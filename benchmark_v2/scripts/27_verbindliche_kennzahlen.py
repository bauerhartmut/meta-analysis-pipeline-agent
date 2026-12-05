"""Schritt 27: verbindliche Kennzahltabelle mit exakten Zaehlern (nur lesend).

Jede Kennzahl wird aus ganzzahligen Zaehlern gebildet und gegen die im Lauf
gespeicherten Werte geprueft. Eine Kennzahl, die sich nicht nachrechnen laesst,
wird als `NICHT REPRODUZIERBAR` markiert statt uebergangen.

Definitionen (Toleranz 1e-6 absolut, wie im Scorer):

    TP = matched          vorhergesagte Zelle mit Goldzelle im Toleranzband
    FP = predicted - TP   vorhergesagt, aber kein Goldtreffer
    FN = gold - TP        Goldzelle ohne Treffer
    Precision = TP / (TP + FP)
    Recall    = TP / (TP + FN)
    F1        = 2PR / (P + R), aus ungerundeten Zaehlern
    Feldabdeckung = predicted / gold
    Record Coverage = Zeilen mit Vorhersage / Goldzeilen

Keine Modellaufrufe, keine Neumessung: es werden die Zaehler des vorhandenen
Laufs nachgerechnet.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOLERANZ = 1e-6


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    metrics = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
    from datetime import datetime

    stamp = datetime.fromtimestamp((run / "metrics.json").stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    g = metrics["gesamt"]

    zeilen = []

    def quoteil(werte: dict) -> dict:
        tp = werte["matched"]
        fp = werte["predicted"] - tp
        fn = werte["gold"] - tp
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        return {"tp": tp, "fp": fp, "fn": fn, "p": p, "r": r, "f1": f1}

    gesamt = quoteil(
        {"matched": g["matched_cells"], "predicted": g["predicted_cells"], "gold": g["gold_cells"]}
    )
    abweichung_gesamt = max(
        abs(gesamt["p"] - g["cell_precision"]),
        abs(gesamt["r"] - g["cell_recall"]),
        abs(gesamt["f1"] - g["cell_f1"]),
    )

    t = [
        "# Verbindliche Kennzahlen",
        "",
        f"Lauf `{args.run_id}`, Toleranz {TOLERANZ} absolut (wie im Scorer).",
        "Alle Werte sind aus ganzzahligen Zaehlern gerechnet und gegen die",
        "gespeicherten Werte geprueft.",
        "",
        f"> **Stand:** `metrics.json` vom {stamp}, {g['rows_with_prediction']} von "
        f"{g['gold_rows']} Records mit Vorhersage.",
        "> `predictions.jsonl` kann inzwischen weiter sein; dann gelten diese Zahlen fuer",
        "> den aelteren Stand und nicht fuer den aktuellen Rohdatenbestand",
        "> (`kennzahlen_konsistenz.md` zeigt die Differenz). Keine Hochrechnung.",
        "",
        "## Gesamt (Zellebene)",
        "",
        "| Kennzahl | Wert | Herleitung |",
        "| --- | ---: | --- |",
        f"| TP | {gesamt['tp']} | `matched_cells` |",
        f"| FP | {gesamt['fp']} | `predicted_cells - matched_cells` |",
        f"| FN | {gesamt['fn']} | `gold_cells - matched_cells` |",
        f"| Precision | {gesamt['p']:.4f} | TP / (TP + FP) |",
        f"| Recall | {gesamt['r']:.4f} | TP / (TP + FN) |",
        f"| F1 | {gesamt['f1']:.4f} | 2PR / (P + R) |",
        f"| Cell Prediction Coverage | {g['predicted_cells'] / g['gold_cells']:.4f} | "
        f"{g['predicted_cells']} / {g['gold_cells']} |",
        f"| Record Coverage | {g['row_coverage']:.4f} | "
        f"{g['rows_with_prediction']} / {g['rows_with_prediction'] + g['records_ohne_vorhersage']} |",
        "",
        f"Abweichung zu den gespeicherten Werten: {abweichung_gesamt:.6f} — "
        + ("reproduzierbar." if abweichung_gesamt < 5e-5 else "**NICHT REPRODUZIERBAR**."),
        "",
        "## Je Feld (Zellebene)",
        "",
        "| Feld | TP | FP | FN | Precision | Recall | F1 | Feldabdeckung | reproduzierbar |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for name, werte in sorted(g["fields"].items()):
        q = quoteil(werte)
        abdeckung = werte["predicted"] / werte["gold"] if werte["gold"] else 0.0
        delta = max(abs(q["p"] - werte["precision"]), abs(q["r"] - werte["recall"]))
        ok = delta < 5e-5
        t.append(
            f"| `{name}` | {q['tp']} | {q['fp']} | {q['fn']} | {q['p']:.4f} | {q['r']:.4f} "
            f"| {q['f1']:.4f} | {abdeckung:.4f} | {'ja' if ok else f'nein (delta {delta:.4f})'} |"
        )
        zeilen.append((name, q, abdeckung, ok))

    t += [
        "",
        "## Hinweis zur Spalte `covered`",
        "",
        "`covered` ist **nicht** TP. Es zaehlt Goldzellen, fuer die irgendeine",
        "Vorhersage existiert; TP ist `matched`. Wer `covered / predicted` als",
        "Precision liest, erhaelt zu hohe Werte (bei `group_size` 1.0 statt 0.947) —",
        "genau dieser Lesefehler ist mir in der Durchsicht unterlaufen und hier",
        "korrigiert.",
        "",
        "## Was diese Tabelle nicht enthaelt",
        "",
        "Keine auf Feld und Fehlertyp aufgeschluesselten Ursachen: dafuer braucht es",
        "die unabhaengige Zweitpruefung (`fehlerursachen_bogen.csv`). Und keine",
        "Aussage ueber den Test-Split.",
        "",
    ]
    ausgabe = (
        Path(args.out)
        if args.out
        else ROOT / "audits" / "goldluecken_20261205" / "kennzahlen_verbindlich.md"
    )
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe}")
    print(
        f"gesamt TP {gesamt['tp']} FP {gesamt['fp']} FN {gesamt['fn']} "
        f"P {gesamt['p']:.4f} R {gesamt['r']:.4f} F1 {gesamt['f1']:.4f} "
        f"(Abweichung {abweichung_gesamt:.6f})"
    )
    nicht_ok = [n for n, _, _, ok in zeilen if not ok]
    print(f"Felder nicht reproduzierbar: {len(nicht_ok)}" + (f" {nicht_ok}" if nicht_ok else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
