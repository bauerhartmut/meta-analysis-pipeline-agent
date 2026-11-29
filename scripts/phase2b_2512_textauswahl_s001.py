#!/usr/bin/env python3
"""Phase 2B: A/B um die Textauswahl, nur S001, gleicher Prompt und gleiches Modell.

Zwei Arme, identischer Code-Pfad (`EffectExtractor._messages` + `chat_json`),
identische Temperatur und Token-Grenze, gleicher Prompt-Wortlaut:

    ALT  select_text             (Themenbegriffe, Produktionseinstellung)
    NEU  select_text_for_effects (ergebnispriorisiert)

Fuer jede gelesene Zeile wird geprueft, ob ihr Zitat im TATSACHLICH
uebergebenen Prompttext steht - das ist die Bedingung, unter der die Pipeline
einen Wert ueberhaupt gelesen haben kann.

Aufruf:
    .venv/bin/python.exe scripts/phase2b_2512_textauswahl_s001.py
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import research_agent.meta.extraction as exmod  # noqa: E402
from research_agent.llm.engine import LLMEngine, unwrap_json_list  # noqa: E402
from research_agent.meta.extraction import EffectExtractor, check_plausibility  # noqa: E402
from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.fulltext import (  # noqa: E402
    locate_quote, select_text, split_sections,
)
from research_agent.research.table_extractor import augment_document_text  # noqa: E402
from phase2b_2512_pipeline_abgleich import zu_g  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
QUELLE = BASE / "primaerstudien" / "S001.txt"
ZIEL = BASE / "daten" / "pipeline_s001_textauswahl.json"
BUDGET = 24000
TOPIC = ("persuasive power of large language models compared with human "
         "communicators: effect of AI-generated messages on compliance, "
         "attitude change and policy support")

# Was Tabelle 1 der Primaerstudie berichtet (Belegstelle im Volltext).
ERWARTET = {
    "M_llm": "67.52", "SD_llm": "20.21",
    "M_human": "59.91", "SD_human": "19.44",
    "differenz": "7.61", "ci_low": "4.66", "ci_high": "10.56", "t_df": "695",
}

MARKER = "Read the effect sizes out of this text:\n"


def prompt_text(messages: list[dict]) -> str:
    user = messages[-1]["content"]
    return user.split(MARKER, 1)[1] if MARKER in user else user


def bewerte(zeilen: list[dict], prompt: str, volltext: str, gold_g: float) -> dict:
    geprueft = []
    for row in zeilen:
        quote = row.get("quote") or ""
        span = locate_quote(prompt, quote) if quote else None
        doc_span = locate_quote(volltext, quote) if quote else None
        g = zu_g(row)
        geprueft.append({
            "outcome": row.get("outcome"), "comparison": row.get("comparison"),
            "effect_type": row.get("effect_type"), "effect": row.get("effect"),
            "se": row.get("se"), "ci_low": row.get("ci_low"),
            "ci_high": row.get("ci_high"), "n": row.get("n"),
            "adjusted": row.get("adjusted"), "unit": row.get("unit"),
            "rejection_reason": check_plausibility(row) or "",
            "zitat_im_prompt": bool(span),
            "zitat_im_volltext": bool(doc_span),
            "zitat": quote[:300],
            "g": (g or {}).get("g"), "weg": (g or {}).get("weg"),
            "delta_g": (abs(g["g"] - gold_g) if g else None),
        })
    werte = " ".join(str(r.get(k) or "") for r in zeilen
                     for k in ("effect", "ci_low", "ci_high", "se", "n", "quote"))
    return {
        "zeilen": geprueft,
        "anzahl_zeilen": len(zeilen),
        "zitate_im_prompt": sum(1 for r in geprueft if r["zitat_im_prompt"]),
        "zitate_im_volltext": sum(1 for r in geprueft if r["zitat_im_volltext"]),
        "plausibel": sum(1 for r in geprueft if not r["rejection_reason"]),
        "konvertierbar": sum(1 for r in geprueft if r["g"] is not None),
        "gold_werte_gesehen": {k: (v in werte) for k, v in ERWARTET.items()},
        "treffer_in_1pct": sum(
            1 for r in geprueft
            if r["delta_g"] is not None
            and r["delta_g"] <= max(0.001, 0.01 * abs(gold_g))),
        "prompt_zeichen": len(prompt),
    }


async def arm(ex: EffectExtractor, aug: str, sections: list[dict],
              llm: LLMEngine) -> tuple[dict, str]:
    messages = ex._messages(aug, TOPIC, sections, frame="first")
    prompt = prompt_text(messages)
    antwort = await llm.chat_json(messages, temperature=0.2, max_tokens=4096)
    roh = [item for item in unwrap_json_list(antwort) if isinstance(item, dict)]
    zeilen = []
    for item in roh:
        row = ex._normalize(item, None)
        reason = check_plausibility(row)
        if reason:
            row["rejection_reason"] = reason
        zeilen.append(row)
    return {"zeilen": zeilen, "roh_anzahl": len(roh)}, prompt


async def main() -> int:
    text = pdf_normalize(QUELLE.read_text(encoding="utf-8", errors="replace"))
    sections = split_sections(text)
    aug, bloecke = augment_document_text(text)

    gold = json.loads((BASE / "daten" / "effect_size_reconstruction.json")
                      .read_text(encoding="utf-8"))
    gold_s001 = next(e for e in gold["effekte"]
                     if e["Study_ID"] == "S001" and e["Report_ID"] == "R001")
    gold_g = float(gold_s001["hedge_g"])

    llm = LLMEngine()
    ex = EffectExtractor(llm, None, double_pass=False)

    # Arm ALT: nur der Selektor wird getauscht, alles andere bleibt.
    original = exmod.select_text_for_effects
    exmod.select_text_for_effects = (
        lambda body, terms=None, budget=24000, sections=None:
        select_text(body, terms, budget, sections)
    )
    try:
        alt, prompt_alt = await arm(ex, aug, sections, llm)
    finally:
        exmod.select_text_for_effects = original

    neu, prompt_neu = await arm(ex, aug, sections, llm)

    bericht = {
        "studie": "S001", "source_id": "arxiv:2505.09662",
        "modell": "gwdg/qwen3.5-397b-a17b", "budget": BUDGET,
        "volltext_zeichen": len(text),
        "augmentiert_zeichen": len(aug),
        "tabellenbloecke": len(bloecke),
        "gold_g": gold_g, "gold_methode": gold_s001.get("methode"),
        "erwartete_werte": ERWARTET,
        "prompt_identisch_ausser_text": True,
        "alt": {**bewerte(alt["zeilen"], prompt_alt, text, gold_g),
                "roh_zeilen": alt["roh_anzahl"],
                "prompt_enthaelt_goldwerte": [
                    k for k, v in ERWARTET.items() if v in prompt_alt]},
        "neu": {**bewerte(neu["zeilen"], prompt_neu, text, gold_g),
                "roh_zeilen": neu["roh_anzahl"],
                "prompt_enthaelt_goldwerte": [
                    k for k, v in ERWARTET.items() if v in prompt_neu]},
    }
    ZIEL.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    for name in ("alt", "neu"):
        a = bericht[name]
        print("%s: Prompt %d Zeichen | Zeilen %d | Zitate im Prompt %d | "
              "plausibel %d | konvertierbar %d | Gold in 1 %%: %d"
              % (name.upper(), a["prompt_zeichen"], a["anzahl_zeilen"],
                 a["zitate_im_prompt"], a["plausibel"], a["konvertierbar"],
                 a["treffer_in_1pct"]))
        print("     Goldwerte im Prompt: %s"
              % (", ".join(a["prompt_enthaelt_goldwerte"]) or "keiner"))
        print("     gelesen: %s"
              % (", ".join(k for k, v in a["gold_werte_gesehen"].items() if v)
                 or "keiner"))
    print("\ngeschrieben:", ZIEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
