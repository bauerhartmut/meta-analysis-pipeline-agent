"""Phase 0, Schritt 1: Bestandsaufnahme fuer v4 (nur lesen).

Erfasst Repository-Zustand, geschuetzte Splits, Datenartefakte und Hashes,
damit jede spaetere Phase gegen denselben Ausgangspunkt geprueft werden kann.
Das Skript schreibt nichts ausser seinem Bericht und aendert keine Daten.

    .venv/bin/python scripts/v4_phase0_inventar.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "data" / "harness_v4" / "phase0"

# Alles, was v4 nicht veraendern darf: Gold-Traeger, eingefrorene Messungen,
# Vergleichsbasis und die geschuetzten Kernbausteine.
FILES = [
    "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl",
    "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl",
    "data/harness_v3/model_run_holdout125_20261122/answers.jsonl",
    "data/harness_v3/model_run_validation195_20261122/answers.jsonl",
    "data/harness_v3/model_eval_holdout125c_20261122/eval.json",
    "data/harness_v3/model_eval_validation195_20261122/eval.json",
    "data/harness_v3/model_eval_dev40h_20261122/eval.json",
    "research_agent/orchestrator.py",
    "research_agent/config.py",
    "research_agent/report.py",
    "research_agent/meta/pooling.py",
    "research_agent/research/table_extractor.py",
    "research_agent/llm/engine.py",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError as exc:  # pragma: no cover - git fehlt
        return f"git-fehler: {exc}"


def main() -> int:
    status = git("status", "--porcelain")
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "git": {
            "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "head": git("rev-parse", "HEAD"),
            "head_subject": git("log", "-1", "--format=%s"),
            "tracking": git("rev-list", "--left-right", "--count", "HEAD...@{upstream}")
            if git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
            else "kein upstream",
            "status_entries": len([line for line in status.splitlines() if line.strip()]),
            "status": status.splitlines(),
        },
        "files": [],
        "missing": [],
    }
    for relative in FILES:
        path = REPO / relative
        if not path.exists():
            payload["missing"].append(relative)
            continue
        payload["files"].append({
            "path": relative,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
            "gitignored": git("check-ignore", "-q", relative) == ""
            and git("check-ignore", relative) != "",
        })

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUT_DIR / "inventar.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("git", "missing")}, ensure_ascii=False, indent=2))
    for entry in payload["files"]:
        print(f"{entry['sha256'][:16]}  {entry['bytes']:>10}  {entry['path']}")
    print(f"geschrieben: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
