"""Effekt-Extraktion NUR fuer S006 (Doppellektuere, 2 Modellaufrufe).

Die anderen sechs Studien bleiben unberuehrt: dieses Skript liest eine Quelle,
ruft den Extraktor mit `double_pass=True` und schreibt die Zeilen in dieselbe
Lauf-DB. Ein dritter Leseversuch laeuft nur, wenn die beiden ersten Lesungen
sich widersprechen (Verhalten von `EffectExtractor`, nicht dieses Skripts).

Volltext: der zuletzt gespeicherte Text fuer `doi:10.1145/3579592`
(`normalisiere_s006_abschnitte.py` hat die Abschnitte gesetzt).

`--fenster` liest nur das Ergebnisfenster (`reading.ergebnisfenster`, ab der
gedruckten Ueberschrift `--ab`). Das Modell sieht dann den Ergebnisbereich mit
beiden Tabellenhaelften statt des ganzen Papiers; geprueft werden die Zitate
weiter gegen den **vollen** gespeicherten Text (`source_text_id`), damit die
Spans stimmen. Tabellenbloecke werden im Fenstermodus nicht angehaengt: die
Tabelle steht dort bereits woertlich, und ein umgesetzter Block waere kein
Zitat mehr.

Aufruf:
    .venv/bin/python scripts/phase2b_2512_s006_extraktion.py [--budget 36000]
    .venv/bin/python scripts/phase2b_2512_s006_extraktion.py --fenster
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
from research_agent.meta import reading                            # noqa: E402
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

    text_llm, bloecke = text, []
    if args.von is not None and args.bis is not None:
        # Ausdruecklicher Zeichenbereich (zweiter, enger Versuch: das Modell
        # hat im Ergebnisfenster wieder den Fliesstext gelesen und die Tabelle
        # uebersehen). Der Bereich ist eine Zahl aus dem Text, keine Heuristik.
        text_llm = text[int(args.von):int(args.bis)]
        fenster = {"start": int(args.von), "end": int(args.bis),
                   "zeichen": len(text_llm), "anschluss": 0,
                   "ab": "Bereich %d-%d" % (args.von, args.bis),
                   "tabellen": []}
        if not text_llm.strip():
            print("FEHLER: leerer Bereich %d-%d" % (args.von, args.bis),
                  flush=True)
            return 3
        print("Bereich: %d-%d (%d Zeichen)" % (args.von, args.bis,
                                               len(text_llm)), flush=True)
    elif args.fenster:
        fenster = reading.ergebnisfenster(text, sections, ab=args.ab)
        if not fenster["zeichen"]:
            print("FEHLER: kein Ergebnisfenster (%s)"
                  % ("; ".join(fenster["gruende"]) or "leer"), flush=True)
            return 3
        text_llm = fenster["text"]
        print("Fenster: %d-%d (%d Zeichen, Anschluss %d), Tabellen: %d"
              % (fenster["start"], fenster["end"], fenster["zeichen"],
                 fenster["anschluss"], len(fenster["tabellen"])), flush=True)
    else:
        from research_agent.research.table_extractor import augment_document_text
        text_llm, bloecke = augment_document_text(text)
        if bloecke:
            db.save_extracted_tables(QUELLE, zeile["id"],
                                     [b.to_dict() for b in bloecke])
    print("Tabellenbloecke: %d | Text fuer das Modell: %d Zeichen"
          % (len(bloecke), len(text_llm)), flush=True)

    cfg = get_config()
    print("Modell: %s | Paesse: %d" % (cfg.tudagpt_model, args.passes),
          flush=True)

    ex = EffectExtractor(LLMEngine(), db, double_pass=args.passes > 1)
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
            "arm1_label", "arm1_mean", "arm1_sd", "arm2_label", "arm2_mean",
            "arm2_sd", "raw_value", "transformation", "extraction_pass",
            "quote_start", "quote_end", "quote")})
        print("  %s | %s | %s | %s=%s | se=%s | n=%s/%s | P%s"
              % (r.get("id"), str(r.get("outcome"))[:34],
                 str(r.get("comparison"))[:34], r.get("effect_type"),
                 r.get("effect"), r.get("se"), r.get("n_treatment"),
                 r.get("n_control"), r.get("extraction_pass")), flush=True)
    ziel = ZIEL.replace(".json", "_bereich.json") if args.von is not None \
        else ZIEL
    with open(ziel, "w", encoding="utf-8") as datei:
        json.dump({"quelle": QUELLE, "topik": TOPIC,
                   "textzeile": zeile["id"], "modell": cfg.tudagpt_model,
                   "zeichen": len(text), "zeichen_gelesen": len(text_llm),
                   "fenster": ({"start": fenster["start"],
                                "ende": fenster["end"],
                                "zeichen": fenster["zeichen"],
                                "anschluss": fenster["anschluss"],
                                "ab": fenster["ab"]}
                               if (args.fenster or (
                                   args.von is not None
                                   and args.bis is not None)) else None),
                   "tabellenbloecke": len(bloecke),
                   "fehlschlag": ex.last_failure, "zeilen": kurz},
                  datei, ensure_ascii=False, indent=1)
    print("geschrieben: %s" % ziel)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=36000,
                    help="TEXT_BUDGET des Extraktors (Zeichen)")
    ap.add_argument("--fenster", action="store_true",
                    help="nur das Ergebnisfenster lesen")
    ap.add_argument("--ab", default="5.2 Results",
                    help="gedruckte Ueberschrift, ab der das Fenster beginnt")
    ap.add_argument("--passes", type=int, default=2,
                    help="1 = ein Aufruf, 2 = Doppellektuere (Standard)")
    ap.add_argument("--von", type=int, default=None,
                    help="Zeichenbereich Anfang (statt --fenster)")
    ap.add_argument("--bis", type=int, default=None,
                    help="Zeichenbereich Ende (statt --fenster)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    EffectExtractor.TEXT_BUDGET = args.budget
    print("TEXT_BUDGET:", args.budget)
    return asyncio.run(lauf(args))


if __name__ == "__main__":
    raise SystemExit(main())
