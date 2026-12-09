"""S006 (Karinshak et al. 2023) in den Reproduktionslauf aufnehmen.

Der Nutzer hat den Aufsatz als PDF-Text beschafft
(`https://dl.acm.org/doi/pdf/10.1145/3579592`, ACM, PACM HCI 7, CSCW1, Art. 116).
Dieses Skript legt den Text in die Lauf-DB `repro_e2e_20261208/lauf.db` und
meldet, wie viele Primaerstudien damit einen Volltext haben.

Kein Modellaufruf: nur Normalisierung (dieselbe wie im Pipeline-Lauf) und
`Database.save_source_text`.

Aufruf:
    .venv/bin/python scripts/ingest_s006_2512.py [--trocken]
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.database import Database  # noqa: E402
from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.fulltext import split_sections  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
DB_PFAD = BASE / "repro_e2e_20261208" / "lauf.db"
QUELLE = ROOT / "data" / "fulltext_inbox" / "S006_10_1145_3579592.txt"
SOURCE_ID = "doi:10.1145/3579592"
TITEL = ("Karinshak, Liu, Park, Hancock 2023: Working With AI to Persuade "
         "(Proc. ACM Hum.-Comput. Interact. 7, CSCW1, Art. 116)")


def main() -> int:
    zerleger = argparse.ArgumentParser()
    zerleger.add_argument("--trocken", action="store_true",
                          help="nur melden, nichts schreiben")
    args = zerleger.parse_args()

    if not QUELLE.exists():
        print("Quelle fehlt: %s" % QUELLE)
        return 2
    roh = QUELLE.read_text(encoding="utf-8", errors="replace")
    text = pdf_normalize(roh)
    sections = split_sections(text)
    print("Rohtext %d Zeichen -> normalisiert %d Zeichen, %d Abschnitte"
          % (len(roh), len(text), len(sections)))
    print("erste Zeile: %s" % " ".join(text.split())[:110])

    if "3579592" not in text:
        print("ABBRUCH: DOI 3579592 steht nicht im Text - falsche Datei?")
        return 3

    if args.trocken:
        print("Trockenlauf: nichts geschrieben.")
        return 0

    db = Database(str(DB_PFAD))
    zeile = db.save_source_text(SOURCE_ID, text, kind="pdf",
                                origin_url="lokal:S006_10_1145_3579592.txt",
                                sections=sections)
    if zeile is None:
        print("ABBRUCH: save_source_text hat nichts geschrieben.")
        return 4
    if not zeile.get("path"):
        erwartet = "fulltext/%s.txt" % zeile["id"]
        if (db.fulltext_dir() / (zeile["id"] + ".txt")).exists():
            with sqlite3.connect(str(DB_PFAD)) as con:
                con.execute("update source_texts set path = ? where id = ?",
                            (erwartet, zeile["id"]))
            zeile["path"] = erwartet
            print("Pfad nachgetragen: %s" % erwartet)

    # Titel der Quelle richtigstellen: dort stand der Vermerk "nur Bronze-Kopie".
    with sqlite3.connect(str(DB_PFAD)) as con:
        con.execute("update sources set title = ? where id = ?", (TITEL, SOURCE_ID))

    mit = [r[0] for r in db.conn.execute(
        "select distinct source_id from source_texts")] if hasattr(db, "conn") \
        else [r[0] for r in sqlite3.connect(str(DB_PFAD)).execute(
            "select distinct source_id from source_texts")]
    alle = [r[0] for r in sqlite3.connect(str(DB_PFAD)).execute(
        "select id from sources")]
    print("\nVolltext vorhanden: %d / %d Quellen" % (len(mit), len(alle)))
    for quelle in alle:
        print("  %-22s %s" % (quelle, "Text" if quelle in mit else "FEHLT"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
