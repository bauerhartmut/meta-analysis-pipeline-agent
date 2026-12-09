"""Effekt-Extraktion NUR fuer S006 (Doppellektuere, 2 Modellaufrufe).

Die anderen sechs Studien bleiben unberuehrt: dieses Skript liest eine Quelle,
ruft den Extraktor mit `double_pass=True` und schreibt die Zeilen in dieselbe
Lauf-DB. Ein dritter Leseversuch laeuft nur, wenn die beiden ersten Lesungen
sich widersprechen (Verhalten von `EffectExtractor`, nicht dieses Skripts).

Volltext: der zuletzt gespeicherte Text fuer `doi:10.1145/3579592`
(`normalisiere_s006_abschnitte.py` hat die Abschnitte gesetzt).

Aufruf:
    .venv/bin/python scripts/phase2b_2512_s006_extraktion.py [--budget 36000]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from research_agent.config import get_config                     # noqa: E402
from research_agent.database import Database                     # noqa: E402
from research_agent.meta.extraction import EffectExtractor        # noqa: E402

TOPIC = ("persuasive power of large language models compared with human "
         "communicators: effect of AI-generated messages on compliance, "
         "attitude change and policy support")
LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
ZIEL = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten",
                    "s006_extraktion.json")
QUELLE = "doi:10.1145/3579592"


async def lauf(args) -> int:
    from research_agent.llm.engine import LLMEngine

    db = Database(DB)
    zeile = db.get_source_text_for_source(QUELLE)
    if not zeile:
        print("FEHLER: kein Volltext fuer %s" % QUELLE)
        return 1
    text = db.read_source_text(zeile["id"]) or ""
    sections = json.loads(zeile.get("sections") or "[]")
    print("Volltext: %d Zeichen, %d Abschnitte, Textzeile %s"
          % (len(text), len(sections), zeile["id"]), flush=True)

    from research_agent.research.table_extractor import augment_document_text
    text_llm, bloecke = augment_document_text(text)
    if bloecke:
        db.save_extracted_tables(QUELLE, zeile["id"],
                                 [b.to_dict() for b in bloecke])
    print("Tabellenbloecke: %d | Text fuer das Modell: %d Zeichen"
          % (len(bloecke), len(text_llm)), flush=True)

    cfg = get_config()
    print("Modell: %s | Doppelpass: ja" % cfg.tudagpt_model, flush=True)

    ex = EffectExtractor(LLMEngine(), db, double_pass=True)
    try:
        await ex.extract(QUELLE, text_llm, topic=TOPIC, sections=sections,
                         source_text_id=zeile["id"])
    except Exception as exc:
        print("FEHLER beim Extraktor: %r" % (exc,), flush=True)
        return 2

    rows = db.get_study_effects(source_id=QUELLE) or []
    print("Zeilen in der DB: %d (Fehlschlag: %s)"
          % (len(rows), ex.last_failure or "nein"), flush=True)
    kurz = []
    for r in rows:
        kurz.append({k: r.get(k) for k in (
            "id", "outcome", "comparison", "effect_type", "effect", "se",
            "ci_low", "ci_high", "n", "n_treatment", "n_control",
            "raw_value", "transformation", "extraction_pass", "quote")})
        print("  %s | %s | %s | %s=%s | se=%s | n=%s/%s | P%s"
              % (r.get("id"), str(r.get("outcome"))[:34],
                 str(r.get("comparison"))[:34], r.get("effect_type"),
                 r.get("effect"), r.get("se"), r.get("n_treatment"),
                 r.get("n_control"), r.get("extraction_pass")), flush=True)
    with open(ZIEL, "w", encoding="utf-8") as datei:
        json.dump({"quelle": QUELLE, "topik": TOPIC,
                   "textzeile": zeile["id"], "modell": cfg.tudagpt_model,
                   "zeichen": len(text), "tabellenbloecke": len(bloecke),
                   "fehlschlag": ex.last_failure, "zeilen": kurz},
                  datei, ensure_ascii=False, indent=1)
    print("geschrieben: %s" % ZIEL)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=36000,
                    help="TEXT_BUDGET des Extraktors (Zeichen)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    EffectExtractor.TEXT_BUDGET = args.budget
    print("TEXT_BUDGET:", args.budget)
    return asyncio.run(lauf(args))


if __name__ == "__main__":
    raise SystemExit(main())
