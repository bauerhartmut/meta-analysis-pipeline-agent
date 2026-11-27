#!/usr/bin/env python3
"""Bewertet den GLM-Lauf auf dem 5-Studien-Testset mit dem Harness-Scorer.

Scorer: ``evaluate_extended.evaluate_numeric`` (Feld und Arm, exakter Wert,
1:1-Verbrauch, Toleranz 1e-6) — unverändert.

Zusätzlich je Goldzelle ohne Treffer eine Fehlerklasse:

* ``c_parser_oder_fenster`` — der Goldwert steht nicht im Prompt (Parser hat
  ihn verschluckt oder das 45.000-Zeichen-Fenster schneidet ihn ab),
* ``a_falscher_wert`` — das Modell nennt Feld und Arm, aber einen anderen Wert,
* ``a_falsche_bindung`` — der Goldwert kommt in der Antwort vor, aber unter
  anderem Feld oder Arm,
* ``b_keine_zelle`` — das Modell sagt zu diesem Feld/Arm nichts.

Die Klassen sind eine Lesehilfe aus Zellvergleich, kein Beweis über die
Ursache im Modell. Ausgabe: ``ergebnis.json`` plus Tabelle auf stdout.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
sys.path.insert(0, str(BENCH))

from evaluate_extended import evaluate_numeric  # noqa: E402

TESTSET = HERE / "testset_ctgov_5.jsonl"
DEFAULT_PRED = HERE / "glm_predictions.jsonl"
OUT = HERE / "ergebnis.json"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def klassifiziere(record: dict[str, Any], row: dict[str, Any]) -> list[dict[str, Any]]:
    gold = [(c["field"], c["arm"], float(c["value"])) for c in record["gold"]["cells"]]
    pred = [(c["field"], c["arm"], float(c["value"])) for c in (row.get("predicted") or {}).get("cells", [])]
    used: set[int] = set()
    matched: set[int] = set()
    for index, (field, arm, value) in enumerate(gold):
        hit = next(
            (j for j, (pf, pa, pv) in enumerate(pred)
             if j not in used and pf == field and pa == arm and abs(pv - value) <= 1e-6),
            None,
        )
        if hit is not None:
            used.add(hit)
            matched.add(index)
    doc_text = ""
    doc_path = REPO / record["document"]["path"]
    if doc_path.exists():
        doc_text = doc_path.read_text(encoding="utf-8", errors="replace")
    gold_im_prompt = row.get("gold_im_prompt") or {}
    zellen = []
    for index, (field, arm, value) in enumerate(gold):
        if index in matched:
            continue
        if not gold_im_prompt.get(field, True):
            klasse = "c_parser_oder_fenster"
        elif any(pf == field and pa == arm for pf, pa, _ in pred):
            klasse = "a_falscher_wert"
        elif any(abs(pv - value) <= 1e-6 for _, _, pv in pred):
            klasse = "a_falsche_bindung"
        else:
            klasse = "b_keine_zelle"
        zellen.append({"field": field, "arm": arm, "gold": value, "klasse": klasse})
    falsch = []
    for j, (field, arm, value) in enumerate(pred):
        if j in used:
            continue
        text = f"{value:g}"
        falsch.append({
            "field": field,
            "arm": arm,
            "value": value,
            "wert_im_dokument": text in doc_text or text.replace(".", ",") in doc_text,
        })
    return zellen, falsch


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, default=DEFAULT_PRED)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    records = read_jsonl(TESTSET)
    rows: dict[str, dict[str, Any]] = {}
    for row in read_jsonl(args.predictions):
        rows[str(row.get("record_id"))] = row
    predictions = {
        record["record_id"]: {"predicted": row.get("predicted") or {}}
        for record in records
        if (row := rows.get(record["record_id"])) and row.get("http_status") == 200
    }

    gesamt = evaluate_numeric(records, predictions)
    je_record = []
    for record in records:
        record_id = record["record_id"]
        row = rows.get(record_id) or {}
        einzeln = evaluate_numeric([record], {record_id: predictions[record_id]} if record_id in predictions else {})
        fn_klassen, fp_zellen = klassifiziere(record, row)
        je_record.append({
            "record_id": record_id,
            "pmcid": record["document"]["id"],
            "outcome_typ": record["context"]["outcome_type"],
            "goldzellen": einzeln["gold_cells"],
            "zellen": einzeln["predicted_cells"],
            "tp": einzeln["matched_cells"],
            "fp": einzeln["predicted_cells"] - einzeln["matched_cells"],
            "fn": einzeln["gold_cells"] - einzeln["matched_cells"],
            "f1": einzeln["cell_f1"],
            "http_status": row.get("http_status"),
            "finish_reason": row.get("finish_reason"),
            "parse_error": row.get("parse_error", ""),
            "prompt_chars": row.get("prompt_chars"),
            "prompt_limited": row.get("prompt_limited"),
            "prompt_tokens": row.get("prompt_tokens"),
            "completion_tokens": row.get("completion_tokens"),
            "gold_im_prompt": row.get("gold_im_prompt"),
            "fn_klassen": fn_klassen,
            "fp_zellen": fp_zellen,
        })

    gesamt_fn = [k for r in je_record for k in r["fn_klassen"]]
    ergebnis = {
        "modell": next((row.get("model_id") for row in rows.values() if row.get("model_id")), ""),
        "prompt_version": next((row.get("prompt_version") for row in rows.values() if row.get("prompt_version")), ""),
        "max_tokens": next((row.get("max_tokens") for row in rows.values() if row.get("max_tokens")), None),
        "kosten": {
            "prompt_tokens": sum(int(r.get("prompt_tokens") or 0) for r in je_record),
            "completion_tokens": sum(int(r.get("completion_tokens") or 0) for r in je_record),
            "records_mit_antwort": sum(1 for r in je_record if r["http_status"] == 200),
        },
        "metriken": {
            "goldzellen": gesamt["gold_cells"],
            "zellen": gesamt["predicted_cells"],
            "tp": gesamt["matched_cells"],
            "fp": gesamt["predicted_cells"] - gesamt["matched_cells"],
            "fn": gesamt["gold_cells"] - gesamt["matched_cells"],
            "precision": gesamt["cell_precision"],
            "recall": gesamt["cell_recall"],
            "f1": gesamt["cell_f1"],
            "record_exact": gesamt["record_exact"],
            "records": gesamt["records"],
            "arm_swap_records": gesamt["arm_swap_records"],
        },
        "fn_nach_klasse": {
            klasse: sum(1 for k in gesamt_fn if k["klasse"] == klasse)
            for klasse in ("c_parser_oder_fenster", "a_falscher_wert", "a_falsche_bindung", "b_keine_zelle")
        },
        "felder": gesamt["fields"],
        "records": je_record,
    }
    args.out.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    m = ergebnis["metriken"]
    print(f"Modell: {ergebnis['modell']}  Prompt: {ergebnis['prompt_version']}  max_tokens: {ergebnis['max_tokens']}")
    print(f"Gold {m['goldzellen']} | Zellen {m['zellen']} | TP {m['tp']} | FP {m['fp']} | FN {m['fn']}")
    print(f"Precision {m['precision']:.4f} | Recall {m['recall']:.4f} | F1 {m['f1']:.4f} | exakt {m['record_exact']}/{m['records']}")
    print(f"FN-Klassen: {ergebnis['fn_nach_klasse']}")
    print(f"Kosten: {ergebnis['kosten']}")
    print()
    print(f"{'Record':<22}{'Typ':<11}{'Gold':>5}{'Zell':>5}{'TP':>4}{'FP':>4}{'FN':>4}{'F1':>7}  Status")
    for r in je_record:
        status = r["finish_reason"] or r["parse_error"] or ""
        print(f"{r['record_id']:<22}{r['outcome_typ']:<11}{r['goldzellen']:>5}{r['zellen']:>5}"
              f"{r['tp']:>4}{r['fp']:>4}{r['fn']:>4}{r['f1']:>7.2f}  {status}")
    print(f"\ngeschrieben: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
