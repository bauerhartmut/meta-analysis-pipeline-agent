"""Schritt 23: Validierungsstichprobe festlegen (nur lesend).

Zieht 20 Kontrollfaelle aus dem restlichen Benchmark, **bevor** irgendein Wert
dieser Faelle gelesen wird. Auswahlkriterien, Rahmen und Seed stehen damit fest,
bevor ein Befund entsteht — so verlangt es die Projektregel zur Stichprobe.

Rahmen:

- alle Records des Laufs,
- ohne die 40 Audit-Zeilen (38 Train/Dev + 2 `audit_exposed`),
- ohne Test-Split (Test bleibt unangetastet),
- Ziehung ohne Zuruecklegen, Seed 20261205.

Der Bogen enthaelt je Fall Studie, Split, Outcome, Zeitpunkt und den
Registry-Anspruch (Typ, Streuung, n), aber **nicht** den Zahlenwert und nicht
die Belegzelle: die zweite Person muss den Wert selbst in der Publikation
finden. Genau das prueft, ob das Auditverfahren auch unbekannte Goldprobleme
findet.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261205
UMFANG = 20
SPALTEN = (
    "nr",
    "record_id",
    "studie",
    "split",
    "outcome",
    "zeitpunkt",
    "registry_typ",
    "registry_streuung",
    "registry_n",
    "gold_felder",
    "typ_tabelle",
    "streuung_tabelle",
    "n_am_wert",
    "analysis_population",
    "evidenz_situation",
    "urteil",
    "kommentar",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    basis = ROOT / "audits" / "goldluecken_20261205"
    belege = json.loads((basis / "adjudikation_belege.json").read_text(encoding="utf-8"))
    audit_ids = {z["record_id"] for z in belege["zeilen"]}
    audit_ids |= {z["record_id"] for z in belege["audit_exposed"]}

    records = [
        json.loads(l)
        for l in (ROOT / "runs" / args.run_id / "records.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    rahmen = [
        r
        for r in records
        if r["record_id"] not in audit_ids and r["document"]["split"] != "test"
    ]
    if len(rahmen) < UMFANG:
        raise SystemExit(f"Rahmen zu klein: {len(rahmen)} < {UMFANG}")

    ziehung = random.Random(SEED).sample(rahmen, UMFANG)
    ziehung.sort(key=lambda r: (r["provenance"]["study_id"], r["record_id"]))

    gold = {}
    for name in ("clean_gold", "challenge_set"):
        for zeile in (ROOT / name / "effects.jsonl").read_text(encoding="utf-8").splitlines():
            if zeile.strip():
                r = json.loads(zeile)
                gold[r["row_key"]] = r

    zeilen = []
    for nummer, r in enumerate(ziehung, start=1):
        g = gold.get(r["provenance"]["row_key"], {})
        a = g.get("intervention") or {}
        zeilen.append(
            {
                "nr": nummer,
                "record_id": r["record_id"],
                "studie": r["provenance"]["study_id"],
                "split": r["document"]["split"],
                "outcome": (r.get("outcome") or {}).get("target", ""),
                "zeitpunkt": (r.get("timepoint") or {}).get("target", ""),
                "registry_typ": a.get("value_type") or "",
                "registry_streuung": a.get("spread_type") or "",
                "registry_n": a.get("n") if a.get("n") is not None else "",
                "gold_felder": ",".join(sorted(c["field"] for c in r["gold"]["cells"])),
                "typ_tabelle": "",
                "streuung_tabelle": "",
                "n_am_wert": "",
                "analysis_population": "",
                "evidenz_situation": "",
                "urteil": "",
                "kommentar": "",
            }
        )

    ausgabe = Path(args.out) if args.out else basis / "validierung_20.csv"
    with ausgabe.open("w", encoding="utf-8", newline="") as fh:
        import csv

        schreiber = csv.DictWriter(fh, fieldnames=SPALTEN)
        schreiber.writeheader()
        for z in zeilen:
            schreiber.writerow(z)

    md = [
        "# Validierungsstichprobe: 20 Kontrollfaelle",
        "",
        f"Lauf `{args.run_id}`, Seed **{SEED}**, Ziehung ohne Zuruecklegen.",
        "",
        "- Rahmen: alle Records ohne die 40 Audit-Zeilen, Test-Split ausgeschlossen.",
        f"- Rahmenumfang: **{len(rahmen)}** Faelle, gezogen: **{len(ziehung)}**.",
        "- Festgelegt vor jeder Einsicht in Werte oder Tabellen dieser Faelle.",
        "",
        "Der Bogen (`validierung_20.csv`) enthaelt bewusst **keinen Zahlenwert** und",
        "keine Belegzelle. Die zweite Person sucht den Wert selbst in der Publikation",
        "und traegt Typ, Streuung, Fallzahl am Wert, Population und Urteil ein. Damit",
        "prueft der Bogen, ob das Auditverfahren auch bislang unbekannte Goldprobleme",
        "findet.",
        "",
        "| Nr | record_id | Studie | Split | Outcome | Zeitpunkt | Gold-Felder |",
        "| ---: | --- | --- | --- | --- | --- | --- |",
    ]
    for z in zeilen:
        md.append(
            f"| {z['nr']} | `{z['record_id']}` | {z['studie']} | {z['split']} "
            f"| {z['outcome'][:40]} | {z['zeitpunkt'][:30]} | {z['gold_felder']} |"
        )
    md += [
        "",
        "Die Auswertung erfolgt zusammen mit den 38 Auditfaellen: Rohuebereinstimmung,",
        "Cohens Kappa, Konfusionsmatrix, Uebereinstimmung je Feld und Konfliktquote",
        "(`22_kappa.py --rater1 A.csv --rater2 B.csv`).",
        "",
    ]
    md_pfad = ausgabe.with_suffix(".md")
    md_pfad.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe} und {md_pfad}")
    print(f"Rahmen {len(rahmen)}, gezogen {len(ziehung)}, Seed {SEED}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
