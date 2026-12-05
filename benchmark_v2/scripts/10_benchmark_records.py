"""Schritt 10: Benchmark-Records aus dem eingefrorenen Gold bauen.

Ein Record je Goldzeile. Der Volltext kommt aus dem PMC-JATS (Body, Abstract
und Tabellen als Text); die Goldzellen kommen ausschliesslich aus den
Goldfeldern der Zeile: Gruppengroesse, Ereignisse (binomial), Mittelwert und
Standardabweichung (kontinuierlich). Es wird nichts geschaetzt und nichts
ergaenzt: fehlt ein Feld im Gold, entsteht keine Goldzelle.

Der Text wird je PMCID einmal in ``runs/<run_id>/texts/<PMCID>.txt`` abgelegt
und von allen Records derselben Studie geteilt. Reihenfolge: Titel, Abstract,
Tabellen, Fliess text. Tabellen stehen vor dem Body, damit die Kuerzung im
Prompt (``--prompt-limit``) nicht zuerst die Zahlen abschneidet.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

from lxml import etree

from common import DIRS, ROOT, now_utc, read_jsonl
from jats import localname, parse_jats, text_of

RUNS = ROOT / "runs"
REPO = ROOT.parent

FIELDS = (
    "intervention_group_size",
    "intervention_events",
    "intervention_mean",
    "intervention_standard_deviation",
    "comparator_group_size",
    "comparator_events",
    "comparator_mean",
    "comparator_standard_deviation",
)


def gold_cells(row: dict) -> list[dict]:
    """Goldzellen einer Zeile; nur gedruckte bzw. registrierte Werte."""
    cells: list[dict] = []
    kind = str(row.get("outcome", {}).get("type") or "").lower()
    for arm in ("intervention", "comparator"):
        data = row.get(arm) or {}
        if data.get("n") is not None:
            cells.append({"field": f"{arm}_group_size", "arm": arm, "value": float(data["n"])})
        if kind == "binary":
            events = data.get("events")
            if events is None and data.get("value_type") == "events":
                events = data.get("value")
            if events is not None:
                cells.append({"field": f"{arm}_events", "arm": arm, "value": float(events)})
        else:
            if data.get("mean") is not None:
                cells.append({"field": f"{arm}_mean", "arm": arm, "value": float(data["mean"])})
            if data.get("sd") is not None:
                cells.append(
                    {
                        "field": f"{arm}_standard_deviation",
                        "arm": arm,
                        "value": float(data["sd"]),
                    }
                )
    return [cell for cell in cells if cell["field"] in FIELDS]


def abstract_text(data: bytes) -> str:
    parser = etree.XMLParser(recover=True, resolve_entities=False, no_network=True, huge_tree=True)
    root = etree.fromstring(data, parser=parser)
    if root is None:
        return ""
    chunks: list[str] = []
    for el in root.iter():
        if localname(el.tag) == "abstract":
            value = text_of(el)
            if value:
                chunks.append(value)
    return " ".join(chunks)


def fulltext(pmcid: str) -> tuple[str, dict]:
    """Text und Kennzahlen eines PMC-Volltexts."""
    path = DIRS["pmc"] / f"{pmcid}.xml.gz"
    if not path.exists():
        return "", {"pmcid": pmcid, "gefunden": False}
    data = gzip.decompress(path.read_bytes())
    jats = parse_jats(data)
    parts: list[str] = [f"TITLE: {jats['title']}"]
    abstract = abstract_text(data)
    if abstract:
        parts.append(f"ABSTRACT: {abstract}")
    table_chars = 0
    for table in jats["tables"]:
        head = f"[{table['label'] or 'Table'}] {table['caption']}".strip()
        parts.append(head)
        for row in table["rows"]:
            line = row["text"]
            if line.strip():
                parts.append(line)
                table_chars += len(line)
    parts.append("BODY:")
    parts.extend(jats["paragraphs"])
    text = "\n".join(part for part in parts if part)
    return text, {
        "pmcid": pmcid,
        "gefunden": True,
        "zeichen": len(text),
        "tabellen": len(jats["tables"]),
        "tabellen_zeichen": table_chars,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--dry-run", action="store_true", help="nur messen, nichts schreiben")
    args = parser.parse_args()

    split_path = DIRS["splits"] / "splits.json"
    splits = json.loads(split_path.read_text(encoding="utf-8"))
    assignments = splits["assignments"]

    gold: list[dict] = []
    for dataset, path in (
        ("clean_gold", DIRS["clean"] / "effects.jsonl"),
        ("challenge_set", DIRS["challenge"] / "effects.jsonl"),
    ):
        for row in read_jsonl(path):
            row["_dataset"] = dataset
            gold.append(row)

    run_dir = RUNS / args.run_id
    text_dir = run_dir / "texts"
    if not args.dry_run:
        text_dir.mkdir(parents=True, exist_ok=True)

    stats: list[dict] = []
    cached: dict[str, str] = {}
    records: list[dict] = []
    missing_text: list[str] = []
    missing_cells: list[str] = []
    for row in gold:
        pmcid = str((row.get("identification") or {}).get("pmcid") or "")
        split = assignments.get(row["study_id"], "")
        if pmcid not in cached:
            text, info = fulltext(pmcid) if pmcid else ("", {"pmcid": "", "gefunden": False})
            cached[pmcid] = text
            stats.append(info)
            if info.get("gefunden"):
                if not args.dry_run:
                    (text_dir / f"{pmcid}.txt").write_text(text, encoding="utf-8")
            else:
                missing_text.append(f"{row['study_id']}:{pmcid or 'ohne_PMCID'}")
        cells = gold_cells(row)
        if not cells:
            missing_cells.append(row["row_key"])
        outcome = row.get("outcome") or {}
        records.append(
            {
                "record_id": f"bmv2:{row['row_key']}",
                "dataset": row["_dataset"],
                "task": "numeric_extraction",
                "document": {
                    "id": pmcid,
                    "kind": "jats_fulltext",
                    "path": str((text_dir / f"{pmcid}.txt").relative_to(REPO)).replace("\\", "/")
                    if pmcid
                    else "",
                    "split": split,
                    "text_chars": len(cached[pmcid]),
                },
                "context": {
                    "intervention": (row.get("intervention") or {}).get("label", ""),
                    "comparator": (row.get("comparator") or {}).get("label", ""),
                    "outcome": outcome.get("name", ""),
                    "outcome_type": outcome.get("type", ""),
                },
                "gold": {"cells": cells, "label": None, "spans": []},
                "timepoint": {"target": outcome.get("timepoint", "")},
                "provenance": {
                    "dataset": row["_dataset"],
                    "study_id": row["study_id"],
                    "row_key": row["row_key"],
                    "pmcid": pmcid,
                    "evidence_tier": (row.get("publication_location") or {}).get("tier", ""),
                    "publication_role": (row.get("identification") or {}).get(
                        "publication_role", ""
                    ),
                },
            }
        )

    if not args.dry_run:
        with (run_dir / "records.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    by_split = Counter(record["document"]["split"] for record in records)
    lengths = sorted(info.get("zeichen", 0) for info in stats if info.get("gefunden"))
    cells_per_row = Counter(len(record["gold"]["cells"]) for record in records)
    print(f"Goldzeilen: {len(gold)} -> Records: {len(records)}")
    print(f"Verteilung Splits: {dict(by_split)}")
    print(f"PMC-Volltexte: {len(stats)} Studien, {len(lengths)} mit Text")
    if lengths:
        print(
            "Textzeichen min/median/max: "
            f"{lengths[0]}/{lengths[len(lengths) // 2]}/{lengths[-1]}"
        )
    print(f"Goldzellen je Zeile: {dict(sorted(cells_per_row.items()))}")
    print(f"Ohne Volltext: {len(missing_text)} {missing_text[:5]}")
    print(f"Ohne Goldzellen: {len(missing_cells)} {missing_cells[:5]}")
    if not args.dry_run:
        print(f"geschrieben: {run_dir / 'records.jsonl'}")
        print(f"gebaut: {now_utc()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
