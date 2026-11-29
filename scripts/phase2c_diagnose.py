#!/usr/bin/env python3
"""Phase 2C, Schritt 1 und 4: Diagnose S004 (24k) und S001 (60k, Ausgabelimit).

Zwei Modellaufrufe, sonst nichts. Je Fall wird gesichert:

  * der tatsaechlich uebergebene Prompt (Volltext, im gitignorierten Ordner),
  * die Rohantwort (Volltext, ebenda),
  * das Parsergebnis: JSON lesbar? wie viele Zeilen? welche?
  * ob die Goldwerte des Falls im Prompt stehen und ob sie in der Antwort
    auftauchen.

Damit ist trennbar, ob null Extraktionen an der Promptauswahl, an der
Lesbarkeit des Texts oder am Ausgabelimit liegen.

Aufruf:
    .venv/bin/python.exe scripts/phase2c_diagnose.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.llm.engine import LLMEngine, unwrap_json_list  # noqa: E402
from research_agent.meta.extraction import EffectExtractor, check_plausibility  # noqa: E402
from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.fulltext import split_sections  # noqa: E402
from research_agent.research.table_extractor import augment_document_text  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
QUELLEN = BASE / "primaerstudien"
ROH = BASE / "phase2c"          # Volltexte der Prompts/Antworten (gitignored)
DATEN = BASE / "daten"

TOPIC = ("persuasive power of large language models compared with human "
         "communicators: effect of AI-generated messages on compliance, "
         "attitude change and policy support")

FAELLE = (
    # name, datei, source_id, budget, max_tokens, goldwerte (aus effects_raw.csv)
    ("s004", "S004.pdf", "osf:c3549", 24000, 4096,
     ("4.17", "4.21", "0.62", "0.51", "3.85", "3.88", "0.87", "0.81")),
    ("s001", "S001.pdf", "arxiv:2505.09662", 60000, 8192,
     ("67.52", "59.91", "7.61", "4.66", "10.56")),
)


def text_von(datei: str) -> str:
    ziel = (QUELLEN / datei).with_suffix(".txt")
    return pdf_normalize(ziel.read_text(encoding="utf-8", errors="replace"))


def prompt_teil(messages: list[dict]) -> str:
    marker = "Read the effect sizes out of this text:\n"
    user = messages[-1]["content"]
    return user.split(marker, 1)[1] if marker in user else user


async def lauf() -> int:
    llm = LLMEngine()
    ergebnis: dict[str, dict] = {}
    ROH.mkdir(parents=True, exist_ok=True)

    for name, datei, source_id, budget, max_tokens, gold in FAELLE:
        text = text_von(datei)
        sections = split_sections(text)
        aug, bloecke = augment_document_text(text)
        ex = EffectExtractor(llm, None, double_pass=False)
        alter_budget = EffectExtractor.TEXT_BUDGET
        EffectExtractor.TEXT_BUDGET = budget
        try:
            messages = ex._messages(aug, TOPIC, sections, frame="first")
        finally:
            EffectExtractor.TEXT_BUDGET = alter_budget
        prompt = prompt_teil(messages)

        print("%s: %d Zeichen Volltext, Prompt %d Zeichen, cap %d ..."
              % (name.upper(), len(text), len(prompt), max_tokens), flush=True)
        roh = str(await llm.chat(messages, temperature=0.2,
                                 max_tokens=max_tokens) or "")

        (ROH / ("%s_prompt.txt" % name)).write_text(prompt, encoding="utf-8")
        (ROH / ("%s_antwort.txt" % name)).write_text(roh, encoding="utf-8")

        geparst, fehler = None, ""
        try:
            geparst = json.loads(roh)
        except Exception as exc:  # noqa: BLE001 - Grund gehoert in den Bericht
            fehler = repr(exc)[:200]
        eintraege = [x for x in unwrap_json_list(geparst) if isinstance(x, dict)] \
            if geparst is not None else []
        zeilen = []
        for item in eintraege:
            row = ex._normalize(item, None)
            zeilen.append({
                "outcome": row["outcome"], "comparison": row["comparison"],
                "effect_type": row["effect_type"], "effect": row["effect"],
                "se": row["se"], "ci_low": row["ci_low"], "ci_high": row["ci_high"],
                "n": row["n"], "adjusted": row["adjusted"],
                "plausibel": check_plausibility(row) is None,
                "zitat": row["quote"][:300],
            })

        ergebnis[name] = {
            "quelle": datei, "source_id": source_id,
            "volltext_zeichen": len(text), "tabellenbloecke": len(bloecke),
            "budget": budget, "max_tokens": max_tokens,
            "prompt_zeichen": len(prompt),
            "prompt_anteil_volltext": round(len(prompt) / max(1, len(aug)), 4),
            "goldwerte_im_prompt": {g: (g in prompt) for g in gold},
            "goldwerte_in_antwort": {g: (g in roh) for g in gold},
            "roh_zeichen": len(roh),
            "roh_ende": roh[-160:],
            "json_ok": geparst is not None,
            "json_fehler": fehler,
            "zeilen": len(zeilen),
            "plausibel": sum(1 for z in zeilen if z["plausibel"]),
            "zeilen_detail": zeilen,
        }
        print("   Antwort %d Zeichen | JSON ok: %s | Zeilen %d"
              % (len(roh), geparst is not None, len(zeilen)), flush=True)

    ziel = DATEN / "phase2c_diagnose.json"
    ziel.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("\ngeschrieben:", ziel)
    print("Volltexte:", ROH)
    return 0


def main() -> int:
    return asyncio.run(lauf())


if __name__ == "__main__":
    raise SystemExit(main())
