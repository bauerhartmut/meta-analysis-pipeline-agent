#!/usr/bin/env python3
"""Diagnose: liest der Extraktor die Zahlen, wenn sie im Fenster stehen?

Nimmt S001, schneidet +-6000 Zeichen um "67.52" und schickt genau diesen
Ausschnitt durch denselben Prompt wie die Pipeline. Ein Modellaufruf.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from research_agent.database import Database  # noqa: E402
from research_agent.llm.engine import LLMEngine  # noqa: E402
from research_agent.meta.extraction import EffectExtractor  # noqa: E402

TOPIC = ("persuasive power of large language models compared with human "
         "communicators: effect of AI-generated messages on compliance, "
         "attitude change and policy support")


async def main() -> int:
    db = Database(str(ROOT / "data/meta_nachbau/arxiv_2512.01431/pipeline_lauf.db"))
    s = db.get_source_text_for_source("arxiv:2505.09662")
    text = db.read_source_text(s["id"])
    pos = text.find("67.52")
    print("Treffer bei", pos, "von", len(text))
    ausschnitt = text[max(0, pos - 6000): pos + 6000]
    print("Ausschnitt:", len(ausschnitt), "Zeichen")

    ex = EffectExtractor(LLMEngine(), None, double_pass=False)
    msgs = ex._messages(ausschnitt, TOPIC, None, frame="first")
    antwort = await ex.llm.chat_json(msgs, temperature=0.2, max_tokens=3000)
    from research_agent.llm.engine import unwrap_json_list
    zeilen = [x for x in unwrap_json_list(antwort) if isinstance(x, dict)]
    print("Zeilen:", len(zeilen))
    for z in zeilen[:6]:
        print(" -", z.get("outcome"), "|", z.get("effect_type"), "|", z.get("effect"),
              "| se", z.get("se"), "| ci", z.get("ci_low"), z.get("ci_high"))
    (ROOT / "data/meta_nachbau/arxiv_2512.01431/daten" / "probe_s001.json").write_text(
        json.dumps({"ausschnitt_zeichen": len(ausschnitt), "zeilen": zeilen},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
