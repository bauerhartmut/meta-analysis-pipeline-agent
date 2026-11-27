#!/usr/bin/env python3
"""Gemini 4 Hydrogen auf dem eingefrorenen GLM-Nulltreffer-Testset.

Der Lauf benutzt **denselben Prompt-Bauer und denselben Parser** wie der
Referenzlauf: ``run_extended_extraction.build_prompt`` mit den Standardwerten
(= Prompt ``v2_timepoint``, wie im P5-Lauf) und ``parse_cells``. Es wird nichts
nachbearbeitet; die Antwort wird so bewertet, wie sie kommt.

Aufruf (Schluessel nur aus der Umgebung, nie in einer Datei):

    export GEMINI_API_KEY=...
    .venv/bin/python public_benchmark/extended_benchmark/gemini_hydrogen_20261127/run_gemini.py --max-tokens 24000

Ausgabe: ``gemini_predictions.jsonl``, eine Zeile je Record, sofort geschrieben
(fortsetzbar). ``--ids`` beschraenkt den Lauf, ``--force`` ignoriert vorhandene
Zeilen.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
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
    build_prompt,
    parse_cells,
)

TESTSET = HERE / "testset_glm_null.jsonl"
OUT = HERE / "gemini_predictions.jsonl"
DEFAULT_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
DEFAULT_MODEL = "gemini-4-hydrogen"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def done_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    fertig = set()
    for row in read_jsonl(path):
        if row.get("http_status") == 200 and row.get("content"):
            fertig.add(str(row.get("record_id")))
    return fertig


def call(
    base: str,
    model: str,
    key: str,
    prompt: str,
    max_tokens: int,
    temperature: float,
    attempts: int = 3,
    timeout: float = 600.0,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    request = urllib.request.Request(
        f"{base.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    letzte: dict[str, Any] = {}
    for versuch in range(1, attempts + 1):
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
                status = response.status
        except urllib.error.HTTPError as error:
            text = error.read().decode("utf-8", "replace")
            letzte = {
                "http_status": error.code,
                "error": text[:400],
                "content": "",
                "finish_reason": "",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "reasoning_tokens": 0,
                "elapsed_s": round(time.monotonic() - started, 2),
                "versuch": versuch,
            }
            if error.code in (429, 500, 502, 503, 504) and versuch < attempts:
                time.sleep(15 * versuch)
                continue
            return letzte
        except Exception as error:  # noqa: BLE001 - Lauf soll weiterlaufen
            letzte = {
                "http_status": 0,
                "error": f"{type(error).__name__}: {error}",
                "content": "",
                "finish_reason": "",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "reasoning_tokens": 0,
                "elapsed_s": round(time.monotonic() - started, 2),
                "versuch": versuch,
            }
            if versuch < attempts:
                time.sleep(10 * versuch)
                continue
            return letzte
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            return {
                "http_status": status,
                "error": "antwort_kein_json",
                "content": body[:400],
                "finish_reason": "",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "reasoning_tokens": 0,
                "elapsed_s": round(time.monotonic() - started, 2),
                "versuch": versuch,
            }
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
            "reasoning_tokens": int(
                details.get("reasoning_tokens")
                or usage.get("reasoning_tokens")
                or 0
            ),
            "elapsed_s": round(time.monotonic() - started, 2),
            "versuch": versuch,
        }
    return letzte


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument("--max-tokens", type=int, default=24000)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--prompt-limit", type=int, default=45000,
                        help="Zeichen des Dokumenttexts im Prompt (Harness-Standard)")
    parser.add_argument("--ids", default="", help="Komma-getrennte record_ids")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--run-id", default="")
    args = parser.parse_args()

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        print("FEHLER: GEMINI_API_KEY fehlt in der Umgebung; kein Aufruf gestartet.")
        return 2

    records = read_jsonl(TESTSET)
    wanted = {value.strip() for value in args.ids.split(",") if value.strip()}
    if wanted:
        records = [record for record in records if record["record_id"] in wanted]
    fertig = set() if args.force else done_ids(OUT)
    offen = [record for record in records if record["record_id"] not in fertig]
    print(f"{len(records)} Records im Testset, {len(offen)} offen", flush=True)

    run_id = args.run_id or datetime.now(timezone.utc).strftime("gemini_%Y%m%d_%H%M%S")
    with OUT.open("a", encoding="utf-8") as handle:
        for position, record in enumerate(offen, start=1):
            text = (REPO / record["document"]["path"]).read_text(
                encoding="utf-8", errors="replace"
            )
            prompt = build_prompt(record, text, limit=args.prompt_limit)
            started = time.monotonic()
            antwort = call(
                args.base, args.model, key, prompt,
                max_tokens=args.max_tokens, temperature=args.temperature,
            )
            cells, parse_error = parse_cells(antwort.get("content") or "")
            payload, _ = _load_payload(antwort.get("content") or "")
            timepoints = payload.get("chosen_timepoint") if isinstance(payload, dict) else None
            row = {
                "record_id": record["record_id"],
                "model": args.model,
                "model_id": args.model,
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
                "total_tokens": (antwort.get("prompt_tokens") or 0)
                + (antwort.get("completion_tokens") or 0),
                "prompt_chars": len(prompt),
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "prompt_version": "v2_timepoint",
                "max_tokens": args.max_tokens,
                "temperature": args.temperature,
                "content_len": len(antwort.get("content") or ""),
                "content_chars": len(antwort.get("content") or ""),
                "parse_error": parse_error,
                "fehlerklasse": (
                    "length_ohne_ergebnis"
                    if (antwort.get("finish_reason") or "") == "length"
                    and not (antwort.get("content") or "")
                    else ("" if cells else parse_error)
                ),
                "chosen_timepoint": timepoints if isinstance(timepoints, str) else "",
                "predicted": {"cells": cells},
                "rows": cells,
                "content": antwort.get("content") or "",
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            print(
                f"[{position}/{len(offen)}] {record['record_id']} "
                f"HTTP {row['http_status']} {len(cells)} Zellen, "
                f"{row['prompt_tokens']}+{row['completion_tokens']} Tokens, "
                f"{row['elapsed_s']}s"
                + (f", Fehler: {row['error'][:120]}" if row["error"] else ""),
                flush=True,
            )
            del started
    print(f"geschrieben: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
