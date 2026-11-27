#!/usr/bin/env python3
"""Prüft jede Goldzelle gegen die Tabellenzeile im gerenderten Volltext.

Für jeden Record werden die Pipe-Zeilen gesucht, die mindestens zwei
verschiedene Goldwerte enthalten, und mit Tabellenkopf und Nachbarzeilen
ausgegeben. So lässt sich sehen, ob die CT.gov-Zahlen tatsächlich in der
Zeile des gerenderten Outcomes stehen — bei kleinen Zahlen (11, 10, 2) ist
„Wert kommt irgendwo im XML vor" kein Beleg.

Aufruf: ``pruefe_goldzeilen.py [--record NCT...]``; Ausgabe auf stdout.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
sys.path.insert(0, str(HERE))

from suche_kandidaten import value_variants  # noqa: E402

TESTSET = HERE / "testset_ctgov_5.jsonl"


def main() -> int:
    nur = None
    if "--record" in sys.argv:
        nur = sys.argv[sys.argv.index("--record") + 1]
    records = [
        json.loads(line)
        for line in TESTSET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for record in records:
        if nur and record["record_id"] != nur:
            continue
        text = (REPO / record["document"]["path"]).read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        gold = [(cell["field"], float(cell["value"])) for cell in record["gold"]["cells"]]
        print("=" * 100)
        print(f"{record['record_id']} {record['document']['id']} — {record['context']['outcome']}")
        print(f"Zeitpunkt: {record['timepoint']['target']} | Arme: {record['context']['intervention']} / {record['context']['comparator']}")
        print(f"Gold: {gold}")
        treffer: list[tuple[int, int, list[str]]] = []
        for index, line in enumerate(lines):
            if not line.strip().startswith("|"):
                continue
            gefunden = [field for field, value in gold if any(v in line for v in value_variants(value))]
            if len(gefunden) >= 2:
                treffer.append((index, len(gefunden), gefunden))
        treffer.sort(key=lambda item: -item[1])
        if not treffer:
            print("  ! keine Tabellenzeile mit >=2 Goldwerten")
        for index, count, felder in treffer[:4]:
            start = max(0, index - 6)
            print(f"  --- Zeile {index + 1}: {count} Goldwerte {felder}")
            for j in range(start, min(len(lines), index + 3)):
                marker = ">>" if j == index else "  "
                print(f"   {marker} {lines[j][:300]}")
        # Fließtext-Belege: Sätze mit mindestens einem Goldwert, ohne Pipe-Zeichen
        print("  --- Fließtext (Sätze mit Goldwert):")
        gezeigt = 0
        for line in lines:
            if line.strip().startswith("|") or not line.strip():
                continue
            for satz in line.replace("  ", " ").split(". "):
                werte = [f for f, v in gold if any(x in satz for x in value_variants(v))]
                if len(werte) >= 1 and len(satz) < 400:
                    print(f"    [{','.join(werte)}] {satz.strip()[:300]}")
                    gezeigt += 1
                    break
            if gezeigt >= 6:
                break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
