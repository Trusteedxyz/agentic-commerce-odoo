"""Los cuerpos que el addon manda a ``POST /v1/rules/evaluate``, guardados como ejemplos.

Cumplen el esquema de ``EvaluationRequestSchema``.
Aquí se comprueba que lo que el addon genera HOY es lo que hay guardado; si cambia a propósito:
``TRUSTEED_REGEN_FIXTURES=1 python3 -m pytest .../test_contract_examples.py`` y se revisa el diff.
"""
import importlib.util
import json

import pytest
import os
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "evaluate-request-contract.json"
PKG = "addon_ct"
NS = types.SimpleNamespace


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


sys.modules[f"{PKG}.utils"].ssrf = _load("utils/ssrf.py", f"{PKG}.utils.ssrf")
_load("utils/agent_reason.py", f"{PKG}.utils.agent_reason")
for _m in ("payment_gate", "order_payload", "enforcement_token_verifier"):
    _load(f"models/{_m}.py", f"{PKG}.models.{_m}")
for _m in ("order_data",):
    if (ROOT / "models" / f"{_m}.py").exists():
        _load(f"models/{_m}.py", f"{PKG}.models.{_m}")
enf = _load("models/sale_order_enforcement.py", f"{PKG}.models.sale_order_enforcement")


def product(id, name="Camiseta", type="consu", categ="All"):
    return NS(id=id, name=name, type=type, is_storable=True, qty_available=5, list_price=10.0,
              categ_id=NS(name=categ, parent_id=None))


def line(prod, qty=1, price=10.0, **flags):
    return NS(product_id=prod, product_uom_qty=qty, price_unit=price, display_type=False, **flags)


class Env(dict):
    context: dict = {}

    def __getitem__(self, k):
        return self

    def sudo(self):
        return self

    def get_param(self, key, default=""):
        return "https://api.trusteed.xyz"

    def get_credentials(self, company_id=None):
        return {"installationId": "5a3c1f0e-8f64-4d57-9a21-0b7c4e2d9a18", "hmacSecret": "not-a-real-secret-0000"}


def partner(company=False):
    return NS(id=1, is_company=company, parent_id=None, street="Calle 1", street2="", country_id=NS(code="ES"))


def body(lines, agent=None, score=None, **extra):
    o = object.__new__(enf.SaleOrderEnforcement)
    o.sudo = lambda: o
    o.id, o.amount_total, o.currency_id = 42, 30.0, NS(name="EUR")
    o.order_line, o.env, o.x_trusteed_agent_token, o.company_id = lines, Env(), None, NS(id=1)
    o.x_trusteed_payment_method = ""
    o.partner_id, o.partner_shipping_id, o.partner_invoice_id = partner(), partner(), partner()
    for k, v in extra.items():
        setattr(o, k, v)
    resp = MagicMock(status_code=200)
    resp.json.return_value = {"decision": "ALLOW", "ruleCode": "", "reason": "", "evaluationId": "e"}
    with patch("requests.post", return_value=resp) as post:
        o._trusteed_cel_call_layer2(agent, score, {"merchantId": "merchant-contract"}, "ev", is_agentic=bool(agent))
    sent = json.loads(post.call_args.kwargs["data"])
    sent["timestamp"] = "2026-12-24T10:00:00+00:00"  # fijo: el reloj no cuenta para el contrato
    return sent


def cases():
    base = [line(product(1)), line(product(2, categ="Bebidas"), qty=2, price=5.0)]
    return {
        "person": body(base),
        "agent_with_score": body(base, agent="did:web:agente.example", score=80.5),
        "agent_without_score": body(base, agent="did:web:agente.example", score=None),
        "shipping_line": body(base + [line(product(90, "Envío", "service"), price=4.9, is_delivery=True)]),
        "discount_line": body(base + [line(product(91, "10% descuento", "service"), price=-3.0, is_reward_line=True)]),
        "downpayment_line": body(base + [line(product(92, "Anticipo", "service"), price=-10.0, is_downpayment=True)]),
        "five_hundred_one_lines": body([line(product(i + 100), price=1.0) for i in range(501)]),
    }


def test_the_bodies_are_the_stored_examples():
    produced = cases()
    if os.environ.get("TRUSTEED_REGEN_FIXTURES"):
        FIXTURE.write_text(json.dumps(produced, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    assert json.loads(FIXTURE.read_text(encoding="utf-8")) == json.loads(json.dumps(produced, sort_keys=True))


def test_no_body_breaks_the_contract_limits():
    for name, b in cases().items():
        oc = b["orderContext"]
        assert oc.get("agentTrustScore", 0) is not None, name
        assert all(l["priceCents"] >= 0 and l["qty"] >= 0 for l in oc.get("lineItems", [])), name
        assert len(oc.get("lineItems", [])) <= 500 and len(oc.get("discountCodes", [])) <= 50, name


_NEEDS_DATOS = pytest.mark.skipif(not (ROOT / 'models' / 'order_data.py').exists(), reason='lectura por dato')


@_NEEDS_DATOS
def test_501_lines_are_declared_not_cut():
    oc = cases()["five_hundred_one_lines"]["orderContext"]
    assert "lineItems" not in oc and "lineItems" in oc["_context_unavailable"]
    assert oc["itemCount"] == 501


@_NEEDS_DATOS
def test_special_lines_do_not_travel_nor_count():
    for name in ("shipping_line", "discount_line", "downpayment_line"):
        oc = cases()[name]["orderContext"]
        assert [l["id"] for l in oc["lineItems"]] == ["1", "2"], name
        assert oc["itemCount"] == 2, name
        assert "_return_policy_mismatch" not in oc.get("cartAttributes", {}), name


def test_agent_score_is_an_integer_between_0_and_100():
    assert cases()["agent_with_score"]["orderContext"]["agentTrustScore"] == 80 or cases()["agent_with_score"]["orderContext"]["agentTrustScore"] == 81
    assert "agentTrustScore" not in cases()["agent_without_score"]["orderContext"]
