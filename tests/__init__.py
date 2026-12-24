# Pruebas con el Odoo REAL (``--test-enable``). Con los dobles de pytest (sin Odoo) no se importan.
try:
    import odoo.tests.common  # noqa: F401
except ImportError:
    pass
else:
    from . import test_odoo_cobro  # noqa: F401
