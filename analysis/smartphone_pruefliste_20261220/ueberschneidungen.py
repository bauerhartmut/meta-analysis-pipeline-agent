"""Vergleicht die 40 Studien mit allen 109 Volltexten auf gemeinsame Stichproben."""
import json
import sqlite3
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, ".")
from research_agent.meta import regelwerk as rw

KOPIE = Path("data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2")
BEWERTUNG = {
    ("PMC10624267", "PMC11280214"): "ein gemeinsamer Autorenname, andere Hochschulen: keine Überschneidung erkennbar",
    ("PMC10690946", "PMC13008961"): "gleiche Stichprobe; nur PMC10690946 druckt r, keine Doppelzählung",
    ("PMC10893754", "PMC13499313"): "nur ein gemeinsamer Autorenname, n 1315 und 6153: keine Überschneidung erkennbar",
    ("PMC12008721", "PMC12522340"): "verdächtig: gleiches Institut, vier gemeinsame Autoren, n 451, 68.7 % Frauen, fast gleiche Quoten, aber andere Erhebungszeit; nur PMC12522340 druckt r",
    ("PMC12513410", "PMC13222477"): "gemeinsame Namen sind Herausgeber der Zeitschrift, keine Autoren",
    ("PMC12832399", "PMC12900322"): "gleiche Arbeitsgruppe und Universität, Erhebung 2022 und 2025: keine Überschneidung erkennbar",
    ("PMC13183832", "PMC13635312"): "gleiche Daten: n, Mittelwerte, Streuungen und Korrelationen gleich",
}
db = sqlite3.connect(f"file:{(KOPIE / 'lauf.db').resolve().as_posix()}?mode=ro", uri=True)
stand = {p: (s, n) for p, s, n in db.execute("SELECT pmcid, stand, n FROM v2_studien")}
m = {}
for p, (_, n) in stand.items():
    art = rw.lies((KOPIE / "fulltext" / f"{p}.xml").read_text(encoding="utf-8"))
    m[p] = {**rw.merkmale(art), "n": n or rw.fallzahl(art, {}).get("n")}
aus = []
for a, b in combinations(sorted(stand), 2):
    if not {stand[a][0], stand[b][0]} & {"Pearson", "Spearman", "ungeklärt"}:
        continue
    x, y = m[a], m[b]
    gemein = {k: sorted(set(x[k]) & set(y[k])) for k in ("autoren", "orte", "zeiten")}
    if gemein["autoren"] or (x["n"] and x["n"] == y["n"]) or (gemein["orte"] and gemein["zeiten"]):
        aus.append({"paar": [a, b], "n": [x["n"], y["n"]], "gemeinsam": gemein, "bewertung_ki": BEWERTUNG[a, b]})
assert len(aus) == len(BEWERTUNG)
ziel = Path(__file__).with_name("ueberschneidungen.json")
ziel.write_text(json.dumps({"verglichen": len(stand), "paare": aus}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print(len(stand), "Studien,", len(aus), "auffällige Paare")
