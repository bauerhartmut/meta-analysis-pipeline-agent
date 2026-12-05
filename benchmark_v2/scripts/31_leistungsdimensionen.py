"""Schritt 31: vier getrennte Leistungsdimensionen fuer den kanonischen Snapshot.

Technische Robustheit und Extraktionsqualitaet werden nicht zu einer Zahl
vermischt. Alles aus dem eingefrorenen Snapshot, keine Modellaufrufe.

    Operational Coverage  = Records mit HTTP-Antwort / Gold-Records
    Extraction Coverage   = Goldzellen mit Vorhersage / Goldzellen
    Selective Precision   = TP / vorhergesagte Zellen
    End-to-End Success    = Records mit verwertbarem Ergebnis / Gold-Records

Zusaetzlich je Split, weil fehlende Aufrufe ungleich verteilt sind.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def status_von(row: dict | None) -> str:
    if row is None:
        return "not_started"
    if (row.get("predicted") or {}).get("cells"):
        return "predicted"
    http = row.get("http_status")
    fk = (row.get("fehlerklasse") or "").strip()
    if http in (0, 429, 503):
        return "gateway"
    if fk.startswith("kein_json") or fk.startswith("json_fehler"):
        return "unparseable"
    if fk == "keine_verwertbaren_zellen":
        return "abstention"
    return "unknown"


def zaehle(records: list[dict], latest: dict[str, dict]) -> dict:
    st: Counter = Counter()
    gold_zellen = pred_zellen = treffer = 0
    for rec in records:
        row = latest.get(rec["record_id"])
        st[status_von(row)] += 1
        gold = [(c["field"], float(c["value"])) for c in rec["gold"]["cells"]]
        pred = [
            (c["field"], float(c["value"]))
            for c in ((row or {}).get("predicted") or {}).get("cells", [])
            if c.get("field") and c.get("value") is not None
        ]
        gold_zellen += len(gold)
        pred_zellen += len(pred)
        used: set[int] = set()
        for feld, wert in gold:
            kand = [
                (abs(pw - wert), i)
                for i, (pf, pw) in enumerate(pred)
                if i not in used and pf == feld
            ]
            if not kand:
                continue
            delta, i = min(kand)
            if delta <= TOL:
                used.add(i)
                treffer += 1
    n = len(records)
    verarbeitet = st["predicted"] + st["abstention"] + st["unparseable"]
    return {
        "records": n,
        "status": dict(st),
        "gold_zellen": gold_zellen,
        "pred_zellen": pred_zellen,
        "treffer": treffer,
        "operational_coverage": verarbeitet / n if n else 0.0,
        "extraction_coverage_zellen": pred_zellen / gold_zellen if gold_zellen else 0.0,
        "selective_precision": treffer / pred_zellen if pred_zellen else 0.0,
        "end_to_end_success": st["predicted"] / n if n else 0.0,
        "erfolg_unter_verarbeiteten": st["predicted"] / verarbeitet if verarbeitet else 0.0,
        "technisch_verarbeitet": verarbeitet,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(snap / "records.jsonl")
    latest: dict[str, dict] = {}
    for row in read_jsonl(snap / "predictions.jsonl"):
        if row.get("model") == args.model:
            latest[row["record_id"]] = row

    gesamt = zaehle(records, latest)
    splits = {
        s: zaehle([r for r in records if r["document"]["split"] == s], latest)
        for s in ("train", "dev", "test")
    }

    out = ROOT / "audits" / "goldluecken_20261205"
    bericht = {
        "snapshot_id": args.snapshot_id,
        "stand": "rekonstruiert, zeitlich durch Dateimetadaten gestuetzt",
        "definitionen": {
            "operational_coverage": "(predicted + abstention + unparseable) / records; "
                                    "technisch verarbeitet = HTTP-Antwort erhalten",
            "extraction_coverage": "vorhergesagte Zellen / Goldzellen",
            "selective_precision": "TP / vorhergesagte Zellen",
            "end_to_end_success": "Records mit verwertbarem Ergebnis / Records",
        },
        "gesamt": gesamt,
        "splits": splits,
    }
    (out / "leistungsdimensionen.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    g = gesamt
    md = [
        "# Vier Leistungsdimensionen — kanonischer Snapshot",
        "",
        f"Snapshot `{args.snapshot_id}`. Rekonstruiert aus einem eindeutigen Praefix,",
        "zeitlich durch Dateimetadaten gestuetzt — nicht durch einen Zeitstempel im Datensatz.",
        "",
        "## Gesamt (209 Records, 810 Goldzellen)",
        "",
        "| Dimension | Wert | Zaehler |",
        "| --- | ---: | --- |",
        f"| Operational Coverage | {g['operational_coverage']:.3f} | "
        f"{g['technisch_verarbeitet']} / {g['records']} technisch verarbeitet |",
        f"| Extraction Coverage | {g['extraction_coverage_zellen']:.3f} | "
        f"{g['pred_zellen']} / {g['gold_zellen']} Goldzellen mit Vorhersage |",
        f"| Selective Precision | {g['selective_precision']:.4f} | "
        f"{g['treffer']} TP / {g['pred_zellen']} Vorhersagen |",
        f"| End-to-End Success | {g['end_to_end_success']:.3f} | "
        f"{g['status'].get('predicted', 0)} / {g['records']} mit verwertbarem Ergebnis |",
        f"| Erfolg unter den verarbeiteten | {g['erfolg_unter_verarbeiteten']:.3f} | "
        f"{g['status'].get('predicted', 0)} / {g['technisch_verarbeitet']} |",
        "",
        "Die vier Zahlen sind nicht austauschbar: Operational Coverage misst das",
        "Gateway, Extraction Coverage die Zellabdeckung, Selective Precision die",
        "Qualitaet des Ausgegebenen, End-to-End den Durchstich bis zum Ergebnis.",
        "",
        "## Statusverteilung",
        "",
        "| Status | Records |",
        "| --- | ---: |",
        *[f"| `{k}` | {v} |" for k, v in sorted(g["status"].items())],
        f"| **Summe** | **{sum(g['status'].values())}** |",
        "",
        "## Je Split",
        "",
        "| Split | Records | predicted | abstention | gateway | unparseable | not_started "
        "| Operational | Extraction (Zellen) | Selective P | End-to-End |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s, w in splits.items():
        st = w["status"]
        md.append(
            f"| {s} | {w['records']} | {st.get('predicted', 0)} | {st.get('abstention', 0)} "
            f"| {st.get('gateway', 0)} | {st.get('unparseable', 0)} | {st.get('not_started', 0)} "
            f"| {w['operational_coverage']:.3f} | {w['extraction_coverage_zellen']:.3f} "
            f"| {w['selective_precision']:.4f} | {w['end_to_end_success']:.3f} |"
        )
    md += [
        "",
        "Die Spalte `not_started` ist ungleich verteilt; jede Split-Kennzahl ist",
        "deshalb nur fuer ihren Split gueltig, nicht als Schaetzung fuer den",
        "Gesamtbestand.",
        "",
        "## Nicht enthalten",
        "",
        "Keine Modellkennzahl ohne unabhaengige Pruefung: Selective Precision ist",
        "Trefferquote gegen das vorhandene Gold, nicht gegen adjudizierte Wahrheit.",
        "",
    ]
    (out / "leistungsdimensionen.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(
        f"Operational {g['operational_coverage']:.3f} ({g['technisch_verarbeitet']}/{g['records']}) | "
        f"Extraction {g['extraction_coverage_zellen']:.3f} ({g['pred_zellen']}/{g['gold_zellen']}) | "
        f"Selective P {g['selective_precision']:.4f} ({g['treffer']}/{g['pred_zellen']}) | "
        f"E2E {g['end_to_end_success']:.3f}"
    )
    print("Splits:", {s: w["status"] for s, w in splits.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
