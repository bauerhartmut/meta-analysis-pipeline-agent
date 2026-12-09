"""Offline-Sensitivitaetslauf Teil C: S003 mit abgeleiteter Armzahl (N/k).

Read-only auf einer Kopie der Lauf-DB. Kein Modell, kein Netz. Der Lauf macht
genau einen Schritt weiter als Teil C: S003 (`pmc:PMC12367540`) druckt **keine**
Armzahl, aber ein Gesamt-N und eine Bedingungszahl. Daraus folgt N/k je
Bedingung - als ausdrueckliche Annahme, nicht als Lesung.

Geprueft wird:

1. ob das Gesamt-N (900) und die Bedingungszahl (12) mit verifiziertem Span
   (`fulltext[start:end] == quote`) im gespeicherten Volltext stehen,
2. ob `set_study_sample` die Ableitung mit `n_source='derived_equal_split'`
   und beiden Belegen speichert,
3. ob der Hauptlauf (ohne `sensitivitaet`) die Zeilen weiterhin verweigert und
   erst `sensitivitaet=True` ein g liefert,
4. wie weit dieses g von den publizierten Werten der Autoren entfernt liegt -
   und warum ein Restunterschied bleibt (die Autoren rechnen mit 150/150).

Ergebnis: berichte/08_s003_sensitivitaet.md und berichte/s003_sensitivitaet.json.
"""

from __future__ import annotations

import csv
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from research_agent.database import Database                        # noqa: E402
from research_agent.meta import reading                             # noqa: E402
from research_agent.meta.convert import g_from_or                   # noqa: E402
from research_agent.meta.pooling import standardize                 # noqa: E402
from research_agent.meta.studies import (ensure_study_schema,        # noqa: E402
                                         get_study_sample,
                                         link_publication_to_study,
                                         register_publication,
                                         register_study,
                                         set_study_sample)

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
KOPIE = os.path.join(LAUF, "lauf_s003.db")
BERICHT = os.path.join(LAUF, "berichte", "08_s003_sensitivitaet.md")
JSON_PFAD = os.path.join(LAUF, "berichte", "s003_sensitivitaet.json")
ROHDATEN = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten",
                        "effects_raw.csv")
GOLD = os.path.join("data", "meta_nachbau", "phase13_goldaudit",
                    "gold_referenz_v2.json")
QUELLE = "pmc:PMC12367540"
STUDIE = "S003"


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
    zeile = db.get_source_text_for_source(QUELLE)
    return db.read_source_text(zeile["id"]) if zeile else ""


def publiziert() -> dict:
    """Publizierte g-Werte je Report aus dem Goldaudit (keine Eingabe)."""
    with open(GOLD, encoding="utf-8") as datei:
        daten = json.load(datei)
    aus = {}
    for satz in daten.get("effekte") or []:
        if isinstance(satz, dict) and str(satz.get("id", "")).startswith("S003/"):
            aus[str(satz["id"])] = satz.get("gold_g_korrigiert",
                                            satz.get("gold_g"))
    return aus


def autoren_arme() -> dict:
    """Report -> gedruckte Armzahl JE ARM aus dem Autorendatensatz."""
    aus = {}
    with open(ROHDATEN, encoding="utf-8-sig", newline="") as datei:
        for zeile in csv.DictReader(datei, delimiter=";"):
            if (zeile.get("Study_ID") or "").strip() != "S003":
                continue
            bericht = (zeile.get("Report_ID") or "").strip()
            try:
                aus["S003/" + bericht] = {
                    "or": float(zeile.get("odds_ratio") or ""),
                    "n_treatment": int(float(zeile.get("n_treatment") or 0)),
                    "n_control": int(float(zeile.get("n_control") or 0)),
                }
            except ValueError:
                continue
    return aus


def span_ok(text: str, quote: str, start: int, ende: int) -> bool:
    return bool(quote) and start >= 0 and text[start:ende] == quote


def zahl(wert) -> str:
    if wert is None:
        return "-"
    if isinstance(wert, float) and wert == int(wert):
        return str(int(wert))
    return str(wert)


def seite() -> str:
    return os.path.join(LAUF, "berichte")


def main() -> int:
    db = kopiere_db()
    try:
        text = quelle_text(db)
        if not text:
            print("FEHLER: kein gespeicherter Volltext fuer %s" % QUELLE)
            return 1
        befund = reading.equal_split_sample(text)

        # Beide Belege muessen woertlich im gespeicherten Text stehen.
        n_ok = span_ok(text, befund["n_quote"], befund["n_start"],
                       befund["n_end"])
        k_ok = span_ok(text, befund["k_quote"], befund["k_start"],
                       befund["k_end"])
        print("Volltext: %d Zeichen, N=%s (Span ok: %s), k=%s (Span ok: %s)"
              % (len(text), befund["n_total"], n_ok, befund["k"], k_ok))
        if befund["grund"]:
            print("Grund: %s" % befund["grund"])
        if not (n_ok and k_ok and befund["n_total"] and befund["k"]):
            print("Ergebnis: keine Ableitung - Beleg fehlt oder Span falsch.")
            return 1

        ensure_study_schema(db)
        register_study(db, STUDIE, design="RCT",
                       setting="Online-Debattenplattform (Prolific)")
        register_publication(db, "pub:" + QUELLE,
                             doi="10.1038/s41562-025-02194-6",
                             source_id=QUELLE)
        link_publication_to_study(db, "pub:" + QUELLE, STUDIE,
                                  "S003.xml, einzige Quelle der Studie")
        gesetzt = set_study_sample(
            db, STUDIE, n_total=befund["n_total"],
            quote=befund["n_quote"], quote_start=befund["n_start"],
            quote_end=befund["n_end"],
            reason="N und k gedruckt; gleiche Aufteilung ist eine Annahme",
            n_source="derived_equal_split", k_gruppen=befund["k"],
            k_quote=befund["k_quote"], k_start=befund["k_start"],
            k_end=befund["k_end"])
        studie = get_study_sample(db, STUDIE)
        print("Studie gesetzt: %s n_total=%s n_k=%s n_per_condition=%s "
              "n_source=%s" % (gesetzt, studie["n_total"], studie["n_k"],
                               studie["n_per_condition"], studie["n_source"]))

        vorher = {z["id"]: z for z in db.get_study_effects(source_id=QUELLE)}
        arme = autoren_arme()
        gold = publiziert()

        # Welche DB-Zeilen sind R001 und R002? Der **gedruckte** OR-Wert im
        # Autorendatensatz verbindet Bericht und Zeile - nicht die Reihenfolge
        # und nicht die Extraktionsnummer. Eine abgeleitete Armzahl gilt nur
        # fuer diese Zeilen: sie ist eine Aussage ueber eine Bedingung, nicht
        # ueber jeden Vergleich der Studie.
        ids_je_report = {}
        for kennung, satz in arme.items():
            ids_je_report[kennung] = [
                z["id"] for z in vorher.values()
                if str(z.get("effect_type") or "") == "or"
                and z.get("effect") is not None
                and abs(float(z["effect"]) - satz["or"]) < 1e-9]
        nur_ids = [i for ids in ids_je_report.values() for i in ids]
        print("Zeilen fuer R001/R002: %d von %d" % (len(nur_ids), len(vorher)))

        # Hauptlauf: das Gate muss die Ableitung verweigern.
        haupt = reading.inherit_arm_counts(db, STUDIE, dry_run=True,
                                           sensitivitaet=False,
                                           nur_ids=nur_ids)
        # Sensitivitaetslauf: nur jetzt darf vererbt werden.
        sens = reading.inherit_arm_counts(db, STUDIE, dry_run=False,
                                          sensitivitaet=True,
                                          nur_ids=nur_ids)

        lesen = {z["id"]: z for z in db.get_study_effects(source_id=QUELLE)}
        zeilen = []
        for kennung, ids in sorted(ids_je_report.items()):
            passagen = sorted((lesen[i] for i in ids if i in lesen),
                              key=lambda z: int(z.get("extraction_pass") or 99))
            if not passagen:
                continue
            zeile = passagen[0]
            haupt_est, _, _, haupt_grund = standardize(zeile)
            est, se, skala, grund = standardize(zeile, sensitivitaet=True)
            autoren = arme[kennung]
            conv = g_from_or(float(zeile["effect"]),
                             zeile.get("ci_low"), zeile.get("ci_high"),
                             ci_level=float(zeile.get("ci_level") or 0.95),
                             n1=autoren["n_treatment"],
                             n2=autoren["n_control"])
            zeilen.append({
                "id": zeile["id"], "kennung": kennung,
                "vergleich": zeile.get("comparison"),
                "passagen": [z["id"] for z in passagen],
                "n_treatment": zeile.get("n_treatment"),
                "n_control": zeile.get("n_control"),
                "n_source": zeile.get("n_source"),
                "hauptlauf_grund": haupt_grund,
                "hauptlauf_est": haupt_est,
                "est": est, "se": se, "skala": skala, "grund": grund,
                "publiziert": gold.get(kennung),
                "autoren_n": autoren,
                "autoren_g": conv.g if conv else None,
                "autoren_se": conv.se if conv else None,
            })

        daten = {"quelle": QUELLE, "studie": STUDIE,
                 "volltext_zeichen": len(text),
                 "beleg_n": {"quote": befund["n_quote"],
                             "start": befund["n_start"],
                             "end": befund["n_end"], "ok": n_ok},
                 "beleg_k": {"quote": befund["k_quote"],
                             "start": befund["k_start"],
                             "end": befund["k_end"], "ok": k_ok},
                 "design": befund["design"],
                 "n_total": befund["n_total"], "k": befund["k"],
                 "n_per_condition": befund["n_per_condition"],
                 "hauptlauf_gate": haupt["gate"],
                 "sensitivitaet_gate": sens["gate"],
                 "sensitivitaet_geschrieben": sens["geschrieben"],
                 "ids_je_report": ids_je_report, "zeilen": zeilen}
        with open(JSON_PFAD, "w", encoding="utf-8") as datei:
            json.dump(daten, datei, ensure_ascii=False, indent=1)
        schreibe_bericht(daten)
        for zeile in zeilen:
            print("%s %s: n=%s/%s g=%s publiziert=%s abweichung=%s"
                  % (zeile["kennung"], zeile["id"],
                     zahl(zeile["n_treatment"]), zahl(zeile["n_control"]),
                     zeile["est"], zeile["publiziert"],
                     (round(zeile["est"] - zeile["publiziert"], 9)
                      if zeile["est"] is not None
                      and zeile["publiziert"] is not None else "-")))
        print("Bericht: %s" % BERICHT)
        return 0
    finally:
        aufraeumen()


def schreibe_bericht(daten: dict) -> None:
    zeilen = daten["zeilen"]
    aus = [
        "# Teil C: S003 mit abgeleiteter Armzahl (N/k)",
        "",
        "Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Das ist",
        "eine **Sensitivitaetsanalyse**, kein Hauptlauf: die Armzahl ist aus",
        "einem gedruckten Gesamt-N und einer gedruckten Bedingungszahl",
        "gerechnet (`n_source='derived_equal_split'`), nicht gelesen.",
        "",
        "## 1. Die beiden Belege im Volltext",
        "",
        "| Groesse | Wert | Zitat | Span |",
        "|---|---|---|---|",
        "| Gesamt-N | %s | `%s` | %d-%d, `fulltext[start:end] == quote`: %s |"
        % (daten["n_total"], kurz(daten["beleg_n"]["quote"]),
           daten["beleg_n"]["start"], daten["beleg_n"]["end"],
           "ja" if daten["beleg_n"]["ok"] else "nein"),
        "| Bedingungszahl k | %s | `%s` | %d-%d, `fulltext[start:end] == quote`: %s |"
        % (daten["k"], kurz(daten["beleg_k"]["quote"]),
           daten["beleg_k"]["start"], daten["beleg_k"]["end"],
           "ja" if daten["beleg_k"]["ok"] else "nein"),
        "",
        "Gedrucktes Design: %s. `k` ist gegen das Produkt des Designs"
        " geprueft; eine Abweichung haette den Lauf abgestanden."
        % (", ".join(daten["design"]) or "-"),
        "",
        "## 2. Die Ableitung",
        "",
        "`n_per_condition = %s / %s = %s`, also je Arm %s. Die Gleichheit der"
        % (daten["n_total"], daten["k"], zahl(daten["n_per_condition"]),
           zahl(daten["n_per_condition"])),
        "Bedingungen steht **nicht** im Text: sie ist die Annahme, die den",
        "Lauf zur Sensitivitaet macht.",
        "",
        "| Gate | erlaubt | Gruende |",
        "|---|---|---|",
        "| Hauptlauf (`sensitivitaet=False`) | %s | %s |"
        % ("ja" if daten["hauptlauf_gate"]["erlaubt"] else "nein",
           "; ".join(daten["hauptlauf_gate"]["gruende"]) or "-"),
        "| Sensitivitaet (`sensitivitaet=True`) | %s | %s |"
        % ("ja" if daten["sensitivitaet_gate"]["erlaubt"] else "nein",
           "; ".join(daten["sensitivitaet_gate"]["gruende"]) or "-"),
        "",
        "## 3. Was `standardize` rechnet",
        "",
    ]
    for zeile in zeilen:
        aus.append("* `%s`: gelesen in %d Lesepaessen (%s); die Tabelle zeigt "
                   "den ersten." % (zeile["kennung"], len(zeile["passagen"]),
                                    ", ".join("`%s`" % p
                                              for p in zeile["passagen"])))
    aus += [
        "",
        "| Zeile | Vergleich | Arme | `n_source` | Hauptlauf | g (Sensitivitaet)"
        " | SE | publiziert | Abweichung |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for zeile in zeilen:
        abw = (zeile["est"] - zeile["publiziert"]) \
            if zeile["est"] is not None and zeile["publiziert"] is not None \
            else None
        aus.append(
            "| `%s` (%s) | %s | %s/%s | `%s` | %s | %s | %s | %s | %s |"
            % (zeile["id"], zeile["kennung"] or "?",
               str(zeile["vergleich"])[:44],
               zahl(zeile["n_treatment"]), zahl(zeile["n_control"]),
               zeile["n_source"],
               "verweigert: " + (zeile["hauptlauf_grund"] or "-"),
               zahl(zeile["est"]), zahl(zeile["se"]),
               zeile["publiziert"] if zeile["publiziert"] is not None else "-",
               ("%.6g" % abw) if abw is not None else "-"))
    aus += [
        "",
        "## 4. Warum ein Restunterschied bleibt",
        "",
        "Der publizierte Wert ist mit den **gedruckten** Autoren-Armen gerechnet.",
        "Der Autorendatensatz (`daten/effects_raw.csv`) nennt fuer S003 `%s/%s`"
        % (zahl((zeilen[0].get("autoren_n") or {}).get("n_treatment"))
           if zeilen else "-",
           zahl((zeilen[0].get("autoren_n") or {}).get("n_control"))
           if zeilen else "-"),
        "je Arm, nicht %s. Die Ableitung N/k ist also **nicht** die Aufteilung,"
        % zahl(daten["n_per_condition"]),
        "mit der die Autoren gerechnet haben: 900 Teilnehmende verteilen sich",
        "auf 12 Bedingungen, aber ein Vergleich fasst mehrere Bedingungen",
        "zusammen.",
        "",
        "| Zeile | Arme | g | SE |",
        "|---|---|---|---|",
    ]
    for zeile in zeilen:
        autoren = zeile.get("autoren_n") or {}
        aus.append("| `%s` | %s/%s (Autoren) | %s | %s |"
                   % (zeile["id"], zahl(autoren.get("n_treatment")),
                      zahl(autoren.get("n_control")),
                      zahl(zeile.get("autoren_g")), zahl(zeile.get("autoren_se"))))
    aus += [
        "",
        "Der Unterschied im Punktwert kommt allein aus der J-Korrektur: sie",
        "haengt an den Freiheitsgraden (n1 + n2 - 2). Der OR selbst ist",
        "gedruckt und wird nicht neu geschaetzt. Ein kleiner Unterschied ist",
        "deshalb kein Widerspruch, sondern die Folge der kleineren Arme.",
        "",
        "## 5. Grenzen",
        "",
        "* Die Ableitung ist eine Annahme ueber gleiche Aufteilung. Sie steht",
        "  im Datensatz (`n_source='derived_equal_split'`) und wird im",
        "  Hauptlauf verweigert; sie ist kein Ersatz fuer eine gedruckte Armzeile.",
        "* Die Autoren rechnen mit geclusterten Standardfehlern und zwei",
        "  Datenpunkten je Human-Human-Debatte. Dieses SE bildet der Lauf nicht",
        "  nach; verglichen wird der Punktwert, nicht die Praezision.",
        "* Ein Pool ueber beide Zeilen waere ein Pool aus einer Quelle",
        "  (`single_cluster_gate`), nicht zwei unabhaengige Einheiten - deshalb",
        "  steht hier kein gepoolter Wert.",
        "",
    ]
    with open(BERICHT, "w", encoding="utf-8") as datei:
        datei.write("\n".join(aus))


def kurz(text: str) -> str:
    """Ein Zitat auf eine Zeile bringen, damit die Tabelle lesbar bleibt."""
    zusammen = " ".join(str(text or "").split())
    return zusammen if len(zusammen) <= 90 else zusammen[:87] + "..."


if __name__ == "__main__":
    sys.exit(main())
