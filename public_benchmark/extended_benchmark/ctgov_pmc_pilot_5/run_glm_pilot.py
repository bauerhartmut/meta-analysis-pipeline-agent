#!/usr/bin/env python3
"""GLM 5.3 (tudagpt2) auf dem 5-Studien-Testset, unveränderter v2-Pfad.

Prompt und Parser sind die des Referenzlaufs:
``run_extended_extraction.build_prompt`` mit Standardwerten (``v2_timepoint``,
45.000 Zeichen Dokumenttext) und ``parse_cells``. Der Request-Payload wird mit
``baue_payload`` gebaut, damit er inhaltlich identisch zum Harness-Aufruf ist;
nur die Usage wird zusätzlich mitgeschrieben.

Schlüssel und Basis-URL kommen aus ``get_config()`` (LLM_BACKEND=tudagpt,
Standard-Basis ist tudagpt2). Der Schlüssel wird nie ausgegeben.

Aufruf:

    .venv/bin/python public_benchmark/extended_benchmark/ctgov_pmc_pilot_5/run_glm_pilot.py \
        --max-tokens 24000

Ausgabe: ``glm_predictions.jsonl`` (fortsetzbar), eine Zeile je Record.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(BENCH.parent))

from extended_benchmark.run_extended_extraction import (  # noqa: E402
    SYSTEM,
    _load_payload,
    baue_payload,
    build_prompt,
    parse_cells,
)
from research_agent.config import get_config  # noqa: E402
from suche_kandidaten import value_variants  # noqa: E402

TESTSET = HERE / "testset_ctgov_5.jsonl"
OUT = HERE / "glm_predictions.jsonl"
MODEL = {"id": "gwdg/glm-5.3", "max_tokens": 24000}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fertige_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {
        str(row.get("record_id"))
        for row in read_jsonl(path)
        if row.get("http_status") == 200 and row.get("content")
    }


def call(prompt: str, key: str, base: str, max_tokens: int, attempts: int = 3) -> dict[str, Any]:
    payload = baue_payload({"id": MODEL["id"], "max_tokens": max_tokens}, prompt)
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
    letzte: dict[str, Any] = {}
    for versuch in range(1, attempts + 1):
        started = time.monotonic()
        request = urllib.request.Request(
            f"{base}/chat/completions", data=body, headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=600) as response:
                raw = response.read().decode("utf-8", "replace")
                status = response.status
        except urllib.error.HTTPError as error:
            text = error.read().decode("utf-8", "replace")
            letzte = {
                "http_status": error.code, "error": text[:400], "content": "",
                "finish_reason": "", "prompt_tokens": 0, "completion_tokens": 0,
                "reasoning_tokens": 0, "elapsed_s": round(time.monotonic() - started, 2),
                "versuch": versuch,
            }
            if error.code in (429, 500, 502, 503, 504) and versuch < attempts:
                time.sleep(20 * versuch)
                continue
            return letzte
        except Exception as error:  # noqa: BLE001
            letzte = {
                "http_status": 0, "error": f"{type(error).__name__}: {error}", "content": "",
                "finish_reason": "", "prompt_tokens": 0, "completion_tokens": 0,
                "reasoning_tokens": 0, "elapsed_s": round(time.monotonic() - started, 2),
                "versuch": versuch,
            }
            if versuch < attempts:
                time.sleep(15 * versuch)
                continue
            return letzte
        data = json.loads(raw)
        choice = (data.get("choices") or [{}])[0]
        usage = data.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}
        return {
            "http_status": status,
            "error": "",
            "content": (choice.get("message") or {}).get("content") or "",
            "finish_reason": choice.get("finish_reason") or "",
            "prompt_tokens": int(usage.get("prompt_tokens") or 0),
            "completion_tokens": int(usage.get("completion_tokens") or 0),
            "reasoning_tokens": int(details.get("reasoning_tokens") or usage.get("reasoning_tokens") or 0),
            "elapsed_s": round(time.monotonic() - started, 2),
            "versuch": versuch,
        }
    return letzte


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-tokens", type=int, default=MODEL["max_tokens"])
    parser.add_argument("--prompt-limit", type=int, default=45000)
    parser.add_argument("--ids", default="")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    config = get_config()
    base = str(getattr(config, "tudagpt_api_base", "")).rstrip("/")
    key = str(getattr(config, "tudagpt_api_key", ""))
    if not base or not key:
        print("FEHLER: keine Gateway-Konfiguration; kein Aufruf gestartet.")
        return 2
    print(f"Gateway: {base} | Modell: {MODEL['id']} | max_tokens: {args.max_tokens}", flush=True)

    records = read_jsonl(TESTSET)
    wanted = {value.strip() for value in args.ids.split(",") if value.strip()}
    if wanted:
        records = [record for record in records if record["record_id"] in wanted]
    done = set() if args.force else fertige_ids(OUT)
    offen = [record for record in records if record["record_id"] not in done]
    print(f"{len(records)} Records, {len(offen)} offen", flush=True)

    run_id = datetime.now(timezone.utc).strftime("glm_ctgov_%Y%m%d_%H%M%S")
    with OUT.open("a", encoding="utf-8") as handle:
        for position, record in enumerate(offen, start=1):
            text = (REPO / record["document"]["path"]).read_text(encoding="utf-8", errors="replace")
            prompt = build_prompt(record, text, limit=args.prompt_limit)
            variants = {
                cell["field"]: value_variants(float(cell["value"]))
                for cell in record["gold"]["cells"]
            }
            gold_im_prompt = {
                field: any(v in prompt for v in values) for field, values in variants.items()
            }
            antwort = call(prompt, key, base, args.max_tokens)
            cells, parse_error = parse_cells(antwort.get("content") or "")
            payload, _ = _load_payload(antwort.get("content") or "")
            row = {
                "record_id": record["record_id"],
                "model": "glm",
                "model_id": MODEL["id"],
                "run_id": run_id,
                "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "http_status": antwort.get("http_status"),
                "error": antwort.get("error") or "",
                "finish_reason": antwort.get("finish_reason") or "",
                "elapsed_s": antwort.get("elapsed_s"),
                "versuche": antwort.get("versuch"),
                "prompt_tokens": antwort.get("prompt_tokens") or 0,
                "completion_tokens": antwort.get("completion_tokens") or 0,
                "reasoning_tokens": antwort.get("reasoning_tokens") or 0,
                "prompt_chars": len(prompt),
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "prompt_limited": len(text) > args.prompt_limit,
                "prompt_version": "v2_timepoint",
                "max_tokens": args.max_tokens,
                "temperature": 0.0,
                "content_len": len(antwort.get("content") or ""),
                "content_chars": len(antwort.get("content") or ""),
                "parse_error": parse_error,
                "fehlerklasse": (
                    "length_ohne_ergebnis"
                    if (antwort.get("finish_reason") or "") == "length" and not (antwort.get("content") or "")
                    else ("" if cells else parse_error)
                ),
                "chosen_timepoint": str((payload or {}).get("chosen_timepoint") or "")
                if isinstance(payload, dict) else "",
                "gold_im_prompt": gold_im_prompt,
                "predicted": {"cells": cells},
                "rows": cells,
                "content": antwort.get("content") or "",
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            print(
                f"[{position}/{len(offen)}] {record['record_id']} HTTP {row['http_status']} "
                f"{len(cells)} Zellen, {row['prompt_tokens']}+{row['completion_tokens']} Tokens, "
                f"{row['elapsed_s']}s"
                + (f", Fehler {row['error'][:100]}" if row["error"] else ""),
                flush=True,
            )
    print(f"geschrieben: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
