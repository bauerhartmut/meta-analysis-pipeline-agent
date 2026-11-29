#!/usr/bin/env python3
"""Phase 5, Modellteil: ausgewaehlte Primaerstudien durch die Effekt-Extraktion.

Der Lauf aus Phase 2B (`phase2b_2512_pipeline_lauf.py`) wurde nach S003 durch
das SYNC-Zeitlimit abgebrochen und schreibt seine JSON erst am Ende. Dieses
Skript setzt ihn fort:

* es extrahiert nur die genannten Dokumente (die bereits gelaufenen bleiben in
  der Lauf-DB und werden von dort gelesen, nicht neu bezahlt),
* es schreibt nach `daten/pipeline_extraktion_phase5.json` und laesst das
  Phase-2B-Artefakt unangetastet,
* es liest die Zeilen anschliessend fuer ALLE Dokumente aus der Lauf-DB, damit
  die Datei vollstaendig ist, auch wenn der Lauf in Teilen lief.

Aufruf:
    .venv/bin/python.exe scripts/phase5_pipeline_lauf.py --dokumente S003,S004
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for pfad in (str(ROOT), str(ROOT / "scripts")):
    if pfad not in sys.path:
        sys.path.insert(0, pfad)

import phase2b_2512_pipeline_lauf as basis  # noqa: E402

from research_agent.database import Database  # noqa: E402
from research_agent.meta.extraction import EffectExtractor  # noqa: E402

ZIEL = basis.BASE / "daten" / "pipeline_extraktion_phase5.json"


def zeilen_aus_db(db: Database, source_id: str) -> list[dict]:
    rows = db.get_study_effects(source_id=source_id) or []
    return [{
        "outcome": r.get("outcome"), "comparison": r.get("comparison"),
        "effect_type": r.get("effect_type"), "effect": r.get("effect"),
        "se": r.get("se"), "ci_low": r.get("ci_low"), "ci_high": r.get("ci_high"),
        "ci_level": r.get("ci_level"), "n": r.get("n"),
        "n_treatment": r.get("n_treatment"), "n_control": r.get("n_control"),
        "raw_value": r.get("raw_value"), "raw_unit": r.get("raw_unit"),
        "transformation": r.get("transformation"),
        "disputed": r.get("disputed"), "rejection_reason": r.get("rejection_reason"),
        "quote": str(r.get("quote") or "")[:300],
    } for r in rows]


async def lauf(args) -> int:
    from research_agent.llm.engine import LLMEngine

    db = Database(str(basis.DB_PFAD))
    llm = LLMEngine()
    gewaehlt = [d for d in basis.DOKUMENTE
                if not args.dokumente or d[0] in args.dokumente]
    for doc in gewaehlt:
        vor = basis.vorbereiten(db, doc)
        if vor is None:
            continue
        print("%s: %d Zeichen, %d Tabellenbloecke -> Extraktion ..."
              % (vor["id"], vor["zeichen"], vor["bloecke"]), flush=True)
        ex = EffectExtractor(llm, db, double_pass=True)
        try:
            pdf = basis.QUELLEN / doc[1]
            await ex.extract(vor["source_id"], vor["text_llm"], topic=basis.TOPIC,
                             sections=vor["sections"],
                             source_text_id=vor["text_id"],
                             # Phase 5: deterministische Arm- und
                             # Regressionstabellen-Lesung mitgeben; ohne PDF
                             # bleibt der Modellpfad unveraendert.
                             pdf_pfad=str(pdf) if pdf.suffix.lower() == ".pdf" else "")
        except Exception as exc:
            print("%s: FEHLER %r" % (vor["id"], exc), flush=True)
            continue
        zeilen = zeilen_aus_db(db, vor["source_id"])
        print("%s: %d Zeilen in der DB%s" % (
            vor["id"], len(zeilen),
            (" (FEHLSCHLAG: %s)" % ex.last_failure) if ex.last_failure else ""),
            flush=True)

    dokumente = []
    for doc in basis.DOKUMENTE:
        sid, datei = doc[0], doc[1]
        if not datei or not (basis.QUELLEN / datei).exists():
            continue
        zeilen = zeilen_aus_db(db, doc[3])
        if not zeilen:
            continue
        dokumente.append({"id": sid, "source_id": doc[3],
                          "zeichen": len((basis.QUELLEN / datei).read_bytes()),
                          "zeilen": zeilen})
    ZIEL.write_text(json.dumps({"topic": basis.TOPIC, "dokumente": dokumente},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben: %s" % ZIEL)
    print("Dokumente: %d | Zeilen: %d"
          % (len(dokumente), sum(len(d["zeilen"]) for d in dokumente)))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dokumente", default="",
                    help="Komma-Liste der IDs, die neu gelesen werden sollen")
    ap.add_argument("--budget", type=int, default=24000)
    args = ap.parse_args()
    args.dokumente = {d.strip() for d in args.dokumente.split(",") if d.strip()}
    logging.basicConfig(level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    EffectExtractor.TEXT_BUDGET = args.budget
    print("TEXT_BUDGET:", args.budget, "| Dokumente:", sorted(args.dokumente))
    return asyncio.run(lauf(args))


if __name__ == "__main__":
    raise SystemExit(main())
