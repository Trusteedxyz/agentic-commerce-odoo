"""Pedidos ya pagados y sin confirmar al actualizar.

No se confirma ni se toca nada: se retienen por transacción (el reintento automático de Odoo no los confirma) y se
avisa UNA vez por pedido. Por lotes y con tope; repetible (``env['payment.transaction']._trusteed_mark_paid_unconfirmed()``).
Nunca debe impedir la actualización: un error de base de datos queda dentro de un savepoint y se registra.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    try:
        with cr.savepoint():
            env = api.Environment(cr, SUPERUSER_ID, {})
            env["payment.transaction"]._trusteed_mark_paid_unconfirmed()
    except Exception:
        _logger.exception("Trusteed: could not mark paid-unconfirmed orders; run it again from a shell")
