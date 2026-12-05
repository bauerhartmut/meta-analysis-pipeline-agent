"""Schritt 24: Coverage und Selective Accuracy ausweisen (nur lesend).

Die bisherige Kennzahl rechnet auf den beantworteten Zeilen. Werden dabei die
40 Konfliktzeilen ausgeschlossen, steigt die Genauigkeit, waehrend die
Abdeckung sinkt. Beides muss zusammen berichtet werden.

Berechnet werden ausschliesslich Strukturgroessen aus Gold und Auditliste
sowie die bereits vorhandenen Zaehler aus `metrics.json`. Es wird **nicht** neu
gemessen: keine Modellaufrufe, keine Bewertung von Vorhersagen.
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
    audit = {z["record_id"] for z in belege["zeilen"]}
    exposed = {z["record_id"] for z in belege["audit_exposed"]}
    konflikt = audit | exposed

    gesamt = len(records)
    bewertbar = [r for r in records if r["record_id"] not in konflikt]
    konflikt_zeilen = [r for r in records if r["record_id"] in konflikt]
    coverage = len(bewertbar) / gesamt if gesamt else 0.0

    rows_mit_vorhersage = metrics["gesamt"]["rows_with_prediction"]
    row_coverage = metrics["gesamt"]["row_coverage"]
    verwertbar = metrics["abdeckung"]["verwertbar"]

    t = [
        "# Coverage und Selective Accuracy",
        "",
        f"Lauf `{args.run_id}`. Nur Strukturgroessen und vorhandene Zaehler; keine",
        "Neumessung.",
        "",
        "## Zeilen",
        "",
        "| Groesse | Wert | Quelle |",
        "| --- | ---: | --- |",
        f"| Goldzeilen gesamt | {gesamt} | `records.jsonl` |",
        f"| davon Konfliktzeilen (38 Audit + 2 `audit_exposed`) | {len(konflikt_zeilen)} | `adjudikation_belege.json` |",
        f"| bewertbar | {len(bewertbar)} | Differenz |",
        f"| **Coverage** (bewertbar / gesamt) | **{coverage:.3f}** | berechnet |",
        "",
        "## Antwortabdeckung (vorhandene Zaehler, unveraendert)",
        "",
        "| Groesse | Wert | Quelle |",
        "| --- | ---: | --- |",
        f"| Zeilen mit Vorhersage | {rows_mit_vorhersage} | `metrics.json` |",
        f"| `row_coverage` | {row_coverage:.3f} | `metrics.json` |",
        f"| verwertbare Antworten | {verwertbar} | `metrics.json` |",
        f"| ohne Aufruf | {metrics['abdeckung']['ohne_aufruf']} | `metrics.json` |",
        f"| Gateway-Fehler | {metrics['abdeckung']['gateway_fehler']} | `metrics.json` |",
        "",
        "## Definitionen",
        "",
        "```",
        "Coverage            = bewertbare Zeilen / alle Goldzeilen",
        "Selective Accuracy  = Genauigkeit auf den bewertbaren Zeilen",
        "Antwortabdeckung    = Zeilen mit verwertbarer Vorhersage / bewertbare Zeilen",
        "```",
        "",
        "Eine hohe Selective Accuracy bei niedriger Coverage ist kein Erfolg. Deshalb",
        "werden beide Zahlen immer zusammen genannt. Die frueher berichtete 0.942",
        "stammt aus einer Teilauswertung auf beantworteten Zeilen ohne die 40",
        "Konfliktzeilen; ihre Coverage ist nicht 1, sondern hoechstens "
        f"{len(bewertbar)}/{gesamt} = {coverage:.3f} und zusaetzlich durch die",
        "Antwortabdeckung begrenzt.",
        "",
        "## Was hier bewusst nicht steht",
        "",
        "Keine neue F1, keine neu gerechnete Genauigkeit: der Lauf ist nicht",
        "abgeschlossen, und eine Teilauswertung waere eine neue Messung. Die",
        "Selektive Genauigkeit wird bei der Auswertung aus derselben Matrix gezogen",
        "wie die bisherige Kennzahl.",
        "",
    ]
    ausgabe = Path(args.out) if args.out else ROOT / "audits" / "goldluecken_20261205" / "kennzahlen_coverage.md"
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe}")
    print(f"gesamt {gesamt}, Konflikt {len(konflikt_zeilen)}, bewertbar {len(bewertbar)}, Coverage {coverage:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
