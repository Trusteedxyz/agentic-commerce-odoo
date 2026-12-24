"""El addon no declara campos almacenados nuevos en modelos de Odoo: sus datos nuevos van en tablas propias.

Un campo almacenado nuevo en ``sale.order`` o ``payment.transaction`` necesita su columna, que solo existe tras
``-u trusteed``; con los ficheros nuevos y la base antigua, Odoo no podría leer ningún pedido.
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("trusteed_foreign_fields", ROOT / "scripts" / "foreign_fields.py")
ff = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ff)
PUBLISHED = json.loads((ROOT / "tests" / "fixtures" / "foreign-fields-18.0.1.2.12.json").read_text())


def _addon(tmp_path, source):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "m.py").write_text(source)
    return tmp_path


def test_no_new_stored_field_in_a_model_that_is_not_ours():
    assert ff.violations(PUBLISHED, ff.scan(ROOT)) == []


def test_a_new_stored_field_is_refused(tmp_path):
    src = "class A(models.Model):\n    _inherit = 'sale.order'\n    x_new = fields.Char()\n"
    assert ff.violations(PUBLISHED, ff.scan(_addon(tmp_path, src))) == ["sale.order.x_new: nuevo (Char)"]


def test_a_type_change_is_refused(tmp_path):
    src = "class A(models.Model):\n    _inherit = 'sale.order'\n    x_trusteed_agent_did = fields.Text()\n"
    assert "cambia de Char a Text" in ff.violations(PUBLISHED, ff.scan(_addon(tmp_path, src)))[0]


def test_computed_not_stored_and_own_models_are_allowed(tmp_path):
    src = ("class A(models.Model):\n    _inherit = 'sale.order'\n    x_calc = fields.Char(compute='_c')\n"
           "    x_rel = fields.Char(related='name')\n"
           "class B(models.Model):\n    _name = 'trusteed.thing'\n    x = fields.Char()\n"
           "class C(models.Model):\n    _inherit = 'sale.order'\n    x_s = fields.Char(compute='_c', store=True)\n")
    assert list(ff.scan(_addon(tmp_path, src))) == ["sale.order.x_s"]


# ── formas que un escáner ingenuo no ve ─────────────────────────────────────────────────────────────
def _files(tmp_path, files):
    for rel, source in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    return tmp_path


def test_a_name_equal_to_inherit_is_an_extension_not_a_new_model(tmp_path):
    src = "class A(models.Model):\n    _name = 'sale.order'\n    _inherit = 'sale.order'\n    x_new = fields.Char()\n"
    assert ff.scan(_addon(tmp_path, src)) == {"sale.order.x_new": "Char"}


def test_a_new_model_with_its_own_name_is_not_flagged(tmp_path):
    src = "class A(models.Model):\n    _name = 'sale.order.copy'\n    _inherit = 'sale.order'\n    x = fields.Char()\n"
    assert ff.scan(_addon(tmp_path, src)) == {}


def test_a_field_from_an_own_mixin_inherited_by_a_foreign_model_counts(tmp_path):
    src = ("class Mixin(models.AbstractModel):\n    _name = 'trusteed.mixin'\n    x_mixed = fields.Char()\n"
           "class Deeper(models.AbstractModel):\n    _name = 'trusteed.deeper'\n    _inherit = ['trusteed.mixin']\n    x_deep = fields.Date()\n"
           "class A(models.Model):\n    _inherit = ['payment.transaction', 'trusteed.deeper']\n")
    assert ff.scan(_addon(tmp_path, src)) == {"payment.transaction.x_mixed": "Char", "payment.transaction.x_deep": "Date"}


def test_an_own_mixin_nobody_foreign_inherits_is_not_flagged(tmp_path):
    src = "class Mixin(models.AbstractModel):\n    _name = 'trusteed.mixin'\n    x_mixed = fields.Char()\n"
    assert ff.scan(_addon(tmp_path, src)) == {}


def test_subfolders_and_wizards_are_scanned(tmp_path):
    src = "class A(models.Model):\n    _inherit = 'sale.order'\n    x_w = fields.Boolean()\n"
    found = ff.scan(_files(tmp_path, {"wizards/w.py": src, "models/sub/deep.py": src.replace("x_w", "x_d")}))
    assert found == {"sale.order.x_w": "Boolean", "sale.order.x_d": "Boolean"}


def test_tests_and_scripts_are_not_scanned(tmp_path):
    src = "class A(models.Model):\n    _inherit = 'sale.order'\n    x_t = fields.Char()\n"
    assert ff.scan(_files(tmp_path, {"tests/t.py": src, "scripts/s.py": src})) == {}


def test_a_type_imported_directly_from_odoo_fields_is_seen(tmp_path):
    src = ("from odoo.fields import Char, Selection as Sel\nfrom odoo import fields as F\n"
           "class A(models.Model):\n    _inherit = 'sale.order'\n    x_a = Char()\n    x_b = Sel([('a', 'A')])\n    x_c = F.Float()\n"
           "    x_d = odoo.fields.Text()\n")
    assert ff.scan(_addon(tmp_path, src)) == {"sale.order.x_a": "Char", "sale.order.x_b": "Selection",
                                              "sale.order.x_c": "Float", "sale.order.x_d": "Text"}


def test_a_field_with_a_type_annotation_is_seen(tmp_path):
    src = ("class A(models.Model):\n    _inherit = 'sale.order'\n    x_a: str = fields.Char()\n"
           "    x_b: 'Char' = fields.Integer(compute='_c')\n    x_c: int = fields.Integer(compute='_c', store=True)\n"
           "    _inherit_note: str\n")
    assert ff.scan(_addon(tmp_path, src)) == {"sale.order.x_a": "Char", "sale.order.x_c": "Integer"}


def test_the_annotated_inherit_is_read_too(tmp_path):
    src = "class A(models.Model):\n    _inherit: str = 'sale.order'\n    x_a = fields.Char()\n"
    assert ff.scan(_addon(tmp_path, src)) == {"sale.order.x_a": "Char"}
