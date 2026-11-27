#!/usr/bin/env python3
"""PAGR-02, Aufgabe 4: Zusammensetzung des Benchmarks.

Berichtet Studien und Goldzellen getrennt, zeigt Dominanz, Statusverteilung,
Belegtypen, Outcome-Typen und die Verknuepfungsqualitaet der Goldzellen.

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python zusammensetzung.py
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
GOLD = BENCH / "pagr01" / "pagr_gold.csv"
AUDIT = BENCH / "pagr01" / "pagr_audit.csv"
VERK = HERE / "verknuepfung.csv"
KAND = BENCH / "pool_kandidaten.jsonl"
RECORDS = BENCH / "records_validation.jsonl"
AUS_JSON = HERE / "zusammensetzung.json"
AUS_MD = HERE / "zusammensetzung.md"

STATUS = ["R1", "R2", "U1", "U2", "U3"]


def main() -> int:
    gold = list(csv.DictReader(GOLD.open(encoding="utf-8")))
    audit = list(csv.DictReader(AUDIT.open(encoding="utf-8")))
    verk = {r["nct"]: r for r in csv.DictReader(VERK.open(encoding="utf-8"))}
    kandidaten = {json.loads(z)["nct"]: json.loads(z) for z in KAND.read_text(encoding="utf-8").splitlines() if z.strip()}
    records = {json.loads(z)["provenance"]["nct"]: json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()}

    je_studie: dict[str, dict] = defaultdict(lambda: {"zellen": 0, **{s: 0 for s in STATUS}})
    for r in audit:
        e = je_studie[r["study_id"]]
        e["zellen"] += 1
        e[r["solvability_status"]] += 1

    gold_je_studie = Counter(r["study_id"] for r in gold)
    belegtypen = Counter(r["source_type"] for r in gold)
    status_gold = Counter(r["solvability_status"] for r in gold)
    outcome_typ = Counter()
    for nct in gold_je_studie:
        outcome_typ[(records[nct]["context"]["outcome_type"], nct)] += 0

    zeilen = []
    for nct in sorted(je_studie):
        k = kandidaten.get(nct, {})
        design = k.get("design", {})
        rec = records.get(nct, {})
        zeilen.append({
            "nct": nct,
            "klasse": verk.get(nct, {}).get("klasse", ""),
            "publikationsart": verk.get(nct, {}).get("publikationsart", ""),
            "phase": ",".join(design.get("phases", []) or []),
            "maskierung": design.get("masking", ""),
            "enrollment": design.get("enrollment"),
            "outcome_typ": rec.get("context", {}).get("outcome_type", ""),
            "zellen": je_studie[nct]["zellen"],
            "goldzellen": gold_je_studie.get(nct, 0),
            **{s: je_studie[nct][s] for s in STATUS},
        })

    gesamt = len(audit)
    gold_gesamt = len(gold)
    max_zellen = max(gold_je_studie.values())
    top4 = sum(sorted(gold_je_studie.values(), reverse=True)[:4])
    studien_mit_gold = len(gold_je_studie)
    klassen_studien = Counter(z["klasse"] for z in zeilen)
    klassen_gold = Counter()
    for nct, n in gold_je_studie.items():
        klassen_gold[verk[nct]["klasse"]] += n

    zellen_klasse: Counter[str] = Counter()
    for r in audit:
        zellen_klasse[verk[r["study_id"]]["klasse"]] += 1

    summary = {
        "version": "PAGR-02",
        "studien_verknuepft": len(zeilen),
        "studien_mit_gold": studien_mit_gold,
        "zellen_gesamt": gesamt,
        "goldzellen": gold_gesamt,
        "loesbarkeitsquote": round(gold_gesamt / gesamt, 4),
        "status_gold": dict(status_gold),
        "belegtypen_gold": dict(belegtypen),
        "max_goldzellen_einer_studie": max_zellen,
        "max_anteil": round(max_zellen / gold_gesamt, 4),
        "top4_anteil": round(top4 / gold_gesamt, 4),
        "studien_je_klasse": dict(sorted(klassen_studien.items())),
        "goldzellen_je_klasse": dict(sorted(klassen_gold.items())),
        "zellen_je_klasse": dict(sorted(zellen_klasse.items())),
        "outcome_typen": dict(Counter(z["outcome_typ"] for z in zeilen)),
        "phasen": dict(Counter(z["phase"] or "NA" for z in zeilen)),
        "maskierung": dict(Counter(z["maskierung"] or "NONE" for z in zeilen)),
        "je_studie": zeilen,
        "dominanz_gate_10_prozent": max_zellen / gold_gesamt <= 0.10,
    }
    AUS_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = [
        "# PAGR-02: Zusammensetzung des Benchmarks",
        "",
        "Studien und Goldzellen werden getrennt berichtet. Eine Studie mit sechs",
        "Zellen traegt sechsmal so viel Gewicht wie eine Studie mit einer Zelle;",
        "die Zellzahl ist deshalb keine unabhaengige Stichprobe.",
        "",
        "## Kennzahlen",
        "",
        f"* verknuepfte Studien: **{len(zeilen)}**",
        f"* Studien mit mindestens einer Goldzelle: **{studien_mit_gold}**",
        f"* Registerzellen insgesamt: **{gesamt}**, davon Gold: **{gold_gesamt}** (Loesbarkeit {summary['loesbarkeitsquote']:.1%})",
        f"* groesste Studie: **{max_zellen} Goldzellen** = {summary['max_anteil']:.1%} aller Goldzellen",
        f"* vier groesste Studien: **{top4} Goldzellen** = {summary['top4_anteil']:.1%}",
        f"* 10-%-Dominanzgrenze eingehalten: **{'ja' if summary['dominanz_gate_10_prozent'] else 'nein'}**",
        "",
        "## Verknuepfungsqualitaet",
        "",
        "| Klasse | Studien | Goldzellen |",
        "|---|---|---|",
    ]
    for k in ("A_identisch", "B_inhaltlich", "C_eingeschraenkt", "D_sachfremd", "E_ohne_ergebnisse"):
        md.append(f"| {k} | {klassen_studien.get(k, 0)} | {klassen_gold.get(k, 0)} |")
    md += [
        "",
        "## Je Studie",
        "",
        "| NCT | Klasse | Phase | Maskierung | Outcome-Typ | Zellen | Gold | R1 | R2 | U3 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for z in zeilen:
        md.append(
            f"| {z['nct']} | {z['klasse']} | {z['phase'] or 'NA'} | {z['maskierung'] or 'NONE'} | "
            f"{z['outcome_typ'] or '-'} | {z['zellen']} | {z['goldzellen']} | {z['R1']} | {z['R2']} | {z['U3']} |"
        )
    md += [
        "",
        "## Belegtypen der Goldzellen",
        "",
        "| Quelle | Zellen |",
        "|---|---|",
    ]
    for k, v in belegtypen.most_common():
        md.append(f"| {k} | {v} |")
    md += [
        "",
        "## Befund",
        "",
        f"Die 44 Goldzellen stammen aus {studien_mit_gold} Studien, aber vier Studien",
        f"liefern {top4} Zellen ({summary['top4_anteil']:.1%}). Die strukturelle Obergrenze",
        "liegt bei sechs Zellen je Studie (zwei Arme x [n, Mittelwert, SD]), sodass",
        f"bei {gold_gesamt} Zellen mindestens {max_zellen} Zellen auf eine Studie entfallen.",
        "Eine 10-%-Grenze ist mit dieser Zellzahl nicht erreichbar; dafuer braucht es",
        "mindestens 60 Goldzellen oder eine Zellkappung je Studie.",
        "",
        f"{klassen_gold.get('C_eingeschraenkt', 0)} Goldzellen stammen aus eingeschraenkt",
        "verknuepften Publikationen (Meta-Analyse, Plattformstudie). Fuer Benchmark A",
        "(reine Extraktion) sind sie brauchbar, solange die Publikation als solche",
        "dokumentiert ist; fuer Benchmark B (Dokumentidentifikation) zaehlen sie als",
        "Fehlfall, nicht als Extraktionsfehler.",
        "",
    ]
    AUS_MD.write_text("\n".join(md), encoding="utf-8")

    print(json.dumps({k: v for k, v in summary.items() if k != "je_studie"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
