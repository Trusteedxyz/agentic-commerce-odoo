"""``payment.transaction``: evaluar el pedido ANTES de cobrar, retener por transacción lo cobrado sin confirmar.

Punto único: toda transacción en línea de un pedido de venta se crea con ``sale_order_ids``: la tienda web
(``website_sale/controllers/payment.py:73``) y el portal de presupuestos y los enlaces de pago
(``sale/controllers/portal.py:410``). Engancharse a ``create`` no depende de ``website_sale`` (el addon se instala sin él).
"""
import logging
import threading
from datetime import timedelta

from odoo import _, api, fields, models

from . import cobro_state, payment_gate
from .sale_order_enforcement import _reraise_if_db_error

_logger = logging.getLogger(__name__)
_NOT_AN_ORDER_PAYMENT = ("validation", "refund")
STUCK_MIN_AGE_HOURS = 1.0  # mismo umbral que la tarea que retiene los atascados


class PaymentTransaction(models.Model):
    _inherit = "payment.transaction"

    @api.model_create_multi
    def create(self, vals_list):
        orders = self.env["sale.order"].sudo()
        providers = self.env["payment.provider"].sudo()
        for vals in vals_list:
            if vals.get("operation") in _NOT_AN_ORDER_PAYMENT:
                continue
            order_ids = payment_gate.order_ids_from_commands(vals.get("sale_order_ids"))
            if not order_ids:
                continue
            code = providers.browse(vals["provider_id"]).code if vals.get("provider_id") else ""
            for order in orders.browse(order_ids).filtered(lambda o: o.state in ("draft", "sent")):
                order._trusteed_prepay_check(code or "")
        records = super().create(vals_list)
        agent_made = records.browse()
        for vals, tx in zip(vals_list, records):
            if vals.get("operation") not in _NOT_AN_ORDER_PAYMENT and self._trusteed_agent_created(
                    payment_gate.order_ids_from_commands(vals.get("sale_order_ids"))):
                agent_made |= tx
        if agent_made:
            cobro_state.set_agent_payment(agent_made)
        return records

    def _trusteed_agent_created(self, order_ids) -> bool:
        """¿Crea este pago un agente? Credencial VERIFICADA (la marca de la evaluación previa al cobro) y una sesión que no es
        pública ni de portal: quien paga desde el navegador de un enlace cuenta como persona, con la credencial que tenga el pedido."""
        if not order_ids or self.env.user.sudo().share:
            return False
        orders = self.env["sale.order"].sudo().browse(order_ids).filtered(lambda o: o.state in ("draft", "sent"))
        token = self.env.context.get("trusteed_agent_token")
        return bool(orders) and all(o._trusteed_token_verified(o.x_trusteed_agent_token or token) for o in orders)

    def _post_process(self):
        """Sin las tablas de marcas (ficheros nuevos, base sin actualizar) NO se procesa un cobro viejo de un pedido sin confirmar.

        El reintento de Odoo lo confirmaría y la migración ya no lo vería: quedaría confirmado sin aviso. Se deja SIN procesar
        (``is_post_processed`` sigue en falso) para que ``-u`` lo retenga y avise. Lo distingue de un cobro que la pasarela
        notifica tarde la hora del cambio de estado: se fija al llegar la notificación, así que el tardío es reciente.
        """
        if not cobro_state.tables_ready(self.env):
            limit = fields.Datetime.now() - timedelta(hours=STUCK_MIN_AGE_HOURS)
            old = self.filtered(lambda t: t.state in payment_gate.PAID_STATES and t.operation not in _NOT_AN_ORDER_PAYMENT
                                and not t.is_post_processed and t.last_state_change and t.last_state_change < limit
                                and t.sale_order_ids.filtered(lambda o: o.state in ("draft", "sent")))
            if old:
                _logger.warning("Trusteed: %s old paid transaction(s) left unprocessed until the module update "
                                "(%s): the update will hold them and warn", len(old), cobro_state.update_command(self.env))
            self = self - old
        return super(PaymentTransaction, self)._post_process()

    def _check_amount_and_confirm_order(self):
        """Odoo (cron y sondeo) no confirma lo retenido: lo decide el comercio, a mano."""
        held_ids = cobro_state.held_ids(self.env, self)
        held = self.filtered(lambda t: t.id in held_ids)
        return super(PaymentTransaction, self - held)._check_amount_and_confirm_order()

    # ── Pedidos que ya estaban atascados ─────────────────────────────────────────────────────────────

    @api.model
    def _trusteed_stuck_domain(self, min_age_hours: float = STUCK_MIN_AGE_HOURS, agents_only: bool = False) -> list:
        """Cobros hechos, sin post-procesar desde hace más de ``min_age_hours``, de un pedido aún sin confirmar.

        ``agents_only``: solo los PAGOS creados por un agente (``trusteed.tx.agent``: credencial verificada y sesión que no
        es pública ni de portal), no los pedidos que solo llevan un token. Un pago de una persona no se retiene nunca desde
        la tarea horaria: tras una parada de Odoo el reintento de Odoo lo confirma.
        """
        limit = fields.Datetime.now() - timedelta(hours=min_age_hours)
        agent = [("id", "in", cobro_state.stuck_agent_payment_ids(self.env))] if agents_only else []
        return agent + [
            ("state", "in", list(payment_gate.PAID_STATES)),
            ("operation", "not in", list(_NOT_AN_ORDER_PAYMENT)),
            ("is_post_processed", "=", False),
            ("id", "not in", list(cobro_state.held_ids(self.env))),
            ("last_state_change", "<", limit),
            ("sale_order_ids.state", "in", ("draft", "sent")),
        ]

    @api.model
    def _trusteed_mark_paid_unconfirmed(
        self, batch: int = 200, cap: int = 5000, min_age_hours: float = STUCK_MIN_AGE_HOURS, agents_only: bool = False, commit: bool = False,
    ) -> dict:
        """Retiene por TRANSACCIÓN los cobros sin post-procesar cuyo pedido ya alcanzó el importe de confirmación y no se confirmó.

        Repetible y por lotes (con tope ``cap``; ``commit`` guarda cada lote en la tarea programada); un savepoint por pedido: un fallo no deja un lote marcado sin avisos.
        Una tarea por pedido. NO confirma nada. Devuelve un resumen ``{marked, orders, failed, remaining}``.
        """
        summary = {"marked": 0, "orders": 0, "failed": 0, "remaining": 0}
        if not cobro_state.tables_ready(self.env):
            return summary  # base sin actualizar: nada que retener todavía (ya hay un ERROR en el registro)
        failed_ids: list = []
        done_orders: set = set()
        while summary["marked"] < cap:
            domain = self._trusteed_stuck_domain(min_age_hours, agents_only)  # sin lo ya retenido en este lote
            txs = self.sudo().search(domain + [("id", "not in", failed_ids)], limit=min(batch, cap - summary["marked"]))
            if not txs:
                break
            for tx in txs:
                order = tx.sale_order_ids[:1]
                try:
                    with self.env.cr.savepoint():
                        if len(tx.sale_order_ids) != 1 or not order._is_confirmation_amount_reached():
                            failed_ids.append(tx.id)  # no es un atasco nuestro (Odoo no lo habría confirmado)
                            continue
                        cobro_state.set_hold(tx, True)
                        if order.id not in done_orders:
                            order._trusteed_schedule_activity(lambda env: (
                                env._("Paid, not confirmed"),
                                env._("This order has a completed payment but was not confirmed. Decide whether to confirm it or refund it."),
                            ))
                            done_orders.add(order.id)
                            summary["orders"] += 1
                        summary["marked"] += 1
                except Exception as exc:
                    failed_ids.append(tx.id)
                    summary["failed"] += 1
                    _logger.warning("CEL: transaction %s could not be marked: %s", tx.id, exc)
            if commit and not getattr(threading.current_thread(), "testing", False):  # en pruebas no se puede guardar
                self.env.cr.commit()  # tarea programada: cada lote suelta sus filas (no 5000 pedidos bloqueados a la vez)
        domain = self._trusteed_stuck_domain(min_age_hours, agents_only)
        summary["remaining"] = self.sudo().search_count(domain + [("id", "not in", failed_ids)])
        _logger.log(
            logging.WARNING if summary["remaining"] or summary["failed"] else logging.INFO,
            "CEL: paid-unconfirmed orders — %(orders)s orders, %(marked)s transactions held, %(failed)s failed, "
            "%(remaining)s remaining (cap %(cap)s)", {**summary, "cap": cap},
        )
        return summary
