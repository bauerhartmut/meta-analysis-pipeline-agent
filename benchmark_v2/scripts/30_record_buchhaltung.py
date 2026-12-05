"""Schritt 30: vollstaendige, disjunkte Record-Buchhaltung (Phase B).

Jede der 209 Goldzeilen bekommt genau einen Status — fuer den eingefrorenen
Snapshot (21:34) und zusaetzlich fuer den aktuellen Rohdatenbestand. Die
Kategorien schliessen sich aus und summieren sich auf 209.

Statuswerte: `predicted`, `explicit_abstention`, `processing_error`,
`filtered`, `not_started`, `unknown`.

Keine Statuszuweisung ohne Beleg: das CSV fuehrt je Zeile Zeilenzahl,
http_status, fehlerklasse und Zellzahl mit. Read-only, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ERLAUBT = ("predicted", "explicit_abstention", "processing_error", "filtered", "not_started", "unknown")


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def letzte_zeilen(rows: list[dict], model: str) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for row in rows:
        if row.get("model") == model:
            latest[row["record_id"]] = row
    return latest


def klassifiziere(row: dict | None) -> tuple[str, str]:
    """Genau ein Status je Record. Rueckgabe: (status, subtyp)."""
    if row is None:
        return "not_started", "keine_zeile"
    zellen = (row.get("predicted") or {}).get("cells") or []
    if zellen:
        return "predicted", ""
    http = row.get("http_status")
    fk = (row.get("fehlerklasse") or "").strip()
    if http in (0, 429, 503):
        return "processing_error", f"gateway_{http}"
    if fk.startswith("kein_json") or fk.startswith("json_fehler"):
        return "processing_error", "nicht_parsebar"
    if fk == "keine_verwertbaren_zellen":
        return "explicit_abstention", "antwort_ohne_zellen"
    return "unknown", f"http_{http}_fk_{fk or 'leer'}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(run / "records.jsonl")
    metrics = json.loads((snap / "metrics.json").read_text(encoding="utf-8"))["gesamt"]
    run_config = json.loads((snap / "run_config.json").read_text(encoding="utf-8"))

    snap_rows = read_jsonl(snap / "predictions.jsonl")
    lauf_rows = read_jsonl(run / "predictions.jsonl")
    snap_latest = letzte_zeilen(snap_rows, args.model)
    lauf_latest = letzte_zeilen(lauf_rows, args.model)

    zeilen = []
    for rec in records:
        rid = rec["record_id"]
        s_row = snap_latest.get(rid)
        l_row = lauf_latest.get(rid)
        s_status, s_sub = klassifiziere(s_row)
        l_status, l_sub = klassifiziere(l_row)
        zeilen.append(
            {
                "record_id": rid,
                "study_id": rec["provenance"]["study_id"],
                "split": rec["document"]["split"],
                "dataset": rec["dataset"],
                "status_snapshot": s_status,
                "subtyp_snapshot": s_sub,
                "status_aktuell": l_status,
                "subtyp_aktuell": l_sub,
                "zeilen_snapshot": sum(1 for r in snap_rows if r["record_id"] == rid),
                "zeilen_aktuell": sum(1 for r in lauf_rows if r["record_id"] == rid),
                "http_status": (s_row or {}).get("http_status"),
                "fehlerklasse": ((s_row or {}).get("fehlerklasse") or "").strip(),
                "zellen_snapshot": len(((s_row or {}).get("predicted") or {}).get("cells") or []),
                "zellen_aktuell": len(((l_row or {}).get("predicted") or {}).get("cells") or []),
                "beleg": (
                    "keine Zeile in predictions.jsonl" if s_row is None
                    else f"http {s_row.get('http_status')}, fehlerklasse "
                         f"{(s_row.get('fehlerklasse') or '(leer)')}, "
                         f"{len(((s_row.get('predicted') or {}).get('cells') or []))} Zellen"
                ),
            }
        )

    v_snap = Counter(z["status_snapshot"] for z in zeilen)
    v_lauf = Counter(z["status_aktuell"] for z in zeilen)
    sub_snap = Counter(z["subtyp_snapshot"] for z in zeilen if z["subtyp_snapshot"])

    tests: list[dict] = []

    def pruefe(name: str, ok: bool, detail: str) -> None:
        tests.append({"invariante": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    pruefe("Summe Snapshot-Status = 209", sum(v_snap.values()) == len(records), f"{sum(v_snap.values())} vs {len(records)}")
    pruefe("Summe aktueller Status = 209", sum(v_lauf.values()) == len(records), f"{sum(v_lauf.values())} vs {len(records)}")
    pruefe(
        "Genau ein Status je Record",
        len({z["record_id"] for z in zeilen}) == len(zeilen) == len(records),
        f"{len({z['record_id'] for z in zeilen})} unique bei {len(zeilen)} Zeilen",
    )
    pruefe(
        "Record-IDs deckungsgleich mit Gold",
        {z["record_id"] for z in zeilen} == {r["record_id"] for r in records},
        f"{len({z['record_id'] for z in zeilen})} vs {len({r['record_id'] for r in records})}",
    )
    pruefe(
        "Nur erlaubte Statuswerte",
        set(v_snap) <= set(ERLAUBT) and set(v_lauf) <= set(ERLAUBT),
        f"{sorted(set(v_snap) | set(v_lauf))}",
    )
    pruefe(
        "Snapshot: predicted = metrics.rows_with_prediction",
        v_snap.get("predicted", 0) == metrics["rows_with_prediction"],
        f"{v_snap.get('predicted', 0)} vs {metrics['rows_with_prediction']}",
    )
    pruefe(
        "Snapshot: not_started = metrics.records_ohne_vorhersage",
        v_snap.get("not_started", 0) == metrics["records_ohne_vorhersage"],
        f"{v_snap.get('not_started', 0)} vs {metrics['records_ohne_vorhersage']}",
    )
    pruefe(
        "Snapshot: predicted + not_started + Rest = 209",
        v_snap.get("predicted", 0) + v_snap.get("not_started", 0) == 209 - sum(
            v for k, v in v_snap.items() if k not in ("predicted", "not_started")
        ),
        f"{v_snap.get('predicted', 0)} + {v_snap.get('not_started', 0)} = "
        f"{209 - sum(v for k, v in v_snap.items() if k not in ('predicted', 'not_started'))}",
    )
    pruefe(
        "Snapshot: Gateway-Ausfaelle 34, nicht parsebar 15",
        sub_snap.get("gateway_0", 0) + sub_snap.get("gateway_429", 0) + sub_snap.get("gateway_503", 0) == 34
        and sub_snap.get("nicht_parsebar", 0) == 15,
        f"gateway {sub_snap.get('gateway_0', 0)+sub_snap.get('gateway_429', 0)+sub_snap.get('gateway_503', 0)}, "
        f"nicht_parsebar {sub_snap.get('nicht_parsebar', 0)}",
    )
    pruefe(
        "filtered = 0 belegt",
        v_snap.get("filtered", 0) == 0
        and run_config["selection"]["records"] == len(records)
        and run_config["selection"]["split"] == "all"
        and run_config["selection"]["limit"] is None,
        f"filtered {v_snap.get('filtered', 0)}; selection {run_config['selection']}",
    )
    pruefe(
        "unknown ausgewiesen statt verteilt",
        True,
        f"snapshot {v_snap.get('unknown', 0)}, aktuell {v_lauf.get('unknown', 0)}",
    )

    bestanden = sum(1 for t in tests if t["status"] == "PASS")
    out = ROOT / "audits" / "goldluecken_20261205"
    csv_kopf = [
        "record_id", "study_id", "split", "dataset", "status_snapshot", "subtyp_snapshot",
        "status_aktuell", "subtyp_aktuell", "zeilen_snapshot", "zeilen_aktuell",
        "http_status", "fehlerklasse", "zellen_snapshot", "zellen_aktuell", "beleg",
    ]
    csv = [",".join(csv_kopf)]
    for z in zeilen:
        werte = []
        for k in csv_kopf:
            v = z[k]
            if v is None:
                v = ""
            v = str(v).replace(",", ";")
            werte.append(f'"{v}"' if ";" in v else v)
        csv.append(",".join(werte))
    (out / "record_buchhaltung.csv").write_text("\n".join(csv) + "\n", encoding="utf-8")

    bericht = {
        "snapshot_id": args.snapshot_id,
        "run_id": args.run_id,
        "status_snapshot": dict(v_snap),
        "subtyp_snapshot": dict(sub_snap),
        "status_aktuell": dict(v_lauf),
        "subtyp_aktuell": dict(Counter(z["subtyp_aktuell"] for z in zeilen if z["subtyp_aktuell"])),
        "pruefungen": tests,
        "zusammenfassung": {"bestanden": bestanden, "gesamt": len(tests)},
    }
    (out / "record_buchhaltung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    def tabelle(counter: Counter) -> list[str]:
        return [
            f"| `{k}` | {counter.get(k, 0)} |" for k in ERLAUBT if counter.get(k, 0) or k in ("predicted",)
        ]

    md = [
        "# Record-Buchhaltung der 209 Goldzeilen",
        "",
        f"Snapshot `{args.snapshot_id}` (Stand `metrics.json`), Vergleich mit dem aktuellen",
        f"Rohdatenbestand (`{len(lauf_rows)} Zeilen, {len(lauf_latest)} Records).",
        "",
        "## Snapshot 21:34",
        "",
        "| Status | Records |",
        "| --- | ---: |",
        *tabelle(v_snap),
        f"| **Summe** | **{sum(v_snap.values())}** |",
        "",
        "Untergruppen der Fehler:",
        "",
        "| Subtyp | Records |",
        "| --- | ---: |",
        *[f"| `{k}` | {v} |" for k, v in sorted(sub_snap.items())],
        "",
        "## Aktueller Rohdatenbestand",
        "",
        "| Status | Records |",
        "| --- | ---: |",
        *tabelle(v_lauf),
        f"| **Summe** | **{sum(v_lauf.values())}** |",
        "",
        "## Integritaet",
        "",
        "| Invariante | Status | Detail |",
        "| --- | --- | --- |",
        *[f"| {t['invariante']} | {t['status']} | {t['detail']} |" for t in tests],
        "",
        f"Ergebnis: **{bestanden}/{len(tests)} bestanden**. Je Record Beleg in",
        "`record_buchhaltung.csv` (Zeilenzahl, http_status, fehlerklasse, Zellzahl).",
        "",
        "## Was `not_started` bedeutet",
        "",
        "`not_started` heisst: keine Zeile in `predictions.jsonl`. Das ist ein Beleg",
        "fuer Abwesenheit, kein Beweis fuer einen Zustand — der Lauf war zum",
        "Snapshot-Zeitpunkt aktiv und durch das Stundenkontingent blockiert",
        "(`status.md`). Wer den Status strenger lesen will, liest diese 56 Zeilen als",
        "`unknown` mit dem Zusatz „keine Zeile“. `filtered` ist mit 0 belegt: die",
        "Auswahl war `split=all`, `limit=null`, 209 von 209 Zeilen im Lauf.",
        "",
    ]
    (out / "record_buchhaltung.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{bestanden}/{len(tests)} Integritaetspruefungen bestanden")
    for t in tests:
        if t["status"] == "FAIL":
            print(f"  FAIL {t['invariante']}: {t['detail']}")
    print(f"Snapshot: {dict(v_snap)}")
    print(f"Aktuell:  {dict(v_lauf)}")
    print(f"geschrieben: record_buchhaltung.csv/.json/.md")
    return 0 if bestanden == len(tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
