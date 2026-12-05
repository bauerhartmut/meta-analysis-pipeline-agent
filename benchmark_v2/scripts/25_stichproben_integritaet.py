"""Schritt 25: Integritaet der Validierungsstichprobe pruefen (nur lesend).

Fuenf Pruefungen, jede mit PASS/FAIL und Beleg:

1. Reproduzierbarkeit: dieselbe Ziehung mit Seed 20261205 liefert dieselben
   record_ids.
2. Kein Test-Split in der Stichprobe.
3. Keine Ueberschneidung mit den 40 Audit-Zeilen.
4. Goldwerte bleiben verborgen: kein Zahlenwert der gezogenen Zeilen steht in
   der CSV, und es gibt keine Wertspalte.
5. Unveraendert seit dem Commit: Datei ist committet und im Arbeitsbaum nicht
   modifiziert.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261205
UMFANG = 20


def git(*args: str) -> str:
    ergebnis = subprocess.run(
        ["git", *args], cwd=ROOT.parent, capture_output=True, text=True, check=False
    )
    return ergebnis.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    basis = ROOT / "audits" / "goldluecken_20261205"
    csv_pfad = basis / "validierung_20.csv"
    zeilen = list(csv.DictReader(csv_pfad.open(encoding="utf-8")))
    ids = [z["record_id"] for z in zeilen]

    records = [
        json.loads(l)
        for l in (ROOT / "runs" / args.run_id / "records.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    nach_id = {r["record_id"]: r for r in records}
    belege = json.loads((basis / "adjudikation_belege.json").read_text(encoding="utf-8"))
    audit = {z["record_id"] for z in belege["zeilen"]} | {
        z["record_id"] for z in belege["audit_exposed"]
    }

    ergebnisse: list[tuple[str, bool, str]] = []

    # 1 Reproduzierbarkeit
    rahmen = [
        r for r in records if r["record_id"] not in audit and r["document"]["split"] != "test"
    ]
    neu = random.Random(SEED).sample(rahmen, UMFANG)
    neu_ids = {r["record_id"] for r in neu}
    ergebnisse.append(
        (
            "Reproduzierbarkeit (Seed 20261205)",
            neu_ids == set(ids),
            f"Rahmen {len(rahmen)}, gezogen {len(neu_ids)}, Ueberschneidung "
            f"{len(neu_ids & set(ids))}/{UMFANG}",
        )
    )

    # 2 kein Test-Split
    test_ids = {i for i in ids if nach_id.get(i, {}).get("document", {}).get("split") == "test"}
    ergebnisse.append(("Kein Test-Split", not test_ids, f"Testfaelle: {len(test_ids)}"))

    # 3 keine Ueberschneidung mit den 40
    ueberschneidung = set(ids) & audit
    ergebnisse.append(
        ("Keine Ueberschneidung mit den 40 Audit-Zeilen", not ueberschneidung,
         f"Treffer: {len(ueberschneidung)}")
    )

    # 4 Goldwerte verborgen
    gold = {}
    for name in ("clean_gold", "challenge_set"):
        for zeile in (ROOT / name / "effects.jsonl").read_text(encoding="utf-8").splitlines():
            if zeile.strip():
                r = json.loads(zeile)
                gold[r["row_key"]] = r
    roh = csv_pfad.read_text(encoding="utf-8")
    werte_gefunden = []
    for i in ids:
        g = gold.get(nach_id[i]["provenance"]["row_key"], {})
        for arm in ("intervention", "comparator"):
            wert = (g.get(arm) or {}).get("value")
            if wert is None:
                continue
            text = f"{wert}".rstrip("0").rstrip(".") if "." in f"{wert}" else f"{wert}"
            if len(text) >= 3 and text in roh:
                werte_gefunden.append(f"{i}:{text}")
    spalten_ok = "value" not in (zeilen[0].keys() if zeilen else {})
    ergebnisse.append(
        (
            "Goldwerte verborgen",
            not werte_gefunden and spalten_ok,
            f"Wertspalte: {'nein' if spalten_ok else 'ja'}, gefundene Zahlen: {len(werte_gefunden)}",
        )
    )

    # 5 unveraendert seit Commit
    log = git("log", "--oneline", "-1", "--", str(csv_pfad.relative_to(ROOT.parent)))
    status = git("status", "--porcelain", "--", str(csv_pfad.relative_to(ROOT.parent)))
    ergebnisse.append(
        (
            "Unveraendert seit Commit",
            bool(log) and not status,
            f"Commit: {log or 'keiner'}, Arbeitsbaum: {'sauber' if not status else 'geaendert'}",
        )
    )

    t = [
        "# Integritaet der Validierungsstichprobe",
        "",
        f"Lauf `{args.run_id}`, Stichprobe `validierung_20.csv` ({len(ids)} Zeilen).",
        "",
        "| Pruefung | Ergebnis | Beleg |",
        "| --- | --- | --- |",
    ]
    for name, ok, beleg_text in ergebnisse:
        t.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {beleg_text} |")
    t += [
        "",
        "Alle Pruefungen laufen gegen die committete Datei und den Lauf, nicht gegen",
        "eine Kopie im Speicher. Ein FAIL heisst: die Stichprobe ist nicht mehr die",
        "vorab festgelegte, und jede Auswertung darauf waere nicht reproduzierbar.",
        "",
    ]
    ausgabe = Path(args.out) if args.out else basis / "stichproben_integritaet.md"
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    for name, ok, beleg_text in ergebnisse:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}: {beleg_text}")
    print(f"geschrieben: {ausgabe}")
    return 0 if all(ok for _, ok, _ in ergebnisse) else 1


if __name__ == "__main__":
    raise SystemExit(main())
