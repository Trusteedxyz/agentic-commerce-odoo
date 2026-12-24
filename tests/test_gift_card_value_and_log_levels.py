"""El valor guardado de una tarjeta regalo llega al servidor, el medio de pago se lee con sudo() y los niveles del registro según la tienda esté conectada."""
import importlib.util
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest

_HERE = Path(__file__).parent


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, _HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_r022 = _load("survivors_r022", "test_r022_payment_method.py")
_od = _load("survivors_od", "test_order_data.py")


def _body_for(product_name):
    order = _r022._make_order()
    order.order_line = [_od.line(_od.product(1, name=product_name), price=50.0)]
    order.partner_shipping_id = order.partner_invoice_id = _od.partner()
    _result, body = _r022._call_layer2_capture_body(order)
    return body


@pytest.mark.parametrize("name", ["Gift card 50", "Tarjeta regalo", "Tarjeta de regalo", "Tarjetas regalo"])
def test_the_stored_value_of_a_gift_card_reaches_the_server(name):
    attrs = _body_for(name)["orderContext"]["cartAttributes"]
    assert attrs["_stored_value_cents"] == "5000"


@pytest.mark.parametrize("name", ["Gift wrapping", "Papel de regalo"])
def test_a_gift_wrapping_is_not_a_gift_card(name):
    attrs = _body_for(name)["orderContext"].get("cartAttributes", {})
    assert "_stored_value_cents" not in attrs


def test_the_payment_method_is_read_with_sudo_because_a_salesman_cannot_read_transactions():
    twin = _r022._make_order()
    provider = MagicMock(code="stripe")
    txs = MagicMock()
    txs.filtered.return_value = txs
    first = MagicMock(provider_id=provider)
    ordered = MagicMock()
    ordered.__getitem__ = lambda s, k: first
    ordered.__bool__ = lambda s: True
    txs.sorted.return_value = ordered
    txs.__bool__ = lambda s: True

    base = type(_r022._make_order())

    class Salesman(base):  # sin permiso de lectura sobre payment.transaction
        @property
        def transaction_ids(self):
            raise PermissionError("AccessError")

        def sudo(self):
            return types.SimpleNamespace(transaction_ids=txs)

    order = Salesman.__new__(Salesman)
    order.__dict__.update({k: v for k, v in twin.__dict__.items() if k != "sudo"})
    order.x_trusteed_payment_method = None
    assert order._trusteed_resolve_payment_method() == "stripe"


# ── Niveles del registro: conectada = avería visible (WARNING); sin conectar = informativo ───────────────────────
import logging  # noqa: E402


def _order(connected):
    order = _r022._make_order()
    order.sudo = lambda: order
    creds = {"installationId": "inst", "hmacSecret": "not-a-real-secret"} if connected else {}
    order._trusteed_cel_credentials = lambda: creds
    return order


def _levels(caplog, text):
    return {r.levelno for r in caplog.records if text in r.getMessage()}


@pytest.mark.parametrize("connected,level", [(True, logging.WARNING), (False, logging.INFO)])
def test_unavailable_snapshot_is_a_warning_only_when_connected(caplog, connected, level):
    order = _order(connected)
    order.env.get_snapshot_result = lambda company_id=None: {"status": "unavailable"}
    with caplog.at_level(logging.DEBUG):
        order._trusteed_cel_snapshot("ev", 1)
    assert _levels(caplog, "snapshot not usable") == {level}


def test_protection_off_is_info_even_if_connected(caplog):
    order = _order(True)
    order.env.get_snapshot_result = lambda company_id=None: {"status": "layer_disabled"}
    with caplog.at_level(logging.DEBUG):
        order._trusteed_cel_snapshot("ev", 1)
    assert _levels(caplog, "snapshot not usable") == {logging.INFO}


@pytest.mark.parametrize("connected,level", [(True, logging.WARNING), (False, logging.INFO)])
def test_layer2_unavailable_log_level(caplog, connected, level):
    order = _order(connected)
    with caplog.at_level(logging.DEBUG):
        order._trusteed_log_degraded("ev", "layer-2 unavailable order %s — fallbackMode=%s", 1, "balanced")
    assert _levels(caplog, "layer-2 unavailable") == {level}


@pytest.mark.parametrize("status,text", [(400, "REJECTED the request (HTTP 400)"), (503, "server error or unexpected answer (HTTP 503)")])
def test_http_errors_say_what_happened_with_the_code(caplog, status, text):
    order = _order(True)
    resp = MagicMock(status_code=status)
    with caplog.at_level(logging.DEBUG), pytest.MonkeyPatch.context() as mp:
        mp.setattr("requests.post", lambda *a, **k: resp)
        assert order._trusteed_cel_call_layer2("did:web:agent", 80.0, {**_r022._BASE_SNAPSHOT}, "ev") is None
    assert any(text in r.getMessage() and r.levelno == logging.WARNING for r in caplog.records)


def test_not_connected_layer2_is_info_and_does_not_call_the_server(caplog):
    order = _order(False)
    order._trusteed_cel_credentials = lambda: {}
    with caplog.at_level(logging.DEBUG), pytest.MonkeyPatch.context() as mp:
        mp.setattr("requests.post", lambda *a, **k: pytest.fail("no debe llamar al servidor"))
        assert order._trusteed_cel_call_layer2("did:web:agent", 80.0, {**_r022._BASE_SNAPSHOT}, "ev") is None
    assert _levels(caplog, "store not connected") == {logging.INFO}
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING and "layer-2" in r.getMessage()]
