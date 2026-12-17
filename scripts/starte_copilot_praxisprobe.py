"""Praxisprobe des Copilot-Modus an einer Kopie eines fertigen Laufs.

Das Original bleibt unberuehrt: die Lauf-DB wird per SQLite-Backup kopiert,
`fulltext/` und `berichte/` per Dateikopie. Die Kopie liegt unter
`data/projekte/<projekt>/praxisprobe_copilot/` (nicht im Repo).

    python scripts/starte_copilot_praxisprobe.py          # Kopie nutzen/anlegen, Server starten
    python scripts/starte_copilot_praxisprobe.py --neu    # Kopie verwerfen und neu anlegen

Danach im Browser: http://127.0.0.1:8795/copilot
"""
import argparse
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LAUF = ROOT / "data/projekte/achtsamkeit-und-stress/laeufe/20261217_104623"
KOPIE = ROOT / "data/projekte/achtsamkeit-und-stress/praxisprobe_copilot"
PORT = 8795


def lege_kopie_an() -> None:
    KOPIE.mkdir(parents=True)
    quelle = sqlite3.connect("file:%s?mode=ro" % (LAUF / "lauf.db").as_posix(), uri=True)
    ziel = sqlite3.connect(str(KOPIE / "lauf.db"))
    quelle.backup(ziel)
    ziel.close()
    quelle.close()
    shutil.copytree(LAUF / "fulltext", KOPIE / "fulltext")
    shutil.copytree(LAUF / "berichte", KOPIE / "berichte")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--neu", action="store_true", help="Kopie verwerfen und neu anlegen")
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()
    if a.neu and KOPIE.exists():
        shutil.rmtree(KOPIE)
    if not KOPIE.exists():
        lege_kopie_an()
        print("Kopie angelegt:", KOPIE)
    else:
        print("Vorhandene Kopie wird weiterverwendet:", KOPIE)
    from research_agent.meta import review_ui

    review_ui.starte(KOPIE, None, lauf="achtsamkeit (Praxisprobe, Kopie)",
                     db_pfad=str(KOPIE / "lauf.db"), port=a.port, blockierend=True)


if __name__ == "__main__":
    main()
