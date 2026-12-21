"""`python einfrieren_offen.py neu` schreibt die Pruefsummen, ohne `neu` werden sie geprueft: eigene Dateien, benutzte fremde Dateien, Version 2, Quelldaten, Volltexte."""
import csv
import hashlib
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ANALYSE = HIER.parent
ALT, BLUTDRUCK = "validierung_einsamkeit_20261221", "validierung_blutdruck_20261220"
FREMD = [f"{ALT}/{n}" for n in ("auswahl.py", "AUSWAHLREGELN.md", "manifest.json", "satz.csv")] + [f"{BLUTDRUCK}/{n}" for n in ("auswerten.py", "anweisung_neutral.md", "version2_eingefroren.json")]
ZIEL = HIER / "pruefsummen.json"
NACH_DEM_LAUF = {ZIEL.name, "ergebnis.json"}


def lf(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def volltext(z: dict) -> Path:
    return (ANALYSE / ALT if z["datensatz"] == "einsamkeit" else HIER) / "volltexte" / f"{z['pmcid']}.xml"


def stand() -> dict:
    return {**{p.name: lf(p) for p in sorted(HIER.iterdir()) if p.is_file() and p.name not in NACH_DEM_LAUF}, **{n: lf(ANALYSE / n) for n in FREMD}}


def pruefe() -> list:
    def roh(p, soll):
        return p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == soll

    def lade(p):
        return json.loads(p.read_text(encoding="utf-8"))
    soll, ist = lade(ZIEL)["dateien"], stand()
    neu, alt = lade(HIER / "manifest.json"), lade(ANALYSE / ALT / "manifest.json")
    fehler = [n for n in sorted(set(soll) | set(ist)) if soll.get(n) != ist.get(n)]
    fehler += [n for n, h in lade(ANALYSE / BLUTDRUCK / "version2_eingefroren.json")["dateien"].items() if lf(HIER.parents[1] / n) != h]
    fehler += [n for m, o in ((neu["quelle"], HIER), (alt["csv"], ANALYSE / ALT)) for n, x in m.items() if not roh(o / "quelle" / n, x["sha256"])]
    for z in csv.DictReader(open(HIER / "satz.csv", encoding="utf-8"), delimiter=";"):
        if not roh(volltext(z), (alt if z["datensatz"] == "einsamkeit" else neu)["volltexte"][z["pmcid"]]["sha256"]):
            fehler.append(z["pmcid"])
    return fehler


if __name__ == "__main__":
    if sys.argv[1:] == ["neu"]:
        if any((HIER / "antworten").glob("*")):
            sys.exit("Es gibt schon Modellantworten; neu einfrieren ist nicht mehr erlaubt")
        ZIEL.write_text(json.dumps({"hinweis": "SHA-256 mit Zeilenende LF", "dateien": stand()}, indent=1) + "\n", encoding="utf-8", newline="\n")
    fehler = pruefe()
    print("\n".join(fehler) or f"unveraendert: {len(stand())} Dateien, Version 2, Quelldaten und Volltexte")
    sys.exit(bool(fehler))
