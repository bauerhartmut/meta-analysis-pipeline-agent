#!/usr/bin/env python3
"""Phase 2B, Pipeline-Teil: die sieben Primaerstudien durch die Effekt-Extraktion.

Die Kette ist dieselbe wie im Orchestrator (Phase Effekt-Extraktion):

    Volltext -> save_source_text -> Tabellenbloecke -> EffectExtractor (LLM)

Es gibt KEINE Suche und keinen Netzzugriff ausser dem Modellaufruf: die
Dokumente liegen lokal unter data/meta_nachbau/arxiv_2512.01431/primaerstudien/.

Aufruf:
    .venv/bin/python.exe scripts/phase2b_2512_pipeline_lauf.py --limit 1 --einfach
    .venv/bin/python.exe scripts/phase2b_2512_pipeline_lauf.py --alle
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.config import get_config  # noqa: E402
from research_agent.database import Database  # noqa: E402
from research_agent.meta.extraction import EffectExtractor  # noqa: E402
from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.fulltext import split_sections  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
QUELLEN = BASE / "primaerstudien"
DB_PFAD = BASE / "pipeline_lauf.db"

TOPIC = ("persuasive power of large language models compared with human "
         "communicators: effect of AI-generated messages on compliance, "
         "attitude change and policy support")

# id, datei, art, source_id, herkunft
DOKUMENTE = [
    ("S001", "S001.pdf", "pdf", "arxiv:2505.09662", "arXiv"),
    ("S002", "S002.pdf", "pdf", "arxiv:2505.00036", "arXiv"),
    ("S003", "S003.xml", "xml", "pmc:PMC12367540", "Europe PMC"),
    ("S004", "S004.pdf", "pdf", "osf:c3549", "OSF/PsyArXiv"),
    ("S005", "S005.xml", "xml", "pmc:PMC10878360", "Europe PMC"),
    # S006 fehlt: keine freie Kopie (siehe access_validation.json)
    ("S007", "S007.xml", "xml", "pmc:PMC12215518", "Europe PMC"),
]


def pdf_text(pfad: Path) -> str:
    """pdftotext -layout, danach die Normalisierung des Projekts."""
    ziel = pfad.with_suffix(".txt")
    if not ziel.exists():
        subprocess.run(["pdftotext", "-layout", str(pfad), str(ziel)],
                       check=True, capture_output=True)
    return pdf_normalize(ziel.read_text(encoding="utf-8", errors="replace"))


def xml_text(pfad: Path) -> str:
    from research_agent.coverage.manager import _xml_to_text
    return _xml_to_text(pfad.read_text(encoding="utf-8", errors="replace"))


def vorbereiten(db: Database, doc: tuple) -> dict | None:
    sid, datei, art, source_id, herkunft = doc
    pfad = QUELLEN / datei
    if not pfad.exists():
        print("%s: Datei fehlt (%s)" % (sid, pfad.name))
        return None
    text = pdf_text(pfad) if art == "pdf" else xml_text(pfad)
    sections = split_sections(text)
    row = db.save_source_text(source_id, text, kind=art,
                              origin_url=f"lokal:{datei}", sections=sections)
    if row and not row.get("path"):
        # Idempotenz-Luecke der App: existiert die Textdatei schon, bleibt der
        # Pfad leer und die Zitatpruefung findet den Volltext nicht. Der Pfad
        # wird hier nachgetragen (nur diese Lauf-DB, keine App-Aenderung).
        erwartet = "fulltext/%s.txt" % row["id"]
        if (db.fulltext_dir() / (row["id"] + ".txt")).exists():
            with sqlite3.connect(str(DB_PFAD)) as con:
                con.execute("update source_texts set path = ? where id = ?",
                            (erwartet, row["id"]))
            row["path"] = erwartet
            print("  Pfad nachgetragen: %s" % erwartet)
    bloecke = 0
    if art == "xml":
        from research_agent.research.jats_tables import blocks_from_jats
        jats = blocks_from_jats(pfad.read_text(encoding="utf-8", errors="replace"))
        if jats and row:
            db.save_extracted_tables(source_id, row["id"], jats)
            bloecke += len(jats)
    from research_agent.research.table_extractor import augment_document_text
    text_llm, tb = augment_document_text(text)
    if tb and row:
        db.save_extracted_tables(source_id, row["id"], [b.to_dict() for b in tb])
        bloecke += len(tb)
    return {"id": sid, "source_id": source_id, "text": text,
            "text_llm": text_llm, "sections": sections,
            "text_id": (row or {}).get("id", ""), "bloecke": bloecke,
            "zeichen": len(text)}


async def lauf(args) -> int:
    from research_agent.llm.engine import LLMEngine

    db = Database(str(DB_PFAD))
    docs = DOKUMENTE[:args.limit] if args.limit else DOKUMENTE
    ergebnis = []
    llm = LLMEngine()
    for doc in docs:
        vor = vorbereiten(db, doc)
        if vor is None:
            continue
        print("%s: %d Zeichen, %d Tabellenbloecke -> Extraktion ..." % (
            vor["id"], vor["zeichen"], vor["bloecke"]), flush=True)
        if args.roh:
            # Nur die Rohantwort zeigen: kein DB-Schreiben, ein Modellaufruf.
            msg = await ex_probe(vor, llm)
            print("--- Rohantwort (erste 1500 Zeichen) ---")
            print(msg[:1500])
            print("--- Ende Rohantwort ---", flush=True)
            return 0
        ex = EffectExtractor(llm, db, double_pass=not args.einfach)
        try:
            await ex.extract(vor["source_id"], vor["text_llm"], topic=TOPIC,
                             sections=vor["sections"], source_text_id=vor["text_id"])
        except Exception as exc:
            print("%s: FEHLER %r" % (vor["id"], exc), flush=True)
            ergebnis.append({**{k: vor[k] for k in ("id", "source_id", "zeichen")},
                             "fehler": repr(exc), "zeilen": []})
            continue
        rows = db.get_study_effects(source_id=vor["source_id"]) or []
        zeilen = [{
            "outcome": r.get("outcome"), "comparison": r.get("comparison"),
            "effect_type": r.get("effect_type"), "effect": r.get("effect"),
            "se": r.get("se"), "ci_low": r.get("ci_low"), "ci_high": r.get("ci_high"),
            "ci_level": r.get("ci_level"), "n": r.get("n"),
            # Phase 2C: Armgroessen und Rohwert/Skala getrennt mitschreiben.
            "n_treatment": r.get("n_treatment"), "n_control": r.get("n_control"),
            "raw_value": r.get("raw_value"), "raw_unit": r.get("raw_unit"),
            "transformation": r.get("transformation"),
            "disputed": r.get("disputed"), "rejection_reason": r.get("rejection_reason"),
            "quote": str(r.get("quote") or "")[:300],
        } for r in rows]
        fehler = ex.last_failure
        print("%s: %d Zeilen extrahiert%s" % (
            vor["id"], len(zeilen), (" (FEHLSCHLAG: %s)" % fehler) if fehler else ""),
            flush=True)
        ergebnis.append({"id": vor["id"], "source_id": vor["source_id"],
                         "zeichen": vor["zeichen"], "zeilen": zeilen,
                         "fehlschlag": fehler})

    ziel = BASE / "daten" / "pipeline_extraktion.json"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps({"topic": TOPIC, "dokumente": ergebnis},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben:", ziel)
    print("Dokumente:", len(ergebnis), "| Zeilen:", sum(len(d["zeilen"]) for d in ergebnis))
    return 0


async def ex_probe(vor: dict, llm) -> str:
    """Eine Lesung mit gekuerztem Text, Rohantwort als Text zurueckgeben."""
    ex = EffectExtractor(llm, None, double_pass=False)
    text = vor["text_llm"][:12000]
    msgs = ex._messages(text, TOPIC, None, frame="first")
    try:
        antwort = await llm.chat(msgs, temperature=0.2, max_tokens=2000)
    except Exception as exc:
        return "FEHLER: %r" % (exc,)
    return str(antwort)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--alle", action="store_true")
    ap.add_argument("--roh", action="store_true", help="nur Rohantwort eines Modellaufrufs zeigen")
    ap.add_argument("--einfach", action="store_true",
                    help="nur eine Lesung statt Doppelpass (Rauchtest)")
    ap.add_argument("--budget", type=int, default=0,
                    help="TEXT_BUDGET des Extraktors ueberschreiben (Zeichen)")
    args = ap.parse_args()
    if not args.limit and not args.alle:
        ap.print_help()
        return 2
    logging.basicConfig(level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    if args.budget:
        EffectExtractor.TEXT_BUDGET = args.budget
        print("TEXT_BUDGET ueberschrieben:", args.budget)
    cfg = get_config()
    print("Modell:", cfg.tudagpt_model, "| Doppelpass:", not args.einfach)
    return asyncio.run(lauf(args))


if __name__ == "__main__":
    raise SystemExit(main())
