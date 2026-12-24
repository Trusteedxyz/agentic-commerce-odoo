#!/usr/bin/env python3
"""Campos ALMACENADOS que el addon declara en modelos que no son suyos (``_inherit`` de ``sale.order``, ``res.*``...).

Un campo almacenado nuevo en un modelo ajeno necesita su columna, y la columna solo existe tras ``-u trusteed``: con
los ficheros nuevos y la base antigua, Odoo no podría leer ninguno de esos registros. Por eso el addon NO declara
campos almacenados nuevos en modelos ajenos: sus datos nuevos viven en tablas propias (``models/cobro_state.py``).

  python3 foreign_fields.py --dump <addon>            # JSON {"modelo.campo": "Tipo"} de los campos almacenados
  python3 foreign_fields.py <addon-publicado> <addon> # sale con 1 si hay campos nuevos o cambios de tipo

La misma pieza la usan la prueba del addon y el guion de publicación.
"""
import ast
import json
import sys
from pathlib import Path

OWN_PREFIX = "trusteed."


def _kw(call: ast.Call, name: str):
    return next((k.value for k in call.keywords if k.arg == name), None)


def _is_true(node) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def _stored(call: ast.Call) -> bool:
    """``fields.X(...)`` sin ``compute`` ni ``related`` (o con ``store=True``) es una columna."""
    if _is_true(_kw(call, "store")):
        return True
    return _kw(call, "compute") is None and _kw(call, "related") is None


def _strings(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, (ast.List, ast.Tuple)):
        return [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return []


_SKIP_DIRS = {"tests", "scripts", "static", "node_modules", "vendor", "i18n", "__pycache__"}


def _py_files(addon: Path):
    for path in sorted(addon.rglob("*.py")):
        rel = path.relative_to(addon).parts
        if not (set(rel[:-1]) & _SKIP_DIRS) and path.name != "__manifest__.py":
            yield path


def _field_imports(tree: ast.Module):
    """Nombres que apuntan al módulo ``odoo.fields`` y nombres de tipo importados directamente de él."""
    modules, kinds = {"fields"}, {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "odoo":
            modules |= {a.asname or a.name for a in node.names if a.name == "fields"}
        elif isinstance(node, ast.ImportFrom) and node.module == "odoo.fields":
            kinds.update({a.asname or a.name: a.name for a in node.names})
        elif isinstance(node, ast.Import):
            modules |= {a.asname for a in node.names if a.name == "odoo.fields" and a.asname}
    return modules, kinds


def _field_type(call, modules, kinds):
    """Tipo (``Char``...) si ``call`` es ``fields.Char(...)``, ``odoo.fields.Char(...)`` o ``Char(...)`` importado."""
    func = call.func
    if isinstance(func, ast.Name):
        return kinds.get(func.id)
    if isinstance(func, ast.Attribute):
        base = func.value
        if isinstance(base, ast.Name) and base.id in modules:
            return func.attr
        if isinstance(base, ast.Attribute) and base.attr == "fields" and isinstance(base.value, ast.Name) and base.value.id == "odoo":
            return func.attr
    return None


def _declared(cls: ast.ClassDef, modules, kinds) -> dict:
    """Campos almacenados que declara la clase, con ``x = fields.X()``, ``x: T = fields.X()`` o ``x = Char()``."""
    out = {}
    for node in cls.body:
        if isinstance(node, ast.Assign):
            targets, call = [t for t in node.targets if isinstance(t, ast.Name)], node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets, call = [node.target], node.value
        else:
            continue
        kind = _field_type(call, modules, kinds) if isinstance(call, ast.Call) else None
        if kind and _stored(call):
            out.update({t.id: kind for t in targets})
    return out


def _classes(addon: Path):
    for path in _py_files(addon):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        modules, kinds = _field_imports(tree)
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            attrs = {t.id: n.value for n in cls.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
            attrs.update({n.target.id: n.value for n in cls.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.value})
            name, inherit = _strings(attrs.get("_name")), _strings(attrs.get("_inherit"))
            if name or inherit:
                yield name[0] if name else None, inherit, _declared(cls, modules, kinds)


def scan(addon: Path) -> dict:
    """``{"modelo.campo": "Tipo"}`` de los campos almacenados que el addon añade a modelos que no son suyos.

    Cuenta: ``_inherit`` sin ``_name``; ``_name`` igual a un ``_inherit`` (extensión con nombre); y los campos de un
    mixin PROPIO que una clase ajena hereda. Mira todos los ``*.py`` del addon salvo pruebas y scripts.
    """
    classes = list(_classes(Path(addon)))
    mixins = {}  # modelo propio -> (modelos de los que hereda, campos)
    for name, inherit, fields_ in classes:
        if name and name not in inherit:
            parents, own = mixins.get(name, ([], {}))
            mixins[name] = (parents + inherit, {**own, **fields_})

    def mixin_fields(model, seen=()):
        if model not in mixins or model in seen:
            return {}
        parents, own = mixins[model]
        merged = {}
        for parent in parents:
            merged.update(mixin_fields(parent, (*seen, model)))
        return {**merged, **own}

    found = {}
    for name, inherit, fields_ in classes:
        extends = name is None or name in inherit
        targets = [m for m in (inherit if extends else []) if m not in mixins and not m.startswith(OWN_PREFIX)]
        if name and name in inherit and name not in mixins and not name.startswith(OWN_PREFIX):
            targets = [name] + [t for t in targets if t != name]
        if not targets:
            continue
        inherited = {}
        for parent in inherit:
            inherited.update(mixin_fields(parent))
        for model in targets:
            found.update({f"{model}.{f}": k for f, k in {**inherited, **fields_}.items()})
    return found


def violations(published: dict, current: dict) -> list:
    """Campos almacenados nuevos o con otro tipo respecto de lo publicado."""
    return [f"{k}: nuevo ({v})" if k not in published else f"{k}: cambia de {published[k]} a {v}"
            for k, v in sorted(current.items()) if published.get(k) != v]


def main(argv) -> int:
    if len(argv) == 2 and argv[0] == "--dump":
        print(json.dumps(scan(Path(argv[1])), indent=1, sort_keys=True))
        return 0
    if len(argv) != 2:
        print(__doc__)
        return 2
    bad = violations(scan(Path(argv[0])), scan(Path(argv[1])))
    for line in bad:
        print("campo almacenado en un modelo ajeno:", line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
