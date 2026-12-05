"""Diagnose: Warum liefert der Referenzprompt an einer klaren Zeile keine Zellen?

Read-only. Baut fuer eine Goldzeile mehrere Prompt-Varianten und ruft sie mit
zwei Modellen auf; ausgegeben werden nur Zellzahl und Antwortanfang. Es wird
nichts am Gold oder an der Pipeline geaendert.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))
sys.path.insert(0, str(REPO))

from run_extended_extraction import (  # noqa: E402
    MODELS,
    build_prompt,
    bestimme_version,
    call,
    parse_cells,
)

from research_agent.config import get_config  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--record-id", required=True)
    parser.add_argument("--models", nargs="+", default=["glm", "qwen"])
    args = parser.parse_args()

    run_dir = ROOT / "runs" / args.run_id
    record = next(
        json.loads(line)
        for line in (run_dir / "records.jsonl").read_text(encoding="utf-8").splitlines()
        if json.loads(line)["record_id"] == args.record_id
    )
    text = (REPO / record["document"]["path"]).read_text(encoding="utf-8", errors="replace")
    target = record["timepoint"]["target"]
    varianten = {
        "v6_referenz": dict(target_timepoint=target, fallback=True),
        "v7_zellzeitpunkt": dict(target_timepoint=target, fallback=False, cell_timepoint=True),
        "v6_n_explizit": dict(target_timepoint=target, fallback=True, n_explizit=True),
    }
    config = get_config()
    key = config.tudagpt_api_key
    base = config.tudagpt_api_base.rstrip("/")
    print(f"Gold: {record['gold']['cells']}")
    print(f"Zeitpunkt: {target}")
    for model in args.models:
        for name, kwargs in varianten.items():
            prompt = build_prompt(record, text, limit=60000, **kwargs)
            version = bestimme_version(
                fallback=kwargs.get("fallback", False),
                target=target,
                cell_timepoint=kwargs.get("cell_timepoint", False),
                n_explizit=kwargs.get("n_explizit", False),
            )
            response = call(MODELS[model], prompt, key, base)
            cells, fehler = parse_cells(response.get("content") or "")
            print(
                f"{model:8s} {name:20s} version={version:24s} status={response.get('http_status')} "
                f"zellen={len(cells)} fehler={fehler or '-'}"
            )
            print("   " + "".join((response.get("content") or "").split())[:300])
            if cells:
                print("   " + json.dumps(cells, ensure_ascii=False)[:300])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
