#!/usr/bin/env python3
"""Phase 7 mit einem Befehl reproduzieren.

Fuehrt in fester Reihenfolge aus:

  1. analysis/s003_clm.R          Originalmodell mit ordinal::clm (R)
  2. scripts/s003_clm.py          unabhaengiger Nachbau und Cluster-Sandwich
  3. scripts/phase7_vergleich.py  R gegen Python gegen Paper
  4. scripts/phase7_gold_patch_s001.py   Einheitenpruefung S001
  5. scripts/phase7_paper_zitate.py      Paperstellen zur Cluster-Schaetzung

R wird in `.R-cran/bin/Rscript.exe` (CRAN-Installation, siehe README im
Ordner `data/meta_nachbau/phase7_reproduzierbarkeit/`) oder im PATH gesucht.

Aufruf:
    python scripts/phase7_reproduzieren.py
    python scripts/phase7_reproduzieren.py --ohne-r    # nur Python-Teile

Exit-Code 0 nur, wenn jeder Schritt erfolgreich war.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATEN = ROOT / "data" / "meta_nachbau" / "s003_debategpt"


def finde_rscript() -> str | None:
    lokal = ROOT / ".R-cran" / "bin" / "Rscript.exe"
    if lokal.exists():
        return str(lokal)
    return shutil.which("Rscript")


def main() -> int:
    ohne_r = "--ohne-r" in sys.argv
    rscript = finde_rscript()
    if rscript is None and not ohne_r:
        print("Kein Rscript gefunden. Entweder R installieren (siehe README in")
        print("data/meta_nachbau/phase7_reproduzierbarkeit/) oder mit --ohne-r")
        print("nur die Python-Teile rechnen (dann fehlt der R-Vergleich).")
        return 2

    schritte: list[tuple[str, list[str]]] = []
    if rscript is not None:
        schritte.append((
            "1/5 R: ordinal::clm",
            [rscript, "analysis/s003_clm.R",
             str(DATEN.relative_to(ROOT)).replace("\\", "/"),
             str((DATEN / "s003_clm_r.json").relative_to(ROOT)).replace("\\", "/")],
        ))
    schritte += [
        ("2/5 Python: Nachbau und Cluster-Sandwich",
         [sys.executable, "scripts/s003_clm.py"]),
        ("3/5 Vergleich R/Python/Paper",
         [sys.executable, "scripts/phase7_vergleich.py"]),
        ("4/5 Goldkorrektur S001",
         [sys.executable, "scripts/phase7_gold_patch_s001.py"]),
        ("5/5 Paperstellen",
         [sys.executable, "scripts/phase7_paper_zitate.py"]),
    ]

    fehler = []
    for name, befehl in schritte:
        print("=" * 70)
        print(name)
        print("=" * 70)
        ergebnis = subprocess.run(befehl, cwd=ROOT)
        if ergebnis.returncode != 0:
            fehler.append(name)
            print(f"FEHLER in {name} (Exit {ergebnis.returncode})")

    print()
    if fehler:
        print("Nicht erfolgreich:", ", ".join(fehler))
        return 1
    print("Alle Schritte erfolgreich.")
    if rscript is None:
        print("Hinweis: ohne R wurde der R-Vergleich uebersprungen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
