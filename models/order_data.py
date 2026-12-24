"""Lectura del pedido para las reglas: cada dato por separado (sin Odoo importado, probable con dobles).

Un fallo al leer un dato no arrastra al resto: se registra, y el nombre del dato perdido se devuelve en
``unavailable`` para declararlo al servidor (``_context_unavailable``). Un dato que no se pudo leer nunca se manda
vacío como si fuera verdad. Solo se leen campos que existen en Odoo 18 (p. ej. ``type`` e ``is_storable``, no ``detailed_type``).
"""
import logging
import re
from typing import Callable, Optional

_logger = logging.getLogger(__name__)

# Programas de lealtad que Odoo añade solo al pedido: no son un código que el comprador haya escrito.
# ``gift_card``: su código vale dinero; no viaja; solo viaja el valor guardado (``storedValueCents``).
_AUTOMATIC_PROGRAM_TYPES = ("loyalty", "ewallet", "gift_card")
_PO_BOX = re.compile(r"\b(p\.?\s*o\.?\s*box|apartado|boite postale)\b", re.IGNORECASE)


def _lines(order):
    """Líneas de PRODUCTO: sin envío, descuentos/recompensas ni anticipos (no son lo que el comprador eligió)."""
    from . import order_payload

    return order_payload.product_lines(order)


# El nombre cuenta SIEMPRE (también con ``loyalty``: una «Gift Card 50» vendida sin programa, o con el programa archivado,
# guarda dinero igual): «gift card(s)», «tarjeta(s) (de) regalo», nunca «gift» suelto («Gift wrapping», «Papel de regalo»).
_GIFT_CARD_NAME = re.compile(r"gift\s*cards?|tarjetas?\s+(de\s+)?regalo", re.IGNORECASE)


def gift_product_ids(env) -> Optional[set]:
    """Productos de tarjeta regalo: disparadores de los programas ``gift_card`` de ``loyalty`` (la 18 no tiene tipo ``gift``).

    ``None`` si ``loyalty`` no está instalado. Los programas se suman al reconocimiento por nombre, no lo sustituyen.
    """
    if "loyalty.program" not in env:
        return None
    programs = env["loyalty.program"].sudo().search([("program_type", "=", "gift_card")])
    return set(programs.mapped("trigger_product_ids").ids)


def lines(order) -> list:
    from . import order_payload

    return [order_payload.line_item(l) for l in _lines(order)]


def categories(order) -> set:
    """Nombres de la categoría de cada producto y de sus ancestros (R032 ve también los padres)."""
    names: set = set()
    for l in _lines(order):
        categ = l.product_id.categ_id
        while categ:
            if categ.name:
                names.add(categ.name)
            categ = getattr(categ, "parent_id", None)
    return names


def lowest_stock(order) -> Optional[float]:
    """Existencias mínimas SOLO de los productos con control de stock (``is_storable``): un servicio no tiene existencias."""
    values = [l.product_id.qty_available for l in _lines(order) if l.product_id.is_storable]
    return min(values) if values else None


def has_subscription(order) -> bool:
    return any(getattr(l, "recurring_invoice", False) for l in _lines(order))


def stored_value_cents(order, gift_ids: Optional[set]) -> int:
    total = 0
    for l in _lines(order):
        in_program = bool(gift_ids) and l.product_id.id in gift_ids
        if in_program or _GIFT_CARD_NAME.search(l.product_id.name or ""):
            total += int(round(l.price_unit * l.product_uom_qty * 100))
    return total


def is_b2b(order) -> bool:
    partner = order.partner_id
    return bool(partner and (partner.is_company or partner.parent_id))


def has_service_line(order) -> bool:
    return any(l.product_id.type == "service" for l in _lines(order))


def shipping_po_box(order) -> bool:
    partner = order.partner_shipping_id
    if not partner:
        return False
    return bool(_PO_BOX.search(" ".join(filter(None, [partner.street, partner.street2]))))


def discount_codes(order) -> list:
    """Códigos que el comprador usó: reglas con código activadas y cupones aplicados, sin los programas automáticos.

    Sin ``sale_loyalty`` el pedido no tiene esos campos: no hay cupones (lista vacía, no un fallo).
    """
    codes: list = []
    if hasattr(order, "code_enabled_rule_ids"):
        codes += [r.code for r in order.code_enabled_rule_ids
                  if r.code and r.program_id.program_type not in _AUTOMATIC_PROGRAM_TYPES]
    if hasattr(order, "applied_coupon_ids"):
        codes += [c.code for c in order.applied_coupon_ids
                  if c.code and c.program_id.program_type not in _AUTOMATIC_PROGRAM_TYPES]
    return list(dict.fromkeys(codes))


def read_all(order, log_id: str = "", reraise: Optional[Callable] = None) -> tuple[dict, list]:
    """Lee cada dato en su propio ``try``. Devuelve ``(valores, nombres_de_los_no_leídos)``; un dato no leído no está en ``valores``.

    ``reraise(exc)`` lanza de nuevo los errores de base de datos (no son un dato ilegible: la transacción está rota).
    """
    values: dict = {}
    unavailable: list = []

    def read(name: str, fn: Callable):
        try:
            values[name] = fn()
        except Exception as exc:
            if reraise:
                reraise(exc)
            unavailable.append(name)
            _logger.warning("CEL[%s] order datum %r unreadable: %s", log_id, name, exc)

    read("lineItems", lambda: lines(order))
    read("productCategories", lambda: categories(order))
    read("lowestStock", lambda: lowest_stock(order))
    read("subscription", lambda: has_subscription(order))
    try:
        values["storedValueCents"] = stored_value_cents(order, gift_product_ids(order.env))
    except Exception as exc:
        if reraise:
            reraise(exc)
        # Sin poder leer los programas, el nombre sigue valiendo, pero se declara que el dato no está completo.
        unavailable.append("storedValueCents")
        _logger.warning("CEL[%s] gift-card programs unreadable: %s", log_id, exc)
        try:
            values["storedValueCents"] = stored_value_cents(order, None)
        except Exception as exc2:
            if reraise:
                reraise(exc2)
            values.pop("storedValueCents", None)
    read("b2b", lambda: is_b2b(order))
    read("shippingPoBox", lambda: shipping_po_box(order))
    read("discountCodes", lambda: discount_codes(order))
    read("hasServiceLine", lambda: has_service_line(order))
    return values, unavailable
