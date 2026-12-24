"""``sale.order``: evaluar antes de cobrar, reutilizar lo evaluado y atender los pedidos pagados sin confirmar.

Las marcas (huella evaluada, credencial gastada, transacciones retenidas) viven en tablas propias (``cobro_state``), sin
permisos para ningún usuario: un cliente RPC no puede escribirlas (una huella a mano saltaría la evaluación).
"""
import logging
import hashlib
from typing import Optional

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from . import cobro_state
from . import payment_gate as gate
from .sale_order_enforcement import _company_id_of, _reraise_if_db_error

_logger = logging.getLogger(__name__)


class SaleOrderCobro(models.Model):
    _inherit = "sale.order"

    def _register_hook(self):
        result = super()._register_hook()
        ready = cobro_state.tables_ready(self.env)  # si faltan: ERROR en el registro (una vez por proceso)
        try:
            with self.env.cr.savepoint():  # el arranque nunca falla ni queda con la transacción rota por el aviso
                (cobro_state.close_reminder if ready else cobro_state.warn_admins)(self.env)
        except Exception as exc:
            _logger.error("Trusteed: could not %s the update reminder: %s", "close" if ready else "create", exc)
        return result

    # ── Evaluación previa al cobro ───────────────────────────────────────────────────────────────────

    def _trusteed_snapshot_or_none(self):
        company_id = _company_id_of(self)
        if company_id is None:
            return None
        snapshot, _kind, _mode = self._trusteed_cel_snapshot("cobro", company_id)
        return snapshot

    def _trusteed_fingerprint(self, snapshot=None) -> str:
        """Huella de lo que decide una regla: pedido, líneas, importe, direcciones, método de pago, credencial y reglas."""
        token = self.x_trusteed_agent_token or self.env.context.get("trusteed_agent_token") or ""
        return gate.fingerprint(
            order_id=self.id,
            rules=gate.rules_hash(snapshot),
            lines=[
                (l.product_id.id, l.product_uom_qty, l.price_unit, getattr(l, "discount", 0.0) or 0.0)
                for l in self.order_line
                if l.product_id
            ],
            amount_total=self.amount_total,
            currency=self.currency_id.name if self.currency_id else "",
            partner=self.partner_id.id,
            shipping=self.partner_shipping_id,
            invoice=self.partner_invoice_id,
            payment_method=self._trusteed_resolve_payment_method(),
            token_hash=hashlib.sha256(token.encode()).hexdigest() if token else "",
        )

    def _trusteed_evaluation_reusable(self, is_agentic: bool = False) -> bool:
        """¿Hay una evaluación previa al pago, fresca, de este pedido, con estas reglas y sin parada de emergencia?"""
        stored = cobro_state.order_marks(self).get("eval_fp")
        if not isinstance(stored, str) or not stored:
            return False
        try:
            snapshot = self._trusteed_snapshot_or_none()
            if snapshot is None:
                return False
            # La parada de emergencia se comprueba SIEMPRE: una evaluación anterior no la salta.
            if is_agentic and snapshot.get("killSwitch") is True:
                return False
            return gate.still_valid(stored, self._trusteed_fingerprint(snapshot), gate.now())
        except Exception as exc:  # una huella que no se puede calcular no sirve: se evalúa de nuevo
            _reraise_if_db_error(exc)
            _logger.debug("CEL order %s: fingerprint unavailable: %s", self.id, exc)
            return False

    def _trusteed_prepay_check(self, provider_code: str) -> None:
        """Evalúa el pedido ANTES de cobrarlo (al crearse la transacción de pago).

        Lanza el mismo ``ValidationError`` que ``action_confirm``: el comprador ve el rechazo sin que se le cobre.
        Si pasa, recuerda la huella para que la confirmación no repita la evaluación.
        """
        if not cobro_state.tables_ready(self.env):
            return  # base sin actualizar: no se evalúa antes de cobrar (ya hay un ERROR en el registro); se evalúa al confirmar
        order = self.with_context(**gate.PrepayMethod.context(provider_code))
        try:
            if not order._trusteed_cel_enforce(prepay=True):
                return  # evaluado como persona con una credencial sin verificar: no vale como huella del agente
        except ValidationError:
            token = self.env.context.get("trusteed_agent_token") or (self.x_trusteed_agent_token and not self.env.user.sudo().share)
            if token or not gate.payment_taken(self._trusteed_transactions()):
                raise
            # Pago parcial previo y una persona: negarle pagar el resto la dejaría con su dinero dentro y sin salida.
            # Se deja crear la transacción SIN guardar huella; al confirmar, la regla se evalúa y se avisa a la tienda.
            _logger.warning("CEL order %s: a rule rejects it but part of it was already paid: the rest may be paid; review on confirm", self.id)
            return
        try:
            snapshot = order._trusteed_snapshot_or_none()
            if snapshot is not None:
                cobro_state.set_order_marks(self, eval_fp=gate.stamp(order._trusteed_fingerprint(snapshot), gate.now()))
        except Exception as exc:  # sin huella solo se evalúa de nuevo al confirmar
            _reraise_if_db_error(exc)
            _logger.warning("CEL order %s: could not remember the pre-payment evaluation: %s", self.id, exc)

    def _trusteed_remember_spent(self, token: str, agent_id: str, trust_score) -> None:
        try:
            cobro_state.set_order_marks(
                self, token_spent=gate.spent_stamp(self.id, self.amount_total, token, agent_id, trust_score, gate.now())
            )
        except Exception as exc:
            _reraise_if_db_error(exc)
            _logger.warning("CEL order %s: could not remember the spent credential: %s", self.id, exc)

    # ── Pago ya hecho ────────────────────────────────────────────────────────────────────────────────

    def _trusteed_transactions(self):
        """Transacciones del pedido leídas con permisos del sistema: un vendedor normal no las lee."""
        txs = getattr(self.sudo(), "transaction_ids", ())
        # Un reembolso real de Odoo es una transacción hija de la cobrada y NO queda vinculada al pedido: se suma aquí.
        children = getattr(txs, "child_transaction_ids", None)
        return txs | children if children is not None and hasattr(txs, "__or__") else txs

    def _trusteed_held_transactions(self):
        txs = self._trusteed_transactions()
        if not hasattr(txs, "filtered"):
            return txs
        held = cobro_state.held_ids(self.env, txs)
        return txs.filtered(lambda t: t.id in held)

    def _trusteed_merchant_decides(self) -> bool:
        """Pedido retenido que confirma a mano un EMPLEADO: la decisión es del comercio, aunque haya credencial de agente."""
        return bool(self._trusteed_held_transactions()) and not self.env.su and gate.is_employee(self.env)

    def _trusteed_release_holds(self) -> None:
        held = self._trusteed_held_transactions()
        if held:
            cobro_state.set_hold(held, False)

    def action_confirm(self):
        result = super().action_confirm()
        self._trusteed_release_holds()
        return result

    def _action_cancel(self):
        result = super()._action_cancel()
        self._trusteed_release_holds()
        return result

    def _send_payment_succeeded_for_order_mail(self):
        """Un pedido retenido no recibe «el pago se ha confirmado»: no está confirmado y sería mentira."""
        return super(SaleOrderCobro, self.filtered(lambda o: not o._trusteed_held_transactions()))._send_payment_succeeded_for_order_mail()

    # ── Avisos ───────────────────────────────────────────────────────────────────────────────────────

    def _trusteed_activity_user_id(self) -> Optional[int]:
        """A quién va la tarea: vendedor, responsable del equipo o un administrador de ventas activo de la compañía.

        Sin vendedor (lo normal en la web) la tarea iría a OdooBot o al usuario público y nadie la vería.
        """
        order = self.sudo()
        for user in (order.user_id, order.team_id.user_id):
            if user and user.active and not user.share:
                return user.id
        group = self.env.ref("sales_team.group_sale_manager", raise_if_not_found=False)
        if group:
            manager = self.env["res.users"].sudo().search([
                ("groups_id", "in", group.id), ("active", "=", True), ("share", "=", False),
                ("company_ids", "in", order.company_id.id),
            ], limit=1)
            if manager:
                return manager.id
        return None

    def _trusteed_schedule_activity(self, texts) -> bool:
        """Crea la tarea con permisos del sistema, sin notificación por pedido y en el idioma de QUIEN la recibe.

        ``texts(env)`` devuelve ``(resumen, nota)`` traducidos con el ``env`` que se le pasa (el del destinatario); así
        los literales siguen siendo extraíbles por Odoo. Sin destinatario, además del registro deja
        una nota en el propio pedido para que se vea; devuelve ``False`` en ese caso.
        """
        user_id = self._trusteed_activity_user_id()
        if not user_id:
            summary = texts(self.env)[0]
            _logger.warning("CEL order %s: nobody to assign the activity to: %s", self.id, summary)
            try:
                self.sudo().message_post(body=self.env._("%s (no active salesperson or sales manager to assign it to)", summary))
            except Exception as exc:  # una nota que falla no debe tumbar el flujo de pago
                _reraise_if_db_error(exc)
            return False
        user = self.env["res.users"].sudo().browse(user_id)
        summary, note = texts(self.sudo().with_context(lang=user.lang or self.env.lang).env)
        self.sudo().with_context(mail_activity_quick_update=True).activity_schedule(
            "mail.mail_activity_data_todo", summary=summary, note=note, user_id=user_id
        )
        return True

    def _trusteed_flag_paid_block(self, rule: str) -> None:
        """Pago ya hecho y regla incumplida: se confirma y se avisa (tarea) al responsable."""
        _logger.warning(
            "CEL order %s breaks rule %s but the payment was already taken: confirmed, review requested", self.id, rule
        )
        try:
            self._trusteed_schedule_activity(lambda env: (
                env._("Order confirmed after payment: review"),
                env._("The order breaks the rule “%s”, but it was confirmed because the payment had already been taken. Please review it.", rule),
            ))
        except Exception as exc:  # el aviso no puede tumbar la confirmación de un pedido ya cobrado
            _reraise_if_db_error(exc)
            _logger.warning("CEL order %s: could not schedule the review activity: %s", self.id, exc)
