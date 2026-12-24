"""Pruebas del cobro contra el Odoo REAL (sin dobles de ORM ni de permisos).

Se ejecutan con: odoo -d <bd> -u trusteed --test-enable --test-tags /trusteed
Solo se sustituye lo que está fuera de Odoo: el servidor de reglas (``_trusteed_cel_enforce_unguarded`` /
``_trusteed_cel_call_layer2``) y la copia firmada de reglas (``_trusteed_snapshot_or_none``).
"""
import importlib
from contextlib import ExitStack
import json
import threading
from collections import deque

from datetime import timedelta
from unittest.mock import patch

from psycopg2 import errors as errors_pg

from odoo import SUPERUSER_ID, api, fields
from odoo.sql_db import db_connect
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.trusteed.models import cobro_state, payment_gate as gate
from odoo.addons.trusteed.models.sale_order_enforcement import SaleOrderEnforcement, _rule_block

SNAPSHOT = {"merchantId": "m-test", "rules": [{"ruleCode": "R030.simple-controls", "mode": "ENFORCE"}]}
BLOCK = "odoo.addons.trusteed.models.sale_order_enforcement.SaleOrderEnforcement._trusteed_cel_enforce_unguarded"
SNAP = "odoo.addons.trusteed.models.sale_order_cobro.SaleOrderCobro._trusteed_snapshot_or_none"
NO_PAYMENT = "odoo.addons.account_payment.models.payment_transaction.PaymentTransaction._create_payment"  # sin contabilidad en el lab


def _blocks(self, token):
    raise _rule_block("trusteed:R030.simple-controls — x evaluationId=e1", "R030.simple-controls")


def _person_blocks(this, token):
    """Evaluador de mentira: con credencial, el rechazo de identidad (R001); sin ella, la regla R030."""
    if token:
        raise ValidationError("trusteed:R001 — Agent identity not verified. evaluationId=e1")
    raise _rule_block("trusteed:R030.simple-controls — x evaluationId=e1", "R030.simple-controls")


@tagged("post_install", "-at_install", "trusteed")
class TestCobro(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.partner = env["res.partner"].create({"name": "Buyer Lab"})
        cls.product = env["product.product"].create({"name": "Shirt", "list_price": 100.0, "taxes_id": False})
        cls.provider = env["payment.provider"].search([], limit=1)
        cls.method = env["payment.method"].search([], limit=1)
        group_s = env.ref("sales_team.group_sale_salesman")
        group_m = env.ref("sales_team.group_sale_manager")
        mk = lambda login, groups: env["res.users"].with_context(no_reset_password=True).create(
            {"name": login, "login": login, "email": login + "@lab.test", "groups_id": [(6, 0, [g.id for g in groups])]})
        cls.salesman = mk("vendedor-lab", [env.ref("base.group_user"), group_s])
        cls.manager = mk("gestor-lab", [env.ref("base.group_user"), group_m])

    # ── ayudas ───────────────────────────────────────────────────────────────────────────────────
    def order(self, **extra):
        vals = {"partner_id": self.partner.id, "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 1})]}
        vals.update(extra)
        o = self.env["sale.order"].create(vals)
        o.require_payment = True
        o.prepayment_percent = 1.0
        return o

    def raw_tx(self, order, ref, state="draft"):
        """Creación SIN sustituir nada: aquí corre la evaluación previa al cobro."""
        return self.env["payment.transaction"].sudo().create({
            "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": order.amount_total,
            "currency_id": order.currency_id.id, "partner_id": order.partner_id.id, "reference": ref,
            "sale_order_ids": [(6, 0, [order.id])], "operation": "online_direct"})

    def tx(self, order, state="done", amount=None, operation="online_direct", age_hours=2, processed=False, ref=None):
        # La evaluación (servidor de reglas) y la copia firmada son lo único externo: aquí pasan sin guardar huella.
        with patch(BLOCK, lambda self, t: None), patch(SNAP, lambda self: None):
            t = self.env["payment.transaction"].sudo().create({
                "provider_id": self.provider.id, "payment_method_id": self.method.id,
                "amount": order.amount_total if amount is None else amount, "currency_id": order.currency_id.id,
                "partner_id": order.partner_id.id, "reference": ref or f"LAB-{order.id}-{state}-{operation}-{age_hours}",
                "sale_order_ids": [(6, 0, [order.id])], "operation": operation,
            })
        t.write({"state": state, "is_post_processed": processed,
                 "last_state_change": fields.Datetime.now() - timedelta(hours=age_hours)})
        order.invalidate_recordset()
        return t

    def held(self, tx):
        return tx.id in cobro_state.held_ids(self.env)

    def activities(self, order, summary=None):
        acts = self.env["mail.activity"].sudo().search([("res_model", "=", "sale.order"), ("res_id", "=", order.id)])
        return acts.filtered(lambda a: not summary or a.summary == summary)

    # ── 1. evaluar al crear la transacción, antes de cobrar ──────────────────────────────────────
    def test_rule_blocks_before_the_transaction_exists(self):
        o = self.order()
        before = self.env["payment.transaction"].sudo().search_count([])
        with patch(BLOCK, _blocks), self.assertRaises(ValidationError):
            self.env["payment.transaction"].sudo().create({
                "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": 100.0,
                "currency_id": o.currency_id.id, "partner_id": self.partner.id, "reference": "LAB-NO-1",
                "sale_order_ids": [(6, 0, [o.id])], "operation": "online_direct"})
        self.assertEqual(self.env["payment.transaction"].sudo().search_count([]), before)

    def test_public_user_is_blocked_before_charging(self):
        o = self.order()
        public = self.env.ref("base.public_user")
        with patch(BLOCK, _blocks), self.assertRaises(ValidationError):
            self.env["payment.transaction"].with_user(public).sudo().create({
                "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": 100.0,
                "currency_id": o.currency_id.id, "partner_id": self.partner.id, "reference": "LAB-NO-2",
                "sale_order_ids": [(6, 0, [o.id])], "operation": "online_direct"})

    def test_refunds_and_validations_are_not_evaluated(self):
        o = self.order()
        calls = []
        with patch(BLOCK, lambda self, t: calls.append(1)):
            for op in ("refund", "validation"):
                self.tx(o, state="draft", operation=op)
        self.assertEqual(calls, [])

    def test_a_pass_stores_the_fingerprint_and_the_confirmation_does_not_evaluate_again(self):
        o = self.order()
        calls = []
        with patch(BLOCK, lambda self, t: calls.append(1)), patch(SNAP, lambda self: SNAPSHOT):
            t = self.raw_tx(o, "LAB-FP-1")
            self.assertTrue(cobro_state.order_marks(o).get("eval_fp"))
            self.assertEqual(len(calls), 1)
            t.write({"state": "done"})  # el cobro ya ocurrió: el método resuelto sale de la transacción, como antes de cobrar
            o.invalidate_recordset()
            o.action_confirm()
        self.assertEqual(len(calls), 1, "la confirmación repitió la evaluación")
        self.assertEqual(o.state, "sale")

    def test_a_changed_order_is_evaluated_again(self):
        o = self.order()
        calls = []
        with patch(BLOCK, lambda self, t: calls.append(1)), patch(SNAP, lambda self: SNAPSHOT):
            self.raw_tx(o, "LAB-FP-2")
            o.order_line.price_unit = 5.0
            o.action_confirm()
        self.assertEqual(len(calls), 2)

    def test_changed_rules_are_evaluated_again(self):
        o = self.order()
        calls = []
        with patch(BLOCK, lambda self, t: calls.append(1)):
            with patch(SNAP, lambda self: SNAPSHOT):
                self.raw_tx(o, "LAB-FP-3")
            with patch(SNAP, lambda self: {**SNAPSHOT, "rules": []}):
                o.action_confirm()
        self.assertEqual(len(calls), 2)

    def test_kill_switch_is_checked_even_with_a_stored_evaluation(self):
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        calls = []
        with patch(BLOCK, lambda self, t: calls.append(1)), patch(SNAP, lambda self: SNAPSHOT):
            self.raw_tx(o, "LAB-FP-4")
        with patch(BLOCK, lambda self, t: calls.append(2)), patch(SNAP, lambda self: {**SNAPSHOT, "killSwitch": True}):
            o.action_confirm()
        self.assertEqual(calls, [1, 2])

    def test_no_false_confirmed_after_payment_activity_from_the_prepay_check(self):
        o = self.order()
        self.tx(o, state="done", amount=30.0, age_hours=0)  # anticipo del 30 % ya cobrado
        with patch(BLOCK, _blocks):
            self.raw_tx(o, "LAB-FP-5")  # pago parcial previo: se deja pagar el resto (ver la prueba de pago parcial)
        self.assertEqual(self.activities(o, "Order confirmed after payment: review").ids, [])
        self.assertEqual(o.state, "draft")

    # ── 2. marcas en tablas propias, sin permisos ────────────────────────────────────────────────
    def test_the_marks_cannot_be_read_or_written_by_a_user(self):
        o = self.order()
        cobro_state.set_order_marks(o, eval_fp="1:a")
        for model, vals in (("trusteed.order.cobro", {"order_id": o.id, "eval_fp": "9999999999:abc"}),
                            ("trusteed.tx.hold", {"transaction_id": self.tx(o).id})):
            with self.assertRaises(AccessError):
                self.env[model].with_user(self.manager).create(vals)
            with self.assertRaises(AccessError):
                self.env[model].with_user(self.manager).search([])
        self.assertEqual(cobro_state.order_marks(o).get("eval_fp"), "1:a")

    def test_the_marks_go_with_the_order_and_are_not_copied(self):
        o = self.order()
        t = self.tx(o)
        cobro_state.set_order_marks(o, eval_fp="1:a", token_spent="x")
        cobro_state.set_hold(t, True)
        self.assertFalse(cobro_state.order_marks(o.copy()))
        o.sudo().action_cancel()
        self.assertFalse(self.held(t), "la retención se libera al cancelar")
        o.sudo().unlink()
        self.assertFalse(self.env["trusteed.order.cobro"].sudo().search([("order_id", "=", o.id)]))

    def test_two_simultaneous_payments_of_one_order_do_not_collide(self):
        """Dos transacciones REALES (conexiones propias, datos confirmados) marcan el mismo pedido a la vez: la segunda
        espera a la primera y no falla con «One row per order» (Odoo no reintenta esa excepción)."""
        dbname = self.env.cr.dbname
        setup = db_connect(dbname).cursor()
        env0 = api.Environment(setup, SUPERUSER_ID, {})
        order = env0["sale.order"].create({"partner_id": env0["res.partner"].create({"name": "Concurrent Lab"}).id})
        tx = env0["payment.transaction"].create({
            "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": 1.0,
            "currency_id": env0.company.currency_id.id, "partner_id": order.partner_id.id,
            "reference": "LAB-CONC-1", "sale_order_ids": [(6, 0, order.ids)],
        })
        ids = (order.id, tx.id, order.partner_id.id)
        setup.commit()
        setup.close()
        errors, first_written = [], threading.Event()

        retried = []

        def mark(env, name):
            cobro_state.set_order_marks(env["sale.order"].browse(ids[0]), eval_fp=f"1:{name}")
            cobro_state.set_hold(env["payment.transaction"].browse(ids[1]), True)

        def pay(env, name, wait_for=None, signal=None):
            if wait_for:
                wait_for.wait(10)
            try:
                mark(env, name)
                if signal:
                    signal.set()
                    threading.Event().wait(0.7)  # el primero sigue sin confirmar mientras el segundo ya escribe
                env.cr.commit()
            except errors_pg.SerializationFailure:
                retried.append(name)  # Odoo lo reintenta (service.model.retrying): se repite abajo
                env.cr.rollback()
            except Exception as exc:  # noqa: BLE001 - se recoge para fallar en el hilo principal
                errors.append((name, repr(exc)))
                env.cr.rollback()

        # Los entornos se crean en el hilo principal: ``Registry(db)`` toma un cerrojo que el arranque de las pruebas tiene.
        crs = [db_connect(dbname).cursor() for _ in range(2)]
        envs = [api.Environment(cr, SUPERUSER_ID, {}) for cr in crs]
        one = threading.Thread(target=pay, args=(envs[0], "a", None, first_written))
        two = threading.Thread(target=pay, args=(envs[1], "b", first_written))
        try:
            one.start()
            two.start()
            one.join(30)
            two.join(30)
            self.assertFalse(one.is_alive() or two.is_alive(), "un hilo se quedó esperando")
            for name in retried:  # el reintento de Odoo: transacción nueva
                cr = db_connect(dbname).cursor()
                crs.append(cr)
                mark(api.Environment(cr, SUPERUSER_ID, {}), name)
                cr.commit()
            self.assertEqual(errors, [], "un error que Odoo NO reintenta (p. ej. restricción de unicidad)")
            self.assertLessEqual(len(retried), 1, "solo el segundo puede necesitar un reintento")
            check = db_connect(dbname).cursor()
            try:
                env = api.Environment(check, SUPERUSER_ID, {})
                self.assertEqual(env["trusteed.order.cobro"].search_count([("order_id", "=", ids[0])]), 1)
                self.assertEqual(env["trusteed.tx.hold"].search_count([("transaction_id", "=", ids[1])]), 1)
                self.assertIn(cobro_state.order_marks(env["sale.order"].browse(ids[0]))["eval_fp"], ("1:a", "1:b"))
            finally:
                check.close()
        finally:
            for cr in crs:
                cr.close()
            clean = db_connect(dbname).cursor()
            env = api.Environment(clean, SUPERUSER_ID, {})
            env["payment.transaction"].browse(ids[1]).unlink()
            env["sale.order"].browse(ids[0]).unlink()
            env["res.partner"].browse(ids[2]).unlink()
            clean.commit()
            clean.close()

    def test_no_new_stored_field_in_odoo_models(self):
        self.assertFalse(hasattr(self.env["sale.order"], "x_trusteed_eval_fp"))
        self.assertNotIn("x_trusteed_review_hold", self.env["payment.transaction"]._fields)

    def test_internal_write_does_work(self):
        o = self.order()
        cobro_state.set_order_marks(o, eval_fp="1:a")
        self.assertEqual(cobro_state.order_marks(o).get("eval_fp"), "1:a")

    # ── 3. marcar atascados por transacción ──────────────────────────────────────────────────────
    def test_marks_the_stuck_transaction_once_with_one_activity_for_the_manager(self):
        o = self.order()  # sin vendedor, como en la web
        o.user_id = False
        t = self.tx(o)
        summary = self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        self.assertTrue(self.held(t))
        # >=: la base de pruebas puede traer pedidos atascados de otros usos; los propios se comprueban abajo
        self.assertGreaterEqual((summary["marked"], summary["orders"]), (1, 1))
        acts = self.activities(o, "Paid, not confirmed")
        self.assertEqual(len(acts), 1)
        self.assertFalse(acts.user_id.share)
        self.assertNotIn(acts.user_id.id, (self.env.ref("base.user_root").id, self.env.ref("base.public_user").id))
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        self.assertEqual(len(self.activities(o, "Paid, not confirmed")), 1, "se repitió el aviso")

    def test_a_healthy_recent_payment_is_not_held(self):
        o = self.order()
        t = self.tx(o, age_hours=0)
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        self.assertFalse(self.held(t))

    def test_a_partial_down_payment_is_not_held(self):
        o = self.order()
        t = self.tx(o, amount=30.0)
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        self.assertFalse(self.held(t))

    def test_processed_refund_validation_and_pending_are_not_held(self):
        o = self.order()
        ts = [self.tx(o, processed=True, ref="LAB-P1"), self.tx(o, state="pending", ref="LAB-P2"),
              self.tx(o, state="done", operation="validation", ref="LAB-P3"), self.tx(o, state="done", amount=-10.0, operation="refund", ref="LAB-P4")]
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        self.assertFalse(any(self.held(t) for t in ts))

    def test_activity_assignment_order(self):
        o = self.order(user_id=self.salesman.id)
        self.assertEqual(o._trusteed_activity_user_id(), self.salesman.id)
        o.user_id = False
        team = self.env["crm.team"].create({"name": "T", "user_id": self.manager.id}) if "crm.team" in self.env else None
        if team:
            o.team_id = team
            self.assertEqual(o._trusteed_activity_user_id(), self.manager.id)

    def test_held_transaction_is_not_auto_confirmed_and_no_buyer_mail(self):
        o = self.order()
        t = self.tx(o)
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        mails = []
        with patch("odoo.addons.sale.models.sale_order.SaleOrder._send_payment_succeeded_for_order_mail", lambda s: mails.append(s.ids)), \
                patch(BLOCK, lambda self, t: None):
            t._check_amount_and_confirm_order()      # lo que hace el cron/sondeo de Odoo
            o._send_payment_succeeded_for_order_mail()  # y el correo «pago confirmado» que prepara a continuación
        self.assertEqual(o.state, "draft")
        self.assertFalse([m for m in mails if m], "salió el correo «pago confirmado» de un pedido retenido")

    def test_unheld_transaction_is_auto_confirmed(self):
        o = self.order()
        t = self.tx(o)
        with patch(BLOCK, lambda self, t: None):
            t._check_amount_and_confirm_order()
        self.assertEqual(o.state, "sale")

    def test_manual_confirmation_releases_the_hold_without_a_second_task(self):
        o = self.order(user_id=self.salesman.id)
        t = self.tx(o)
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        with patch(BLOCK, _blocks):
            o.with_user(self.manager).action_confirm()
        self.assertEqual(o.state, "sale")
        self.assertFalse(self.held(t))
        self.assertEqual(self.activities(o, "Order confirmed after payment: review").ids, [])

    def test_agent_with_credential_held_order_can_be_confirmed_by_an_employee(self):
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        self.tx(o)
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        with patch(BLOCK, _blocks):
            o.with_user(self.manager).action_confirm()
        self.assertEqual(o.state, "sale")

    def test_cancelling_releases_the_hold(self):
        o = self.order()
        t = self.tx(o)
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        o._action_cancel()
        self.assertFalse(self.held(t))

    # ── 4. pedido pagado: se confirma y se avisa; permisos reales ────────────────────────────────
    def test_salesman_confirms_a_paid_order_without_access_error(self):
        o = self.order(user_id=self.salesman.id)
        self.tx(o, age_hours=0, ref="LAB-S1")
        with patch(BLOCK, _blocks):
            o.with_user(self.salesman).action_confirm()
        self.assertEqual(o.state, "sale")
        acts = self.activities(o, "Order confirmed after payment: review")
        self.assertEqual(len(acts), 1)
        self.assertEqual(acts.user_id, self.salesman)

    def test_unpaid_order_still_blocks(self):
        o = self.order(user_id=self.salesman.id)
        with patch(BLOCK, _blocks), self.assertRaises(ValidationError):
            o.with_user(self.salesman).action_confirm()
        self.assertEqual(o.state, "draft")

    def test_pending_transfer_still_blocks_the_manual_confirmation(self):
        o = self.order()
        self.tx(o, state="pending", age_hours=0, ref="LAB-T1")
        with patch(BLOCK, _blocks), self.assertRaises(ValidationError):
            o.with_user(self.manager).action_confirm()

    def test_paid_order_blocked_rule_carries_trusteed_rule(self):
        o = self.order()
        with patch("odoo.addons.trusteed.models.sale_order_enforcement.SaleOrderEnforcement._trusteed_cel_snapshot",
                   lambda self, e, c: ({"merchantId": "m", "rules": [{"ruleCode": "R030.simple-controls", "enabled": True, "mode": "enforce"}]}, None, "balanced")), \
                patch("odoo.addons.trusteed.models.sale_order_enforcement.SaleOrderEnforcement._trusteed_cel_call_layer2",
                      lambda self, *a, **k: {"decision": "BLOCK", "ruleCode": "R030.simple-controls", "evaluationId": "e9", "agent_reason": None}):
            with self.assertRaises(ValidationError) as ctx:
                o._trusteed_cel_enforce_unguarded(None)
        self.assertEqual(ctx.exception.trusteed_rule, "R030.simple-controls")

    # ── 5. dinero cobrado ────────────────────────────────────────────────────────────────────────
    def test_payment_taken_nets_refunds_and_ignores_validations(self):
        o = self.order()
        a = self.tx(o, amount=100.0, ref="LAB-N1")
        v = self.tx(o, state="done", amount=0.0, operation="validation", ref="LAB-N2")
        r = self.tx(o, state="done", amount=-100.0, operation="refund", ref="LAB-N3")
        self.assertTrue(gate.payment_taken(a + v))
        self.assertFalse(gate.payment_taken(a + v + r))
        self.assertFalse(gate.payment_taken(v))

    # ── 6. la credencial no se gasta dos veces ───────────────────────────────────────────────────
    def test_spent_credential_is_not_verified_nor_consumed_again(self):
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        o._trusteed_remember_spent("tok.tok.tok", "did:web:a", 80.0)
        self.assertTrue(cobro_state.order_marks(o).get("token_spent"))
        with patch("odoo.addons.trusteed.models.sale_order_enforcement.SaleOrderEnforcement._trusteed_cel_snapshot",
                   lambda self, e, c: ({"merchantId": "m", "rules": []}, None, "balanced")), \
                patch("odoo.addons.trusteed.models.enforcement_token_verifier.verify_agent_token",
                      side_effect=AssertionError("verified again")), \
                patch("odoo.addons.trusteed.models.sale_order_enforcement._consume_nonce_with_failure_mode",
                      side_effect=AssertionError("consumed again")):
            o._trusteed_cel_enforce_unguarded("tok.tok.tok")  # no lanza

    def test_spent_credential_does_not_serve_another_order_or_amount(self):
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        o._trusteed_remember_spent("tok.tok.tok", "did:web:a", 80.0)
        stamp = cobro_state.order_marks(o).get("token_spent")
        self.assertIsNone(gate.spent_lookup(stamp, o.id + 1, o.amount_total, "tok.tok.tok", gate.now()))
        self.assertIsNone(gate.spent_lookup(stamp, o.id, o.amount_total + 1, "tok.tok.tok", gate.now()))
        self.assertIsNone(gate.spent_lookup(stamp, o.id, o.amount_total, "other.tok.en", gate.now()))

    # ── 7. migración ─────────────────────────────────────────────────────────────────────────────
    def test_migration_marks_stuck_orders_and_survives_a_failure(self):
        o = self.order()
        t = self.tx(o)
        from importlib import util
        import os
        path = os.path.join(os.path.dirname(importlib.import_module("odoo.addons.trusteed").__file__), "migrations", "18.0.1.2.13", "post-migration.py")
        spec = util.spec_from_file_location("trusteed_mig", path)
        mig = util.module_from_spec(spec)
        spec.loader.exec_module(mig)
        mig.migrate(self.env.cr, "18.0.1.2.12")
        t.invalidate_recordset()
        self.assertTrue(self.held(t))
        # un error de base de datos dentro de la migración no la tumba ni deja el cursor roto
        with patch.object(type(self.env["payment.transaction"]), "_trusteed_mark_paid_unconfirmed",
                          side_effect=Exception("boom")):
            mig.migrate(self.env.cr, "18.0.1.2.12")
        self.env.cr.execute("SELECT 1")

    def test_one_failing_order_does_not_leave_the_rest_without_tasks(self):
        o1, o2 = self.order(), self.order()
        t1, t2 = self.tx(o1, ref="LAB-F1"), self.tx(o2, ref="LAB-F2")
        original = type(o1)._trusteed_schedule_activity
        def flaky(self, texts):
            if self.id == o1.id:
                raise Exception("no se puede avisar")
            return original(self, texts)
        with patch.object(type(o1), "_trusteed_schedule_activity", flaky):
            summary = self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        self.assertEqual(summary["failed"], 1)
        self.assertFalse(self.held(t1), "el lote quedó marcado sin aviso")
        self.assertTrue(self.held(t2))

    # ── 8. traducciones cargadas como lo hace Odoo ───────────────────────────────────────────────
    def test_translations_are_loaded_by_odoo(self):
        from odoo.tools.translate import code_translations
        for lang in ("es_ES", "de_DE", "fr_FR", "nl_NL"):
            tr = code_translations.get_python_translations("trusteed", lang)
            self.assertIn("Paid, not confirmed", tr, lang)
            self.assertNotIn(tr["Paid, not confirmed"], ("", "Paid, not confirmed"), lang)

    def test_hourly_cron_agent_with_credential_rejected_after_charge_is_held_and_flagged_once(self):
        cron = self.env.ref("trusteed.ir_cron_paid_unconfirmed")
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        o._trusteed_remember_spent("tok.tok.tok", "did:web:a", o.amount_total)  # credencial VERIFICADA y consumida
        t = self.tx(o)
        cron.sudo().method_direct_trigger()
        cron.sudo().method_direct_trigger()
        self.assertTrue(self.held(t))
        self.assertEqual(len(self.activities(o)), 1, "debe avisar una sola vez")

    def test_hourly_cron_never_holds_a_healthy_person_two_hours_unprocessed_and_odoo_confirms_it(self):
        cron = self.env.ref("trusteed.ir_cron_paid_unconfirmed")
        o = self.order()  # persona: sin credencial de agente
        t = self.tx(o, age_hours=2)
        cron.sudo().method_direct_trigger()
        self.assertFalse(self.held(t), "a una persona no se la retiene")
        self.assertEqual(len(self.activities(o)), 0, "ni se avisa")
        with patch(BLOCK, lambda self, t: None):
            t._check_amount_and_confirm_order()  # el reintento de Odoo, tras la parada
        self.assertEqual(o.state, "sale")

    # ── 8b. ficheros nuevos, base sin actualizar (faltan las tablas de marcas) ──────────────────────
    def no_tables(self):
        """Quita las tablas dentro de la transacción de la prueba (DDL transaccional: se deshace al terminar)."""
        self.env.cr.execute("DROP TABLE trusteed_tx_hold, trusteed_order_cobro")
        flag = "_trusteed_cobro_tables_ready"
        setattr(self.env.registry, flag, None)
        self.addCleanup(setattr, self.env.registry, flag, None)

    def update_done(self):
        """Lo que hace ``-u trusteed``: crear las tablas (``_auto_init`` de los dos modelos) sin reiniciar el proceso."""
        with patch.object(self.env.registry, "_post_init_queue", deque(), create=True):
            self.env["trusteed.order.cobro"]._auto_init()
            self.env["trusteed.tx.hold"]._auto_init()

    def hook(self):
        self.env["sale.order"]._register_hook()

    def test_tables_missing_a_person_buys_and_confirms_without_a_pre_payment_evaluation(self):
        self.no_tables()
        o = self.order()
        calls = []
        with patch(BLOCK, lambda self, t: calls.append(1)), patch(SNAP, lambda self: SNAPSHOT):
            self.raw_tx(o, "LAB-NT-1")  # crear la transacción no falla ni evalúa antes de cobrar
            self.assertEqual(calls, [])
            o.action_confirm()  # la evaluación llega una sola vez, al confirmar
        self.assertEqual((o.state, calls), ("sale", [1]))
        self.assertEqual(cobro_state.order_marks(o), {})

    def test_tables_missing_an_agent_order_is_evaluated_once_and_a_rule_still_rejects_it(self):
        self.no_tables()
        ok, bad = self.order(x_trusteed_agent_token="tok.tok.tok"), self.order(x_trusteed_agent_token="tok.tok.tok")
        calls = []
        with patch(BLOCK, lambda self, t: calls.append(1)), patch(SNAP, lambda self: SNAPSHOT):
            ok._trusteed_remember_spent("tok.tok.tok", "did:web:a", 80.0)  # sin tabla: ni falla ni guarda
            ok.action_confirm()
        self.assertEqual((ok.state, calls), ("sale", [1]))
        with patch(BLOCK, _blocks), patch(SNAP, lambda self: SNAPSHOT), self.assertRaises(ValidationError):
            bad.action_confirm()
        self.assertEqual(bad.state, "draft")
        self.assertEqual(self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed(),
                         {"marked": 0, "orders": 0, "failed": 0, "remaining": 0})

    def test_tables_missing_one_error_one_task_however_many_times_it_is_noticed(self):
        self.no_tables()
        self.env["mail.activity"].sudo().search([("summary", "=", cobro_state.ACTIVITY_SUMMARY)]).unlink()
        with self.assertLogs("odoo.addons.trusteed.models.cobro_state", "ERROR") as logs:
            for _ in range(3):
                self.hook()
                cobro_state.order_marks(self.order())
                cobro_state.held_ids(self.env)
        self.assertEqual(len(logs.records), 1)
        self.assertIn("odoo -d %s -u trusteed --stop-after-init" % self.env.cr.dbname, logs.output[0])
        acts = self.env["mail.activity"].sudo().search([("summary", "=", cobro_state.ACTIVITY_SUMMARY)])
        self.assertEqual(len(acts), len(acts.user_id), "una tarea por administrador, ninguna repetida")
        self.assertEqual(len(acts), len(set(acts.user_id.ids)))
        self.assertIn("-u trusteed --stop-after-init", acts[:1].note)

    def test_the_startup_notice_cannot_break_the_transaction(self):
        self.no_tables()

        def bad_sql(env):
            env.cr.execute("SELECT * FROM a_table_that_does_not_exist")

        with patch.object(cobro_state, "warn_admins", bad_sql), self.assertLogs("odoo.addons.trusteed.models.sale_order_cobro", "ERROR"):
            self.hook()  # no lanza
        self.env.cr.execute("SELECT 1")  # la transacción sigue viva: el fallo quedó dentro de un savepoint
        self.assertEqual(self.env.cr.fetchone(), (1,))

    def test_after_the_update_without_restart_everything_works_and_the_task_closes_itself(self):
        self.no_tables()
        self.hook()
        self.assertTrue(self.env["mail.activity"].sudo().search_count([("summary", "=", cobro_state.ACTIVITY_SUMMARY)]))
        o = self.order()
        self.assertFalse(cobro_state.set_order_marks(o, eval_fp="1:a"), "sin tablas no escribe")
        self.update_done()  # el ``-u``: el mismo proceso vuelve a mirar
        self.assertTrue(cobro_state.tables_ready(self.env))
        self.assertTrue(cobro_state.set_order_marks(o, eval_fp="1:a"))
        self.assertEqual(cobro_state.order_marks(o).get("eval_fp"), "1:a")
        self.hook()
        self.assertFalse(self.env["mail.activity"].sudo().search_count([("summary", "=", cobro_state.ACTIVITY_SUMMARY)]),
                         "la tarea de actualizar se cierra sola")

    # ── 8c. cobros viejos de pedidos sin confirmar mientras faltan las tablas ───────────────────
    def test_tables_missing_an_old_paid_order_is_not_confirmed_and_the_update_then_holds_it(self):
        self.no_tables()
        o = self.order()
        t = self.tx(o, age_hours=2)
        with patch(BLOCK, lambda self, t: None), patch(NO_PAYMENT, lambda self, **k: None):
            t._post_process()
        self.assertEqual(o.state, "draft", "el reintento de Odoo no confirma el cobro viejo")
        self.assertFalse(t.is_post_processed, "sigue sin procesar para que el -u lo vea")
        self.update_done()
        summary = self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        self.assertGreaterEqual((summary["marked"], summary["orders"]), (1, 1))
        self.assertTrue(self.held(t))
        self.assertEqual(len(self.activities(o, "Paid, not confirmed")), 1)

    def test_tables_missing_a_current_payment_is_confirmed_as_always(self):
        self.no_tables()
        for hours, ref in ((0, "LAB-NT-NOW"), (0.5, "LAB-NT-HALF")):
            o = self.order()
            t = self.tx(o, age_hours=hours, ref=ref)
            with patch(BLOCK, lambda self, t: None), patch(NO_PAYMENT, lambda self, **k: None):
                t._post_process()
            self.assertEqual((o.state, t.is_post_processed), ("sale", True), ref)

    def test_tables_missing_a_charge_the_gateway_notifies_late_is_confirmed(self):
        self.no_tables()
        o = self.order()
        t = self.tx(o, state="pending", age_hours=3, ref="LAB-NT-LATE")  # iniciado hace 3 h, sin avisar la pasarela
        t.sudo().write({"create_date": fields.Datetime.now() - timedelta(hours=3)})
        t._set_done()  # llega la notificación ahora
        with patch(BLOCK, lambda self, t: None), patch(NO_PAYMENT, lambda self, **k: None):
            t._post_process()
        self.assertEqual((o.state, t.is_post_processed), ("sale", True))

    def test_tables_missing_an_old_payment_of_an_already_confirmed_order_is_processed_normally(self):
        self.no_tables()
        o = self.order()
        t = self.tx(o, age_hours=2)
        with patch(BLOCK, lambda self, t: None):
            o.action_confirm()
        with patch(NO_PAYMENT, lambda self, **k: None):
            t._post_process()
        self.assertTrue(t.is_post_processed, "el pedido ya estaba confirmado: no hay nada que dejar para el -u")

    def test_tables_missing_an_old_payment_already_processed_is_not_touched_again(self):
        self.no_tables()
        o = self.order()
        t = self.tx(o, age_hours=2, processed=True)
        with patch(BLOCK, lambda self, t: None), patch(NO_PAYMENT, lambda self, **k: None):
            t._post_process()
        self.assertEqual(o.state, "sale", "solo se aparta lo que está SIN procesar")

    def test_with_the_tables_an_old_paid_order_is_still_confirmed_by_odoo(self):
        o = self.order()
        t = self.tx(o, age_hours=2)
        with patch(BLOCK, lambda self, t: None), patch(NO_PAYMENT, lambda self, **k: None):
            t._post_process()
        self.assertEqual((o.state, t.is_post_processed), ("sale", True))

    # ── 8d. la retención sale de la VERIFICACIÓN de la credencial, no de que el pedido lleve un token ──────
    def _agent_blocks(self, order):
        """Evaluador de mentira: con token, el rechazo de identidad (R001, texto plano); sin token, la regla R030."""
        def blocks(this, token):
            if token:
                raise ValidationError("trusteed:R001 — Agent identity not verified. evaluationId=e1")
            raise _rule_block("trusteed:R030.simple-controls — x evaluationId=e1", "R030.simple-controls")
        return blocks

    def _paid_person_with_token(self):
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        self.tx(o, age_hours=0, ref=f"LAB-CRED-{o.id}")
        return o

    def test_a_person_with_a_token_that_was_not_verified_is_confirmed_and_flagged_after_paying(self):
        for fail, label in (("R001", "olvidada, caducada, inválida"), ("internal", "avería nuestra"), ("raises", "excepción")):
            o = self._paid_person_with_token()

            def blocks(this, token, fail=fail):
                if token and fail == "R001":
                    raise ValidationError("trusteed:R001 — Agent identity not verified. evaluationId=e1")
                if token and fail == "internal":
                    raise ValidationError("trusteed:CEL-INTERNAL-ERROR — The store's agent checks could not run")
                if token:
                    raise RuntimeError("boom")
                raise _rule_block("trusteed:R030.simple-controls — x evaluationId=e1", "R030.simple-controls")

            with patch(BLOCK, blocks):
                o.action_confirm()
            self.assertEqual(o.state, "sale", label)
            if fail != "raises":  # una excepción propia en la ruta de la credencial deja pasar al que pagó sin evaluar reglas
                self.assertEqual(len(self.activities(o, "Order confirmed after payment: review")), 1, label)

    def test_an_unverified_token_that_breaks_no_rule_is_confirmed(self):
        o = self._paid_person_with_token()

        def blocks(this, token):
            if token:
                raise ValidationError("trusteed:R001 — Agent identity not verified. evaluationId=e1")

        with patch(BLOCK, blocks):
            o.action_confirm()
        self.assertEqual(o.state, "sale")

    def test_a_verified_agent_that_paid_is_still_held_for_the_merchant(self):
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        o._trusteed_remember_spent("tok.tok.tok", "did:web:a", o.amount_total)  # verificada ANTES de crear el pago
        self.tx(o, age_hours=0, ref=f"LAB-CRED-V-{o.id}")
        with patch(BLOCK, _blocks), self.assertRaises(ValidationError):
            o.action_confirm()
        self.assertEqual(o.state, "draft")

    def test_the_verification_mark_is_only_for_that_order_amount_and_token(self):
        a, b = self.order(), self.order()
        a._trusteed_remember_spent("tok.tok.tok", "did:web:a", a.amount_total)
        self.assertTrue(a._trusteed_token_verified("tok.tok.tok"))
        self.assertFalse(a._trusteed_token_verified("other.tok.en"))
        self.assertFalse(b._trusteed_token_verified("tok.tok.tok"), "la marca es de otro pedido")
        self.assertFalse(a._trusteed_token_verified(""))
        a.sudo().write({"order_line": [(1, a.order_line[0].id, {"product_uom_qty": 2})]})
        self.assertFalse(a._trusteed_token_verified("tok.tok.tok"), "otro importe")

    def test_no_stamp_is_left_unless_the_server_accepted_the_nonce(self):
        from odoo.addons.trusteed.models import sale_order_enforcement as enf

        for outcome, stamped in (("ACCEPTED", True), ("REPLAY", False), ("INDETERMINATE", False)):
            o = self.order(x_trusteed_agent_token="tok.tok.tok")
            verified = {"agentId": "did:web:a", "trustScore": 80.0, "nonce": "n1", "exp": 9999999999}
            snap = {"merchantId": "m", "rules": [], "fallbackMode": "balanced"}
            with patch.object(enf.SaleOrderEnforcement, "_trusteed_cel_snapshot", lambda self, e, c: (snap, None, "balanced")), \
                    patch("odoo.addons.trusteed.models.enforcement_token_verifier.verify_agent_token", return_value=verified), \
                    patch("odoo.addons.trusteed.models.nonce_consumer.consume_nonce", return_value={"outcome": outcome}), \
                    patch.object(enf.SaleOrderEnforcement, "_trusteed_cel_credentials", lambda self: {"installationId": "i", "hmacSecret": "s"}):
                o._trusteed_cel_enforce_unguarded("tok.tok.tok")
            self.assertEqual(o._trusteed_token_verified("tok.tok.tok"), stamped, outcome)

    def test_a_result_without_nonce_is_never_taken_as_accepted(self):
        from odoo.addons.trusteed.models import sale_order_enforcement as enf

        attrs = enf._consume_nonce_with_failure_mode(self.env, {"merchantId": "m"}, {"agentId": "did:web:a", "exp": 1}, "balanced", "e1", {})
        self.assertNotEqual(attrs, {}, "{} significa ACCEPTED y deja la marca de verificada")

    def test_the_hourly_task_does_not_hold_a_person_whose_token_was_not_verified(self):
        cron = self.env.ref("trusteed.ir_cron_paid_unconfirmed")
        o = self.order(x_trusteed_agent_token="tok.tok.tok")
        t = self.tx(o)
        cron.sudo().method_direct_trigger()
        self.assertFalse(self.held(t), "un token escrito no es una identidad verificada")
        self.assertEqual(len(self.activities(o)), 0)

    # ── 8e. quién creó el pago decide quién espera: el pago de un agente verificado se retiene; el resto se confirma ──
    TOK = "tok.tok.tok"

    def agent_started_order(self, **extra):
        o = self.order(x_trusteed_agent_token=self.TOK, **extra)
        o._trusteed_remember_spent(self.TOK, "did:web:a", o.amount_total)  # credencial verificada (nonce aceptado) al evaluar antes de cobrar
        return o

    def portal_user(self):
        return self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "portal-lab", "login": "portal-lab", "email": "portal-lab@lab.test",
            "groups_id": [(6, 0, [self.env.ref("base.group_portal").id])]})

    def test_the_payment_created_by_a_verified_agent_is_marked_and_a_portal_payment_is_not(self):
        o = self.agent_started_order()
        agent_tx = self.tx(o, age_hours=0, ref="LAB-AG-1")
        self.assertIn(agent_tx.id, cobro_state.agent_payment_ids(self.env, agent_tx))
        o2 = self.agent_started_order()
        with patch(BLOCK, lambda self, t: None), patch(SNAP, lambda self: None):
            portal_tx = self.env["payment.transaction"].with_user(self.portal_user()).sudo().create({
                "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": o2.amount_total,
                "currency_id": o2.currency_id.id, "partner_id": o2.partner_id.id, "reference": "LAB-AG-2",
                "sale_order_ids": [(6, 0, [o2.id])], "operation": "online_direct"})
        self.assertEqual(cobro_state.agent_payment_ids(self.env, portal_tx), set(), "una sesión de portal es una persona")
        self.assertEqual(cobro_state.agent_payment_ids(self.env, self.tx(self.order(), age_hours=0, ref="LAB-AG-3")), set(),
                         "sin credencial verificada no es un pago de agente")

    def test_v2_a_person_pays_from_the_portal_an_order_an_agent_started_and_a_rule_then_rejects_it(self):
        o = self.agent_started_order()
        with patch(BLOCK, lambda self, t: None), patch(SNAP, lambda self: None):
            t = self.env["payment.transaction"].with_user(self.portal_user()).sudo().create({
                "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": o.amount_total,
                "currency_id": o.currency_id.id, "partner_id": o.partner_id.id, "reference": "LAB-V2A",
                "sale_order_ids": [(6, 0, [o.id])], "operation": "online_direct"})
        t.write({"state": "done", "last_state_change": fields.Datetime.now()})
        calls = []

        def blocks(this, token):
            calls.append(token)
            return _person_blocks(this, token)

        with patch(BLOCK, blocks):
            o.action_confirm()
        self.assertEqual((o.state, calls), ("sale", ["tok.tok.tok", None]), "la credencial no se pudo verificar: se evaluó como persona y se confirmó")
        self.assertEqual(len(self.activities(o, "Order confirmed after payment: review")), 1)
        self.assertFalse(self.held(t))

    def test_v2_the_notice_of_payment_arrives_late_and_no_rule_is_broken_nothing_is_held_not_even_the_agents_own(self):
        from odoo.addons.trusteed.models import sale_order_enforcement as enf
        from odoo.addons.trusteed.models import payment_gate as pg

        o = self.agent_started_order()
        o.sudo().write({"order_line": [(1, o.order_line[0].id, {"product_uom_qty": 1})]})
        # la verificación se hizo hace 2 h (caducada para el cobro de antes); el token (5 min) también
        cobro_state.set_order_marks(o, token_spent=pg.spent_stamp(o.id, o.amount_total, self.TOK, "did:web:a", 80.0, pg.now() - 7200))
        t = self.tx(o, age_hours=0, ref="LAB-V2B")
        self.assertIn(t.id, cobro_state.agent_payment_ids(self.env, t), "es un pago del propio agente")
        snap = {"merchantId": "m", "rules": [], "fallbackMode": "balanced"}
        with patch.object(enf.SaleOrderEnforcement, "_trusteed_cel_snapshot", lambda self, e, c: (snap, None, "balanced")), \
                patch("odoo.addons.trusteed.models.enforcement_token_verifier.verify_agent_token", side_effect=AssertionError("verified again")), \
                patch("odoo.addons.trusteed.models.sale_order_enforcement._consume_nonce_with_failure_mode", side_effect=AssertionError("consumed again")):
            o.action_confirm()
        self.assertEqual(o.state, "sale")
        self.assertFalse(self.held(t))

    def test_v2_before_the_charge_a_person_with_an_expired_order_credential_can_buy_and_reads_her_language(self):
        o = self.agent_started_order()
        portal = self.portal_user()
        create = lambda ref: self.env["payment.transaction"].with_user(portal).sudo().create({
            "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": o.amount_total,
            "currency_id": o.currency_id.id, "partner_id": o.partner_id.id, "reference": ref,
            "sale_order_ids": [(6, 0, [o.id])], "operation": "online_direct"})
        seen = []

        def ok(this, token):
            seen.append(token)
            if token:
                raise ValidationError("trusteed:R001 — Agent identity not verified. evaluationId=e1")

        with patch(BLOCK, ok), patch(SNAP, lambda self: None):
            create("LAB-V2C-1")  # no lanza: la credencial caducada del pedido no cuenta para quien paga desde el portal
        self.assertEqual(seen, [self.TOK, None])
        with patch(BLOCK, _person_blocks), patch(SNAP, lambda self: None), self.assertRaises(ValidationError) as ctx:
            create("LAB-V2C-2")
        message = str(ctx.exception.args[0])
        self.assertNotIn("trusteed:", message)
        self.assertNotIn("R030", message)
        self.assertNotIn("evaluationId", message)

    def test_v2_an_agent_by_api_with_an_expired_credential_cannot_use_the_person_path_before_the_charge(self):
        o = self.agent_started_order()
        with patch(BLOCK, _person_blocks), patch(SNAP, lambda self: None), self.assertRaises(ValidationError) as ctx:
            self.raw_tx(o, "LAB-V2D")  # sesión interna (API): conserva la credencial y la regla de identidad la rechaza
        self.assertIn("R001", str(ctx.exception.args[0]))

    def test_v1_an_employee_or_the_api_confirms_an_already_paid_order_before_the_hourly_task(self):
        for user, label in ((self.manager, "empleado"), (self.salesman, "vendedor")):
            for agent_payment in (False, True):
                o = self.agent_started_order(user_id=self.salesman.id) if agent_payment else self.order(user_id=self.salesman.id)
                self.tx(o, age_hours=0, ref=f"LAB-V1-{label}-{agent_payment}")
                with patch(BLOCK, _person_blocks):
                    o.with_user(user).action_confirm()
                self.assertEqual(o.state, "sale", (label, agent_payment))
                self.assertEqual(len(self.activities(o, "Order confirmed after payment: review")), 1, (label, agent_payment))

    def test_the_agent_confirming_with_its_own_credential_after_its_payment_is_still_held(self):
        o = self.agent_started_order()
        self.tx(o, age_hours=0, ref="LAB-V1-AG")
        with patch(BLOCK, lambda this, token: _person_blocks(this, None)), self.assertRaises(ValidationError):
            o.with_user(self.manager).with_context(trusteed_agent_token=self.TOK).action_confirm()
        self.assertEqual(o.state, "draft")

    # ── 8f. las reglas son las de quien HIZO el pedido; quien paga solo decide credencial sin verificar, espera y texto ──
    SERVER_RULE = {"ruleCode": "R034.sku-blocklist", "enabled": True, "mode": "ENFORCE"}
    LAYER2 = "odoo.addons.trusteed.models.sale_order_enforcement.SaleOrderEnforcement._trusteed_cel_call_layer2"
    SNAPSHOT = "odoo.addons.trusteed.models.sale_order_enforcement.SaleOrderEnforcement._trusteed_cel_snapshot"

    def store(self, kill_switch=False, agent_rule=True):
        """Tienda con parada de emergencia y/o una regla que solo bloquea a agentes (el servidor la decide)."""
        snap = {"merchantId": "m-8f", "killSwitch": kill_switch, "fallbackMode": "balanced",
                "rules": [self.SERVER_RULE] if agent_rule else []}

        def layer2(this, agent_id, score, snapshot, eval_id, is_agentic=False, nonce_attrs=None):
            if is_agentic:
                return {"decision": "BLOCK", "ruleCode": "R034.sku-blocklist", "evaluationId": "e8f"}
            return {"decision": "ALLOW", "evaluationId": "e8f"}

        stack = ExitStack()
        stack.enter_context(patch(self.SNAPSHOT, lambda this, eval_id, company: (snap, None, "balanced")))
        stack.enter_context(patch(self.LAYER2, layer2))
        stack.enter_context(patch(SNAP, lambda this: snap))
        return stack

    def portal_payment(self, order, ref):
        return self.env["payment.transaction"].with_user(self.portal_user()).sudo().create({
            "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": order.amount_total,
            "currency_id": order.currency_id.id, "partner_id": order.partner_id.id, "reference": ref,
            "sale_order_ids": [(6, 0, [order.id])], "operation": "online_direct"})

    def test_8f_paid_from_the_portal_with_the_kill_switch_on_is_rejected_before_the_charge(self):
        o = self.agent_started_order()
        with self.store(kill_switch=True), self.assertRaises(ValidationError):
            self.portal_payment(o, "LAB-8F-1")

    def test_8f_paid_from_the_portal_with_an_agents_only_rule_is_rejected_before_the_charge(self):
        o = self.agent_started_order()
        with self.store(), self.assertRaises(ValidationError):
            self.portal_payment(o, "LAB-8F-2")

    def test_8f_a_portal_payment_left_unpaid_does_not_free_the_order_from_the_agent_rules_on_the_api(self):
        o = self.agent_started_order(user_id=self.salesman.id)
        with self.store():
            try:
                self.portal_payment(o, "LAB-8F-3")    # abre el pago sin pagarlo; no debe dejar una huella que la API reutilice
            except ValidationError:
                pass
            with self.assertRaises(ValidationError):
                o.with_user(self.salesman).with_context(**gate.PrepayMethod.context(self.provider.code)).action_confirm()
        self.assertEqual(o.state, "draft")

    def test_8f_an_agent_rule_broken_after_paying_from_the_portal_confirms_with_a_task(self):
        o = self.agent_started_order()
        with self.store(agent_rule=False):
            t = self.portal_payment(o, "LAB-8F-4")
        t.write({"state": "done", "last_state_change": fields.Datetime.now()})
        with self.store():
            o.action_confirm()
        self.assertEqual(o.state, "sale")
        self.assertEqual(len(self.activities(o, "Order confirmed after payment: review")), 1)
        self.assertFalse(self.held(t))

    def test_8f_a_person_evaluated_for_an_unverifiable_credential_leaves_no_fingerprint_for_the_api_to_reuse(self):
        o = self.order(x_trusteed_agent_token=self.TOK)

        def blocks(this, token):
            if token:
                raise ValidationError("trusteed:R001 — Agent identity not verified. evaluationId=e1")

        with patch(BLOCK, blocks), patch(SNAP, lambda this: {"merchantId": "m-8f", "rules": []}):
            self.portal_payment(o, "LAB-8F-6")
        self.assertFalse(cobro_state.order_marks(o).get("eval_fp"))

    def test_8f_a_verified_credential_that_expired_still_gets_the_agent_rules_when_paying_from_the_portal(self):
        o = self.order(x_trusteed_agent_token=self.TOK)
        cobro_state.set_order_marks(o, token_spent=gate.spent_stamp(
            o.id, o.amount_total, self.TOK, "did:web:a", 80.0, gate.now() - 7200))   # verificada hace 2 h
        with self.store(), self.assertRaises(ValidationError):
            self.portal_payment(o, "LAB-8F-5")

    def test_the_system_user_retrying_the_post_processing_is_not_an_employee_deciding(self):
        o = self.agent_started_order()
        self.tx(o, age_hours=0, ref="LAB-SYS-1")
        system = o.with_env(self.env(su=False))  # el cron de Odoo: usuario sistema, sin sudo
        with patch(BLOCK, lambda this, token: _person_blocks(this, None)), self.assertRaises(ValidationError):
            system.action_confirm()
        self.assertEqual(o.state, "draft")

    def test_a_held_agent_order_is_not_invoiced_nor_confirmed_by_any_automatic_path_and_the_seller_decides(self):
        self.env["ir.config_parameter"].sudo().set_param("sale.automatic_invoice", "True")
        o = self.agent_started_order(user_id=self.salesman.id)
        t = self.tx(o, age_hours=2, ref="LAB-HOLD-1")
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed(agents_only=True)
        self.assertTrue(self.held(t))
        with patch(BLOCK, lambda this, token: None), patch(NO_PAYMENT, lambda self, **k: None):
            t._post_process()                                   # el reintento de Odoo (cron) con la facturación automática
            self.env["payment.transaction"]._cron_post_process()
        self.assertEqual((o.state, o.invoice_count), ("draft", 0), "ni confirmado ni facturado")
        self.assertFalse(o.picking_ids, "ni enviado")
        with patch(BLOCK, _person_blocks):
            o.with_user(self.salesman).action_confirm()         # el vendedor lo acepta desde el panel
        self.assertEqual(o.state, "sale")
        o2 = self.agent_started_order(user_id=self.salesman.id)
        t2 = self.tx(o2, age_hours=2, ref="LAB-HOLD-2")
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed(agents_only=True)
        o2.with_user(self.salesman)._action_cancel()            # o lo cancela
        self.assertEqual(o2.state, "cancel")
        self.assertFalse(self.held(t2))

    # ── 9. casos límite ────────────────────────────────────────────────────────
    def test_the_error_reaching_the_client_is_a_plain_validation_error(self):
        o = self.order()
        with patch(BLOCK, _blocks), self.assertRaises(ValidationError) as ctx:
            o._trusteed_cel_enforce()
        self.assertIs(type(ctx.exception), ValidationError, "RuleBlock no puede salir hacia el cliente")

    def test_partial_payment_before_a_new_block_lets_the_rest_be_paid_without_fingerprint(self):
        o = self.order()
        self.tx(o, amount=30.0, ref="LAB-PARCIAL-1")  # 30 % ya cobrado, antes de que la regla empezara a rechazar
        with patch(BLOCK, _blocks), patch(SNAP, lambda self: SNAPSHOT):
            rest = self.raw_tx(o, "LAB-PARCIAL-2")  # no lanza
        self.assertTrue(rest.exists())
        self.assertFalse(cobro_state.order_marks(o).get("eval_fp"), "sin huella: al confirmar se vuelve a evaluar y se avisa")

    def test_a_real_child_refund_not_linked_to_the_order_is_subtracted(self):
        o = self.order()
        paid = self.tx(o, amount=100.0, ref="LAB-REEMB-1")
        with patch(BLOCK, lambda self, t: None), patch(SNAP, lambda self: None):
            self.env["payment.transaction"].sudo().create({
                "provider_id": self.provider.id, "payment_method_id": self.method.id, "amount": -100.0,
                "currency_id": o.currency_id.id, "partner_id": self.partner.id, "reference": "LAB-REEMB-2",
                "operation": "refund", "source_transaction_id": paid.id, "state": "done"})
        o.invalidate_recordset()
        self.assertFalse(o.sudo().transaction_ids.filtered(lambda t: t.operation == "refund"), "el reembolso no cuelga del pedido")
        self.assertFalse(gate.payment_taken(o._trusteed_transactions()))

    def test_the_task_is_written_in_the_language_of_its_recipient(self):
        self.env["res.lang"]._activate_lang("es_ES")
        self.salesman.lang = "es_ES"
        o = self.order(user_id=self.salesman.id)
        self.tx(o, ref="LAB-IDIOMA-1")
        self.env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
        acts = self.activities(o)
        self.assertEqual(len(acts), 1)
        self.assertNotEqual(acts.summary, "Paid, not confirmed")

    def test_without_a_recipient_the_order_gets_a_note(self):
        o = self.order()
        before = len(o.message_ids)
        with patch.object(type(o), "_trusteed_activity_user_id", lambda self: None):
            done = o._trusteed_schedule_activity(lambda env: (env._("Paid, not confirmed"), env._("x")))
        self.assertFalse(done)
        self.assertGreater(len(o.message_ids), before)

    def test_a_person_reads_a_phrase_in_her_language_not_the_agent_text(self):
        self.env["res.lang"]._activate_lang("es_ES")
        from odoo.addons.trusteed.utils import person_message
        en = "The store does not deliver this order to that destination."
        env_es = self.env(context=dict(self.env.context, lang="es_ES"))
        self.assertEqual(person_message.phrase_for(self.env(context=dict(self.env.context, lang="en_US")), "destination"), en)
        self.assertNotEqual(person_message.phrase_for(env_es, "destination"), en)
