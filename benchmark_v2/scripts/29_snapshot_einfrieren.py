"""Schritt 29: den Stand hinter `metrics.json` einfrieren (Phase A).

Der Lauf schreibt fortlaufend in `predictions.jsonl`; `metrics.json` ist ein
aelterer Stand. Der Stand selbst ist nicht als Datei gespeichert, laesst sich
aber rekonstruieren: die Datei wird nur angehaengt, also entspricht der Stand
einem Praefix. Gesucht wird der Praefix, dessen Nachzaehlung die gespeicherten
Zaehler **exakt** reproduziert. Gibt es genau einen, ist die Rekonstruktion
belegt; gibt es keinen oder mehrere, bricht das Skript ab.

Danach: Snapshot-Verzeichnis mit Eingaben, Manifest und Pruefsummen anlegen und
die Wiederherstellung pruefen (Nachzaehlung aus dem Snapshot gegen metrics.json).

Read-only gegenueber dem Lauf. Keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def nachzaehlen(records: list[dict], latest: dict[str, dict]) -> dict:
    per_field: dict[str, dict[str, int]] = {}
    for rec in records:
        for c in rec["gold"]["cells"]:
            per_field.setdefault(c["field"], {"gold": 0, "predicted": 0, "matched": 0})
            per_field[c["field"]]["gold"] += 1
    gesamt = {"predicted": 0, "matched": 0, "rows": 0, "missing": 0}
    for rec in records:
        gold = [(c["field"], float(c["value"])) for c in rec["gold"]["cells"]]
        row = latest.get(rec["record_id"])
        if row is None:
            gesamt["missing"] += 1
        pred = [
            (c["field"], float(c["value"]))
            for c in ((row or {}).get("predicted") or {}).get("cells", [])
            if c.get("field") and c.get("value") is not None
        ]
        gesamt["predicted"] += len(pred)
        if pred:
            gesamt["rows"] += 1
        for feld, _ in pred:
            per_field.setdefault(feld, {"gold": 0, "predicted": 0, "matched": 0})
            per_field[feld]["predicted"] += 1
        used: set[int] = set()
        for feld, wert in gold:
            kandidaten = [
                (abs(p_wert - wert), i)
                for i, (p_feld, p_wert) in enumerate(pred)
                if i not in used and p_feld == feld
            ]
            if not kandidaten:
                continue
            delta, i = min(kandidaten)
            if delta <= TOL:
                used.add(i)
                per_field[feld]["matched"] += 1
                gesamt["matched"] += 1
    return {"gesamt": gesamt, "per_field": per_field}


def sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    h.update(pfad.read_bytes())
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    snap = ROOT / "snapshots" / args.snapshot_id
    if snap.exists() and any(snap.iterdir()):
        print(f"ABBRUCH: {snap} existiert bereits und wird nicht ueberschrieben")
        return 2

    records = read_jsonl(run / "records.jsonl")
    metrics = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
    g = metrics["gesamt"]
    roh = (run / "predictions.jsonl").read_bytes()
    lines = roh.splitlines(keepends=True)
    text_zeilen = [l.decode("utf-8") for l in lines]
    ziel = (g["rows_with_prediction"], g["predicted_cells"], g["matched_cells"], g["records_ohne_vorhersage"])

    treffer = []
    for n in range(1, len(lines) + 1):
        latest: dict[str, dict] = {}
        for raw in text_zeilen[:n]:
            if not raw.strip():
                continue
            row = json.loads(raw)
            if row.get("model") == args.model:
                latest[row["record_id"]] = row
        r = nachzaehlen(records, latest)["gesamt"]
        if (r["rows"], r["predicted"], r["matched"], r["missing"]) == ziel:
            treffer.append(n)
    if len(treffer) != 1:
        print(f"ABBRUCH: {len(treffer)} Praefixe passen auf {ziel}: {treffer[:10]}")
        return 1
    n = treffer[0]
    print(f"Praefix eindeutig: {n} von {len(lines)} Zeilen reproduziert {ziel}")

    snap.mkdir(parents=True, exist_ok=True)
    # Byte-exakt schreiben: write_text wuerde unter Windows \n nach \r\n wandeln.
    with (snap / "predictions.jsonl").open("wb") as fh:
        fh.write(b"".join(lines[:n]))
    for name in ("metrics.json", "records.jsonl", "run_config.json"):
        shutil.copy2(run / name, snap / name)

    def git_hash(pfad: str) -> str:
        import subprocess

        out = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", pfad],
            cwd=ROOT.parent, capture_output=True, text=True,
        )
        return out.stdout.strip() or "unbekannt"

    def head_hash() -> str:
        import subprocess

        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT.parent, capture_output=True, text=True)
        return out.stdout.strip() or "unbekannt"

    dateien = ["predictions.jsonl", "metrics.json", "records.jsonl", "run_config.json"]
    manifest = {
        "snapshot_id": args.snapshot_id,
        "run_id": args.run_id,
        "modell": args.model,
        "status": "intermediate",
        "zeitstempel_metrics": datetime.fromtimestamp((run / "metrics.json").stat().st_mtime).isoformat(timespec="seconds"),
        "zeitstempel_predictions_datei": datetime.fromtimestamp((run / "predictions.jsonl").stat().st_mtime).isoformat(timespec="seconds"),
        "zaehler": {
            "gold_records": g["gold_rows"],
            "gold_cells": g["gold_cells"],
            "prediction_rows": n,
            "predicted_records": g["rows_with_prediction"],
            "predicted_cells": g["predicted_cells"],
            "matched_cells": g["matched_cells"],
            "records_ohne_zeile": g["records_ohne_vorhersage"],
            "empty_cell_rows": n - g["rows_with_prediction"],
        },
        "kennzahlen": {
            "cell_precision": g["cell_precision"],
            "cell_recall": g["cell_recall"],
            "cell_f1": g["cell_f1"],
            "row_coverage": g["row_coverage"],
        },
        "matching": {
            "regel": "Greedy je Zeile, nur gleiches Feld, jede Vorhersagezelle hoechstens einmal",
            "toleranz": "1e-6 absolut",
            "wertvergleich": "float, keine relative Toleranz",
        },
        "git": {
            "head_aktuell": head_hash(),
            "head_im_lauf": json.loads((run / "run_config.json").read_text(encoding="utf-8"))["git"]["head"],
            "scorer_commit": git_hash("benchmark_v2/scripts/12_evaluate_benchmark.py"),
            "kennzahlen_commit": git_hash("benchmark_v2/scripts/27_verbindliche_kennzahlen.py"),
            "konsistenz_commit": git_hash("benchmark_v2/scripts/28_kennzahlen_konsistenz.py"),
            "snapshot_commit": git_hash("benchmark_v2/scripts/29_snapshot_einfrieren.py"),
        },
        "rekonstruktion": {
            "methode": "eindeutiges Praefix der fortlaufend geschriebenen predictions.jsonl",
            "praefix_zeilen": n,
            "datei_zeilen_aktuell": len([l for l in lines if l.strip()]),
            "kandidaten": len(treffer),
            "geprueft": "Nachzaehlung (records, predicted, matched, missing) == metrics.json",
            "einschraenkung": "belegt den Stand der Zaehler, nicht die Uhrzeit; der Zeitstempel stammt aus der Datei-Metainformation",
        },
        "dateien": [
            {"name": name, "bytes": (snap / name).stat().st_size, "sha256": sha256(snap / name)}
            for name in dateien
        ],
    }
    with (snap / "manifest.json").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")
    with (snap / "checksums.sha256").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(f"{sha256(snap / name)}  {name}\n" for name in dateien))

    # Wiederherstellung pruefen: aus dem Snapshot nachzaehlen, gegen metrics.json
    snap_records = read_jsonl(snap / "records.jsonl")
    latest: dict[str, dict] = {}
    for row in read_jsonl(snap / "predictions.jsonl"):
        if row.get("model") == args.model:
            latest[row["record_id"]] = row
    r = nachzaehlen(snap_records, latest)
    felder = []
    for feld, werte in sorted(g["fields"].items()):
        rr = r["per_field"].get(feld, {"gold": 0, "predicted": 0, "matched": 0})
        felder.append(
            {
                "feld": feld,
                "gold": [rr["gold"], werte["gold"]],
                "predicted": [rr["predicted"], werte["predicted"]],
                "matched": [rr["matched"], werte["matched"]],
                "ok": all(rr[k] == werte[k] for k in ("gold", "predicted", "matched")),
            }
        )
    gesamt_ok = (
        r["gesamt"]["predicted"] == g["predicted_cells"]
        and r["gesamt"]["matched"] == g["matched_cells"]
        and r["gesamt"]["rows"] == g["rows_with_prediction"]
        and r["gesamt"]["missing"] == g["records_ohne_vorhersage"]
        and sum(w["gold"] for w in r["per_field"].values()) == g["gold_cells"]
    )
    repro = {
        "snapshot_id": args.snapshot_id,
        "wiederherstellung": "PASS" if gesamt_ok and all(f["ok"] for f in felder) else "FAIL",
        "gesamt": {
            "predicted": [r["gesamt"]["predicted"], g["predicted_cells"]],
            "matched": [r["gesamt"]["matched"], g["matched_cells"]],
            "rows": [r["gesamt"]["rows"], g["rows_with_prediction"]],
            "missing": [r["gesamt"]["missing"], g["records_ohne_vorhersage"]],
        },
        "felder": felder,
    }
    with (snap / "reproduktion.json").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(repro, ensure_ascii=False, indent=1) + "\n")
    with (snap / "checksums.sha256").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(
            f"{sha256(snap / name)}  {name}\n"
            for name in dateien + ["manifest.json", "reproduktion.json"]
        ))

    print(f"Snapshot: {snap}")
    print(
        f"Wiederherstellung {repro['wiederherstellung']}: predicted {repro['gesamt']['predicted']}, "
        f"matched {repro['gesamt']['matched']}, rows {repro['gesamt']['rows']}, "
        f"missing {repro['gesamt']['missing']}, Felder ok {sum(1 for f in felder if f['ok'])}/{len(felder)}"
    )
    return 0 if repro["wiederherstellung"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
