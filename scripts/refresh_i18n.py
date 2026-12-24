#!/usr/bin/env python3
"""Regenera i18n/*.po con las referencias ``#:`` que Odoo exige para cargar una traducción.

Sin ``#: code:…`` / ``#: model:…`` Odoo ignora la entrada. Uso:

  1. Exporta el POT con Odoo:  odoo -d <bd> --modules=trusteed --i18n-export=/ruta/trusteed.pot --stop-after-init
  2. python3 scripts/refresh_i18n.py /ruta/trusteed.pot i18n/

Conserva las traducciones existentes por ``msgid``; solo escribe las entradas traducidas (el resto sigue en inglés).
"""
import sys
from pathlib import Path

import polib


def refresh(pot_path: str, i18n_dir: str) -> dict:
    pot = polib.pofile(pot_path)
    report = {}
    for po_file in sorted(Path(i18n_dir).glob("*.po")):
        old = polib.pofile(str(po_file))
        known = {e.msgid: e.msgstr for e in old if e.msgstr}
        new = polib.POFile()
        new.metadata = old.metadata
        new.metadata_is_fuzzy = []
        for entry in pot:
            if entry.msgid in known:
                new.append(polib.POEntry(msgid=entry.msgid, msgstr=known[entry.msgid], occurrences=entry.occurrences,
                                         comment=entry.comment, msgctxt=entry.msgctxt))
        new.save(str(po_file))
        report[po_file.name] = (len(new), [m for m in known if m not in {e.msgid for e in pot}])
    return report


if __name__ == "__main__":
    for name, (count, dropped) in refresh(sys.argv[1], sys.argv[2]).items():
        print(f"{name}: {count} entradas con referencia; sin lugar en el código (descartadas): {dropped}")
