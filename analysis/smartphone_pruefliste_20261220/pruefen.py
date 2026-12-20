"""Unabhaengige Pruefung der Listen. Liest nur, rechnet nichts zusammen."""
import csv
import html
import json
import re
import sqlite3
import sys
from pathlib import Path

HIER = Path(__file__).parent
KOPIE = Path("data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2")
daten = json.loads((HIER / "daten.json").read_text(encoding="utf-8"))
db = sqlite3.connect(f"file:{(KOPIE / 'lauf.db').resolve().as_posix()}?mode=ro", uri=True)
stand = {p: (s, r, n) for p, s, r, n in db.execute("SELECT pmcid, stand, r_gedruckt, n FROM v2_studien")}
fehler, belege, mensch = [], 0, 0


def glatt(text):
    return re.sub(r"\s+", "", text)


gruppen = []
for datei, soll in daten.items():
    with open(HIER / datei, encoding="utf-8-sig", newline="") as f:
        reihen = list(csv.DictReader(f, delimiter=";"))
    gruppen.append({z["pmcid"] for z in reihen})
    if len(reihen) != int(re.search(r"\d+", datei).group()) or len(gruppen[-1]) != len(reihen):
        fehler.append(f"{datei}: falsche Anzahl {len(reihen)}")
    alt = {z["pmcid"]: z for z in soll}
    for z in reihen:
        p = z["pmcid"]
        for k, v in alt[p].items():
            if not k.startswith("mensch_") and z[k] != str(v if v is not None else ""):
                fehler.append(f"{p}: Spalte {k} wurde geändert")
        s, r, n = stand[p]
        if (s == "ungeklärt") != ("ungeklaert" in datei):
            fehler.append(f"{p}: falsche Liste")
        if "vorgemerkt" in datei and (float(z["r_gedruckt"]) != float(str(r).replace("−", "-")) or int(z["n"]) != n or not z["korrelationsart"].startswith(s)):
            fehler.append(f"{p}: weicht von der Lauf-Kopie ab: {z['r_gedruckt']}/{r}, {z['n']}/{n}, {z['korrelationsart']}/{s}")
        # Rohtext ohne Markup, unabhaengig vom Erzeuger gelesen
        xml = (KOPIE / "fulltext" / f"{p}.xml").read_text(encoding="utf-8")
        roh = glatt(html.unescape(re.sub(r"<[^>]+>", "", xml)))
        for k in ("zitat_satz", "handy_beleg", "handy_richtung_beleg", "schlaf_beleg", "schlaf_richtung_beleg", "korrelationsart_beleg", "n_beleg"):
            if z[k] and z[k] != "im Text nicht gefunden":
                belege += 1
                if glatt(z[k]) not in roh:
                    fehler.append(f"{p}: {k} steht nicht wörtlich im Volltext")
        for teil in z["zitat_tabelle"].split(" || ")[-1].split(" | "):
            if teil and glatt(teil) not in roh:
                fehler.append(f"{p}: Tabellenwert {teil} fehlt im Volltext")
        belegt = re.sub(r"(?<=\d),(?=\d)", ".", re.sub("[−–]", "-", " ".join((z["zitat_tabelle"], z["zitat_satz"], z["weitere_werte"]))))
        zahlen = [float(x) for x in re.findall(r"(?<![\d.])-?\d?\.\d+", belegt)]
        if (z["vorzeichen"] == "negativ") != bool(re.search("[-−–]", z["r_gedruckt"])):
            fehler.append(f"{p}: Vorzeichen passt nicht zu r")
        if z["schlaf_richtung"].startswith("hoch =") and z["schlaf_richtung_nachweis"] == "Richtung nicht gedruckt":
            fehler.append(f"{p}: Skalenrichtung ohne Beleg behauptet")
        for wert in re.findall(r"-?\d\.\d+", z["r_gedruckt"]):
            if float(wert) not in zahlen:
                fehler.append(f"{p}: r {wert} steht in keinem Beleg")
        m = {k: z[k].strip() for k in z if k.startswith("mensch_")}
        if m["mensch_status"] not in ("offen", "freigegeben", "abgelehnt"):
            fehler.append(f"{p}: ungültiger Status {m['mensch_status']!r}")
        if m["mensch_status"] != "offen":
            mensch += 1
            if not m["mensch_name"] or not re.fullmatch(r"\d{4}-\d\d-\d\d", m["mensch_datum"]):
                fehler.append(f"{p}: Name oder Datum fehlt")
            if m["mensch_status"] == "abgelehnt" and not m["mensch_kommentar"]:
                fehler.append(f"{p}: Begründung fehlt")
            if m["mensch_status"] == "freigegeben" and not (m["mensch_r"] and m["mensch_n"]):
                fehler.append(f"{p}: selbst gelesenes r oder n fehlt")
            elif m["mensch_status"] == "freigegeben" and not m["mensch_kommentar"] and (
                    m["mensch_r"].replace(",", ".") != z["r_gedruckt"] or m["mensch_n"] != z["n"]):
                fehler.append(f"{p}: eigener Wert weicht ab, Kommentar fehlt")
if gruppen[0] & gruppen[1]:
    fehler.append(f"in beiden Listen: {gruppen[0] & gruppen[1]}")
print(f"{len(gruppen[0])} vorgemerkt, {len(gruppen[1])} ungeklärt, Überschneidung {len(gruppen[0] & gruppen[1])}, "
      f"{belege} wörtliche Belege geprüft, {mensch} menschliche Urteile")
print("\n".join(fehler) or "keine Fehler")
sys.exit(bool(fehler))
