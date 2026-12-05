"""Schritt 24: Coverage ausweisen — gesamt, je Feld, je Record und Zelle.

Die bisherige Kennzahl rechnet auf beantworteten Zeilen. Werden dabei die 40
Konfliktzeilen ausgeschlossen, steigt die Genauigkeit, waehrend die Abdeckung
sinkt. Beides muss zusammen berichtet werden, und zwar nicht nur aggregiert:
ein Agent kann bei Gruppengroessen zuverlaessig sein und bei Mittelwerten
scheitern.

Berechnet werden Strukturgroessen aus Gold und Auditliste sowie die bereits
vorhandenen Zaehler aus `metrics.json`. Es wird **nicht** neu gemessen.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    records = [
        json.loads(l)
        for l in (run / "records.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    metrics = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
    belege = json.loads(
        (ROOT / "audits" / "goldluecken_20261205" / "adjudikation_belege.json").read_text(
            encoding="utf-8"
        )
    )
    konflikt = {z["record_id"] for z in belege["zeilen"]} | {
        z["record_id"] for z in belege["audit_exposed"]
    }

    gesamt = len(records)
    bewertbar = [r for r in records if r["record_id"] not in konflikt]
    konflikt_zeilen = [r for r in records if r["record_id"] in konflikt]
    coverage = len(bewertbar) / gesamt if gesamt else 0.0
    g = metrics["gesamt"]

    t = [
        "# Coverage und Selective Accuracy",
        "",
        f"Lauf `{args.run_id}`. Strukturgroessen und vorhandene Zaehler; keine",
        "Neumessung, keine Modellaufrufe.",
        "",
        "## Zeilen",
        "",
        "| Groesse | Wert | Quelle |",
        "| --- | ---: | --- |",
        f"| Goldzeilen gesamt | {gesamt} | `records.jsonl` |",
        f"| Konfliktzeilen (38 Audit + 2 `audit_exposed`) | {len(konflikt_zeilen)} | Auditliste |",
        f"| bewertbar | {len(bewertbar)} | Differenz |",
        f"| **Coverage** (bewertbar / gesamt) | **{coverage:.3f}** | berechnet |",
        "",
        "## Record- und Zellabdeckung",
        "",
        "| Begriff | Definition | Wert |",
        "| --- | --- | ---: |",
        f"| Record Coverage | Zeilen mit Vorhersage / Goldzeilen | "
        f"{g['rows_with_prediction']}/{gesamt} = {g['row_coverage']:.3f} |",
        f"| Cell Prediction Coverage | vorhergesagte Zellen / Goldzellen | "
        f"{g['predicted_cells']}/{g['gold_cells']} = {g['predicted_cells'] / g['gold_cells']:.3f} |",
        f"| Cell Match Coverage | Treffer / Goldzellen | "
        f"{g['matched_cells']}/{g['gold_cells']} = {g['cell_coverage']:.3f} |",
        "",
        "Die drei Zahlen sind nicht austauschbar: knapp die Haelfte der Zeilen hat eine",
        "Vorhersage, gut die Haelfte der Goldzellen wird vorhergesagt, und weniger als",
        "die Haelfte trifft.",
        "",
        "## Abdeckung je Feld",
        "",
        "`Feldabdeckung` ist der Anteil der Goldzellen eines Feldes, fuer den ueberhaupt",
        "eine Vorhersage existiert; `Recall` der Anteil, der inhaltlich trifft. `TP` ist",
        "`matched`, nicht `covered`: eine Goldzelle kann eine Vorhersage haben und trotzdem",
        "falsch sein. Exakte Zaehler in `kennzahlen_verbindlich.md`.",
        "",
        "| Feld | Gold | Vorhersage | Goldzellen mit Vorhersage | davon TP | Feldabdeckung | Recall | Precision |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, werte in sorted(g["fields"].items()):
        gold_n = werte["gold"]
        abdeckung = werte["predicted"] / gold_n if gold_n else 0.0
        t.append(
            f"| `{name}` | {gold_n} | {werte['predicted']} | {werte['covered']} "
            f"| {werte['matched']} | {abdeckung:.3f} | {werte['recall']:.3f} "
            f"| {werte['precision']:.3f} |"
        )

    t += [
        "",
        "Bemerkenswert: bei `mean` und `standard_deviation` ist die Feldabdeckung hoch",
        "(32 von 43 bzw. 24 von 27), aber Precision und Recall liegen unter 0.5. Dort",
        "fehlt also nicht die Vorhersage, sondern sie trifft die falsche Zahl oder die",
        "falsche Spalte. Bei `events` und `group_size` ist es umgekehrt: niedrige",
        "Abdeckung, hohe Precision.",
        "",
        "## Antwortabdeckung (vorhandene Zaehler, unveraendert)",
        "",
        "| Groesse | Wert | Quelle |",
        "| --- | ---: | --- |",
        f"| Zeilen mit Vorhersage | {g['rows_with_prediction']} | `metrics.json` |",
        f"| `row_coverage` | {g['row_coverage']:.3f} | `metrics.json` |",
        f"| verwertbare Antworten | {metrics['abdeckung']['verwertbar']} | `metrics.json` |",
        f"| ohne Aufruf | {metrics['abdeckung']['ohne_aufruf']} | `metrics.json` |",
        f"| Gateway-Fehler | {metrics['abdeckung']['gateway_fehler']} | `metrics.json` |",
        "",
        "## Definitionen",
        "",
        "```",
        "Coverage           = bewertbare Zeilen / alle Goldzeilen",
        "Record Coverage    = Zeilen mit Vorhersage / alle Goldzeilen",
        "Cell Coverage      = vorhergesagte (oder treffende) Zellen / alle Goldzellen",
        "Selective Accuracy = Genauigkeit auf den bewertbaren Zeilen",
        "```",
        "",
        "Eine hohe Selective Accuracy bei niedriger Coverage ist kein Erfolg. Deshalb",
        "werden alle Zahlen immer zusammen genannt.",
        "",
        "## Zur frueher berichteten 0.942",
        "",
        "Die Zahl ist **kein** Accuracy-Wert auf 169 Zeilen und keine Aussage ueber den",
        "Goldbestand. Sie stammt aus einer Teilauswertung auf Zellebene ueber die",
        "beantworteten Zeilen ohne die 40 Konfliktzeilen (85 Zeilen, 376 Goldzellen);",
        "dort sind Zell-Precision, Zell-Recall und Zell-F1 je 0.942 (`bericht.md`).",
        "",
        "Zwei Einschraenkungen:",
        "",
        "1. Die zugehoerigen TP, FP und FN sind nicht gespeichert. Aus gerundeten",
        "   P/R/F1-Werten lassen sie sich nicht zurueckrechnen (0.942 * 376 ist keine",
        "   ganze Zahl); die Zahl wird hier deshalb nicht als Accuracy ausgegeben.",
        "2. Ihr Nenner ist die Teilmenge der 85 beantworteten Zeilen, nicht die 169",
        "   bewertbaren und nicht die 209 Goldzeilen.",
        "",
        f"Bei der Auswertung werden TP, FP, FN, Coverage ({coverage:.3f}) und die",
        "Antwortabdeckung im selben Bericht mitgeliefert.",
        "",
        "## Was hier bewusst nicht steht",
        "",
        "Keine neue F1, keine neu gerechnete Genauigkeit: der Lauf ist nicht",
        "abgeschlossen, und eine Teilauswertung waere eine neue Messung.",
        "",
    ]
    ausgabe = (
        Path(args.out)
        if args.out
        else ROOT / "audits" / "goldluecken_20261205" / "kennzahlen_coverage.md"
    )
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe}")
    print(
        f"gesamt {gesamt}, Konflikt {len(konflikt_zeilen)}, bewertbar {len(bewertbar)}, "
        f"Coverage {coverage:.3f}, Record {g['row_coverage']:.3f}, Zell-Treffer {g['cell_coverage']:.3f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
