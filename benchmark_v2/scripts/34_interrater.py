"""Schritt 34: Inter-Rater-Reliabilitaet der Adjudikation (zwei Personen blind).

Liest zwei ausgefuellte Boegen (`bogen_a.csv`, `bogen_b.csv`) und berichtet je
Kriterium Uebereinstimmung, Cohen's Kappa und die Faelle, die eine dritte
Adjudikation brauchen. Mit `--vorlage` werden leere Boegen aus der Vorlage
erzeugt.

Ein leerer oder halb ausgefuellter Bogen wird nicht als Ergebnis ausgegeben:
die Auswertung meldet dann ausdruecklich, dass sie nicht belastbar ist, und
nennt die Zahl der bewerteten Paare.

Kappa-Formel identisch zu `22_kappa.py`. Keine Modellaufrufe, keine Goldaenderung.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KRITERIEN = ("vollstaendig", "korrekt", "statistiktyp_eindeutig")
ERLAUBT = {
    "vollstaendig": {"ja", "nein", "teilweise"},
    "korrekt": {"ja", "nein", "teilweise"},
    "statistiktyp_eindeutig": {"ja", "nein"},
}


def kappa(a: list[str], b: list[str]) -> tuple[float, float]:
    sys.path.insert(0, str(ROOT / "scripts"))
    mod = importlib.import_module("22_kappa")
    return mod.kappa(a, b)


def lies(pfad: Path) -> list[dict]:
    with pfad.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def norm(wert: str) -> str:
    return (wert or "").strip().lower()


def vorlage_schreiben(ziel_a: Path, ziel_b: Path, quelle: Path) -> None:
    basis = lies(quelle)
    kopf = list(basis[0].keys())
    for ziel in (ziel_a, ziel_b):
        if ziel.exists():
            continue
        with ziel.open("w", encoding="utf-8", newline="\n") as fh:
            writer = csv.DictWriter(fh, fieldnames=kopf, lineterminator="\n")
            writer.writeheader()
            for zeile in basis:
                leer = {k: ("" if k in KRITERIEN or k in ("begruendung", "korrekturwert") else zeile[k]) for k in kopf}
                writer.writerow(leer)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default="audits/goldluecken_20261205/adjudikation_38")
    parser.add_argument("--vorlage", action="store_true", help="leere Boegen A und B anlegen")
    args = parser.parse_args()

    ziel = ROOT / args.dir
    pfad_a, pfad_b = ziel / "bogen_a.csv", ziel / "bogen_b.csv"
    if args.vorlage:
        vorlage_schreiben(pfad_a, pfad_b, ziel / "bogen.csv")
        print(f"Vorlagen: {pfad_a.name}, {pfad_b.name}")
        if not pfad_a.exists() or not pfad_b.exists():
            return 1

    if not (pfad_a.exists() and pfad_b.exists()):
        print("ABBRUCH: bogen_a.csv oder bogen_b.csv fehlt (mit --vorlage anlegen)")
        return 2

    a, b = lies(pfad_a), lies(pfad_b)
    if len(a) != len(b):
        print(f"ABBRUCH: {len(a)} Zeilen in A, {len(b)} in B")
        return 2
    ids_a = [z["record_id"] for z in a]
    ids_b = [z["record_id"] for z in b]
    if ids_a != ids_b:
        print("ABBRUCH: Reihenfolge der record_ids unterscheidet sich")
        return 2

    ergebnis = {}
    konflikte: list[dict] = []
    for krit in KRITERIEN:
        paare = [(norm(za[krit]), norm(zb[krit])) for za, zb in zip(a, b)
                 if norm(za[krit]) or norm(zb[krit])]
        ungueltig = [(x, y) for x, y in paare if x not in ERLAUBT[krit] or y not in ERLAUBT[krit]]
        vollstaendig = [(x, y) for x, y in paare if x and y]
        if vollstaendig:
            beob, k = kappa([x for x, _ in vollstaendig], [y for _, y in vollstaendig])
        else:
            beob, k = 0.0, 0.0
        ergebnis[krit] = {
            "bewertete_paare": len(vollstaendig),
            "nur_eine_seite": len(paare) - len(vollstaendig),
            "uebereinstimmung": round(beob, 4),
            "kappa": round(k, 4),
            "ungueltige_werte": len(ungueltig),
            "verteilung_a": dict(Counter(x for x, _ in vollstaendig)),
            "verteilung_b": dict(Counter(y for _, y in vollstaendig)),
        }

    for za, zb in zip(a, b):
        abweichend = [krit for krit in KRITERIEN if norm(za[krit]) != norm(zb[krit])]
        if abweichend:
            konflikte.append(
                {
                    "nr": za["nr"],
                    "record_id": za["record_id"],
                    "studie": za["studie"],
                    "kriterien": abweichend,
                    "a": {k: za[k] for k in abweichend},
                    "b": {k: zb[k] for k in abweichend},
                }
            )

    faelle = len(a)
    voll_a = sum(1 for z in a if all(norm(z[k]) for k in KRITERIEN))
    voll_b = sum(1 for z in b if all(norm(z[k]) for k in KRITERIEN))
    bewertbar = min(voll_a, voll_b) > 0 and all(
        ergebnis[k]["bewertete_paare"] == voll_a == voll_b for k in KRITERIEN
    )
    status = "belastbar" if (bewertbar and voll_a == faelle == voll_b) else (
        "teilweise" if bewertbar else "nicht auswertbar"
    )

    bericht = {
        "faelle": faelle,
        "vollstaendig_bewertet_a": voll_a,
        "vollstaendig_bewertet_b": voll_b,
        "status": status,
        "kriterien": ergebnis,
        "konflikte": konflikte,
        "konfliktquote": round(len(konflikte) / faelle, 4) if faelle else 0.0,
        "hinweis": "Kappa auf einer gezielten Typkonflikt-Auswahl beschreibt die "
                   "Beurteilbarkeit dieser 38 Faelle, nicht des gesamten Goldstandards.",
    }
    (ziel / "interrater.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    md = [
        "# Inter-Rater-Reliabilitaet der Adjudikation",
        "",
        f"Faelle: {faelle} | vollstaendig bewertet: A {voll_a}, B {voll_b}",
        f"Status: **{status}**",
        "",
    ]
    if status == "nicht auswertbar":
        md += [
            "Es liegen keine beidseitig bewerteten Paare vor. Diese Datei enthaelt",
            "deshalb **keine** Uebereinstimmungswerte — ein Kappa von 0,00 waere hier",
            "kein Ergebnis, sondern ein leeres Feld.",
            "",
        ]
    else:
        md += [
            "| Kriterium | bewertete Paare | Uebereinstimmung | Cohen's Kappa |",
            "| --- | ---: | ---: | ---: |",
            *[
                f"| {k} | {v['bewertete_paare']} | {v['uebereinstimmung']:.3f} | {v['kappa']:.3f} |"
                for k, v in ergebnis.items()
            ],
            "",
            f"Faelle mit Abweichung: {len(konflikte)} von {faelle} "
            f"({len(konflikte) / faelle:.3f}); sie gehen in die dritte Adjudikation.",
            "",
        ]
    md += [
        "## Grenzen",
        "",
        "- Kappa setzt Unabhaengigkeit voraus; zwei Personen am selben Paket mit",
        "  derselben Anleitung teilen deren Schwaechen. Die Zahl misst Beurteilbarkeit,",
        "  nicht Wahrheit.",
        "- Die 38 Faelle sind eine gezielte Typkonflikt-Auswahl. Keine Hochrechnung auf",
        "  den Goldstandard.",
        "",
    ]
    with (ziel / "interrater.md").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    with (ziel / "adjudikation_noetig.csv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("nr,record_id,studie,kriterien,bewertung_a,bewertung_b,adjudiziert,begruendung\n")
        for k in konflikte:
            fh.write(
                f'{k["nr"]},{k["record_id"]},{k["studie"]},"{";".join(k["kriterien"])}",'
                f'"{json.dumps(k["a"], ensure_ascii=False)}","{json.dumps(k["b"], ensure_ascii=False)}",,\n'
            )

    print(f"Status: {status} | vollstaendig A {voll_a}/{faelle}, B {voll_b}/{faelle} | Konflikte {len(konflikte)}")
    for k, v in ergebnis.items():
        print(f"  {k}: Paare {v['bewertete_paare']}, Uebereinstimmung {v['uebereinstimmung']:.3f}, Kappa {v['kappa']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
