"""Schritt 7: Studienbasierte Train/Dev/Test-Splits.

Die Aufteilung erfolgt ausschliesslich auf Studienebene: alle Zeilen einer
Studie liegen in genau einem Split. Stratifiziert wird nach Datensatz-
zugehoerigkeit (nur Clean, nur Challenge, beide), damit alle drei Splits
beide Datensaetze enthalten. Seed ist fest.
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict

from common import DIRS, now_utc, read_jsonl, write_json

SEED = 20261204
SPLIT_NAMES = ("train", "dev", "test")


def allocate(n: int) -> dict[str, int]:
    if n <= 0:
        return {name: 0 for name in SPLIT_NAMES}
    if n < 3:
        return {"train": n, "dev": 0, "test": 0}
    n_dev = max(1, round(n * 0.15))
    n_test = max(1, round(n * 0.15))
    n_train = n - n_dev - n_test
    return {"train": n_train, "dev": n_dev, "test": n_test}


def main() -> int:
    rows = list(read_jsonl(DIRS["clean"] / "effects.jsonl")) + list(
        read_jsonl(DIRS["challenge"] / "effects.jsonl")
    )
    membership: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        membership[row["study_id"]].add(row["dataset"])
    groups: dict[str, list[str]] = defaultdict(list)
    for sid, datasets in membership.items():
        key = "beide" if len(datasets) == 2 else next(iter(datasets))
        groups[key].append(sid)

    rng = random.Random(SEED)
    assignments: dict[str, str] = {}
    for key in sorted(groups):
        ids = sorted(groups[key])
        rng.shuffle(ids)
        quota = allocate(len(ids))
        cursor = 0
        for split in SPLIT_NAMES:
            for sid in ids[cursor : cursor + quota[split]]:
                assignments[sid] = split
            cursor += quota[split]

    studies = {name: [] for name in SPLIT_NAMES}
    for sid, split in assignments.items():
        studies[split].append(sid)
    for name in studies:
        studies[name].sort()

    row_counts = {}
    for split in SPLIT_NAMES:
        ids = set(studies[split])
        subset = [r for r in rows if r["study_id"] in ids]
        row_counts[split] = {
            "studien": len(ids),
            "clean_zeilen": sum(1 for r in subset if r["dataset"] == "clean_gold"),
            "challenge_zeilen": sum(1 for r in subset if r["dataset"] == "challenge_set"),
        }

    result = {
        "created_at": now_utc(),
        "seed": SEED,
        "unit": "study",
        "assignments": assignments,
        "studies": studies,
        "summary": row_counts,
        "strata": {key: len(ids) for key, ids in sorted(groups.items())},
    }
    write_json(DIRS["splits"] / "splits.json", result)

    lines = [
        "# Train/Dev/Test-Splits",
        "",
        f"Seed: {SEED}. Einheit: Studie. Keine Studie liegt in zwei Splits.",
        "",
        "| Split | Studien | Clean-Zeilen | Challenge-Zeilen |",
        "| --- | ---: | ---: | ---: |",
    ]
    for split in SPLIT_NAMES:
        info = row_counts[split]
        lines.append(f"| {split} | {info['studien']} | {info['clean_zeilen']} | {info['challenge_zeilen']} |")
    lines += ["", "## Stratifizierung", "", "| Schicht | Studien |", "| --- | ---: |"]
    lines += [f"| {key} | {count} |" for key, count in result["strata"].items()]
    (DIRS["splits"] / "splits.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Splits: {dict((k, v['studien']) for k, v in row_counts.items())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
