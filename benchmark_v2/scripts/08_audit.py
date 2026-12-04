"""Schritt 8: Unabhaengige 10-%-Stichprobe.

Die Stichprobe wird vor der Pruefung gezogen (fester Seed), geschichtet nach
Datensatz. Geprueft wird mit einem zweiten, bewusst einfacheren Parser-Pfad:
stdlib-ElementTree statt lxml, eigener Zahlenausdruck, keine rowspan-Logik.
Damit soll ein Fehler im Produktionsparser auffallen, nicht bestaetigt werden.
"""

from __future__ import annotations

import gzip
import json
import math
import random
import re
import xml.etree.ElementTree as ET
from decimal import Decimal

from common import DIRS, now_utc, read_gz_json, read_jsonl, token_value, write_json, write_jsonl

SEED = 20261204
NUMBER_RE = re.compile(r"(?<![\w.,])[-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")


def ln(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def cells_of(row: ET.Element) -> list[str]:
    return [
        re.sub(r"\s+", " ", "".join(cell.itertext())).strip()
        for cell in row
        if ln(cell.tag) in ("td", "th")
    ]


def tokens_of(text: str) -> list[str]:
    return [m.group(0).replace(",", "") for m in NUMBER_RE.finditer(text)]


def has_number(text: str, value: Decimal, integer_only: bool) -> bool:
    for token in tokens_of(text):
        parsed = token_value(token)
        if parsed != value:
            continue
        if integer_only and "." in token:
            continue
        return True
    return False


def check_publication(row: dict, jats_xml: bytes) -> list[str]:
    problems: list[str] = []
    loc = row["publication_location"]
    if loc["tier"] == "text_values_only":
        root = ET.fromstring(jats_xml)
        body = " ".join(
            re.sub(r"\s+", " ", "".join(el.itertext()))
            for el in root.iter()
            if ln(el.tag) == "p"
        )
        for side in ("intervention", "comparator"):
            arm = row[side]
            for key in ("value", "mean", "sd", "events", "spread", "ci_lower", "ci_upper"):
                if arm[key] is None:
                    continue
                if not has_number(body, Decimal(str(arm[key])), key == "events"):
                    problems.append(f"{side}.{key} nicht im Fließtext")
        return problems

    root = ET.fromstring(jats_xml)
    wraps = [el for el in root.iter() if ln(el.tag) == "table-wrap"]
    if loc["table_index"] is None or loc["table_index"] >= len(wraps):
        return ["Tabellenindex ausserhalb der Publikation"]
    tables = [el for el in wraps[loc["table_index"]].iter() if ln(el.tag) == "table"]
    if not tables:
        return ["table-wrap ohne table"]
    trs = [el for el in tables[0].iter() if ln(el.tag) == "tr"]
    indices = [loc["row_index"]]
    if loc["tier"] == "table_arm_rows" and loc["second_row_index"] is not None:
        indices.append(loc["second_row_index"])
    for idx in indices:
        if idx is None or idx >= len(trs):
            problems.append(f"Zeilenindex {idx} ausserhalb der Tabelle")
    if problems:
        return problems
    text = " ".join(" | ".join(cells_of(trs[idx])) for idx in indices)
    for side in ("intervention", "comparator"):
        arm = row[side]
        for key in ("value", "mean", "sd", "spread", "ci_lower", "ci_upper"):
            if arm[key] is None:
                continue
            if not has_number(text, Decimal(str(arm[key])), False):
                problems.append(f"{side}.{key}={arm[key]} nicht in der Zeile")
        if arm["events"] is not None and not has_number(text, Decimal(str(arm["events"])), True):
            problems.append(f"{side}.events={arm['events']} nicht in der Zeile")
        if loc["n_in_table"]:
            table_text = " ".join(" | ".join(cells_of(tr)) for tr in trs)
            if not has_number(table_text, Decimal(str(arm["n"])), True):
                problems.append(f"{side}.n={arm['n']} nicht in der Tabelle")
    return problems


def check_registry(row: dict) -> list[str]:
    problems: list[str] = []
    raw = DIRS["ctgov_raw"] / f"{row['study_id']}.json.gz"
    if not raw.exists():
        return ["Registry-Rohdatei fehlt"]
    record = read_gz_json(raw)
    try:
        om = record["resultsSection"]["outcomeMeasuresModule"]["outcomeMeasures"][
            row["source"]["outcome_index"]
        ]
        cat = om["classes"][row["source"]["class_index"]]["categories"][row["source"]["category_index"]]
        ms = {m["groupId"]: m for m in cat["measurements"]}
        denom = {c["groupId"]: c["value"] for c in om["denoms"][row["source"]["denom_index"]]["counts"]}
        groups = {g["id"]: g.get("title") for g in om["groups"]}
    except Exception as exc:  # noqa: BLE001
        return [f"Registry-Zeiger: {exc}"]
    for side in ("intervention", "comparator"):
        arm = row[side]
        gid = row["source"]["group_ids"][side]
        if gid not in ms:
            problems.append(f"{side}: groupId fehlt")
            continue
        if str(denom.get(gid)) != arm["printed"]["n"]:
            problems.append(f"{side}.n != Registry")
        if ms[gid].get("value") != arm["printed"]["value"]:
            problems.append(f"{side}.value != Registry")
        if arm["sd"] is not None and ms[gid].get("spread") != arm["printed"]["sd"]:
            problems.append(f"{side}.sd != Registry")
        if groups.get(gid) != arm["label"]:
            problems.append(f"{side}.label != Registry")
    return problems


def main() -> int:
    rows = list(read_jsonl(DIRS["clean"] / "effects.jsonl")) + list(
        read_jsonl(DIRS["challenge"] / "effects.jsonl")
    )
    rng = random.Random(SEED)
    sample: list[dict] = []
    for dataset in ("clean_gold", "challenge_set"):
        subset = sorted([r for r in rows if r["dataset"] == dataset], key=lambda r: r["row_id"])
        take = max(1, math.ceil(len(subset) * 0.10))
        sample.extend(rng.sample(subset, min(take, len(subset))))
    sample.sort(key=lambda r: r["row_id"])

    results = []
    problems_total = 0
    for row in sample:
        xml_path = DIRS["pmc"] / f"{row['identification']['pmcid']}.xml.gz"
        pub_problems = (
            check_publication(row, gzip.decompress(xml_path.read_bytes())) if xml_path.exists() else ["PMC-XML fehlt"]
        )
        reg_problems = check_registry(row)
        problems = pub_problems + reg_problems
        problems_total += len(problems)
        results.append(
            {
                "row_id": row["row_id"],
                "study_id": row["study_id"],
                "dataset": row["dataset"],
                "tier": row["publication_location"]["tier"],
                "outcome": row["outcome"]["name"],
                "values": {
                    "intervention": row["intervention"]["printed"],
                    "comparator": row["comparator"]["printed"],
                },
                "table": row["publication_location"]["table_label"],
                "row_index": row["publication_location"]["row_index"],
                "problems": problems,
            }
        )

    write_jsonl(DIRS["audits"] / "stichprobe_10prozent.jsonl", results)
    summary = {
        "created_at": now_utc(),
        "seed": SEED,
        "rows_total": len(rows),
        "sample_size": len(sample),
        "sample_clean": sum(1 for r in sample if r["dataset"] == "clean_gold"),
        "sample_challenge": sum(1 for r in sample if r["dataset"] == "challenge_set"),
        "rows_with_problems": sum(1 for r in results if r["problems"]),
        "problems_total": problems_total,
        "problems": [r for r in results if r["problems"]],
    }
    write_json(DIRS["audits"] / "stichprobe_10prozent.json", summary)
    print(json.dumps({k: summary[k] for k in ("rows_total", "sample_size", "sample_clean", "sample_challenge", "rows_with_problems")}, indent=1))
    return 0 if problems_total == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
