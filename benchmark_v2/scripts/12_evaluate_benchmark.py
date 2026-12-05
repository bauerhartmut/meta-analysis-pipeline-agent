"""Schritt 12: Auswertung eines Benchmark-v2-Laufs.

Bewertet werden Zellen und Zeilen getrennt.

- Zelle: Identitaet ist (Feld, Arm). Ein Treffer verlangt den exakten Wert
  (Toleranz 1e-6 absolut, keine relative Toleranz). Jede Goldzelle und jede
  Vorhersage wird hoechstens einmal gepaart.
- Zeile: exakt, wenn alle Goldzellen getroffen sind und keine zusaetzliche
  Zelle vorhergesagt wurde. Zeilen-Precision = exakte Zeilen / Zeilen mit
  mindestens einer Vorhersage; Zeilen-Recall = exakte Zeilen / Goldzeilen.
- Coverage: Anteil der Goldzellen (bzw. Goldzeilen), fuer die ueberhaupt eine
  Vorhersage am selben Feld und Arm existiert, unabhaengig vom Wert.
- Exakte Uebereinstimmung: Zeilen-Recall, also der Anteil vollstaendig
  richtiger Goldzeilen.

Ausgegeben werden Gesamtwerte, Werte je Split und je Datensatz.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def f1(precision: float, recall: float) -> float:
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def score(records: list[dict], predictions: dict[str, dict]) -> dict:
    gold_cells = predicted_cells = matched = 0
    covered_cells = 0
    gold_rows = rows_with_prediction = exact_rows = covered_rows = 0
    missing_rows = 0
    per_field: dict[str, dict[str, int]] = defaultdict(
        lambda: {"gold": 0, "predicted": 0, "matched": 0, "covered": 0}
    )

    for record in records:
        gold = [
            (cell["field"], float(cell["value"])) for cell in record["gold"]["cells"]
        ]
        row = predictions.get(record["record_id"])
        if row is None:
            missing_rows += 1
        pred = [
            (cell["field"], float(cell["value"]))
            for cell in ((row or {}).get("predicted") or {}).get("cells", [])
            if cell.get("field") and cell.get("value") is not None
        ]
        gold_rows += 1
        gold_cells += len(gold)
        predicted_cells += len(pred)
        if pred:
            rows_with_prediction += 1
        for field, _value in gold:
            per_field[field]["gold"] += 1
        for field, _value in pred:
            per_field[field]["predicted"] += 1

        used: set[int] = set()
        row_covered = False
        for field, value in gold:
            candidates = [
                (abs(p_value - value), index)
                for index, (p_field, p_value) in enumerate(pred)
                if index not in used and p_field == field
            ]
            if not candidates:
                continue
            row_covered = True
            per_field[field]["covered"] += 1
            covered_cells += 1
            delta, index = min(candidates)
            if delta <= TOL:
                used.add(index)
                matched += 1
                per_field[field]["matched"] += 1
        if row_covered:
            covered_rows += 1
        # Exakt: alle Goldzellen getroffen und keine zusaetzliche Zelle.
        if gold and len(used) == len(gold) and len(pred) == len(used):
            exact_rows += 1

    cell_precision = safe_div(matched, predicted_cells)
    cell_recall = safe_div(matched, gold_cells)
    row_precision = safe_div(exact_rows, rows_with_prediction)
    row_recall = safe_div(exact_rows, gold_rows)
    fields = {
        field: {
            "gold": counts["gold"],
            "predicted": counts["predicted"],
            "matched": counts["matched"],
            "covered": counts["covered"],
            "recall": round(safe_div(counts["matched"], counts["gold"]), 4),
            "precision": round(safe_div(counts["matched"], counts["predicted"]), 4),
        }
        for field, counts in sorted(per_field.items())
    }
    return {
        "records": len(records),
        "records_ohne_vorhersage": missing_rows,
        "gold_cells": gold_cells,
        "predicted_cells": predicted_cells,
        "matched_cells": matched,
        "cell_precision": round(cell_precision, 4),
        "cell_recall": round(cell_recall, 4),
        "cell_f1": round(f1(cell_precision, cell_recall), 4),
        "cell_coverage": round(safe_div(covered_cells, gold_cells), 4),
        "gold_rows": gold_rows,
        "rows_with_prediction": rows_with_prediction,
        "exact_rows": exact_rows,
        "row_precision": round(row_precision, 4),
        "row_recall": round(row_recall, 4),
        "row_f1": round(f1(row_precision, row_recall), 4),
        "row_coverage": round(safe_div(covered_rows, gold_rows), 4),
        "exact_match": round(safe_div(exact_rows, gold_rows), 4),
        "fields": fields,
        "tolerance_abs": TOL,
    }


def table(title: str, metrics: dict[str, dict]) -> list[str]:
    lines = [f"### {title}", ""]
    lines.append(
        "| Gruppe | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Zeilen-P | Zeilen-R | Zeilen-F1 | Coverage (Zellen) | Exakt |"
    )
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, value in metrics.items():
        lines.append(
            f"| {name} | {value['gold_rows']} | {value['gold_cells']} | "
            f"{value['cell_precision']:.3f} | {value['cell_recall']:.3f} | {value['cell_f1']:.3f} | "
            f"{value['row_precision']:.3f} | {value['row_recall']:.3f} | {value['row_f1']:.3f} | "
            f"{value['cell_coverage']:.3f} | {value['exact_rows']}/{value['gold_rows']} |"
        )
    lines.append("")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    run_dir = ROOT / "runs" / args.run_id
    records = read_jsonl(run_dir / "records.jsonl")
    rows = read_jsonl(run_dir / "predictions.jsonl")
    latest: dict[str, dict] = {}
    for row in rows:
        if row.get("model") == args.model:
            latest[row["record_id"]] = row
    # Alle Goldzeilen bleiben in der Auswertung. Eine Zeile ohne Vorhersage
    # zaehlt als Fehlzeile und drueckt den Recall; sie darf nicht stillschweigend
    # aus dem Nenner fallen.

    overall = {"gesamt": score(records, latest)}
    by_split = {
        split: score(
            [r for r in records if r["document"]["split"] == split], latest
        )
        for split in ("train", "dev", "test")
        if any(r["document"]["split"] == split for r in records)
    }
    by_dataset = {
        dataset: score([r for r in records if r["dataset"] == dataset], latest)
        for dataset in ("clean_gold", "challenge_set")
        if any(r["dataset"] == dataset for r in records)
    }
    # Pro Studie: bei 25 Studien kann eine schwierige Studie die Gesamtmetrik
    # stark ziehen. Die Aufschluesselung steht nur im Bericht, nicht in jeder
    # Kennzahl, damit metrics.json lesbar bleibt.
    by_study: dict[str, dict] = {}
    for study in sorted({r["provenance"]["study_id"] for r in records}):
        sub = [r for r in records if r["provenance"]["study_id"] == study]
        value = score(sub, latest)
        by_study[study] = {
            "split": sub[0]["document"]["split"],
            "gold_rows": value["gold_rows"],
            "gold_cells": value["gold_cells"],
            "exact_rows": value["exact_rows"],
            "cell_precision": value["cell_precision"],
            "cell_recall": value["cell_recall"],
            "cell_f1": value["cell_f1"],
        }

    config_path = run_dir / "run_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    fehlend = overall["gesamt"]["records_ohne_vorhersage"]
    gateway = sum(1 for row in latest.values() if row.get("http_status") != 200)
    verwertbar = sum(
        1 for row in latest.values() if (row.get("predicted") or {}).get("cells")
    )
    result = {"abdeckung": {"ohne_aufruf": fehlend, "gateway_fehler": gateway, "verwertbar": verwertbar},
    
        "run_id": args.run_id,
        "model": args.model,
        "prompt_version": config.get("prompt", {}).get("version", ""),
        "git_head": config.get("git", {}).get("head", ""),
        "dataset_version": config.get("dataset", {}).get("version", ""),
        "gesamt": overall["gesamt"],
        "splits": by_split,
        "datasets": by_dataset,
        "studien": by_study,
    }
    (run_dir / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    head = config.get("git", {}).get("head", "")
    lines = [
        f"# Benchmark-v2-Lauf {args.run_id}",
        "",
        f"- Modell: `{config.get('model', {}).get('id', args.model)}` (Gateway TUDaGPT)",
        f"- Prompt-Version: `{result['prompt_version']}`",
        f"- Datensatz: benchmark_v2 {result['dataset_version']}",
        f"- Commit: `{head}`",
        f"- Zeichenlimit im Prompt: {config.get('prompt', {}).get('character_limit')}",
        f"- Ausgewertete Zeilen: {overall['gesamt']['gold_rows']}",
        "",
        "Zelltreffer verlangen den exakten Wert (Toleranz 1e-6 absolut). Eine Zeile ist",
        "exakt, wenn alle Goldzellen getroffen sind und keine zusaetzliche Zelle",
        "vorhergesagt wurde. Coverage zaehlt Goldzellen mit irgendeiner Vorhersage am",
        "selben Feld und Arm, unabhaengig vom Wert.",
        "",
    ]
    lines.extend(table("Gesamt", overall))
    lines.extend(table("Je Split", by_split))
    lines.extend(table("Je Datensatz", by_dataset))
    lines.append("### Je Studie")
    lines.append("")
    lines.append("| Studie | Split | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Exakt |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for study, value in sorted(
        by_study.items(), key=lambda item: (-item[1]["gold_rows"], item[0])
    ):
        lines.append(
            f"| {study} | {value['split']} | {value['gold_rows']} | {value['gold_cells']} | "
            f"{value['cell_precision']:.3f} | {value['cell_recall']:.3f} | "
            f"{value['cell_f1']:.3f} | {value['exact_rows']}/{value['gold_rows']} |"
        )
    lines.append("")
    lines.append("### Abdeckung des Laufs")
    lines.append("")
    lines.append(f"- Verwertbare Antworten: {verwertbar}")
    lines.append(f"- Gateway-Fehlzeilen (kein HTTP 200): {gateway}")
    lines.append(f"- Goldzeilen ohne Aufruf: {fehlend}")
    if gateway or fehlend:
        lines.append("")
        lines.append(
            "**Achtung: Der Lauf ist unvollstaendig.** Fehlende Zeilen zaehlen als "
            "Fehlzeile; Recall und Zeilen-Recall sind dadurch nach unten verzerrt."
        )
    lines.append("")
    fehler = defaultdict(int)
    for row in latest.values():
        fehler[row.get("fehlerklasse") or "ok"] += 1
    lines.append("### Fehlerklassen")
    lines.append("")
    for name, count in sorted(fehler.items(), key=lambda item: -item[1]):
        lines.append(f"- `{name}`: {count}")
    lines.append("")
    (run_dir / "auswertung.md").write_text("\n".join(lines), encoding="utf-8")

    for name, value in overall["gesamt"].items():
        if name == "fields":
            continue
        print(f"{name}: {value}")
    for split, value in by_split.items():
        print(
            f"{split}: Zell-P {value['cell_precision']:.3f} Zell-R {value['cell_recall']:.3f} "
            f"Zeilen-R {value['row_recall']:.3f} exakt {value['exact_rows']}/{value['gold_rows']}"
        )
    print(f"geschrieben: {run_dir / 'metrics.json'} und {run_dir / 'auswertung.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
