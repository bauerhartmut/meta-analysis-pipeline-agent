"""Dokumentengetrennte Referenzmessung B6 (Dev 379, unveraenderte Pipeline).

Liest nur: Records-JSONL (Gold), resolution.json des B6g-Laufs (entschiedene Zellen).
Keine Modellaufrufe, kein Netz, keine Gold-/Matching-/Metrikveraenderung.
Matching-Regel identisch zu Phase B: Feld inklusive Arm plus Wert, Toleranz 1e-6.

Schreibt: data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json + bericht.md

    PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_dokumentreferenz.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.evaluation import (  # noqa: E402
    TOLERANCE,
    assert_holdout_clearance,
    cell_key,
    load_jsonl,
    zahl,
)
from research_agent.harness_v4.cli import _select  # noqa: E402

RECORDS = "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
RESOLUTION = Path("data/harness_v4/phaseB_b6g_dokreferenz_input_placeholder")
RESOLUTION_FILE = Path("data/harness_v4/phaseB_b6g_dev379/resolution.json")
OUT_DIR = Path("data/harness_v4/phaseB_b6g_dokreferenz")


def _same(left: float, right: float) -> bool:
    return abs(left - right) <= max(TOLERANCE, abs(right) * TOLERANCE)


def main() -> int:
    assert_holdout_clearance("dev", False)
    records = load_jsonl(RECORDS)
    chosen = _select(records, "dev", None)
    by_id = {str(r.get("record_id") or ""): r for r in chosen}

    payload = json.loads(RESOLUTION_FILE.read_text(encoding="utf-8"))
    runs = payload.get("runs", [])

    # Gold je Dokument sammeln
    per_doc: dict[str, dict] = defaultdict(
        lambda: {"records": set(), "gold": 0, "tp": 0, "fp": 0, "resolved": 0}
    )
    total_tp = total_fp = total_fn = 0

    for run in runs:
        rid = str(run.get("record_id") or "")
        doc = str(run.get("document_id") or "")
        rec = by_id.get(rid)
        if rec is None:
            continue
        per_doc[doc]["records"].add(rid)
        gold_cells = []
        for cell in (rec.get("gold") or {}).get("cells") or []:
            v = zahl(cell.get("value"))
            if v is None:
                continue
            gold_cells.append({"field": str(cell.get("field") or ""), "value": v})
        per_doc[doc]["gold"] += len(gold_cells)

        resolved = []
        for _field, cell in (run.get("cells") or {}).items():
            if cell.get("status") == "resolved" and cell.get("value") is not None:
                v = zahl(cell.get("value"))
                if v is None:
                    continue
                resolved.append({"field": str(cell.get("field") or ""), "value": v})
        per_doc[doc]["resolved"] += len(resolved)

        used = [False] * len(resolved)
        tp = 0
        for gold in gold_cells:
            key = cell_key(gold)
            hit = None
            for idx, cell in enumerate(resolved):
                if used[idx]:
                    continue
                if cell_key({"field": cell["field"]}) != key:
                    continue
                if _same(float(cell["value"]), float(gold["value"])):
                    hit = idx
                    break
            if hit is not None:
                used[hit] = True
                tp += 1
        fp = sum(1 for u in used if not u)
        fn = len(gold_cells) - tp
        per_doc[doc]["tp"] += tp
        per_doc[doc]["fp"] += fp
        total_tp += tp
        total_fp += fp
        total_fn += fn

    rows = []
    for doc, d in sorted(per_doc.items()):
        tp, fp, gold = d["tp"], d["fp"], d["gold"]
        fn = gold - tp
        prec = tp / (tp + fp) if (tp + fp) else None
        rec = tp / (tp + fn) if (tp + fn) else None
        f1 = (
            2 * prec * rec / (prec + rec)
            if prec is not None and rec is not None and (prec + rec)
            else None
        )
        rows.append(
            {
                "document_id": doc,
                "records": len(d["records"]),
                "gold_cells": gold,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "resolved": d["resolved"],
                "precision": round(prec, 6) if prec is not None else None,
                "recall": round(rec, 6) if rec is not None else None,
                "f1": round(f1, 6) if f1 is not None else None,
            }
        )

    rows.sort(key=lambda r: (-r["gold_cells"], r["document_id"]))
    recalls = sorted([r["recall"] for r in rows if r["recall"] is not None])
    precs = [r["precision"] for r in rows if r["precision"] is not None]
    docs_with_hit = sum(1 for r in rows if r["tp"] > 0)
    docs_zero = [r["document_id"] for r in rows if r["tp"] == 0]

    def _median(vals):
        if not vals:
            return None
        n = len(vals)
        mid = n // 2
        if n % 2:
            return vals[mid]
        return (vals[mid - 1] + vals[mid]) / 2

    gprec = total_tp / (total_tp + total_fp) if (total_tp + total_fp) else None
    grec = total_tp / (total_tp + total_fn) if (total_tp + total_fn) else None
    gf1 = (
        2 * gprec * grec / (gprec + grec)
        if gprec is not None and grec is not None and (gprec + grec)
        else None
    )

    # Konzentration: Top-Dokumente nach Gold
    top2_gold = sum(r["gold_cells"] for r in rows[:2])
    top11_gold = sum(r["gold_cells"] for r in rows[:11])
    top2_tp = sum(r["tp"] for r in sorted(rows, key=lambda r: -r["tp"])[:2])

    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "basis": "B6g unveraendert, Dev 379, 67 Dokumente, 1471 Goldzellen",
        "records_file": RECORDS,
        "resolution_file": str(RESOLUTION_FILE),
        "global": {
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
            "precision": round(gprec, 6) if gprec is not None else None,
            "recall": round(grec, 6) if grec is not None else None,
            "f1": round(gf1, 6) if gf1 is not None else None,
        },
        "documents": len(rows),
        "docs_with_hit": docs_with_hit,
        "docs_without_hit": len(docs_zero),
        "docs_without_hit_ids": sorted(docs_zero),
        "median_doc_recall": round(_median(recalls), 6) if recalls else None,
        "mean_doc_precision_resolved": (
            round(sum(p for p in precs) / len(precs), 6) if precs else None
        ),
        "top2_gold_share": round(top2_gold / 1471, 4),
        "top11_gold_share": round(top11_gold / 1471, 4),
        "per_document": rows,
        "regel_fuer_experimente": (
            "Kuenftige Hypothesen nur im gepaarten Dokumentvergleich werten: "
            "gleiche Dokumente, gleiche Zellregel, Differenz je Dokument berichten; "
            "keine Pool-Kennzahl ohne Dokumentstreuung."
        ),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "dokumentreferenz.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        "# Dokumentengetrennte Referenzmessung B6 (Dev 379)",
        "",
        f"Stand: {datetime.now().strftime('%d.%m.%Y')} · Basis B6g unveraendert · "
        f"{len(rows)} Dokumente, 379 Records, 1471 Goldzellen.",
        "Regel: Feld inklusive Arm plus Wert, Toleranz 1e-6. Nur lesend auf "
        "`yun699_volltext_v2.jsonl` und `phaseB_b6g_dev379/resolution.json`.",
        "",
        "## Global (Kontrolle)",
        "",
        f"TP {total_tp}, FP {total_fp}, FN {total_fn} · "
        f"Precision {gprec:.4f} · Recall {grec:.4f} · F1 {gf1:.4f}."
        .replace(".", ","),
        "",
        f"Dokumente mit mindestens einem Treffer: {docs_with_hit}/67; "
        f"ohne Treffer: {len(docs_zero)} ({', '.join(sorted(docs_zero))}).",
        "",
        f"Median Dokument-Recall: {_median(recalls):.4f}. "
        f"Top-2 Goldanteil: {top2_gold}/1471, Top-11: {top11_gold}/1471."
        .replace(".", ","),
        "",
        "## Je Dokument (nach Gold absteigend)",
        "",
        "| Dokument | Records | Gold | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        def f(v):
            return "—" if v is None else f"{v:.4f}".replace(".", ",")
        lines.append(
            f"| `{r['document_id']}` | {r['records']} | {r['gold_cells']} | "
            f"{r['tp']} | {r['fp']} | {r['fn']} | {f(r['precision'])} | "
            f"{f(r['recall'])} | {f(r['f1'])} |"
        )
    lines += [
        "",
        "## Bindung an Phase-III-Regel",
        "",
        "- Jede kuenftige Hypothese (hoechstens drei Ursachen je Runde) wird "
        "gepaart je Dokument gegen diese Referenz gemessen.",
        "- Erfolg nur bei gepaarter Verbesserung auf denselben 67 Dokumenten, "
        "nicht bei reiner Pool-F1-Kosmetik.",
        "- P2 (Tabellen-Kopfpfad) nur dann pruefen, wenn vorab ein Beispiel "
        "belegt, dass Kopfpfad-Information final durch die Resolution kommt.",
        "",
        "## Reproduktion",
        "",
        "```bash",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_dokumentreferenz.py",
        "```",
        "",
    ]
    (OUT_DIR / "bericht.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary["global"], ensure_ascii=False))
    print(f"geschrieben: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
