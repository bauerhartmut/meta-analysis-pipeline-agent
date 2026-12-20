"""Legt die getrennte Auswertungskopie v2 an. Poolt nicht, ruft kein Modell auf.

Ort: <projekt>/audit_kopien/20261219_231601_v2, also ausserhalb von `laeufe/`.
Das Studio sieht die Kopie deshalb nicht als Lauf. Das Original wird nur gelesen.
Die alten Berichte liegen unveraendert in `berichte_original/`, alle alten
Tabellen und Zeilen bleiben in der Datenbank. Neu sind nur Tabellen mit `v2_`.
"""
import csv
import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

HIER = Path(__file__).parent
PROJEKT = Path("data/projekte/smartphone-sucht-und-schlafqualitaet")
ORIGINAL = PROJEKT / "laeufe/20261219_231601"
ZIEL = PROJEKT / "audit_kopien/20261219_231601_v2"
if ZIEL.exists():
    raise SystemExit(f"{ZIEL} gibt es schon; nichts geändert.")
zeit = datetime.now(timezone.utc).isoformat(timespec="seconds")


def lies(pfad):
    return list(csv.DictReader(open(pfad, encoding="utf-8")))


review = json.loads((ORIGINAL / "berichte/review.json").read_text(encoding="utf-8"))
alt = {z["pmcid"]: z for z in review["zeilen"] if z["entscheidung"] != "human_rejected"}
regel = {z["pmcid"]: z for z in lies(HIER / "lauf_v02/entscheidungen.csv")}
audit = {z["pmcid"]: z for z in lies("analysis/smartphone_audit_20261220/02_studien.csv")}
lesung = {}
for z in audit.values():
    soll = z["urteil"]
    art = z["korrelationsart"] if z["korrelationsart"] in ("Pearson", "Spearman") else "unklar"
    if z["pmcid"] == "PMC13018123":
        stand = "ausgeschlossen"
    elif z["pmcid"] in ("PMC11280214", "PMC10624267", "PMC12513410"):
        stand = "ungeklärt"
    elif z["pmcid"] in alt or z["pmcid"] in ("PMC12450477", "PMC8611562"):
        stand = art
    else:
        stand = "nicht geeignet"
    lesung[z["pmcid"]] = dict(nr=z["nr"], stand=stand, r=z["r_original"], n=z["n_geprueft"], art=art, grund=z["begruendung"])
for name in ("pruefsatz_handurteile.csv", "handurteile_rest.csv"):
    for z in lies(HIER / name):
        stand = {"kandidat_pearson": "Pearson", "kandidat_spearman": "Spearman", "unsicher": "ungeklärt"}.get(z["erwartet"], "nicht geeignet")
        lesung[z["pmcid"]] = dict(nr="", stand=stand, r=z["r"], n=z["n"], art=z["art"], grund=z["grund"])
assert len(lesung) == 109 and set(lesung) == set(regel)

(ZIEL / "berichte").mkdir(parents=True)
shutil.copytree(ORIGINAL / "berichte", ZIEL / "berichte_original")
shutil.copytree(ORIGINAL / "fulltext", ZIEL / "fulltext")
shutil.copytree(HIER / "lauf_v02", ZIEL / "berichte/regelwerk_schattenlauf_v02")
quelle = sqlite3.connect(f"file:{(ORIGINAL / 'lauf.db').resolve().as_posix()}?mode=ro&immutable=1", uri=True)
db = sqlite3.connect(ZIEL / "lauf.db")
quelle.backup(db)
quelle.close()
db.executescript("""
CREATE TABLE v2_studien (pmcid TEXT PRIMARY KEY, nr TEXT, stand TEXT, r REAL, r_gedruckt TEXT, korrelationsart TEXT, n INTEGER,
  original_r REAL, original_n INTEGER, regel_urteil TEXT, regel_gruende TEXT, grund TEXT, entschieden_durch TEXT, freigabe TEXT);
CREATE TABLE v2_historie (nr INTEGER PRIMARY KEY AUTOINCREMENT, zeit TEXT, pmcid TEXT, aktion TEXT, vorher TEXT, nachher TEXT, grund TEXT, beleg TEXT, durch TEXT);
CREATE TRIGGER v2_historie_fest1 BEFORE UPDATE ON v2_historie BEGIN SELECT RAISE(ABORT, 'Historie ist unveränderlich'); END;
CREATE TRIGGER v2_historie_fest2 BEFORE DELETE ON v2_historie BEGIN SELECT RAISE(ABORT, 'Historie ist unveränderlich'); END;
CREATE VIEW v2_pearson AS SELECT * FROM v2_studien WHERE stand = 'Pearson';
CREATE VIEW v2_spearman AS SELECT * FROM v2_studien WHERE stand = 'Spearman';
CREATE VIEW v2_ungeklaert AS SELECT * FROM v2_studien WHERE stand = 'ungeklärt';
""")
AUFTRAG, KI = "Nutzerauftrag vom 2026-12-20", "KI-Lesung, keine menschliche Prüfung"


def zahl(t, typ):
    try:
        return typ(t)
    except (TypeError, ValueError):
        return None


def historie(pmcid, aktion, vorher, nachher, grund, beleg, durch):
    db.execute("INSERT INTO v2_historie (zeit,pmcid,aktion,vorher,nachher,grund,beleg,durch) VALUES (?,?,?,?,?,?,?,?)",
               (zeit, pmcid, aktion, vorher, nachher, grund, beleg, durch))


historie("", "Kopie angelegt", "laeufe/20261219_231601", ZIEL.name, "Original bleibt unverändert, keine Berechnung", "original_pruefsummen.json", AUFTRAG)
for p, l in sorted(lesung.items(), key=lambda x: (x[1]["nr"] or "T", x[0])):
    a, e = alt.get(p), regel[p]
    auftrag = p in ("PMC13018123", "PMC12003382")
    db.execute("INSERT INTO v2_studien VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (p, l["nr"], l["stand"], zahl(l["r"], float), l["r"], l["art"], zahl(l["n"], int), a and a["effect"], a and a["n"],
                e["urteil"], e["gruende"], l["grund"], AUFTRAG if auftrag else KI,
                "entfällt" if l["stand"] in ("ausgeschlossen", "nicht geeignet") else "offen"))
    vor = f"gepoolt, r = {a['effect']}, n = {a['n']}" if a else "nicht im Pool"
    if p == "PMC13018123":
        historie(p, "ausgeschlossen", vor, "nicht im Datensatz", "zurückgezogen am 2026-09-08", "PubMed: Retracted Publication; Mitteilung PMC13595562", AUFTRAG)
    elif p == "PMC12003382":
        historie(p, "n korrigiert", vor, "r = 0.40, n = 527", "719 ausgegebene, 527 gültige Bögen",
                 "a total of 527 valid questionnaires were collected", AUFTRAG)
    elif l["stand"] in ("Pearson", "Spearman", "ungeklärt"):
        aktion = ("zurückgestellt" if l["stand"] == "ungeklärt" else "getrennt geführt") if a else \
            ("als ungeklärt geführt" if l["stand"] == "ungeklärt" else "als Kandidat vorgemerkt")
        historie(p, aktion, vor, f"{l['stand']}: r = {l['r']}, n = {l['n']}", l["grund"], e["gruende"], KI)
db.commit()
for tab in ("v2_studien", "v2_pearson", "v2_spearman", "v2_ungeklaert", "v2_historie"):
    c = db.execute(f"SELECT * FROM {tab}")
    with open(ZIEL / "berichte" / f"{tab}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([d[0] for d in c.description])
        w.writerows(c)
db.close()
(ZIEL / "HINWEIS.md").write_text(f"""# Auswertungskopie v2 (angelegt {zeit})

Kopie von `laeufe/20261219_231601`. Das Original bleibt unverändert.
Es wurde nichts neu berechnet, und es gibt hier kein gepooltes Ergebnis.

- `lauf.db`: alle alten Tabellen, dazu `v2_studien`, `v2_historie` und die Sichten `v2_pearson`, `v2_spearman`, `v2_ungeklaert`
- `berichte_original/`: die alten Berichte, unverändert. Sie enthalten das alte Ergebnis mit 12 Studien.
- `berichte/`: die neuen Tabellen und der Schattenlauf

Jede Studie mit Wert steht auf `freigabe = offen`. Gelesen hat sie eine KI,
kein Mensch. Das Protokoll wurde nachträglich geändert
(`analysis/smartphone_regelwerk_20261220/00_protokollaenderung_v2.md`).
""", encoding="utf-8")
