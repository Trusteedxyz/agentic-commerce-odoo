"""Marcas de cobro en tablas PROPIAS: ni una columna nueva en ``sale.order`` ni en ``payment.transaction``.

Un campo almacenado nuevo en un modelo de Odoo necesita su columna, y la columna solo existe tras ``-u trusteed``:
con los ficheros nuevos y la base antigua, Odoo no podría leer NINGÚN pedido. Estas dos tablas son nuestras: si faltan,
solo falla este código, que lo detecta una vez por proceso, lo registra como ERROR y deja pasar a las personas.

- ``trusteed.order.cobro``: huella evaluada antes de cobrar y sello de la credencial de agente ya gastada.
- ``trusteed.tx.hold``: transacción cobrada cuyo pedido no se confirmó; Odoo no la confirma, lo decide el comercio.
- ``trusteed.tx.agent``: pago CREADO por un agente (credencial verificada y sesión que no es pública ni de portal). Solo
  ese pago espera decisión del comercio si una regla lo rechaza tras el cobro; el resto se confirma y se avisa.

Sin permisos de acceso para ningún usuario (ver ``ir.model.access.csv``): solo se escriben desde el código, con sudo.
Se borran en cascada con el pedido o la transacción y no se copian con ellos.
"""
import logging
from typing import Optional

from odoo import api, fields, models

_logger = logging.getLogger(__name__)
_TABLES = ("trusteed_order_cobro", "trusteed_tx_hold", "trusteed_tx_agent")
_REGISTRY_FLAG = "_trusteed_cobro_tables_ready"
ACTIVITY_SUMMARY = "Trusteed: run the module update"


class TrusteedOrderCobro(models.Model):
    _name = "trusteed.order.cobro"
    _description = "Trusteed: payment marks of a sale order"

    order_id = fields.Many2one("sale.order", required=True, ondelete="cascade", index=True)
    eval_fp = fields.Char(help="Fingerprint (order, lines, amount, addresses, payment method, credential, rules) "
                               "evaluated BEFORE the payment.")
    token_spent = fields.Char(help="Stamp that this order's agent credential was already verified and consumed.")
    _sql_constraints = [("order_unique", "unique(order_id)", "One row per order.")]

    def _auto_init(self):
        result = super()._auto_init()
        setattr(self.pool, _REGISTRY_FLAG, None)  # las tablas acaban de crearse (-u): volver a mirar
        return result


class TrusteedTxHold(models.Model):
    _name = "trusteed.tx.hold"
    _description = "Trusteed: payment transaction held for review"

    transaction_id = fields.Many2one("payment.transaction", required=True, ondelete="cascade", index=True)
    _sql_constraints = [("tx_unique", "unique(transaction_id)", "One row per transaction.")]

    def _auto_init(self):
        result = super()._auto_init()
        setattr(self.pool, _REGISTRY_FLAG, None)
        return result


class TrusteedTxAgent(models.Model):
    _name = "trusteed.tx.agent"
    _description = "Trusteed: payment transaction created by a verified agent"

    transaction_id = fields.Many2one("payment.transaction", required=True, ondelete="cascade", index=True)
    _sql_constraints = [("tx_agent_unique", "unique(transaction_id)", "One row per transaction.")]

    def _auto_init(self):
        result = super()._auto_init()
        setattr(self.pool, _REGISTRY_FLAG, None)
        return result


def update_command(env) -> str:
    return f"odoo -d {env.cr.dbname} -u trusteed --stop-after-init"


def tables_ready(env) -> bool:
    """¿Existen las tablas? Se mira UNA vez por registro (proceso); un ``-u`` recarga el registro y vuelve a mirar."""
    registry = getattr(env, "registry", None)
    if registry is None:  # entorno sin registro (dobles de prueba): no hay tablas que mirar
        return False
    state = getattr(registry, _REGISTRY_FLAG, None)
    if state is None:
        env.cr.execute("SELECT bool_and(to_regclass(t) IS NOT NULL) FROM unnest(%s::text[]) AS t", [list(_TABLES)])
        state = bool(env.cr.fetchone()[0])
        setattr(registry, _REGISTRY_FLAG, state)
        if not state:
            _logger.error(
                "Trusteed: the module files are newer than the database (tables %s are missing). "
                "Run the update: %s. Until then the payment checks are reduced: people can buy, agent orders "
                "with a credential are handled as if Trusteed had failed.", ", ".join(_TABLES), update_command(env),
            )
    return state


def _order_row(order):
    return order.env["trusteed.order.cobro"].sudo().search([("order_id", "=", order.id)], limit=1)


def order_marks(order) -> dict:
    """``{"eval_fp": ..., "token_spent": ...}`` del pedido; vacío si no hay marcas o faltan las tablas."""
    if not tables_ready(order.env):
        return {}
    row = _order_row(order)
    return {"eval_fp": row.eval_fp or "", "token_spent": row.token_spent or ""} if row else {}


_ORDER_COLUMNS = ("eval_fp", "token_spent")


def set_order_marks(order, **values) -> bool:
    """Guarda marcas del pedido. ``False`` (sin escribir) si faltan las tablas.

    Un solo ``INSERT … ON CONFLICT DO UPDATE``: dos pagos simultáneos del mismo pedido (portal) no chocan con la
    restricción de unicidad, que Odoo no reintenta.
    """
    if not tables_ready(order.env):
        return False
    unknown = set(values) - set(_ORDER_COLUMNS)
    if unknown:
        raise ValueError(f"unknown order marks: {sorted(unknown)}")
    cols = [c for c in _ORDER_COLUMNS if c in values]
    names = ", ".join(["order_id", *cols])
    marks = ", ".join(["%s"] * (len(cols) + 1))
    sets = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols) or "order_id = EXCLUDED.order_id"
    order.env.cr.execute(
        f"INSERT INTO trusteed_order_cobro ({names}, create_date, write_date) VALUES ({marks}, NOW() AT TIME ZONE 'UTC', NOW() AT TIME ZONE 'UTC') "
        f"ON CONFLICT (order_id) DO UPDATE SET {sets}, write_date = NOW() AT TIME ZONE 'UTC'",
        [order.id, *[values[c] or None for c in cols]],
    )  # nombres de columna fijos (lista blanca); los valores van parametrizados
    order.env["trusteed.order.cobro"].invalidate_model()
    return True


def held_ids(env, transactions=None) -> set:
    """Ids de las transacciones retenidas (entre ``transactions`` si se dan)."""
    if not tables_ready(env):
        return set()
    domain = [("transaction_id", "in", transactions.ids)] if transactions is not None else []
    return set(env["trusteed.tx.hold"].sudo().search(domain).mapped("transaction_id").ids)


def set_hold(transactions, held: bool) -> bool:
    """Retiene o libera transacciones. ``False`` (sin escribir) si faltan las tablas.

    Retener es ``INSERT … ON CONFLICT DO NOTHING``: dos procesos que retienen la misma transacción no chocan.
    """
    env = transactions.env
    if not tables_ready(env):
        return False
    if held:
        for tx_id in set(transactions.ids):
            env.cr.execute(
                "INSERT INTO trusteed_tx_hold (transaction_id, create_date, write_date) "
                "VALUES (%s, NOW() AT TIME ZONE 'UTC', NOW() AT TIME ZONE 'UTC') ON CONFLICT (transaction_id) DO NOTHING",
                [tx_id],
            )
    else:
        env["trusteed.tx.hold"].sudo().search([("transaction_id", "in", transactions.ids)]).unlink()
    env["trusteed.tx.hold"].invalidate_model()
    return True


def set_agent_payment(transactions) -> bool:
    """Marca los pagos como creados por un agente. ``INSERT … ON CONFLICT DO NOTHING``. ``False`` si faltan las tablas."""
    env = transactions.env
    if not tables_ready(env):
        return False
    for tx_id in set(transactions.ids):
        env.cr.execute(
            "INSERT INTO trusteed_tx_agent (transaction_id, create_date, write_date) "
            "VALUES (%s, NOW() AT TIME ZONE 'UTC', NOW() AT TIME ZONE 'UTC') ON CONFLICT (transaction_id) DO NOTHING",
            [tx_id],
        )
    env["trusteed.tx.agent"].invalidate_model()
    return True


def agent_payment_ids(env, transactions) -> set:
    """Ids, entre ``transactions``, de los pagos creados por un agente; vacío si faltan las tablas."""
    if not tables_ready(env) or not transactions.ids:
        return set()
    env.cr.execute("SELECT transaction_id FROM trusteed_tx_agent WHERE transaction_id = ANY(%s)", [list(transactions.ids)])
    return {row[0] for row in env.cr.fetchall()}


def stuck_agent_payment_ids(env) -> list:
    """Pagos de agente cobrados y sin procesar (candidatos a retener); vacío si faltan las tablas."""
    if not tables_ready(env):
        return []
    env.flush_all()
    env.cr.execute(
        "SELECT a.transaction_id FROM trusteed_tx_agent a JOIN payment_transaction t ON t.id = a.transaction_id "
        "WHERE t.state IN ('done', 'authorized') AND NOT COALESCE(t.is_post_processed, FALSE)"
    )
    return [row[0] for row in env.cr.fetchall()]


def close_reminder(env) -> int:
    """Tras el ``-u``: la tarea «run the module update» ya no hace falta. Devuelve cuántas cerró."""
    activities = env["mail.activity"].sudo().search([("summary", "=", ACTIVITY_SUMMARY)])
    count = len(activities)
    activities.unlink()
    return count


def warn_admins(env) -> Optional[int]:
    """Aviso visible: una tarea para quienes administran Trusteed con el comando exacto. Una sola, sin repetir."""
    activity = env["mail.activity"].sudo()
    if activity.search_count([("summary", "=", ACTIVITY_SUMMARY)]):
        return None
    group = env.ref("trusteed.group_admin", raise_if_not_found=False)
    users = (group.users if group else env["res.users"]).filtered(lambda u: u.active and not u.share)
    users = users or env.ref("base.user_admin")
    note = (
        f"The Trusteed module files are newer than the database: the tables {', '.join(_TABLES)} are missing. "
        f"Run: {update_command(env)} and restart. Until then payment checks are reduced and an ERROR is logged."
    )
    for user in users:
        user.partner_id.sudo().activity_schedule(
            "mail.mail_activity_data_todo", summary=ACTIVITY_SUMMARY, note=note, user_id=user.id
        )
    return len(users)
