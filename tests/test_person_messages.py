"""Mensajes: la persona recibe una frase propia por categoría; el empleado, además, la regla."""
import importlib.util
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
NS = types.SimpleNamespace
PKG = "addon_pm"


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
pm = _load("utils/person_message.py", f"{PKG}.utils.person_message")
_load("models/payment_gate.py", f"{PKG}.models.payment_gate")
_load("models/order_payload.py", f"{PKG}.models.order_payload")
_load("models/enforcement_token_verifier.py", f"{PKG}.models.enforcement_token_verifier")
enf = _load("models/sale_order_enforcement.py", f"{PKG}.models.sale_order_enforcement")
ValidationError = sys.modules["odoo.exceptions"].ValidationError

ENV = NS(_=lambda text, *a: text % a if a else text)  # el ``env._`` de Odoo: aquí sin traducción

PHRASES = {
    "destination": "The store does not deliver this order to that destination.",
    "payment_method": "The store does not accept this payment method for this order.",
    "timing": "The store is not accepting this order right now.",
    "other": "This order doesn't meet the store's conditions. Contact the store if you think this is a mistake.",
}


@pytest.mark.parametrize("rule,category", [
    ("R019.country-jurisdiction", "destination"), ("R014.delivery-risk-guard", "destination"),
    ("R025.sensitive-delivery-address", "destination"), ("R022.payment-rail-restriction", "payment_method"),
    ("R020.business-hours", "timing"), ("R030.simple-controls", "other"), ("R032.category-blocklist", "other"),
])
def test_category_phrase_for_a_person(rule, category):
    msg = pm.person_message(ENV, rule, None, "trusteed:R0 — x evaluationId=abc | Más info: https://trusteed.xyz", employee=False)
    assert msg == PHRASES[category]
    assert "trusteed" not in msg and "http" not in msg and not re.search(r"R\d{3}|\d", msg)


def test_server_category_is_used_when_the_rule_is_unknown():
    assert pm.person_message(ENV, "R099.x", "payment_method", "", employee=False) == PHRASES["payment_method"]
    assert pm.person_message(ENV, "R099.x", "evil", "", employee=False) == PHRASES["other"]


def test_employee_sees_the_rule_and_the_evaluation_id():
    msg = pm.person_message(ENV, "R030.simple-controls", None, "trusteed:R030 — x evaluationId=abc12345", employee=True)
    assert "R030.simple-controls" in msg and "evaluationId=abc12345" in msg and PHRASES["other"] in msg


def test_never_claims_nothing_was_charged_when_there_is_payment():
    text = "Checkout declined. The order was not placed and nothing was charged. Escalate."
    assert "nothing was charged" not in pm.without_false_charge_claim(text, True)
    assert pm.without_false_charge_claim(text, False) == text


def test_is_employee_degrades_to_false():
    gate = sys.modules[f"{PKG}.models.payment_gate"]
    assert gate.is_employee(NS()) is False
    assert gate.is_employee(NS(user=NS(has_group=lambda g: g == "base.group_user"))) is True


def _order(user_is_employee):
    o = object.__new__(enf.SaleOrderEnforcement)
    o.env = NS(user=NS(has_group=lambda g: user_is_employee), _=ENV._)
    return o


def _block(rule="R019.country-jurisdiction", category=None):
    e = enf.RuleBlock("trusteed:merchant_policy — Checkout declined: not placed and nothing was charged. evaluationId=ev1")
    e.trusteed_rule, e.trusteed_category = rule, category
    return e


def test_person_via_the_web_gets_the_phrase():
    got = _order(False)._trusteed_audience_error(_block(), None, False)
    assert str(got) == PHRASES["destination"]


def test_employee_in_the_panel_gets_the_rule_name():
    got = _order(True)._trusteed_audience_error(_block(), None, False)
    assert "R019.country-jurisdiction" in str(got) and PHRASES["destination"] in str(got)


def test_agent_with_credential_keeps_its_text_but_not_the_false_claim_when_paid():
    exc = _block()
    assert _order(False)._trusteed_audience_error(exc, "tok", False) is exc
    paid = _order(False)._trusteed_audience_error(exc, "tok", True)
    assert "nothing was charged" not in str(paid) and "trusteed:merchant_policy" in str(paid)


def test_a_block_that_is_not_a_rule_is_left_alone():
    exc = ValidationError("trusteed:R000-SNAPSHOT-UNAVAILABLE — x")
    assert _order(False)._trusteed_audience_error(exc, None, False) is exc


def _msgids(po_text):
    """msgid de un .po, también los que polib parte en varias líneas."""
    found = set()
    for block in re.findall(r'^msgid ((?:".*"\n?)+)', po_text, re.M):
        found.add("".join(re.findall(r'"(.*)"', block)).replace('\\"', '"'))
    return found


def test_every_phrase_is_translated():
    root = pm.__file__.rsplit("/utils/", 1)[0]
    for lang in ("es", "en"):
        ids = _msgids(open(f"{root}/i18n/{lang}.po", encoding="utf-8").read())
        for text in list(PHRASES.values()) + ["Rule “%s” blocks this order."]:
            assert text in ids, (lang, text)
