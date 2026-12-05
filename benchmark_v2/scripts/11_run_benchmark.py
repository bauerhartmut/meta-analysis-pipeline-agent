"""Schritt 11: Benchmark-v2-Lauf gegen das TUDaGPT-Gateway.

Der Lauf ist an Modell und Prompt-Version gebunden; beides steht vor dem
ersten Aufruf in ``run_config.json``. Der Prompt kommt unveraendert aus
``public_benchmark/extended_benchmark/run_extended_extraction.py``
(Referenzfassung ``v6_target_fallback``: Zielzeitpunkt aus der Goldzeile,
Rueckfall auf den naechsten berichteten Zeitpunkt). Die Antwort wird nicht
nachbearbeitet.

Fortsetzen: vorhandene (record_id, model)-Zeilen werden uebersprungen.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))
sys.path.insert(0, str(REPO))

from run_extended_extraction import (  # noqa: E402
    MODELS,
    _call_once,
    _prompt_repair,
    bestimme_version,
    build_prompt,
    parse_cells,
    parse_timepoints,
)

import run_extended_extraction as extraktion  # noqa: E402
from research_agent.config import get_config  # noqa: E402

RUNS = ROOT / "runs"
PROMPT_VERSION = "v6_target_fallback"
PROMPT_LIMIT = 60000
LOCK = threading.Lock()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout.strip()
    except Exception:  # noqa: BLE001 - Git fehlt nie, darf den Lauf aber nicht stoppen
        return ""


def run_config(run_id: str, args: argparse.Namespace, records: list[dict]) -> dict:
    manifest = json.loads((ROOT / "dataset_manifest.json").read_text(encoding="utf-8"))
    spec = MODELS[args.model]
    counts: dict[str, int] = {}
    for record in records:
        split = record["document"]["split"]
        counts[split] = counts.get(split, 0) + 1
    return {
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset": {
            "name": "benchmark_v2",
            "version": manifest["version"],
            "built_at": manifest["built_at"],
            "files": {entry["file"]: entry["sha256"] for entry in manifest["files"]},
        },
        "git": {
            "head": git("rev-parse", "HEAD"),
            "head_subject": git("log", "-1", "--pretty=%s"),
            "benchmark_v2_commits": git(
                "log", "-3", "--pretty=%h %s", "--", "benchmark_v2"
            ).splitlines(),
        },
        "model": {"gateway": "tudagpt", "id": spec["id"], "max_tokens": spec["max_tokens"]},
        "prompt": {
            "version": PROMPT_VERSION,
            "source": "public_benchmark/extended_benchmark/run_extended_extraction.py",
            "target_mode": "target_timepoint_mit_rueckfall",
            "character_limit": args.prompt_limit,
            "temperature": 0.0,
            "system_prompt": "siehe SYSTEM in run_extended_extraction.py",
        },
        "selection": {
            "split": args.split,
            "records": len(records),
            "per_split": counts,
            "limit": args.limit,
        },
        "workers": args.workers,
    }


def done_keys(path: Path, *, retry_failed: bool = False) -> set[tuple[str, str]]:
    """Erledigte (record_id, model)-Paare.

    Mit ``retry_failed`` zaehlen nur Zeilen mit HTTP 200 als erledigt; eine
    Gateway-Fehlzeile (429/503/Timeout) wird dann erneut versucht. Leere
    Zelllisten bleiben erledigt: das ist eine Modellantwort, kein Ausfall.
    """
    keys: set[tuple[str, str]] = set()
    if not path.exists():
        return keys
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not (row.get("record_id") and row.get("model")):
            continue
        if retry_failed and row.get("http_status") != 200:
            continue
        keys.add((str(row["record_id"]), str(row["model"])))
    return keys


def rufe_auf(
    spec: dict, prompt: str, key: str, base: str, *, attempts: int = 5, timeout: float = 600.0
) -> dict:
    """Ein Aufruf mit eigenem Zeitlimit und Wiederholung.

    Das Standardlimit von 300 s reichte bei langen Volltexten nicht: im ersten
    Durchgang liefen 54 von 209 Auftraegen in einen Read-Timeout. Wiederholt
    werden 0 (Timeout/Verbindung), 429, 500, 502, 503 und 504.
    """
    letzte: dict = {"http_status": 0, "content": "", "error": "kein Versuch"}
    for versuch in range(1, attempts + 1):
        letzte = _call_once(spec, prompt, key, base, timeout=timeout)
        letzte["attempt"] = versuch
        status = letzte.get("http_status")
        if status == 200 and letzte.get("content"):
            return letzte
        if status in (0, 429, 500, 502, 503, 504) and versuch < attempts:
            warte = min(120.0, 20.0 * versuch) + random.uniform(0, 5)
            print(f"  {spec['id']} {status}, warte {warte:.1f}s (Versuch {versuch})", flush=True)
            time.sleep(warte)
            continue
        return letzte
    return letzte


def json_kaputt(fehler: str) -> bool:
    return fehler in ("kein_json", "kein_objet") or fehler.startswith("json_fehler")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--records", type=Path, default=None)
    parser.add_argument("--split", default="all", choices=("all", "train", "dev", "test"))
    parser.add_argument("--model", default="glm", choices=sorted(MODELS))
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--prompt-limit", type=int, default=PROMPT_LIMIT)
    parser.add_argument("--ids", default=None, help="Komma-getrennte record_ids")
    parser.add_argument(
        "--retry-failed",
        action="store_true",
        help="Zeilen ohne HTTP 200 erneut versuchen (Gateway-Fehler, Timeouts)",
    )
    parser.add_argument(
        "--cache-buster",
        action="store_true",
        help=(
            "Session-Tag in den Systemprompt haengen: das Gateway liefert sonst die "
            "gecachte Antwort einer identischen Anfrage zurueck, auch eine leere"
        ),
    )
    parser.add_argument("--session-tag", default="", help="fester Session-Tag fuer --cache-buster")
    parser.add_argument(
        "--repair-length",
        action="store_true",
        help="nur Zeilen mit finish_reason length mit dem kurzen Reparaturprompt erneut fragen",
    )
    parser.add_argument(
        "--attempts",
        type=int,
        default=8,
        help="Wiederholungen je Auftrag bei Timeout, 429 und 5xx (Gateway ist oft ueberlastet)",
    )
    parser.add_argument("--dry-run", action="store_true", help="nur Auswahl zeigen, kein Aufruf")
    args = parser.parse_args()

    run_dir = RUNS / args.run_id
    records_path = args.records or (run_dir / "records.jsonl")
    records = [
        json.loads(line)
        for line in records_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if args.split != "all":
        records = [r for r in records if r["document"]["split"] == args.split]
    if args.ids:
        wanted = {value.strip() for value in args.ids.split(",") if value.strip()}
        records = [r for r in records if r["record_id"] in wanted]
    if args.limit:
        records = records[: args.limit]

    out_path = run_dir / "predictions.jsonl"
    letzte: dict[str, dict] = {}
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            letzte[str(row.get("record_id"))] = row
    if args.repair_length:
        # Nur Zeilen, die am Tokenlimit haengen geblieben sind: der Inhalt ist
        # leer, weil das Reasoning das Budget verbraucht hat.
        jobs = [
            record
            for record in records
            if letzte.get(record["record_id"], {}).get("finish_reason") == "length"
        ]
        records = jobs
    else:
        done = done_keys(out_path, retry_failed=args.retry_failed)
        jobs = [record for record in records if (record["record_id"], args.model) not in done]
    print(
        f"{len(records)} Records, {len(jobs)} offene Auftraege, Modell {MODELS[args.model]['id']}, "
        f"Prompt {PROMPT_VERSION}, {args.workers} Threads",
        flush=True,
    )
    if args.dry_run:
        print("DRY-RUN: keine Anfrage, kein Schreiben", flush=True)
        for record in jobs[:5]:
            target = record["timepoint"]["target"]
            label = bestimme_version(fallback=True, target=target)
            print(f"  {record['record_id']} split={record['document']['split']} version={label}")
            if not args.repair_length and label != PROMPT_VERSION:
                print(f"FEHLER: Versionslabel {label} weicht von {PROMPT_VERSION} ab", flush=True)
                return 2
        return 0

    if args.cache_buster:
        # Der Tag aendert den Systemprompt und damit den Cache-Schluessel.
        extraktion.SESSION_TAG = args.session_tag or uuid.uuid4().hex[:12]
        print("Cache-Buster aktiv: neuer Session-Tag", flush=True)

    config = get_config()
    key = config.tudagpt_api_key
    base = config.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 2

    run_dir.mkdir(parents=True, exist_ok=True)
    config_path = run_dir / "run_config.json"
    if not config_path.exists():
        config_path.write_text(
            json.dumps(run_config(args.run_id, args, records), ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
        print(f"Konfiguration: {config_path}", flush=True)

    counters = {"fertig": 0, "zellen": 0, "fehler": 0}
    started = time.monotonic()

    def work(record: dict) -> None:
        text_path = REPO / str(record["document"].get("path") or "")
        text = text_path.read_text(encoding="utf-8", errors="replace") if text_path.exists() else ""
        target = str(record["timepoint"].get("target") or "")
        spec = dict(MODELS[args.model])
        if args.repair_length:
            # Kurzer Reparaturauftrag wie im Referenzrunner: kleines Budget,
            # kurzer Text, hoechstens sechs Zellen.
            prompt = _prompt_repair(
                record, text, target or "not applicable", limit=15000
            )
            label = f"{PROMPT_VERSION}_repair"
            spec["max_tokens"] = 6000
        else:
            prompt = build_prompt(
                record,
                text,
                limit=args.prompt_limit,
                target_timepoint=target or None,
                fallback=True,
            )
            label = bestimme_version(fallback=True, target=target)
        if args.cache_buster:
            label = f"{label}_cb"
        response = rufe_auf(spec, prompt, key, base, attempts=args.attempts)
        cells, parse_error = parse_cells(response.get("content") or "")
        # Strukturell kaputtes JSON bekommt genau einen zweiten Versuch, wie im
        # Referenzrunner; Reasoning-Ausfaelle (length) werden nicht wiederholt.
        if json_kaputt(parse_error):
            zweite = rufe_auf(spec, prompt, key, base)
            zweite_cells, zweite_fehler = parse_cells(zweite.get("content") or "")
            if zweite.get("content") and not json_kaputt(zweite_fehler):
                response, cells, parse_error = zweite, zweite_cells, zweite_fehler
        timepoints, _ = parse_timepoints(response.get("content") or "")
        status = response.get("http_status")
        # Ausfaelle des Gateways zuerst benennen; eine leere Antwort ist kein
        # Parserfehler, sondern ein fehlender Aufruf.
        if status != 200:
            fehlerklasse = "timeout" if status == 0 else f"http_{status}"
        elif not cells:
            fehlerklasse = parse_error or "keine_zellen"
        else:
            fehlerklasse = ""
        inhalt = response.get("content") or ""
        row = {
            "record_id": record["record_id"],
            "model": args.model,
            "prompt_version": label,
            "split": record["document"]["split"],
            "dataset": record["dataset"],
            "http_status": status,
            # Metadaten je Antwort: damit lassen sich Gateway-Fehler von
            # Modellfehlern trennen (leer, unlesbar, abgeschnitten, gecacht).
            "request_id": response.get("request_id") or "",
            "cache_buster": extraktion.SESSION_TAG,
            "response_time_s": response.get("elapsed_s"),
            "finish_reason": response.get("finish_reason"),
            "response_empty": not inhalt.strip(),
            "json_valid": bool(inhalt.strip()) and not json_kaputt(parse_error),
            "attempt": response.get("attempt"),
            "fehlerklasse": fehlerklasse,
            "predicted": {
                "cells": cells,
                "timepoint": timepoints.get("chosen", ""),
                "discarded_timepoints": timepoints.get("discarded", []),
            },
            "content": response.get("content") or "",
            "error": response.get("error") or "",
        }
        with LOCK:
            with out_path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            counters["fertig"] += 1
            counters["zellen"] += len(cells)
            if fehlerklasse:
                counters["fehler"] += 1
            if counters["fertig"] % 10 == 0 or counters["fertig"] == len(jobs):
                print(
                    f"  {counters['fertig']}/{len(jobs)} fertig, {counters['zellen']} Zellen, "
                    f"{counters['fehler']} Fehlzeilen, {time.monotonic() - started:.0f}s",
                    flush=True,
                )

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(work, jobs))

    print(
        f"Fertig: {counters['fertig']} Auftraege, {counters['zellen']} Zellen, "
        f"{counters['fehler']} Fehlzeilen, {time.monotonic() - started:.0f}s",
        flush=True,
    )
    print(f"Vorhersagen: {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
