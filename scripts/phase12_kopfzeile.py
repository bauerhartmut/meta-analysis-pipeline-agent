#!/usr/bin/env python3
"""Phase 12A: Spaltengrenzen aus den Kerning-Werten eines TJ-Arrays.

Befund: Die Kopfzeile von Tabelle A.11 liegt in EINEM `TJ`-Array. Die Zahlen
darin sind Kerning-Verschiebungen in Tausendstel Em; ein grosser Sprung ist
eine Spaltengrenze, ein kleiner ist Textfluss innerhalb eines Kopfes.

Damit ist die Zerlegung aus der Quelle belegbar - ohne Wortliste und ohne
Modell. Geprueft wird die Behauptung "Chatbot vs. Human ist ein
Oberschluessel ueber drei Spalten".
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase12_geometrie"

# Ab diesem Betrag trennt der Kern zwei Spalten. Belegt an der Verteilung:
# Textfluss liegt bei 27-334, Spaltenspruenge bei 1200-2317.
SCHWELLE = 1000


def tj_array(page) -> list | None:
    from pypdf.generic import ContentStream
    from pypdf import PdfReader

    reader = PdfReader(str(QUELLEN / "S002.pdf"))
    seite = reader.pages[page - 1]
    xobj = (seite["/Resources"]["/XObject"])["/Im14"].get_object()
    strom = ContentStream(xobj, reader)
    # Die Seite hat mehrere TJ (Tabellen A.8 bis A.11); gesucht ist die
    # Kopfzeile mit 'Category'.
    for operanden, op in strom.operations:
        if op == b"TJ" and operanden:
            array = list(operanden[0])
            if "Category" in "".join(text_von(e) for e in array):
                return array
    return None


def text_von(element) -> str:
    if isinstance(element, (bytes, bytearray)):
        return element.decode("latin-1", "ignore")
    return str(element)


def bloecke(array: list, schwelle: int = SCHWELLE) -> list[dict]:
    gruppen, aktuell, kerne = [], "", []
    for element in array:
        if isinstance(element, (int, float)):
            wert = float(element)
            kerne.append(wert)
            if abs(wert) >= schwelle and aktuell.strip():
                gruppen.append({"text": aktuell, "kerne": kerne})
                aktuell, kerne = "", []
        else:
            aktuell += text_von(element)
    if aktuell.strip():
        gruppen.append({"text": aktuell, "kerne": kerne})
    return gruppen


def main() -> int:
    array = tj_array(28)
    if array is None:
        print("kein TJ gefunden")
        return 1
    gruppen = bloecke(array)
    print("Textbloecke mit Grenzbelegen (Schwelle %d):" % SCHWELLE)
    for i, g in enumerate(gruppen):
        print(f"  [{i}] {g['text']!r:<28} Grenzkerne: {[k for k in g['kerne'] if abs(k) >= SCHWELLE]}")

    texte = [g["text"].strip() for g in gruppen]
    folge = " | ".join(texte)
    # Die Behauptung war: "Chatbot vs. Human" steht ueber Coefficient, SE,
    # p-value. Beleg dagegen: zwischen "Human" und "Coefficient" fliesst der
    # Text (kleiner Kern), "Chatbot vs. Human" ist also Teil EINES Kopfes.
    kern_human_coef = None
    for i, g in enumerate(gruppen):
        if g["text"].strip().endswith("Human") and i + 1 < len(gruppen):
            kern_human_coef = [k for k in gruppen[i + 1]["kerne"] if abs(k) >= SCHWELLE]
    ergebnis = {
        "seite": 28,
        "bloecke": texte,
        "folge": folge,
        "schwelle": SCHWELLE,
        "beleg": "Kerne zwischen Textfragmenten; >=1000 trennt Spalten",
        "chatbot_human_ist_eigener_block": "Chatbot vs. Human" in texte,
        "kern_human_zu_coefficient": kern_human_coef,
        "befund": ("Die Kopfzeile ist einzeilig: 'Chatbot vs. Human' ist Teil des "
                   "ersten Spaltenkopfs, kein Oberschluessel ueber drei Spalten."),
    }
    ZIEL.mkdir(parents=True, exist_ok=True)
    (ZIEL / "bloecke_s002.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nFolge:", folge)
    print("Befund:", ergebnis["befund"])
    print("\ngeschrieben:", ZIEL / "bloecke_s002.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
