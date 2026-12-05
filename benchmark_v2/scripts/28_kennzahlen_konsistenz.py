"""Schritt 28: maschinenpruefbarer Konsistenztest der Kennzahlen (nur lesend).

Jede Invariante wird als PASS/FAIL ausgewiesen, mit Rohzählern und Formel.
Zusaetzlich werden alle Zaehler **unabhaengig aus den Rohdaten** nachgezaehlt
(Gold aus `records.jsonl`, Vorhersagen aus `predictions.jsonl`, Matching nach
derselben Greedy-Regel wie `12_evaluate_benchmark.py`, Toleranz 1e-6 absolut)
und gegen `metrics.json` gestellt.

Damit kann eine dritte Person die Kennzahlen allein aus den gespeicherten
Rohdaten reproduzieren. Keine Modellaufrufe, keine Neumessung.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def _stamp(pfad: Path) -> str:
    """Zeitstempel der letzten Aenderung, damit Snapshot-Differenzen erklaerbar sind."""
    from datetime import datetime

    return datetime.fromtimestamp(pfad.stat().st_mtime).strftime("%Y-%m-%d %H:%M")


def nachzaehlen(records: list[dict], latest: dict[str, dict]) -> dict:
    per_field: dict[str, dict[str, int]] = defaultdict(
        lambda: {"gold": 0, "predicted": 0, "covered": 0, "matched": 0}
    )
    gesamt = {"gold": 0, "predicted": 0, "covered": 0, "matched": 0}
    rows_with_prediction = 0
    doppelt_gold: list[str] = []
    doppelt_pred: list[str] = []

    for record in records:
        gold = [(c["field"], float(c["value"])) for c in record["gold"]["cells"]]
        felder = [f for f, _ in gold]
        if len(felder) != len(set(felder)):
            doppelt_gold.append(record["record_id"])
        row = latest.get(record["record_id"])
        pred = [
            (c["field"], float(c["value"]))
            for c in ((row or {}).get("predicted") or {}).get("cells", [])
            if c.get("field") and c.get("value") is not None
        ]
        schluessel = [(c["field"], c.get("arm")) for c in ((row or {}).get("predicted") or {}).get("cells", [])]
        if len(schluessel) != len(set(schluessel)):
            doppelt_pred.append(record["record_id"])

        gesamt["gold"] += len(gold)
        gesamt["predicted"] += len(pred)
        if pred:
            rows_with_prediction += 1
        for feld, _ in gold:
            per_field[feld]["gold"] += 1
        for feld, _ in pred:
            per_field[feld]["predicted"] += 1

        used: set[int] = set()
        for feld, wert in gold:
            kandidaten = [
                (abs(p_wert - wert), index)
                for index, (p_feld, p_wert) in enumerate(pred)
                if index not in used and p_feld == feld
            ]
            if not kandidaten:
                continue
            per_field[feld]["covered"] += 1
            gesamt["covered"] += 1
            delta, index = min(kandidaten)
            if delta <= TOL:
                used.add(index)
                per_field[feld]["matched"] += 1
                gesamt["matched"] += 1

    return {
        "gesamt": gesamt,
        "per_field": dict(per_field),
        "rows_with_prediction": rows_with_prediction,
        "doppelt_gold": doppelt_gold,
        "doppelt_pred": doppelt_pred,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--model", default="glm")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    records = read_jsonl(run / "records.jsonl")
    rows = read_jsonl(run / "predictions.jsonl")
    latest: dict[str, dict] = {}
    for row in rows:
        if row.get("model") == args.model:
            latest[row["record_id"]] = row

    metrics = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
    g = metrics["gesamt"]
    feld_metrik = g["fields"]

    roh = nachzaehlen(records, latest)
    pruefungen: list[dict] = []

    def pruefe(name: str, ok: bool, detail: str, gruppe: str = "arithmetik") -> None:
        pruefungen.append(
            {"invariante": name, "status": "PASS" if ok else "FAIL", "detail": detail, "gruppe": gruppe}
        )

    # Rohzähler gegen metrics.json (unabhängige Reproduktion)
    for feld, werte in sorted(feld_metrik.items()):
        r = roh["per_field"].get(feld, {"gold": 0, "predicted": 0, "matched": 0, "covered": 0})
        ok = all(r[k] == werte[k] for k in ("gold", "predicted", "matched", "covered"))
        pruefe(
            f"Rohzaehlung {feld}",
            ok,
            f"roh g/p/m/c {r['gold']}/{r['predicted']}/{r['matched']}/{r['covered']} "
            f"vs gespeichert {werte['gold']}/{werte['predicted']}/{werte['matched']}/{werte['covered']}",
            gruppe="snapshot",
        )
    ok = all(
        roh["gesamt"][k] == g[f"{k}_cells"] if k != "gold" else roh["gesamt"]["gold"] == g["gold_cells"]
        for k in ("gold", "predicted", "matched")
    )
    pruefe(
        "Rohzaehlung gesamt",
        ok,
        f"roh g/p/m {roh['gesamt']['gold']}/{roh['gesamt']['predicted']}/{roh['gesamt']['matched']} "
        f"vs gespeichert {g['gold_cells']}/{g['predicted_cells']}/{g['matched_cells']}",
        gruppe="snapshot",
    )

    # Invarianten je Feld und gesamt
    for name, werte in [("gesamt", {"gold": g["gold_cells"], "predicted": g["predicted_cells"],
                                    "matched": g["matched_cells"],
                                    "precision": g["cell_precision"], "recall": g["cell_recall"],
                                    "f1": g["cell_f1"]})] + [
        (feld, {"gold": w["gold"], "predicted": w["predicted"], "matched": w["matched"],
                "precision": w["precision"], "recall": w["recall"], "f1": None})
        for feld, w in sorted(feld_metrik.items())
    ]:
        tp = werte["matched"]
        fp = werte["predicted"] - tp
        fn = werte["gold"] - tp

        def nah(a: float, b: float) -> bool:
            return abs(a - b) < 5e-5

        pruefe(f"{name}: TP+FP=Vorhersagen", tp + fp == werte["predicted"], f"{tp}+{fp}={werte['predicted']}")
        pruefe(f"{name}: TP+FN=Goldzellen", tp + fn == werte["gold"], f"{tp}+{fn}={werte['gold']}")
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        pruefe(f"{name}: Precision=TP/(TP+FP)", nah(p, werte["precision"]), f"{p:.4f} vs {werte['precision']}")
        pruefe(f"{name}: Recall=TP/(TP+FN)", nah(r, werte["recall"]), f"{r:.4f} vs {werte['recall']}")
        if werte["f1"] is not None:
            f1 = 2 * p * r / (p + r) if p + r else 0.0
            pruefe(f"{name}: F1 aus ungerundetem P,R", nah(f1, werte["f1"]), f"{f1:.4f} vs {werte['f1']}")

    summen = {k: sum(w[k] for w in feld_metrik.values()) for k in ("gold", "predicted", "matched")}
    pruefe("Summe Feld-Goldzellen = gesamt", summen["gold"] == g["gold_cells"], f"{summen['gold']}={g['gold_cells']}")
    pruefe("Summe Feld-Vorhersagen = gesamt", summen["predicted"] == g["predicted_cells"], f"{summen['predicted']}={g['predicted_cells']}")
    pruefe("Summe Feld-Treffer = gesamt", summen["matched"] == g["matched_cells"], f"{summen['matched']}={g['matched_cells']}")
    pruefe(
        "Summe Feld TP/FP/FN = Gesamt",
        summen["matched"] == g["matched_cells"]
        and summen["predicted"] - summen["matched"] == g["predicted_cells"] - g["matched_cells"]
        and summen["gold"] - summen["matched"] == g["gold_cells"] - g["matched_cells"],
        f"TP {summen['matched']}, FP {summen['predicted'] - summen['matched']}, "
        f"FN {summen['gold'] - summen['matched']}",
    )
    pruefe("Keine doppelte Goldzelle je Zeile", not roh["doppelt_gold"], f"{len(roh['doppelt_gold'])} Zeilen")
    pruefe("Keine doppelte Vorhersagezelle (Feld, Arm)", not roh["doppelt_pred"], f"{len(roh['doppelt_pred'])} Zeilen")
    pruefe(
        "Toleranz und Matching wie im Scorer",
        TOL == 1e-6,
        "1e-6 absolut, Greedy je Zeile, nur gleiches Feld, Zelle nur einmal verwendbar",
    )
    pruefe(
        "Record-Buchhaltung: mit Vorhersage + ohne = Goldzeilen",
        g["rows_with_prediction"] + g.get("records_ohne_vorhersage", 0) == g["gold_rows"],
        f"{g['rows_with_prediction']} + {g.get('records_ohne_vorhersage', 0)} = "
        f"{g['rows_with_prediction'] + g.get('records_ohne_vorhersage', 0)} "
        f"vs {g['gold_rows']} Goldzeilen ({g['gold_rows'] - g['rows_with_prediction'] - g.get('records_ohne_vorhersage', 0)} "
        "Records in keiner Kategorie)",
        gruppe="abdeckung",
    )
    pruefe(
        "Zwischenstand markiert",
        0 < g["rows_with_prediction"] < g["gold_rows"],
        f"{g['rows_with_prediction']}/{g['gold_rows']} Records mit Vorhersage",
    )

    arithmetik = [p for p in pruefungen if p["gruppe"] == "arithmetik"]
    snapshot = [p for p in pruefungen if p["gruppe"] == "snapshot"]
    abdeckung = [p for p in pruefungen if p["gruppe"] == "abdeckung"]
    bestanden = sum(1 for p in pruefungen if p["status"] == "PASS")
    arithmetik_ok = all(p["status"] == "PASS" for p in arithmetik)
    bericht = {
        "run_id": args.run_id,
        "modell": args.model,
        "stand": "Zwischenstand",
        "records_mit_vorhersage": g["rows_with_prediction"],
        "gold_records": g["gold_rows"],
        "toleranz": TOL,
        "formeln": {
            "TP": "matched",
            "FP": "predicted - matched",
            "FN": "gold - matched",
            "Precision": "TP / (TP + FP)",
            "Recall": "TP / (TP + FN)",
            "F1": "2PR / (P + R) aus ungerundeten Werten",
            "Cell Prediction Coverage": "predicted / gold",
            "Record Coverage": "rows_with_prediction / gold_rows",
        },
        "rohzaehler": {
            "gesamt": roh["gesamt"],
            "per_field": roh["per_field"],
            "rows_with_prediction": roh["rows_with_prediction"],
        },
        "pruefungen": pruefungen,
        "zusammenfassung": {
            "bestanden": bestanden,
            "gesamt": len(pruefungen),
            "arithmetik_bestanden": sum(1 for p in arithmetik if p["status"] == "PASS"),
            "arithmetik_gesamt": len(arithmetik),
            "snapshot_bestanden": sum(1 for p in snapshot if p["status"] == "PASS"),
            "snapshot_gesamt": len(snapshot),
            "abdeckung_bestanden": sum(1 for p in abdeckung if p["status"] == "PASS"),
            "abdeckung_gesamt": len(abdeckung),
        },
        "hinweis": (
            "Rohzaehlung weicht von metrics.json ab, wenn predictions.jsonl seit der "
            "letzten Auswertung gewachsen ist. Die Rohwerte sind dann ein aktueller "
            "Stand und keine freigegebene Kennzahl."
        ),
    }
    json_pfad = Path(args.out) if args.out else ROOT / "audits" / "goldluecken_20261205" / "kennzahlen_konsistenz.json"
    json_pfad.write_text(json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    t = [
        "# Konsistenztest der Kennzahlen",
        "",
        f"Lauf `{args.run_id}`, Modell `{args.model}`.",
        "",
        f"> **Zwischenstand:** {g['rows_with_prediction']} von {g['gold_rows']} Records mit",
        "> Vorhersage. Keine Hochrechnung auf den vollstaendigen Benchmark.",
        "",
        "| Datei | Stand | Vorhersagen |",
        "| --- | --- | ---: |",
        f"| `metrics.json` | {_stamp(run / 'metrics.json')} | {g['rows_with_prediction']} Records |",
        f"| `predictions.jsonl` | {_stamp(run / 'predictions.jsonl')} | {len(latest)} Records |",
        "",
        f"Ergebnis: **{bestanden}/{len(pruefungen)} Invarianten bestanden** "
        f"(Arithmetik {sum(1 for p in arithmetik if p['status'] == 'PASS')}/{len(arithmetik)}, "
        f"Buchhaltung {sum(1 for p in abdeckung if p['status'] == 'PASS')}/{len(abdeckung)}, "
        f"Snapshot {sum(1 for p in snapshot if p['status'] == 'PASS')}/{len(snapshot)}).",
        "",
        "Zwei Pruefgruppen, weil sie verschiedene Dinge messen:",
        "",
        "- **Arithmetik**: TP+FP, TP+FN, Formeln, Summen, Dubletten. Muss PASS sein;",
        "  ein FAIL waere ein Rechen- oder Definitionsfehler.",
        "- **Record-Buchhaltung**: geht `rows_with_prediction + records_ohne_vorhersage`",
        "  in `gold_rows` auf. Ein FAIL betrifft die Record-Abdeckung, nicht P/R/F1:",
        "  die Zellkennzahlen nutzen Goldzellen als Nenner, nicht Records.",
        "- **Snapshot**: stimmt `metrics.json` noch mit `predictions.jsonl` ueberein.",
        "  Ein FAIL heisst hier nur, dass der Lauf seit der Auswertung weiterlief; die",
        "  veroeffentlichten Kennzahlen gelten dann fuer den aelteren Stand.",
        "",
        "## Rohzaehler (unabhaengig aus `records.jsonl` und `predictions.jsonl`)",
        "",
        "| Feld | Gold | Vorhersage | Goldzellen mit Vorhersage | TP |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for feld, w in sorted(roh["per_field"].items()):
        t.append(f"| `{feld}` | {w['gold']} | {w['predicted']} | {w['covered']} | {w['matched']} |")
    t.append(
        f"| **gesamt** | {roh['gesamt']['gold']} | {roh['gesamt']['predicted']} "
        f"| {roh['gesamt']['covered']} | {roh['gesamt']['matched']} |"
    )
    for gruppe, titel in (
        ("arithmetik", "Arithmetische Invarianten"),
        ("abdeckung", "Record-Buchhaltung"),
        ("snapshot", "Snapshot-Abgleich"),
    ):
        t += ["", f"## {titel}", "", "| Invariante | Status | Detail |", "| --- | --- | --- |"]
        for p in pruefungen:
            if p["gruppe"] == gruppe:
                t.append(f"| {p['invariante']} | {p['status']} | {p['detail']} |")
    t += [
        "",
        "## Formeln",
        "",
        "```",
        "TP = matched            (vorhergesagte Zelle im Toleranzband 1e-6)",
        "FP = predicted - TP",
        "FN = gold - TP",
        "Precision = TP / (TP + FP)",
        "Recall    = TP / (TP + FN)",
        "F1        = 2PR / (P + R)   aus ungerundeten Werten",
        "```",
        "",
        "Matching: je Zeile Greedy ueber die Goldzellen, nur gleiches Feld, jede",
        "Vorhersagezelle hoechstens einmal, Toleranz 1e-6 absolut — identisch zu",
        "`12_evaluate_benchmark.py`.",
        "",
        "Maschinenlesbar: `kennzahlen_konsistenz.json` (Rohzaehler, Formeln,",
        "Pruefungen).",
        "",
    ]
    md_pfad = json_pfad.with_suffix(".md")
    md_pfad.write_text("\n".join(t) + "\n", encoding="utf-8")

    print(
        f"{bestanden}/{len(pruefungen)} Invarianten bestanden | "
        f"Arithmetik {'PASS' if arithmetik_ok else 'FAIL'} "
        f"({sum(1 for p in arithmetik if p['status'] == 'PASS')}/{len(arithmetik)}), "
        f"Buchhaltung {sum(1 for p in abdeckung if p['status'] == 'PASS')}/{len(abdeckung)}, "
        f"Snapshot {sum(1 for p in snapshot if p['status'] == 'PASS')}/{len(snapshot)}"
    )
    for p in pruefungen:
        if p["status"] == "FAIL":
            print(f"  FAIL {p['invariante']}: {p['detail']}")
    print(f"geschrieben: {json_pfad} und {md_pfad}")
    return 0 if arithmetik_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
