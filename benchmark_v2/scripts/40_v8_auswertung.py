"""Schritt 40: v7 gegen v8 auswerten (setzt den Lauf aus Schritt 41 voraus).

Liest den Lauf aus Schritt 41 und vergleicht die beiden Arme (Kontrolle gegen Variante).
Berechnet TP/FP/FN, Precision, Recall, F1 gesamt und je Feld, dazu die
Label-Verifikation: ist `source.row_label` woertlicher Teilstring des
Quelldokuments? Leere Labels zaehlen getrennt, nicht als Treffer.

Keine Modellaufrufe, keine Aenderung an Gold oder Scorer.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
TOL = 1e-6


def read_jsonl(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def normiere(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def bewerte(records: list[dict], preds: dict[str, dict]) -> dict:
    per_field: dict[str, dict[str, int]] = defaultdict(lambda: {"gold": 0, "pred": 0, "tp": 0})
    tp = fp = fn = 0
    for rec in records:
        gold = [(c["field"], float(c["value"])) for c in rec["gold"]["cells"]]
        p = [
            (c["field"], float(c["value"]))
            for c in ((preds.get(rec["record_id"]) or {}).get("predicted") or {}).get("cells", [])
            if c.get("field") and c.get("value") is not None
        ]
        used: set[int] = set()
        for feld, wert in gold:
            per_field[feld]["gold"] += 1
            kand = [(abs(pw - wert), i) for i, (pf, pw) in enumerate(p) if i not in used and pf == feld]
            if kand:
                d, i = min(kand)
                if d <= TOL:
                    used.add(i)
                    tp += 1
                    per_field[feld]["tp"] += 1
        for feld, _ in p:
            per_field[feld]["pred"] += 1
        fp += len(p) - len(used)
        fn += len(gold) - len(used)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec_ = tp / (tp + fn) if tp + fn else 0.0
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(prec, 4), "recall": round(rec_, 4),
        "f1": round(2 * prec * rec_ / (prec + rec_) if prec + rec_ else 0.0, 4),
        "per_field": {
            f: {
                "gold": v["gold"], "pred": v["pred"], "tp": v["tp"],
                "precision": round(v["tp"] / v["pred"], 4) if v["pred"] else 0.0,
                "recall": round(v["tp"] / v["gold"], 4) if v["gold"] else 0.0,
            }
            for f, v in sorted(per_field.items())
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--antworten", default=str(ROOT / "experiments" / "v8" / "run_190" / "antworten.jsonl"))
    parser.add_argument("--basis-arm", default="v7")
    parser.add_argument("--variante-arm", default="v8")
    args = parser.parse_args()

    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(snap / "records.jsonl")
    alle = read_jsonl(Path(args.antworten))
    basis = {r["record_id"]: r for r in alle if r.get("arm") == args.basis_arm}
    v8_rows = [r for r in alle if r.get("arm") == args.variante_arm]

    if not v8_rows or not basis:
        print(
            f"ABBRUCH: nur {len(basis)} Zeilen {args.basis_arm} und {len(v8_rows)} Zeilen "
            f"{args.variante_arm} in {args.antworten} - Lauf noch nicht fertig?"
        )
        return 2

    v8 = {r["record_id"]: r for r in v8_rows}
    ids = sorted(set(basis) & set(v8))
    teil = [r for r in records if r["record_id"] in ids]

    ergebnis_v6 = bewerte(teil, basis)
    ergebnis_v8 = bewerte(teil, v8)

    # Label-Verifikation
    text_cache: dict[str, str] = {}
    labels = Counter()
    label_details = []
    for rid in ids:
        rec = next(r for r in teil if r["record_id"] == rid)
        pfad = REPO / (rec.get("document", {}).get("path") or "")
        if pfad.is_file() and rid not in text_cache:
            text_cache[rid] = normiere(pfad.read_text(encoding="utf-8", errors="ignore"))
        text = text_cache.get(rid, "")
        roh = v8[rid].get("content") or ""
        try:
            quelle = (json.loads(roh) or {}).get("source") or {}
        except json.JSONDecodeError:
            quelle = {}
        label = (quelle.get("row_label") or "").strip()
        if not label:
            labels["leer"] += 1
        elif normiere(label) and normiere(label) in text:
            labels["woertlich"] += 1
        else:
            labels["nicht_belegt"] += 1
        label_details.append(
            {"record_id": rid, "row_label": label, "status": (
                "leer" if not label else ("woertlich" if normiere(label) in text else "nicht_belegt")
            )}
        )

    # Gewonnene und verlorene Zellen gegenueber v6
    gewonnen, verloren = [], []
    for rid in ids:
        def zellen(zeile: dict) -> set[tuple[str, float]]:
            return {
                (c["field"], round(float(c["value"]), 6))
                for c in ((zeile.get("predicted") or {}).get("cells") or [])
                if c.get("field") and c.get("value") is not None
            }
        a, b = zellen(basis.get(rid, {})), zellen(v8.get(rid, {}))
        for feld, wert in sorted(b - a):
            gewonnen.append({"record_id": rid, "feld": feld, "wert": wert})
        for feld, wert in sorted(a - b):
            verloren.append({"record_id": rid, "feld": feld, "wert": wert})

    bericht = {
        "quelle": args.antworten,
        "basis_arm": args.basis_arm,
        "variante_arm": args.variante_arm,
        "snapshot_id": args.snapshot_id,
        "records_verglichen": len(ids),
        "basis": ergebnis_v6,
        "variante": ergebnis_v8,
        "delta": {
            "tp": ergebnis_v8["tp"] - ergebnis_v6["tp"],
            "fp": ergebnis_v8["fp"] - ergebnis_v6["fp"],
            "fn": ergebnis_v8["fn"] - ergebnis_v6["fn"],
            "precision": round(ergebnis_v8["precision"] - ergebnis_v6["precision"], 4),
            "recall": round(ergebnis_v8["recall"] - ergebnis_v6["recall"], 4),
            "f1": round(ergebnis_v8["f1"] - ergebnis_v6["f1"], 4),
        },
        "labels": dict(labels),
        "label_details": label_details,
        "gewonnene_zellen": gewonnen,
        "verlorene_zellen": verloren,
    }
    out = ROOT / "audits" / "goldluecken_20261205"
    (out / "v8_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    md = [
        f"# {args.variante_arm} gegen {args.basis_arm} — Auswertung",
        "",
        f"Quelle `{Path(args.antworten).name}`, {len(ids)} Records mit Zeile in beiden Armen.",
        "",
        f"| Kennzahl | {args.basis_arm} | {args.variante_arm} | Delta |",
        "| --- | ---: | ---: | ---: |",
        f"| TP | {ergebnis_v6['tp']} | {ergebnis_v8['tp']} | {bericht['delta']['tp']:+d} |",
        f"| FP | {ergebnis_v6['fp']} | {ergebnis_v8['fp']} | {bericht['delta']['fp']:+d} |",
        f"| FN | {ergebnis_v6['fn']} | {ergebnis_v8['fn']} | {bericht['delta']['fn']:+d} |",
        f"| Precision | {ergebnis_v6['precision']:.4f} | {ergebnis_v8['precision']:.4f} | {bericht['delta']['precision']:+.4f} |",
        f"| Recall | {ergebnis_v6['recall']:.4f} | {ergebnis_v8['recall']:.4f} | {bericht['delta']['recall']:+.4f} |",
        f"| F1 | {ergebnis_v6['f1']:.4f} | {ergebnis_v8['f1']:.4f} | {bericht['delta']['f1']:+.4f} |",
        "",
        "## Label-Verifikation (v8)",
        "",
        "| Status | Records |",
        "| --- | ---: |",
        *[f"| {k} | {v} |" for k, v in sorted(labels.items())],
        "",
        f"Zellen gegenueber {args.basis_arm} gewonnen: {len(gewonnen)}, verloren: {len(verloren)}.",
        "",
        "## Je Feld",
        "",
        f"| Feld | Gold | {args.basis_arm} P | {args.variante_arm} P | {args.basis_arm} R | {args.variante_arm} R |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for feld in sorted(set(ergebnis_v6["per_field"]) | set(ergebnis_v8["per_field"])):
        a = ergebnis_v6["per_field"].get(feld, {})
        b = ergebnis_v8["per_field"].get(feld, {})
        md.append(
            f"| `{feld}` | {b.get('gold', a.get('gold', 0))} | {a.get('precision', 0):.3f} "
            f"| {b.get('precision', 0):.3f} | {a.get('recall', 0):.3f} | {b.get('recall', 0):.3f} |"
        )
    md += [
        "",
        "## Grenzen",
        "",
        "- Label „woertlich“ heisst: der Text steht so im Dokument. Es heisst nicht, dass es",
        "  die richtige Zeile fuer diesen Record ist.",
        "- Vergleich nur auf den Records, die in beiden Laeufen eine Zeile haben.",
        "- Keine Aussage ueber semantische Korrektheit; dafuer braucht es die Adjudikation.",
        "",
    ]
    (out / "v8_auswertung.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(
        f"Records {len(ids)} | {args.basis_arm} F1 {ergebnis_v6['f1']:.4f} -> "
        f"{args.variante_arm} F1 {ergebnis_v8['f1']:.4f} | "
        f"TP {ergebnis_v6['tp']}->{ergebnis_v8['tp']} FP {ergebnis_v6['fp']}->{ergebnis_v8['fp']}"
    )
    print("Labels:", dict(labels), "| gewonnen", len(gewonnen), "| verloren", len(verloren))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
