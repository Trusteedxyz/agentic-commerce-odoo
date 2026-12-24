"""El cobro: evaluar ANTES de cobrar, no gastar la credencial dos veces y no bloquear lo ya cobrado.

Los productos y pedidos de estas pruebas llevan los campos REALES de Odoo 18 (``type``, ``is_storable``,
``qty_available``, ``categ_id``) y NO ``detailed_type`` (quitado en la 18.0): leerlo lanzaría AttributeError.
"""
import importlib.util
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).parent.parent
PKG = "addon_gate"


def _load(rel, key):
    for p in (PKG, f"{PKG}.models", f"{PKG}.utils"):
        sys.modules.setdefault(p, types.ModuleType(p))
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = key.rsplit(".", 1)[0]
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


_load("utils/ssrf.py", f"{PKG}.utils.ssrf")
_load("utils/agent_reason.py", f"{PKG}.utils.agent_reason")
_load("utils/person_message.py", f"{PKG}.utils.person_message")
gate = _load("models/payment_gate.py", f"{PKG}.models.payment_gate")
_enf = _load("models/sale_order_enforcement.py", f"{PKG}.models.sale_order_enforcement")


class Product18:
    """Campos reales de product.product en Odoo 18 (sin detailed_type)."""
    def __init__(self, id, type="consu", is_storable=True, qty_available=5, name="Camiseta"):
        self.id, self.type, self.is_storable, self.qty_available, self.name = id, type, is_storable, qty_available, name


def line(pid, qty=1, price=10.0, discount=0.0):
    return types.SimpleNamespace(product_id=Product18(pid), product_uom_qty=qty, price_unit=price, discount=discount)


def addr(pid=1, country="ES", street="Calle 1", city="Madrid", zip_="28001"):
    return types.SimpleNamespace(id=pid, country_id=types.SimpleNamespace(code=country), street=street, street2="",
                                 city=city, zip=zip_)


def base_data(**over):
    d = dict(lines=[(1, 1, 10.0, 0.0), (2, 2, 5.0, 0.0)], amount_total=20.0, currency="EUR", partner=7,
             shipping=addr(8), invoice=addr(9), payment_method="demo", token_hash="")
    d.update(over)
    return d


class TestFingerprint:
    def test_same_order_same_fingerprint(self):
        assert gate.fingerprint(**base_data()) == gate.fingerprint(**base_data())

    @pytest.mark.parametrize("over", [
        {"order_id": 99},                                        # otro pedido
        {"rules": "otras-reglas"},                               # reglas cambiadas dentro de la hora
        {"lines": [(1, 1, 10.0, 0.0), (2, 3, 5.0, 0.0)]},        # cantidad
        {"lines": [(1, 1, 10.0, 0.0), (2, 2, 4.0, 0.0)]},        # precio
        {"lines": [(1, 1, 10.0, 0.0)]},                           # una línea menos
        {"amount_total": 21.0},                                   # importe
        {"shipping": addr(8, country="KP")},                      # dirección de envío
        {"invoice": addr(9, street="Otra calle")},                # dirección de facturación
        {"payment_method": "custom"},                             # método de pago
        {"token_hash": "abc"},                                    # otra credencial
    ])
    def test_any_change_changes_fingerprint(self, over):
        assert gate.fingerprint(**base_data()) != gate.fingerprint(**base_data(**over))

    def test_line_order_does_not_matter(self):
        a = gate.fingerprint(**base_data(lines=[(1, 1, 10.0, 0.0), (2, 2, 5.0, 0.0)]))
        b = gate.fingerprint(**base_data(lines=[(2, 2, 5.0, 0.0), (1, 1, 10.0, 0.0)]))
        assert a == b


class TestStoredEvaluation:
    def test_valid_while_unchanged_and_fresh(self):
        fp = gate.fingerprint(**base_data())
        stored = gate.stamp(fp, now=1000)
        assert gate.still_valid(stored, fp, now=1000 + 60)

    def test_invalid_when_order_changed(self):
        stored = gate.stamp(gate.fingerprint(**base_data()), now=1000)
        assert not gate.still_valid(stored, gate.fingerprint(**base_data(amount_total=99.0)), now=1001)

    def test_invalid_when_expired(self):
        fp = gate.fingerprint(**base_data())
        assert not gate.still_valid(gate.stamp(fp, now=1000), fp, now=1000 + gate.EVALUATION_TTL_SECONDS + 1)

    @pytest.mark.parametrize("stored", [None, "", "basura", "x:y:z", "abc:" + "0" * 64])
    def test_garbage_is_never_valid(self, stored):
        assert not gate.still_valid(stored, gate.fingerprint(**base_data()), now=1)


class TestOrderIdsFromCommands:
    def test_set_and_link(self):
        assert gate.order_ids_from_commands([(6, 0, [4, 5]), (4, 9, 0)]) == [4, 5, 9]

    @pytest.mark.parametrize("cmds", [None, [], "x", [(0, 0, {})], [(5,)], 7])
    def test_nothing(self, cmds):
        assert gate.order_ids_from_commands(cmds) == []


class TestPaidFallbackRule:
    @pytest.mark.parametrize("paid,token,expected", [
        (True, False, True),    # persona o agente SIN credencial, ya cobrado: se confirma
        (True, True, False),    # agente con credencial: como hoy
        (False, False, False),  # sin pago previo (panel, transferencia): se bloquea
        (False, True, False),
    ])
    def test_matrix(self, paid, token, expected):
        assert gate.confirm_despite_block(has_payment_taken=paid, has_agent_token=token) is expected

    def test_payment_taken_states(self):
        mk = lambda state, amount=10.0: types.SimpleNamespace(state=state, amount=amount, operation="online_direct")
        txs = [mk("pending"), mk("cancel")]
        assert not gate.payment_taken(txs)
        assert gate.payment_taken(txs + [mk("authorized")])
        assert gate.payment_taken([mk("done")])



class TestNetPaidAmount:
    def _tx(self, state, amount, operation="online_direct"):
        return types.SimpleNamespace(state=state, amount=amount, operation=operation)

    def test_refund_nets_the_charge(self):
        assert not gate.payment_taken([self._tx("done", 100.0), self._tx("done", -100.0, "refund")])

    def test_partial_refund_still_counts(self):
        assert gate.payment_taken([self._tx("done", 100.0), self._tx("done", -40.0, "refund")])

    def test_validation_is_not_a_charge(self):
        assert not gate.payment_taken([self._tx("done", 0.0, "validation"), self._tx("done", 5.0, "validation")])

    def test_pending_and_cancelled_are_not_a_charge(self):
        assert not gate.payment_taken([self._tx("pending", 100.0), self._tx("cancel", 100.0)])


class TestSpentCredential:
    def test_same_order_amount_and_token(self):
        stamp = gate.spent_stamp(7, 100.0, "tok", "did:web:a", 80, now=1000)
        assert gate.spent_lookup(stamp, 7, 100.0, "tok", now=1010) == ("did:web:a", 80)

    @pytest.mark.parametrize("order,amount,token", [(8, 100.0, "tok"), (7, 101.0, "tok"), (7, 100.0, "otra")])
    def test_anything_else_is_not_served(self, order, amount, token):
        stamp = gate.spent_stamp(7, 100.0, "tok", "did:web:a", 80, now=1000)
        assert gate.spent_lookup(stamp, order, amount, token, now=1010) is None

    def test_expired_or_garbage(self):
        stamp = gate.spent_stamp(7, 100.0, "tok", "did:web:a", 80, now=1000)
        assert gate.spent_lookup(stamp, 7, 100.0, "tok", now=1000 + gate.EVALUATION_TTL_SECONDS + 1) is None
        for bad in (None, "", "x", "[1]", "[1,2,3,4]"):
            assert gate.spent_lookup(bad, 7, 100.0, "tok", now=1) is None
