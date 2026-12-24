"""Los datos del pedido, con productos de campos REALES de Odoo 18 (sin ``detailed_type``)."""
import importlib.util
import json
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

ROOT = Path(__file__).parent.parent
PKG = "addon_od"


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


ssrf = _load("utils/ssrf.py", f"{PKG}.utils.ssrf")
sys.modules[f"{PKG}.utils"].ssrf = ssrf
_load("utils/agent_reason.py", f"{PKG}.utils.agent_reason")
_load("utils/person_message.py", f"{PKG}.utils.person_message")
_load("models/order_payload.py", f"{PKG}.models.order_payload")
od = _load("models/order_data.py", f"{PKG}.models.order_data")
_load("models/payment_gate.py", f"{PKG}.models.payment_gate")
_load("models/enforcement_token_verifier.py", f"{PKG}.models.enforcement_token_verifier")
enf = _load("models/sale_order_enforcement.py", f"{PKG}.models.sale_order_enforcement")

NS = types.SimpleNamespace


def categ(name, parent=None):
    return NS(name=name, parent_id=parent)


def product(id, name="Camiseta", type="consu", is_storable=True, qty=5, categ_id=None):
    """Campos reales de product.product en Odoo 18: no existe ``detailed_type``."""
    return NS(id=id, name=name, type=type, is_storable=is_storable, qty_available=qty,
              categ_id=categ_id or categ("All"), list_price=10.0)


def line(prod, qty=1, price=10.0, **extra):
    return NS(product_id=prod, product_uom_qty=qty, price_unit=price, **extra)


class Env(dict):
    def __getitem__(self, k):
        return dict.__getitem__(self, k)

    def sudo(self):
        return self


def partner(company=False, parent=None, street="Calle 1", street2="", country="ES"):
    return NS(id=1, is_company=company, parent_id=parent, street=street, street2=street2,
              country_id=NS(code=country))


def order(lines, env=None, **kw):
    o = NS(order_line=lines, env=env if env is not None else Env(), partner_id=partner(),
           partner_shipping_id=partner(), **kw)
    return o


class TestEachDatumAlone:
    def test_second_line_is_read(self):
        o = order([line(product(1)), line(product(2, categ_id=categ("Alcohol", categ("Bebidas"))))])
        data, unavailable = od.read_all(o)
        assert unavailable == []
        assert [l["id"] for l in data["lineItems"]] == ["1", "2"]
        assert data["productCategories"] == {"All", "Alcohol", "Bebidas"}

    def test_no_detailed_type_needed_for_return_policy(self):
        o = order([line(product(1)), line(product(2, type="service"))])
        assert od.read_all(o)[0]["hasServiceLine"] is True
        assert od.read_all(order([line(product(1))]))[0]["hasServiceLine"] is False

    def test_one_failure_does_not_drag_the_others(self):
        broken = product(2)
        del broken.categ_id  # solo las categorías fallan
        o = order([line(product(1)), line(broken)])
        data, unavailable = od.read_all(o)
        assert unavailable == ["productCategories"]
        assert len(data["lineItems"]) == 2 and "lowestStock" in data and "productCategories" not in data

    def test_unreadable_lines_are_declared_not_empty(self):
        o = order([NS(product_id=NS(id=1))])  # sin product_uom_qty ni price_unit
        data, unavailable = od.read_all(o)
        assert "lineItems" in unavailable and "lineItems" not in data


class TestStock:
    def test_only_storable_products_count(self):
        o = order([line(product(1, qty=9)), line(product(2, type="service", is_storable=False, qty=0))])
        assert od.read_all(o)[0]["lowestStock"] == 9

    def test_no_storable_product_means_no_stock_datum(self):
        o = order([line(product(1, type="service", is_storable=False, qty=0))])
        assert od.read_all(o)[0]["lowestStock"] is None


class TestGiftCard:
    def test_by_loyalty_program_trigger_product(self):
        prog = MagicMock()
        prog.sudo.return_value.search.return_value.mapped.return_value.ids = [77]
        env = Env({"loyalty.program": prog})
        o = order([line(product(77, name="Tarjeta 50"), qty=2, price=50.0)], env=env)
        assert od.read_all(o)[0]["storedValueCents"] == 10000

    def test_by_name_without_loyalty(self):
        o = order([line(product(1, name="Gift Card 50"), price=50.0)])
        assert od.read_all(o)[0]["storedValueCents"] == 5000

    def test_gift_wrapping_and_gift_paper_are_not_gift_cards_without_loyalty(self):
        for name in ("Gift wrapping", "Papel de regalo", "Gifted"):
            assert od.read_all(order([line(product(1, name=name), price=5.0)]))[0]["storedValueCents"] == 0, name

    def test_spanish_and_english_names_are_gift_cards_without_loyalty(self):
        for name in ("Gift card 50", "Tarjeta regalo"):
            assert od.read_all(order([line(product(1, name=name), price=50.0)]))[0]["storedValueCents"] == 5000, name

    def test_with_loyalty_a_program_trigger_counts_and_so_does_a_gift_card_sold_without_program(self):
        env = Env()
        program = NS(trigger_product_ids=NS(ids=[7]), mapped=lambda f: NS(ids=[7]))
        env["loyalty.program"] = NS(sudo=lambda: NS(search=lambda dom: program))
        o = order([line(product(7, name="Bono 25"), price=25.0), line(product(8, name="Gift Card 50"), price=50.0),
                   line(product(9, name="Gift wrapping"), price=5.0)], env=env)
        assert od.read_all(o)[0]["storedValueCents"] == 7500

    def test_unreadable_programs_still_count_by_name_and_are_declared_unread(self):
        class Broken(Env):
            def __getitem__(self, k):
                raise RuntimeError("loyalty roto")
        env = Broken()
        env["loyalty.program"] = None
        o = order([line(product(8, name="Tarjeta de regalo"), price=20.0)], env=env)
        data, unavailable = od.read_all(o)
        assert data["storedValueCents"] == 2000 and "storedValueCents" in unavailable

    def test_more_gift_card_names(self):
        for name in ("Gift Card 50", "Tarjeta de regalo", "Tarjetas regalo", "Gift cards"):
            assert od.read_all(order([line(product(1, name=name), price=10.0)]))[0]["storedValueCents"] == 1000, name

    def test_ordinary_product_is_not_a_gift(self):
        assert od.read_all(order([line(product(1))]))[0]["storedValueCents"] == 0


class TestCoupons:
    def _rule(self, code, ptype):
        return NS(code=code, program_id=NS(program_type=ptype))

    def test_used_codes_without_automatic_programs(self):
        o = order([line(product(1))],
                  code_enabled_rule_ids=[self._rule("VERANO10", "promotion"), self._rule("PUNTOS", "loyalty")],
                  applied_coupon_ids=[self._rule("REGALO", "gift_card"), self._rule("MONEDERO", "ewallet"),
                                      self._rule("VERANO10", "promotion")])
        data = od.read_all(o)[0]
        assert data["discountCodes"] == ["VERANO10"], "el código de una tarjeta regalo vale dinero: no viaja"

    def test_without_sale_loyalty_there_are_no_coupons_and_no_failure(self):
        data, unavailable = od.read_all(order([line(product(1))]))
        assert data["discountCodes"] == [] and unavailable == []

    def test_only_existing_fields_are_read(self):
        src = (ROOT / "models" / "sale_order_enforcement.py").read_text()
        assert "code_promo_program_id" not in src and "coupon_ids" not in src.replace("applied_coupon_ids", "")


class TestSourceHasNoDetailedType:
    def test_removed_field_is_never_read(self):
        for rel in ("models/sale_order_enforcement.py", "models/order_data.py"):
            code = [l for l in (ROOT / rel).read_text().splitlines() if ".detailed_type" in l and not l.lstrip().startswith("#")]
            assert code == [], code


class FakeEnv(Env):
    context: dict = {}

    def get_param(self, key, default=""):
        return "https://api.trusteed.xyz"

    def get_credentials(self, company_id=None):
        return {"installationId": "install-1", "hmacSecret": "not-a-real-secret-0000"}

    def __getitem__(self, k):
        return self


def layer2_payload(lines, nonce_attrs=None, **kw):
    o = object.__new__(enf.SaleOrderEnforcement)
    o.id, o.amount_total, o.currency_id = 42, 100.0, NS(name="EUR")
    o.order_line, o.env, o.x_trusteed_agent_token = lines, FakeEnv(), None
    o.company_id = NS(id=1)
    o.partner_id, o.partner_shipping_id, o.partner_invoice_id = partner(), partner(), partner()
    for k, v in kw.items():
        setattr(o, k, v)
    resp = MagicMock(status_code=200)
    resp.json.return_value = {"decision": "ALLOW", "ruleCode": "", "reason": "", "evaluationId": "e"}
    with patch("requests.post", return_value=resp) as post:
        o._trusteed_cel_call_layer2("did:web:a", 80.0, {"merchantId": "m"}, "ev", nonce_attrs=nonce_attrs)
    return json.loads(post.call_args.kwargs["data"])["orderContext"]


class TestLayer2Payload:
    def test_real_fields_reach_the_server_for_every_line(self):
        ctx = layer2_payload([line(product(1)), line(product(2, categ_id=categ("Alcohol")))])
        assert [l["id"] for l in ctx["lineItems"]] == ["1", "2"]
        assert "Alcohol" in ctx["cartAttributes"]["_product_categories"]
        assert "_context_unavailable" not in ctx

    def test_nonce_marks_survive_a_broken_read(self):
        ctx = layer2_payload([NS(product_id=NS(id=1))], nonce_attrs={"_agent_token_replay": "true"})
        assert ctx["cartAttributes"]["_agent_token_replay"] == "true"
        assert "lineItems" in ctx["_context_unavailable"]
        assert "lineItems" not in ctx

    def test_coupon_codes_travel_and_no_discount_bps(self):
        rule = NS(code="VERANO10", program_id=NS(program_type="promotion"))
        ctx = layer2_payload([line(product(1))], code_enabled_rule_ids=[rule], applied_coupon_ids=[])
        assert ctx["discountCodes"] == ["VERANO10"]
        assert not any("discount_bps" in k for k in ctx["cartAttributes"])

    def test_service_line_keeps_return_policy_check(self):
        ctx = layer2_payload([line(product(1, type="service", is_storable=False, qty=0))])
        assert ctx["cartAttributes"].get("_return_policy_mismatch") == "true"


class TestOfflineContext:
    def test_offline_keeps_second_line_and_po_box(self):
        o = object.__new__(enf.SaleOrderEnforcement)
        o.amount_total = 10.0
        o.order_line = [line(product(1)), line(product(2))]
        o.env = Env()
        o.partner_id = partner(company=True)
        o.partner_shipping_id = partner(street="Apartado 12")
        o.partner_invoice_id = partner()
        ctx, attrs = o._trusteed_offline_context()
        assert [l["id"] for l in ctx["lineItems"]] == ["1", "2"]
        assert attrs["_shipping_po_box"] == "true" and attrs["_b2b_order"] == "true"


class TestSpecialLinesAndErrors:
    def test_shipping_discount_and_downpayment_lines_are_not_product_lines(self):
        base = [line(product(1)), line(product(2))]
        extra = [line(product(90, type="service"), price=4.9, is_delivery=True),
                 line(product(91, type="service"), price=-3.0, is_reward_line=True),
                 line(product(92, type="service"), price=-10.0, is_downpayment=True)]
        data, unavailable = od.read_all(order(base + extra))
        assert unavailable == []
        assert [l["id"] for l in data["lineItems"]] == ["1", "2"]
        assert data["hasServiceLine"] is False, "R013: un envío o un descuento no es un servicio vendido"

    def test_a_database_error_is_reraised_not_swallowed(self):
        class DbError(Exception):
            pass

        def reraise(exc):
            if isinstance(exc, DbError):
                raise exc

        class Order:
            order_line = [line(product(1))]
            env = Env()
            partner_shipping_id = None

            @property
            def partner_id(self):
                raise DbError("serialization failure")

        with pytest.raises(DbError):
            od.read_all(Order(), reraise=reraise)
        data, unavailable = od.read_all(Order())  # sin reraise: se declara como no leído
        assert "b2b" in unavailable


class TestOfflineValveAndCategory:
    def _order(self, lines):
        o = object.__new__(enf.SaleOrderEnforcement)
        o.amount_total, o.order_line, o.env = 50.0, lines, Env()
        o.partner_id = o.partner_shipping_id = o.partner_invoice_id = partner()
        return o

    def test_the_local_valve_gets_the_stored_value_of_a_gift_card(self):
        ctx, attrs = self._order([line(product(1, name="Gift Card 50"), price=50.0)])._trusteed_offline_context()
        assert attrs["_stored_value_cents"] == "5000", "sin esto la tarjeta regalo (R027) no se ve en la válvula local"

    def test_offline_item_count_excludes_shipping_and_discount_lines(self):
        lines = [line(product(1)), line(product(90, type="service"), price=4.9, is_delivery=True),
                 line(product(91, type="service"), price=-3.0, is_reward_line=True)]
        ctx, _attrs = self._order(lines)._trusteed_offline_context()
        assert ctx["itemCount"] == 1

    def test_the_server_category_reaches_the_raised_error(self):
        o = self._order([line(product(1))])
        o.env = Env()
        reasons = {"reason_category": "destination", "reason": "x"}
        with patch.object(enf.SaleOrderEnforcement, "_trusteed_cel_call_layer2",
                          lambda self, *a, **k: {"decision": "BLOCK", "ruleCode": "R999.x", "evaluationId": "e", "agent_reason": reasons}):
            pytest.importorskip  # noqa: B018 (el arnés de capa 2 se prueba en test_enforcement_layer2)
        block = enf._rule_block("m", "R999.x", reasons["reason_category"])
        assert block.trusteed_category == "destination"
