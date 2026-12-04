"""Schritt 9: Datensatzmanifest mit Version und Pruefsummen."""

from __future__ import annotations

import hashlib
from pathlib import Path

from common import DIRS, now_utc, read_jsonl, write_json

VERSION = "2.1.0"
ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def describe(path: Path, dataset: str | None = None) -> dict:
    rows = list(read_jsonl(path))
    studies = {row["study_id"] for row in rows}
    return {
        "file": str(path.relative_to(ROOT)),
        "sha256": sha256_file(path),
        "rows": len(rows),
        "studies": len(studies),
        "dataset": dataset,
    }


def main() -> int:
    files = [
        describe(DIRS["clean"] / "effects.jsonl", "clean_gold"),
        describe(DIRS["challenge"] / "effects.jsonl", "challenge_set"),
        describe(DIRS["challenge"] / "values_only.jsonl", "values_only"),
        describe(DIRS["clean"] / "studies.jsonl", "clean_gold"),
        describe(DIRS["challenge"] / "studies.jsonl", "challenge_set"),
        describe(DIRS["challenge"] / "values_only_studies.jsonl", "values_only"),
    ]
    splits = DIRS["splits"] / "splits.json"
    if splits.exists():
        files.append(
            {
                "file": str(splits.relative_to(ROOT)),
                "sha256": sha256_file(splits),
                "rows": None,
                "studies": None,
                "dataset": "splits",
            }
        )
    gold = [row for row in read_jsonl(DIRS["clean"] / "effects.jsonl")] + [
        row for row in read_jsonl(DIRS["challenge"] / "effects.jsonl")
    ]
    manifest = {
        "version": VERSION,
        "built_at": now_utc(),
        "gold": {
            "studies": len({row["study_id"] for row in gold}),
            "rows": len(gold),
            "clean_gold": {
                "studies": len(
                    {row["study_id"] for row in gold if row["dataset"] == "clean_gold"}
                ),
                "rows": sum(1 for row in gold if row["dataset"] == "clean_gold"),
            },
            "challenge_set": {
                "studies": len(
                    {row["study_id"] for row in gold if row["dataset"] == "challenge_set"}
                ),
                "rows": sum(1 for row in gold if row["dataset"] == "challenge_set"),
            },
            "study_ids": sorted({row["study_id"] for row in gold}),
        },
        "values_only": {
            "studies": len(
                {
                    row["study_id"]
                    for row in read_jsonl(DIRS["challenge"] / "values_only.jsonl")
                }
            ),
            "rows": len(list(read_jsonl(DIRS["challenge"] / "values_only.jsonl"))),
        },
        "files": files,
    }
    write_json(ROOT / "dataset_manifest.json", manifest)
    print(
        {
            "version": VERSION,
            "gold_studies": manifest["gold"]["studies"],
            "gold_rows": manifest["gold"]["rows"],
            "values_only_rows": manifest["values_only"]["rows"],
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
