"""S006-Volltext deterministisch in Abschnitte setzen (0 Modellaufrufe).

Der ACM-Text kam als **eine** Zeile (111 093 Zeichen). `split_sections` findet
darin nur "Full text", und `_messages` kann keinen Ergebnis-Abschnitt
bevorzugen. Dieses Skript setzt Zeilenumbrueche vor die gedruckten
Abschnitts- und Tabellenueberschriften - nicht vor jede Zahl.

Regeln (nur Zeichen einfuegen, nie Zeichen aendern):

1. Laufzeile `Proc. ACM Hum.-Comput. Interact., Vol. 7` = Seitenumbruch.
2. Tabellen- und Abbildungsunterschriften `Table N.` / `Figure N.`.
3. Nummerierte Ueberschriften `1 INTRODUCTION`, `3.1 Method`,
   `6.1.2 Participants.` - Abschnittsnummer, Leerzeichen, Grossbuchstabe.

Die Pruefung am Ende vergleicht beide Texte ohne Leerraum: sie muessen gleich
sein, sonst bricht das Skript ab.

Ergebnis: neue Zeile in `source_texts` (die alte bleibt), Bericht
`berichte/s006_abschnitte.json`.
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from research_agent.database import Database                 # noqa: E402
from research_agent.research.fulltext import split_sections  # noqa: E402

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
BERICHTE = os.path.join(LAUF, "berichte")
QUELLE = "doi:10.1145/3579592"
TEXT_DATEI = os.path.join("data", "fulltext_inbox", "S006_10_1145_3579592.txt")

# Reihenfolge zaehlt: die Seitenlaufzeile zuerst, damit sie nicht in eine
# Tabellenunterschrift hineinschneidet.
MUSTER = [
    ("seite", re.compile(r"(?<!\n)(Proc\. ACM Hum\.-Comput\. Interact\., Vol\. 7)")),
    ("tabelle", re.compile(r"(?<!\n)(Table \d+\.)")),
    ("abbildung", re.compile(r"(?<!\n)(Figure \d+\.)")),
    ("ueberschrift", re.compile(
        r"(?<![0-9.\n])(\d{1,2}(?:\.\d{1,2}){0,3}) ([A-Z][A-Za-z][A-Za-z ,&\-]{2,50}?)"
        r"(?=[\.\s][A-Z]|\.)")),
    ("rueckenteil", re.compile(r"(?<!\n)(REFERENCES|ACKNOWLEDGMENTS)")),
]


def umbrechen(text: str) -> tuple[str, dict]:
    """Fuegt Umbrueche ein und zaehlt sie je Regel.

    Ueberschriften brauchen zwei Umbrueche: einen davor und einen danach.
    `_canonical_section` prueft die **ganze Zeile**; steht die Ueberschrift
    mit dem folgenden Absatz in einer Zeile, erkennt sie nichts.
    """
    einfuegen = []  # (position, text)
    zaehler = {}
    for name, muster in MUSTER:
        treffer = 0
        for treffer_muster in muster.finditer(text):
            treffer += 1
            einfuegen.append((treffer_muster.start(), "\n\n"))
            if name == "ueberschrift":
                einfuegen.append((treffer_muster.end(), "\n"))
        zaehler[name] = treffer

    ergebnis = text
    # Von hinten nach vorn, damit die Positionen gueltig bleiben.
    for stelle, text_teil in sorted(einfuegen, key=lambda x: -x[0]):
        ergebnis = ergebnis[:stelle] + text_teil + ergebnis[stelle:]
    return ergebnis, zaehler


def ohne_leerraum(text: str) -> str:
    return re.sub(r"\s+", "", text)


def main() -> int:
    db = Database(DB)
    alt = db.get_source_text_for_source(QUELLE)
    if not alt:
        print("FEHLER: kein Volltext fuer %s" % QUELLE)
        return 1
    # Immer aus der Originaldatei arbeiten: ein zweiter Lauf darf sich nicht
    # auf die Umbrueche des ersten Laufs stuetzen.
    with open(TEXT_DATEI, encoding="utf-8", errors="replace") as datei:
        roh = datei.read()
    if not roh.strip():
        print("FEHLER: %s ist leer" % TEXT_DATEI)
        return 1
    neu, zaehler = umbrechen(roh)
    print("alt: %d Zeichen, %d Zeilen | neu: %d Zeichen, %d Zeilen"
          % (len(roh), roh.count("\n") + 1, len(neu), neu.count("\n") + 1))
    print("Umbrueche:", zaehler)

    if ohne_leerraum(roh) != ohne_leerraum(neu):
        print("ABBRUCH: der Umbruch hat Zeichen geaendert.")
        return 2

    abschnitte = split_sections(neu)
    print("Abschnitte: %d" % len(abschnitte))
    for abschnitt in abschnitte:
        print("  %-14s %6d-%6d  %s"
              % (abschnitt["key"], abschnitt["start"], abschnitt["end"],
                 abschnitt["title"][:56]))

    os.makedirs(TEXT_DATEI.rsplit(os.sep, 1)[0] or ".", exist_ok=True)
    with open(TEXT_DATEI.replace(".txt", "_abschnitte.txt"), "w",
              encoding="utf-8") as datei:
        datei.write(neu)

    zeile = db.save_source_text(
        QUELLE, neu, kind="pdf",
        origin_url="lokal:S006_10_1145_3579592_abschnitte.txt (Umbruch gesetzt)",
        sections=abschnitte)
    if zeile is None:
        print("ABBRUCH: save_source_text hat nichts geschrieben.")
        return 3
    if not zeile.get("path"):
        print("Hinweis: Pfad blieb leer (Textdatei existierte schon).")
    print("neue Textzeile: %s (%d Zeichen, path=%s)"
          % (zeile["id"], zeile["chars"], zeile.get("path") or "-"))

    os.makedirs(BERICHTE, exist_ok=True)
    with open(os.path.join(BERICHTE, "s006_abschnitte.json"), "w",
              encoding="utf-8") as datei:
        json.dump({"quelle": QUELLE, "alte_textzeile": alt["id"],
                   "neue_textzeile": zeile["id"], "zeichen_alt": len(roh),
                   "zeichen_neu": len(neu), "umbrueche": zaehler,
                   "abschnitte": abschnitte}, datei, ensure_ascii=False,
                  indent=1)
    print("geschrieben: berichte/s006_abschnitte.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
