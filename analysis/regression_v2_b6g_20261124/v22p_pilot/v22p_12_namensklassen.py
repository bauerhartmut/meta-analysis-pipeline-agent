"""Namensklassen der Record-Armbezeichnungen (reine Diagnose).

Drei Klassen, keine Zuordnung, keine Synonyme:

    generisch        Control, Placebo, Usual care, Standard care, Sham, ...
    arm_spezifisch   Basic, Plus, Standard, Arm A, Gruppe 1, Vitamin D, Dosis ...
    komponente       Interventionsbestandteile (mehrere Komponenten, Prozess-,
                     Ziel- oder Umgebungssprache)

Die Klassifikation ist selbst regelbasiert und damit fehleranfaellig; was nicht
eindeutig passt, bleibt ``mehrdeutig``. Es wird nichts gebunden.

Zusaetzlich: Kreuztabelle Orientierung x woertlicher Armname, damit die
Fallzahlen sich auf 20 abbilden.

Ausgabe: v22p_12_namensklassen.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
DIAGNOSE = OUT / "v22p_11_armdiagnose.json"

GENERISCH = (
    "control", "placebo", "usual care", "standard care", "routine care",
    "treatment as usual", "no intervention", "no treatment", "sham",
    "waitlist", "waiting list", "attention control", "standard treatment",
    "usual treatment", "comparison group", "no supplement",
)
ARM_MUSTER = (
    r"\barm\s*[a-z0-9]\b", r"\bgroup\s*[a-z0-9]\b", r"\bgruppe\s*[a-z0-9]\b",
    r"^basic$", r"^plus$", r"^standard$", r"\bintervention\s*[a-z0-9]\b",
    r"\b(vitamin|dose|dosage|high[- ]dose|low[- ]dose|supplementation)\b",
)
KOMPONENTEN_WOERTER = (
    "processes", "targeting", "environmental", "self-regulation", "cognition",
    "behaviour", "behavior", "component", "multilevel", "multi-level",
    "education", "counselling", "counseling", "training", "support",
)


def klassifiziere(name: str) -> tuple[str, str]:
    """(Klasse, Begruendung) - mehrdeutig bleibt mehrdeutig."""
    text = (name or "").strip().lower()
    if not text:
        return "mehrdeutig", "leerer Name"
    for wort in GENERISCH:
        if wort in text:
            return "generisch", f"enthaelt generische Rollenbezeichnung '{wort}'"
    treffer = [m for m in ARM_MUSTER if re.search(m, text)]
    komponenten = [w for w in KOMPONENTEN_WOERTER if w in text]
    verbunden = (" + " in text or " and " in text or "," in text
                 or len(text.split()) >= 6)
    if treffer and not komponenten:
        return "arm_spezifisch", f"Armmuster {treffer[0]!r}"
    if komponenten and (verbunden or len(komponenten) >= 2):
        return "komponente", f"Komponentensprache: {', '.join(komponenten[:3])}"
    if treffer:
        return "arm_spezifisch", f"Armmuster {treffer[0]!r}, zusaetzlich Komponentensprache"
    return "mehrdeutig", "kein Muster greift eindeutig"


def main() -> int:
    diagnose = json.loads(DIAGNOSE.read_text(encoding="utf-8"))
    faelle = diagnose["faelle"]

    kreuz: dict[str, dict[str, int]] = {
        "korrekt": {"ja": 0, "nein": 0},
        "falsch": {"ja": 0, "nein": 0},
        "unbekannt": {"ja": 0, "nein": 0},
    }
    klassen = {"generisch": 0, "arm_spezifisch": 0, "komponente": 0, "mehrdeutig": 0}
    zeilen = []

    for f in faelle:
        if f["orientierung"] == "arme_in_spalten":
            art = "korrekt" if f["achse_arm_gefunden"] in ("spalte", "beide") else (
                "falsch" if f["achse_arm_gefunden"] == "zeile" else "korrekt")
        elif f["orientierung"] == "arme_in_zeilen":
            art = "korrekt" if f["achse_arm_gefunden"] in ("zeile", "beide") else (
                "falsch" if f["achse_arm_gefunden"] == "spalte" else "korrekt")
        else:
            art = "unbekannt"
        kreuz[art]["ja" if f["arm_woertlich"] else "nein"] += 1

        klasse, begruendung = klassifiziere(f["armname_gesucht"])
        klassen[klasse] += 1
        zeilen.append({
            "record_id": f["record_id"], "arm": f["arm"],
            "record_arm": f["armname_gesucht"],
            "tabellenarme": (f["tabellenarme_zeilen"] + f["tabellenarme_spalten"])[:4],
            "orientierung": f["orientierung"], "achse": f["achse_arm_gefunden"],
            "woertlich": f["arm_woertlich"],
            "aehnlichster": f["aehnlichster_name"].get("kandidat", ""),
            "aehnlichkeit": f["aehnlichster_name"].get("wert", 0.0),
            "klasse": klasse, "klassenbegruendung": begruendung,
            "fehlerklasse": f["fehlerklasse"],
        })

    summe = sum(sum(v.values()) for v in kreuz.values())
    ergebnis = {
        "zweck": "Namensklassen der Record-Armbezeichnungen, reine Diagnose",
        "hinweis": "keine Zuordnung, keine Synonyme, keine Modellaufrufe",
        "faelle": summe,
        "kreuztabelle_orientierung_x_woertlich": kreuz,
        "namensklassen": klassen,
        "anteil_generisch": round(klassen["generisch"] / max(summe, 1), 3),
        "einzelfaelle": zeilen,
    }
    (OUT / "v22p_12_namensklassen.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "einzelfaelle"},
                     ensure_ascii=False, indent=1))
    for z in zeilen:
        print(f"  {z['record_id']:12} {z['arm']:12} {z['klasse']:16} "
              f"arm='{z['record_arm'][:34]:34}' naehe={z['aehnlichkeit']} "
              f"w={z['woertlich']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
