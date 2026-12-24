"""Forma del cuerpo que el addon manda a ``POST /v1/rules/evaluate`` (puro, sin Odoo).

El cuerpo cumple el contrato de ``EvaluationRequestSchema``: ``agentTrustScore`` es un entero 0..100 o se omite (nunca
``null``), ``priceCents`` no es negativo, hay como mucho 500 líneas y 50 códigos. Todo va acotado y lo que no cabe se
DECLARA en ``_context_unavailable``, nunca se recorta en silencio.
"""
from typing import Optional

CONTEXT_UNAVAILABLE_KEY = "_context_unavailable"  # lista de datos que no se pudieron leer: nunca se manda vacío como verdad
MAX_LINES = 500
MAX_CODES = 50
MAX_INT = 10**12
# Líneas que Odoo añade solas (descuentos/recompensas, envío, anticipos): no son lo que el comprador eligió.
SPECIAL_LINE_FLAGS = ("is_reward_line", "is_delivery", "is_downpayment")


def is_product_line(line) -> bool:
    return bool(getattr(line, "product_id", None)) and not getattr(line, "display_type", False) and not any(
        getattr(line, flag, False) is True for flag in SPECIAL_LINE_FLAGS
    )


def product_lines(order) -> list:
    return [l for l in order.order_line if is_product_line(l)]


def bounded_int(value, upper: int = MAX_INT) -> int:
    """Entero ``0 <= n <= upper``: sin negativos (descuentos), sin NaN ni infinitos."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0
    if number != number:  # NaN
        return 0
    return int(max(0, min(round(number), upper)))


def trust_score(value) -> Optional[int]:
    """Entero 0..100 o ``None`` (y entonces la clave se OMITE; nunca ``null``)."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number:
        return None
    return int(max(0, min(round(number), 100)))


def line_item(line) -> dict:
    return {
        "id": str(line.product_id.id),
        "qty": bounded_int(line.product_uom_qty),
        "priceCents": bounded_int(line.price_unit * 100),
    }


def capped(items: list, limit: int) -> tuple:
    """``(items, None)`` si caben; si no, ``([], True)``: ni un recorte silencioso ni una lista a medias."""
    return (items, False) if len(items) <= limit else ([], True)
