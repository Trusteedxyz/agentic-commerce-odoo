"""El cobro y las reglas: piezas puras (sin Odoo) de la evaluación ANTES de cobrar.

Orden real de Odoo 18 con la pasarela en línea: el cobro (``payment.transaction`` en ``done``/``authorized``) llega ANTES
de ``action_confirm``. Por eso la regla se evalúa antes del cobro y no solo al confirmar. Tres decisiones:

1. Se evalúa al CREAR la transacción (antes de cobrar): un rechazo no llega a cobrar.
2. Lo evaluado vale para la confirmación mientras el pedido no cambie (huella): la credencial del agente es de un solo uso.
3. Si pese a todo hay un cobro hecho, una persona o un agente SIN credencial no se rechaza: se confirma y se avisa.
"""
import hashlib
import json
import time
from typing import Iterable, Optional

# Pasado este tiempo la evaluación previa ya no sirve y se vuelve a evaluar al confirmar.
EVALUATION_TTL_SECONDS = 3600
PAID_STATES = ("done", "authorized")


def now() -> int:
    return int(time.time())


def rules_hash(snapshot) -> str:
    """Huella de la copia de reglas: si el comercio las cambia dentro de la hora, la evaluación previa deja de valer."""
    rules = snapshot.get("rules", []) if isinstance(snapshot, dict) else []
    return hashlib.sha256(json.dumps(rules, sort_keys=True, default=str).encode()).hexdigest()


def fingerprint(*, order_id=None, rules: str = "", lines: Iterable, amount_total, currency, partner, shipping, invoice,
                payment_method: str, token_hash: str) -> str:
    """Huella de lo que decide una regla: líneas, importe, direcciones, método de pago y credencial.

    ``lines``: ``(id de producto, cantidad, precio unitario, descuento)``. ``shipping`` e ``invoice``: el contacto
    (``id``, ``country_id.code``, calle, ciudad, código postal). El orden de las líneas no cuenta.
    """
    def party(p):
        if p is None:
            return None
        country = getattr(getattr(p, "country_id", None), "code", None)
        return [getattr(p, "id", None), country, getattr(p, "street", None), getattr(p, "street2", None),
                getattr(p, "city", None), getattr(p, "zip", None)]

    body = {
        "order": order_id, "rules": rules,
        "lines": sorted([[l[0], float(l[1]), float(l[2]), float(l[3])] for l in lines]),
        "amount": round(float(amount_total), 4), "currency": currency, "partner": partner,
        "shipping": party(shipping), "invoice": party(invoice), "payment": payment_method or "", "token": token_hash or "",
    }
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()


def stamp(fp: str, now: int) -> str:
    return f"{int(now)}:{fp}"


def still_valid(stored: Optional[str], current_fp: str, now: int) -> bool:
    """¿Sigue valiendo la evaluación guardada? Misma huella y no caducada. Basura ⇒ no."""
    if not isinstance(stored, str) or stored.count(":") != 1:
        return False
    ts_raw, fp = stored.split(":")
    try:
        ts = int(ts_raw)
    except ValueError:
        return False
    return fp == current_fp and 0 <= now - ts <= EVALUATION_TTL_SECONDS


def order_ids_from_commands(commands) -> list:
    """Ids de pedido de un valor de creación de ``sale_order_ids`` (comandos ``(6, 0, ids)`` y ``(4, id)``)."""
    ids: list = []
    if not isinstance(commands, (list, tuple)):
        return ids
    for cmd in commands:
        if not isinstance(cmd, (list, tuple)) or not cmd:
            continue
        if cmd[0] == 6 and len(cmd) >= 3 and isinstance(cmd[2], (list, tuple)):
            ids.extend(i for i in cmd[2] if isinstance(i, int))
        elif cmd[0] == 4 and len(cmd) >= 2 and isinstance(cmd[1], int):
            ids.append(cmd[1])
    return ids


def paid_amount(transactions: Iterable) -> float:
    """Dinero cobrado y no devuelto: suma de las transacciones ``done``/``authorized`` que no son validaciones.

    Los reembolsos de Odoo 18 son transacciones ``refund`` con importe NEGATIVO: restan solos.
    """
    return sum(
        float(getattr(tx, "amount", 0) or 0)
        for tx in transactions or []
        if getattr(tx, "state", None) in PAID_STATES and getattr(tx, "operation", None) != "validation"
    )


def payment_taken(transactions: Iterable) -> bool:
    return paid_amount(transactions) > 0


def confirm_despite_block(*, has_payment_taken: bool, has_agent_token: bool) -> bool:
    """Con el pago ya hecho, solo el pago que creó un agente (``has_agent_token``) espera decisión; el resto se confirma pese a la regla."""
    return bool(has_payment_taken) and not has_agent_token


class PrepayMethod:
    """Marcador (objeto, no cadena) del método de pago que se va a usar: el contexto de un cliente RPC solo trae JSON."""
    KEY = "trusteed_prepay_method"
    __slots__ = ("code",)

    def __init__(self, code: str):
        self.code = code

    @classmethod
    def context(cls, code: str) -> dict:
        return {cls.KEY: cls(code or "")}

    @classmethod
    def from_context(cls, context) -> Optional[str]:
        marker = (context or {}).get(cls.KEY)
        return marker.code if isinstance(marker, cls) else None


# ── Credencial del agente: una verificación y un consumo por pedido y credencial ─────────────────────────────

def spent_key(order_id, amount, token: str) -> str:
    return hashlib.sha256(f"{order_id}|{amount}|{token}".encode()).hexdigest()


def spent_stamp(order_id, amount, token: str, agent_id: str, trust_score, now: int) -> str:
    return json.dumps([int(now), spent_key(order_id, amount, token), agent_id, trust_score])


def spent_lookup(stored, order_id, amount, token: str, now: Optional[int]):
    """``(agentId, trustScore)`` si ESTA credencial ya se verificó y consumió para ESTE pedido e importe; si no, ``None``.

    ``now=None``: sin caducidad (con el pago ya hecho la verificación es un hecho pasado; solo quedan las reglas)."""
    try:
        ts, key, agent_id, score = json.loads(stored)
    except (TypeError, ValueError):
        return None
    if not isinstance(ts, int) or not isinstance(agent_id, str) or (now is not None and not 0 <= now - ts <= EVALUATION_TTL_SECONDS):
        return None
    return (agent_id, score) if key == spent_key(order_id, amount, token) else None


def is_employee(env) -> bool:
    """¿Quien actúa es personal de la tienda (panel)? Ante la duda, no."""
    try:
        return bool(env.user.has_group("base.group_user"))
    except Exception:
        return False
