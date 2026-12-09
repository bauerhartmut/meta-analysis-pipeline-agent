"""Offline-Re-Analyse Teil C: S002 mit Tabellen-Armzahlen.

Read-only auf einer Kopie der Lauf-DB (die Volltexte liegen neben ihr). Kein
Modell, kein Netz. Geprueft wird:

1. welche Tabellen der Textlayer als Armzahlen-Tabelle hergibt und welche er
   ablehnt (mit Grund),
2. wie viele der 34 S002-Effektzeilen danach belegt auf `hedges_g` stehen,
3. ob die beiden publizierten Paare (S002/R001, S002/R002) damit erreichbar
   sind - und wenn nicht, warum,
4. was `build_analysis` aus denselben Zeilen macht (ein Lauf, keine Behauptung).

Ergebnis: berichte/07_tabellen_arme.md und berichte/tabellen_arme.json.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from research_agent.database import Database                      # noqa: E402
from research_agent.meta import reading                           # noqa: E402
from research_agent.meta.pooling import build_analysis, standardize  # noqa: E402
from research_agent.meta.studies import (ensure_study_schema,      # noqa: E402
                                        get_study_sample,
                                        link_publication_to_study,
                                        register_publication,
                                        register_study)

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
KOPIE = os.path.join(LAUF, "lauf_tabellen.db")
BERICHT = os.path.join(LAUF, "berichte", "07_tabellen_arme.md")
JSON_PFAD = os.path.join(LAUF, "berichte", "tabellen_arme.json")
REFERENZ = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten",
                        "effect_size_reconstruction.json")
S002 = "arxiv:2505.00036"
STUDIE = "S002"


def kopiere_db() -> Database:
    for endung in ("", "-wal", "-shm"):
        ziel = KOPIE + endung
        if os.path.exists(ziel):
            os.remove(ziel)
    quelle = sqlite3.connect(DB)
    ziel = sqlite3.connect(KOPIE)
    try:
        quelle.backup(ziel)
    finally:
        ziel.close()
        quelle.close()
    return Database(KOPIE)


def aufraeumen() -> None:
    for endung in ("", "-wal", "-shm"):
        ziel = KOPIE + endung
        if os.path.exists(ziel):
            os.remove(ziel)


def quelle_text(db: Database) -> str:
    zeile = db.get_source_text_for_source(S002)
    return db.read_source_text(zeile["id"]) if zeile else ""


def skalen(db: Database) -> dict:
    """Wie viele Zeilen stehen auf welcher Skala?"""
    aus = {}
    for zeile in db.get_study_effects(source_id=S002):
        if not int(zeile.get("quote_start") or -1) >= 0:
            aus["ohne_beleg"] = aus.get("ohne_beleg", 0) + 1
            continue
        _, _, skala, grund = standardize(zeile)
        key = skala or ("abgestanden: " + grund[:48])
        aus[key] = aus.get(key, 0) + 1
    return aus


def konvertierte(db: Database) -> list:
    aus = []
    for zeile in db.get_study_effects(source_id=S002):
        if str(zeile.get("n_source") or "") != "table_reported":
            continue
        est, se, skala, grund = standardize(zeile)
        aus.append({"id": zeile.get("id"),
                    "vergleich": zeile.get("comparison") or "",
                    "zeitpunkt": zeile.get("time_point") or "",
                    "n_treatment": zeile.get("n_treatment"),
                    "n_control": zeile.get("n_control"),
                    "skala": skala, "g": est, "se_g": se, "grund": grund})
    return aus


def publizierte_paare() -> list:
    """Die beiden S002-Paare der Rekonstruktion - mit ihren gedruckten Armen."""
    with open(REFERENZ, "r", encoding="utf-8") as fh:
        tabelle = json.load(fh)
    aus = []
    for eintrag in tabelle.get("effekte", []):
        if eintrag.get("Study_ID") != STUDIE:
            continue
        aus.append({"effekt": "%s/%s" % (eintrag["Study_ID"],
                                         eintrag["Report_ID"]),
                    "methode": eintrag.get("methode") or "",
                    "beta": eintrag.get("beta"),
                    "n_treatment": eintrag.get("n_treatment"),
                    "n_control": eintrag.get("n_control"),
                    "autoren_g": eintrag.get("autoren_g")})
    return aus


def hauptteil() -> dict:
    db = kopiere_db()
    try:
        text = quelle_text(db)
        befunde = reading.table_arm_counts(text)
        ensure_study_schema(db)
        register_study(db, STUDIE, design="RCT (Feldexperiment)")
        register_publication(db, "P-" + STUDIE, doi="", source_id=S002)
        link_publication_to_study(db, "P-" + STUDIE, STUDIE,
                                  "Volltext der Quelle im Lauf")
        vorher = skalen(db)
        lauf = reading.inherit_table_arm_counts(db, STUDIE, text=text,
                                                dry_run=False)
        nachher = skalen(db)
        zeilen = db.get_study_effects(source_id=S002)
        analyse = build_analysis(zeilen)
        return {
            "zeichen": len(text),
            "tabellen": [{k: t[k] for k in ("caption", "beleg", "bedingungen",
                                            "werte", "studie", "zeitpunkt",
                                            "verschoben")}
                         for t in befunde["tabellen"]],
            "abgelehnte_tabellen": [{k: t[k] for k in ("caption", "grund")}
                                    for t in befunde["abgelehnt"]],
            "vorher": vorher, "nachher": nachher,
            "vererbt": lauf["vererbt"], "abgestanden": lauf["abgestanden"],
            "zeilen": len(zeilen),
            "konvertiert": konvertierte(db),
            "publiziert": publizierte_paare(),
            "analyse": {"usable": analyse.get("usable"),
                        "groups": {k: len(v.get("rows") or [])
                                   for k, v in (analyse.get("groups") or {}).items()}},
            "studie": {k: get_study_sample(db, STUDIE).get(k)
                       for k in ("n_total", "n_treatment", "n_control",
                                 "n_source")},
        }
    finally:
        aufraeumen()


def schreibe_md(d: dict) -> None:
    z = ["# Teil C: Armzahlen aus Tabellen (S002)", "",
         "Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Jede",
         "Zahl stammt aus dem gespeicherten Volltext oder aus der Rekonstruktions-",
         "tabelle; der Leser prueft seine Belege gegen `fulltext[start:end]`.", "",
         "Die Zuordnung Zeile -> Tabelle haengt an gedruckten Belegen: die",
         "Ueberschrift ueber dem Zitat nennt die Studie, das Zitat nennt den",
         "Zeitpunkt, und Tabellenkopf plus Ueberschrift nennen beides. Die",
         "normalisierte `population`-Spalte wird dafuer nicht mehr gelesen.", "",
         "## 1. Was der Textlayer als Armzahlen-Tabelle hergibt", ""]
    for t in d["tabellen"]:
        z += ["* `%s` (Study %s, %s)" % (t["caption"], t["studie"] or "-",
                                         t["zeitpunkt"] or "-"),
              "  * Beleg: `%s`" % t["beleg"],
              "  * Bedingungen: %s" % ", ".join(t["bedingungen"]),
              "  * Werte: %s" % t["werte"],
              "  * Zeilenschild `N` verschoben: %s"
              % ("ja" if t["verschoben"] else "nein")]
    if not d["tabellen"]:
        z.append("keine akzeptierte Tabelle")
    z += ["", "Abgelehnt (mit Grund):", ""]
    for t in d["abgelehnte_tabellen"]:
        z.append("* `%s` - %s" % (t["caption"], t["grund"]))
    z += ["", "## 2. S002-Effektzeilen vor und nach der Vererbung", "",
          "| Stand | Skala/Status | Zeilen |", "|---|---|---|"]
    for stand, werte in (("vorher", d["vorher"]), ("nachher", d["nachher"])):
        for key, n in sorted(werte.items()):
            z.append("| %s | %s | %d |" % (stand, key, n))
    z += ["", "Vererbt: %d von %d Zeilen. Abgestanden: %d Zeilen."
          % (len(d["vererbt"]), d["zeilen"], len(d["abgestanden"])), "",
          "| Zeile | Vergleich | Zeitpunkt | Arme | g | SE | danach |",
          "|---|---|---|---|---|---|---|"]
    for k in d["konvertiert"]:
        z.append("| `%s` | %s | %s | %s/%s | %s | %s | %s |" % (
            k["id"], k["vergleich"][:48], k["zeitpunkt"] or "-",
            k["n_treatment"], k["n_control"],
            "%.6f" % k["g"] if k["g"] is not None else "-",
            "%.6f" % k["se_g"] if k["se_g"] is not None else "-",
            (k["skala"] and "auf `%s`" % k["skala"]) or k["grund"] or "-"))
    gruende = {}
    for e in d["abgestanden"]:
        gruende[e["grund"]] = gruende.get(e["grund"], 0) + 1
    z += ["", "Warum %d Zeilen keine Tabellen-Arme bekommen:"
          % len(d["abgestanden"]), "",
          "| Grund | Zeilen |", "|---|---|"]
    for grund, n in sorted(gruende.items(), key=lambda p: -p[1]):
        z.append("| %s | %d |" % (grund, n))
    z += ["", "## 3. Die publizierten S002-Paare", "",
          "| Paar | Methode | n1/n2 (Rekonstruktion) | Autoren-g | im Text gedruckt |",
          "|---|---|---|---|---|"]
    for p in d["publiziert"]:
        z.append("| %s | %s | %s/%s | %s | %s |" % (
            p["effekt"], p["methode"], p["n_treatment"], p["n_control"],
            p["autoren_g"], "siehe Abschnitt 1"))
    z += ["", "Die Frage \"wie nahe an den publizierten Werten\" ist fuer diese",
          "beiden Paare **nicht** beantwortbar, und zwar aus zwei Gruenden, die",
          "im Lauf belegt sind: R001 wird vom Extraktor nie als `b = 0.014`",
          "gelesen, und R002 ist eine Regression ueber Study 2, deren",
          "Balancetabelle (A.8) eine zerstueckelte Kopfzeile hat - der Leser",
          "steht dort absichtlich still. Die vererbten Arme gehoeren zu Study 1",
          "(A.2/A.3) und damit zu einem anderen Schaetzer; ein Vergleich der",
          "g-Werte waere ein Vergleich zweier Fragen.", "",
          "## 4. Was `build_analysis` aus denselben Zeilen macht", "",
          "`usable` = %s Zeilen, Gruppen: %s" % (
              d["analyse"]["usable"], ", ".join(
                  "%s (%d Zeilen)" % (k, v)
                  for k, v in (d["analyse"]["groups"] or {}).items()) or "-"),
          "", "## 5. Studie", "",
          "| n_total | n_treatment | n_control | n_source |", "|---|---|---|---|",
          "| %s | %s | %s | %s |" % (
              d["studie"]["n_total"], d["studie"]["n_treatment"],
              d["studie"]["n_control"], d["studie"]["n_source"] or "-"), "",
          "Die Studie traegt hier bewusst **keine** Armzahl: S002 druckt zwei",
          "Tabellen (sofort und langfristig) mit verschiedenen Zahlen. Eine",
          "Studienzahl muesste eine der beiden waehlen - das waere eine",
          "Entscheidung, keine Lesung. Die Arme stehen deshalb an der Zeile",
          "(`n_source='table_reported'`), mit Kopfzeilen-Beleg in der Tabelle.", ""]
    with open(BERICHT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(z) + "\n")


def main() -> int:
    d = hauptteil()
    with open(JSON_PFAD, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)
    schreibe_md(d)
    print("geschrieben:", BERICHT)
    print("tabellen=%d abgelehnt=%d vererbt=%d konvertiert=%d" % (
        len(d["tabellen"]), len(d["abgelehnte_tabellen"]),
        len(d["vererbt"]), len(d["konvertiert"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
