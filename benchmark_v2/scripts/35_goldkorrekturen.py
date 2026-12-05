"""Schritt 35: Goldkorrekturen auswerten (Bogen lesen, nichts anwenden).

Prueft jede Zeile in `goldkorrekturen.csv` gegen den kanonischen Snapshot:
existiert die Zelle, stimmt `gold_wert_alt` mit dem gespeicherten Wert ueberein,
ist die Korrekturart erlaubt, sind zwei Pruefer eingetragen.

Der Snapshot wird nicht veraendert. Ein leerer Bogen wird als solcher
ausgewiesen, nicht als Ergebnis von null Korrekturen.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTEN = ("wert", "arm", "zeitpunkt", "statistiktyp", "population", "streichung")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", default="goldluecken_20261205")
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    args = parser.parse_args()

    audit = ROOT / "audits" / args.audit
    snap = ROOT / "snapshots" / args.snapshot_id
    bogen = audit / "goldkorrekturen.csv"

    records = {}
    for zeile in (snap / "records.jsonl").read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        rec = json.loads(zeile)
        records[rec["record_id"]] = {
            (c["field"], c.get("arm") or ""): float(c["value"]) for c in rec["gold"]["cells"]
        }

    if not bogen.exists():
        with bogen.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(
                "nr,record_id,feld,arm,gold_wert_alt,gold_wert_neu,korrekturart,publikation,"
                "begruendung,pruefer_a,pruefer_b,adjudiziert_von,datum,status\n"
            )

    with bogen.open(encoding="utf-8", newline="") as fh:
        zeilen = [z for z in csv.DictReader(fh) if (z.get("nr") or "").strip()]

    pruefungen: list[dict] = []
    probleme: list[str] = []

    def pruefe(name: str, ok: bool, detail: str) -> None:
        pruefungen.append({"invariante": name, "status": "PASS" if ok else "FAIL", "detail": detail})
        if not ok:
            probleme.append(name)

    for z in zeilen:
        nr = z["nr"]
        rec = records.get(z["record_id"])
        pruefe(f"Zeile {nr}: Record existiert", rec is not None, z["record_id"])
        if rec is None:
            continue
        schluessel = (z["feld"], (z.get("arm") or "").strip())
        if schluessel not in rec and not (z["feld"], "") in rec:
            pruefe(f"Zeile {nr}: Zelle existiert", False, f"{schluessel}")
            continue
        alt = rec.get(schluessel) or rec.get((z["feld"], ""))
        try:
            gleich = abs(float(z["gold_wert_alt"]) - alt) < 1e-9
        except (TypeError, ValueError):
            gleich = False
        pruefe(f"Zeile {nr}: gold_wert_alt stimmt mit Snapshot", gleich, f"{z['gold_wert_alt']} vs {alt}")
        pruefe(f"Zeile {nr}: Korrekturart erlaubt", z.get("korrekturart") in ARTEN, z.get("korrekturart", ""))
        pruefe(
            f"Zeile {nr}: zwei Pruefer",
            bool((z.get("pruefer_a") or "").strip()) and bool((z.get("pruefer_b") or "").strip()),
            f"a={z.get('pruefer_a', '')} b={z.get('pruefer_b', '')}",
        )

    nach_art = Counter(z["korrekturart"] for z in zeilen)
    nach_status = Counter((z.get("status") or "offen") for z in zeilen)
    bestanden = sum(1 for p in pruefungen if p["status"] == "PASS")

    auswertbar = bool(zeilen)
    bericht = {
        "snapshot_id": args.snapshot_id,
        "status": "auswertbar" if auswertbar else "leer",
        "korrekturen": len(zeilen),
        "nach_art": dict(nach_art),
        "nach_status": dict(nach_status),
        "pruefungen": pruefungen,
        "zusammenfassung": {"bestanden": bestanden, "gesamt": len(pruefungen)},
        "hinweis": "Der Snapshot bleibt unveraendert. Korrekturen sind Vorschlaege fuer "
                   "eine neue Goldversion, keine Aenderung am kanonischen Stand.",
    }
    (audit / "goldkorrekturen_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    md = [
        "# Goldkorrekturen — Auswertung",
        "",
        f"Snapshot `{args.snapshot_id}` (unveraendert). Bogen: `goldkorrekturen.csv`.",
        "",
    ]
    if not auswertbar:
        md += [
            "Der Bogen ist **leer**. Es gibt keine Korrekturvorschlaege und damit keine",
            "Zahlen — „0 Korrekturen“ waere hier keine Aussage ueber den Goldstandard,",
            "sondern nur der Stand vor der Pruefung.",
            "",
        ]
    else:
        md += [
            f"Korrekturvorschlaege: {len(zeilen)}",
            "",
            "| Korrekturart | Anzahl |",
            "| --- | ---: |",
            *[f"| `{k}` | {v} |" for k, v in sorted(nach_art.items())],
            "",
            "| Status | Anzahl |",
            "| --- | ---: |",
            *[f"| `{k}` | {v} |" for k, v in sorted(nach_status.items())],
            "",
            f"Pruefungen: {bestanden}/{len(pruefungen)} bestanden.",
            "",
        ]
    md += [
        "## Was daraus nicht folgt",
        "",
        "Kein Anteil am Gesamtgold. Die 38 Auditfaelle sind gezielte Typkonflikte;",
        "eine Hochrechnung auf 209 Records oder 810 Goldzellen waere unzulaessig.",
        "",
    ]
    with (audit / "goldkorrekturen_auswertung.md").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    print(f"Status: {bericht['status']} | Korrekturen {len(zeilen)} | Pruefungen {bestanden}/{len(pruefungen)}")
    if probleme:
        print("  FAIL:", probleme[:5])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
