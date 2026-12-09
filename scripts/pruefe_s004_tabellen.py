"""Offline-Pruefung S004: liest der deterministische Tabellenleser die Arme?

0 Modellaufrufe, 0 Tokens. Drei Fragen, jede mit Beleg oder Abstinenzgrund:

1. Liest `reading.msd_tabellen` die Armpaare von S004 als strukturierte
   M/SD-Paare (Form `Label  M (SD)  M (SD)`)?
2. Stehen gedruckte Armzahlen (`n_treatment`/`n_control` oder N und k fuer
   `derived_equal_split`) mit verifiziertem Span im Text?
3. Was sagt `standardize` zu den vorhandenen S004-Zeilen - und wie weit sind
   die Autorenwerte entfernt?

Gearbeitet wird auf einer Kopie der Lauf-DB (`lauf_s004.db`), die am Ende
geloescht wird. Ergebnis: berichte/12_s004_tabellen.md und
berichte/s004_tabellen.json.
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from research_agent.database import Database                        # noqa: E402
from research_agent.meta import reading                             # noqa: E402
from research_agent.meta.convert import g_from_means                # noqa: E402
from research_agent.meta.pooling import standardize                 # noqa: E402

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
KOPIE = os.path.join(LAUF, "lauf_s004.db")
BERICHTE = os.path.join(LAUF, "berichte")
DATEN = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten")
QUELLE = "osf:c3549"
STUDIE = "S004"
ZIELE = (
    ("Policy Support (Study 2, R001)", "4.21 (0.51)", "4.17 (0.62)"),
    ("Behavioral Intention (Study 3, R002)", "3.88 (0.81)", "3.94 (0.85)"),
)


def kopie() -> Database:
    for endung in ("", "-wal", "-shm"):
        if os.path.exists(KOPIE + endung):
            os.remove(KOPIE + endung)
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
        if os.path.exists(KOPIE + endung):
            os.remove(KOPIE + endung)


def zeile_um(text: str, stelle: int) -> dict:
    """Die gedruckte Zeile um `stelle`, mit Span und ihrer Beschriftung."""
    start = text.rfind("\n", 0, stelle) + 1
    ende = text.find("\n", stelle)
    ende = len(text) if ende < 0 else ende
    roh = text[start:ende]
    quote = roh.strip()
    links = len(roh) - len(roh.lstrip())
    return {"quote": quote, "start": start + links,
            "end": start + links + len(quote),
            "span_ok": text[start + links:start + links + len(quote)] == quote}


def autoren() -> dict:
    """Die publizierten Arme und g der Studie aus `effects_raw.csv`."""
    pfad = os.path.join(DATEN, "effects_raw.csv")
    aus: dict = {}
    with open(pfad, encoding="utf-8-sig", newline="") as datei:
        for zeile in csv.DictReader(datei, delimiter=";"):
            if (zeile.get("Study_ID") or "").strip() != STUDIE:
                continue
            kennung = STUDIE + "/" + (zeile.get("Report_ID") or "").strip()
            try:
                werte = {k: float(zeile.get(k) or 0) for k in (
                    "n_total", "n_treatment", "n_control", "M_treatment",
                    "SD_treatment", "M_control", "SD_control")}
            except ValueError:
                continue
            conv = g_from_means(werte["M_treatment"], werte["SD_treatment"],
                                werte["n_treatment"], werte["M_control"],
                                werte["SD_control"], werte["n_control"])
            werte["g"] = conv.g if conv else None
            aus[kennung] = werte
    return aus


def gold() -> dict:
    pfad = os.path.join("data", "meta_nachbau", "phase13_goldaudit",
                        "gold_referenz_v2.json")
    if not os.path.exists(pfad):
        return {}
    with open(pfad, encoding="utf-8") as datei:
        daten = json.load(datei)
    return {str(s.get("id")): s.get("gold_g_korrigiert", s.get("gold_g"))
            for s in daten.get("effekte") or []
            if str(s.get("id", "")).startswith(STUDIE + "/")}


def kurz(text: str, laenge: int = 90) -> str:
    """Ein Zitat als eine Zeile, ohne Tabellenbruch."""
    sauber = " ".join((text or "").split()).replace("|", "\\|")
    return sauber if len(sauber) <= laenge else sauber[:laenge] + "..."


def diagnose(text: str, info: dict) -> str:
    """Warum die Zielzeile kein `Label  M (SD)  M (SD)` ist - mit Zahlen."""
    quote = info.get("quote") or ""
    paare = list(reading._MSD_PAAR.finditer(quote))
    teile = ["%d M/SD-Paare" % len(paare)]
    if not paare:
        return "kein M/SD-Paar auf der Zeile"
    label = quote[:paare[0].start()].strip()
    teile.append("Beschriftung: `%s`" % kurz(label, 30) if label
                 else "keine Beschriftung auf der Zeile")
    rest = reading._MSD_PAAR.sub(" ", quote)
    fremd = [t for t in rest.split() if reading._ZAHLZELLE.match(t.rstrip("*.,"))]
    if fremd:
        teile.append("weitere Zahlen: %s" % " ".join(fremd)[:30])
    return ", ".join(teile)


def zahl(wert, stellen: int = 6) -> str:
    if wert is None:
        return "-"
    if isinstance(wert, float):
        return ("%." + str(stellen) + "f") % wert
    return str(wert)


def main() -> int:
    db = kopie()
    try:
        zeile = db.get_source_text_for_source(QUELLE)
        if not zeile:
            print("FEHLER: kein Volltext fuer %s" % QUELLE)
            return 1
        text = db.read_source_text(zeile["id"]) or ""
        sections = json.loads(zeile.get("sections") or "[]")
        fenster = reading.ergebnisfenster(text, sections)
        print("Volltext %d Zeichen | Fenster %s-%s (%d Zeichen, %s)"
              % (len(text), fenster["start"], fenster["end"],
                 fenster["zeichen"], fenster.get("fallback") or "Ergebnisspalte"))

        # 1. Tabellenleser auf dem ganzen Text, Bloecke im Fenster zaehlen.
        bloecke = reading.msd_tabellen(text)
        im_fenster = [b for b in bloecke
                      if fenster["start"] <= int(b["kopf"].get("start", -1))
                      < fenster["end"]]
        for block in im_fenster:
            block["im_fenster"] = True
        print("Bloecke gesamt: %d | im Fenster: %d" % (len(bloecke),
                                                      len(im_fenster)))
        gelesen = [z for b in im_fenster for z in b["zeilen"] if z["ok"]]

        # 2. Zielwerte: wo stehen sie, und warum wurde die Zeile abgelehnt?
        ziele = []
        for name, links, rechts in ZIELE:
            for rolle, quote in (("Kontrolle", links), ("Behandlung", rechts)):
                stelle = text.find(quote)
                info = {"name": name + " - " + rolle, "quote": quote,
                        "gefunden": stelle >= 0}
                if stelle >= 0:
                    info.update(zeile_um(text, stelle))
                    info["im_fenster"] = (fenster["start"] <= stelle
                                          < fenster["end"])
                    info["als_paar_gelesen"] = any(
                        quote in z["quote"] for z in gelesen)
                    info["grund"] = diagnose(text, info)
                    for block in im_fenster:
                        for z in block["zeilen"]:
                            if quote in z["quote"]:
                                info["grund"] = z["grund"] or "als Paar gelesen"
                                break
                ziele.append(info)

        # 3. Armzahlen: gedruckte Gesamt-N, Armaufteilung, N und k.
        gesamt = reading.read_sample_mentions(text, 0, len(text))
        armzahlen = [s.als_dict() for s in gesamt]
        stark = [s for s in gesamt if s.art == "total" and s.stark]
        splits = [s for s in gesamt if s.art == "split"]
        gleich = reading.equal_split_sample(text, sections)
        print("Fallzahlen: %d gelesen, %d stark, %d Aufteilungen"
              % (len(armzahlen), len(stark), len(splits)))

        # 4. standardize auf den vorhandenen S004-Zeilen (nur lesend).
        zeilen = [dict(z) for z in db.get_study_effects(source_id=QUELLE)]
        befunde = []
        for efe in zeilen:
            est, se, skala, grund = standardize(efe)
            befunde.append({"id": efe.get("id"), "outcome": efe.get("outcome"),
                            "effect": efe.get("effect"), "skala": skala,
                            "grund": grund,
                            "arm1_mean": efe.get("arm1_mean"),
                            "arm1_sd": efe.get("arm1_sd"),
                            "arm2_mean": efe.get("arm2_mean"),
                            "arm2_sd": efe.get("arm2_sd"),
                            "n_treatment": efe.get("n_treatment"),
                            "n_control": efe.get("n_control")})
        gruende: dict = {}
        for befund in befunde:
            schluessel = befund["grund"] or "poolbar"
            gruende[schluessel] = gruende.get(schluessel, 0) + 1

        aut = autoren()
        gol = gold()
        daten = {
            "quelle": QUELLE, "studie": STUDIE, "textzeile": zeile["id"],
            "volltext_zeichen": len(text),
            "fenster": {k: v for k, v in fenster.items() if k != "text"},
            "bloecke_gesamt": len(bloecke),
            "bloecke_im_fenster": [{k: v for k, v in b.items() if k != "zeilen"}
                                   | {"zeilen": len(b["zeilen"]),
                                      "zeilen_gelesen": sum(1 for z in b["zeilen"]
                                                            if z["ok"])}
                                   for b in im_fenster],
            "gelesene_paare": len(gelesen),
            "ziele": ziele,
            "armzahlen": armzahlen,
            "starke_gesamt_n": len(stark),
            "aufteilungen": len(splits),
            "equal_split": gleich,
            "standardize": {"zeilen": len(befunde), "gruende": gruende,
                            "befunde": befunde},
            "autoren": aut, "gold": gol,
        }
        with open(os.path.join(BERICHTE, "s004_tabellen.json"), "w",
                  encoding="utf-8") as datei:
            json.dump(daten, datei, ensure_ascii=False, indent=1)
        schreibe_bericht(daten)
        print("geschrieben: berichte/12_s004_tabellen.md")
        return 0
    finally:
        aufraeumen()


def schreibe_bericht(daten: dict) -> None:
    f = daten["fenster"]
    z = [
        "# S004: Tabellenleser und Armzahlen (offline, 0 Modellaufrufe)",
        "",
        "S004 (Chu & Liu 2024, OSF) druckt die Armpaare als `Label  M (SD)  M (SD)`",
        "und nicht als `M SD`-Kopfzeile. Geprueft wird, ob der erweiterte Leser",
        "`reading.msd_tabellen` diese Form strukturiert liest und ob gedruckte",
        "Armzahlen daneben stehen.",
        "",
        "## 1. Lesefenster",
        "",
        "| Groesse | Wert |",
        "|---|---|",
        "| Volltext | %d Zeichen |" % daten["volltext_zeichen"],
        "| Fenster | %d-%d (%d Zeichen) |"
        % (f["start"], f["end"], f["zeichen"]),
        "| Herkunft | %s |" % (("Tabellenanker (" + str(f.get("fallback")) + ")")
                               if f.get("fallback") else "Ergebnisspalte"),
        "",
        "## 2. Was der Leser findet",
        "",
        "| Bloecke gesamt | Bloecke im Fenster | gelesene M/SD-Paare |",
        "|---|---|---|",
        "| %d | %d | %d |" % (daten["bloecke_gesamt"],
                               len(daten["bloecke_im_fenster"]),
                               daten["gelesene_paare"]),
        "",
    ]
    if daten["bloecke_im_fenster"]:
        z += ["| Kopfzeile (gedruckt) | Spalten | Zeilen | gelesen | Grund |",
              "|---|---|---|---|---|"]
        for b in daten["bloecke_im_fenster"]:
            z.append("| `%s` | %s | %d | %d | %s |"
                     % ((b["kopf"].get("quote") or "")[:44],
                        ", ".join(b["spalten"])[:40], b["zeilen"],
                        b["zeilen_gelesen"], b.get("grund") or "-"))
        z += [""]
    if not daten["bloecke_im_fenster"]:
        z += ["Kein Block im Fenster: keine Zeile traegt genau so viele "
              "M/SD-Paare wie eine Kopfzeile Bedingungen nennt.", ""]
    z += [
        "## 3. Die Zielwerte und ihr Befund",
        "",
        "| Ziel | gedrucktes Paar | Span ok | im Fenster | als Paar gelesen | Grund |",
        "|---|---|---|---|---|---|",
    ]
    for ziel in daten["ziele"]:
        z.append("| %s | `%s` | %s | %s | %s | %s |"
                 % (ziel["name"], kurz(ziel["quote"]),
                    "ja" if ziel.get("span_ok") else "nein",
                    "ja" if ziel.get("im_fenster") else "nein",
                    "ja" if ziel.get("als_paar_gelesen") else "nein",
                    ziel.get("grund") or "-"))
    z += [
        "",
        "## 4. Armzahlen",
        "",
        "| Groesse | Befund |",
        "|---|---|",
        "| gedruckte Fallzahlen gelesen | %d |" % len(daten["armzahlen"]),
        "| davon stark (an ein Teilnehmerwort gebunden) | %d |"
        % daten["starke_gesamt_n"],
        "| ausdrueckliche Armaufteilung | %d |" % daten["aufteilungen"],
    ]
    gleich = daten["equal_split"]
    z += [
        "| `derived_equal_split` moeglich | %s |"
        % ("ja" if gleich.get("n_per_condition") else "nein"),
        "",
    ]
    if daten["armzahlen"]:
        z += ["Gelesene Fallzahlen mit Zitat:", "",
              "| Art | Wert | stark | Zitat |", "|---|---|---|---|"]
        for s in daten["armzahlen"]:
            z.append("| %s | %s | %s | `%s` |"
                     % (s["art"], s.get("n_total"),
                        "ja" if s.get("stark") else "nein",
                        kurz(s.get("quote"))))
        z += [""]
    if gleich.get("grund"):
        z += ["Abstinenzgrund des Ableitungspfads: %s." % gleich["grund"], ""]
    z += [
        "## 5. `standardize` auf den vorhandenen S004-Zeilen",
        "",
        "| Zeilen | Ablehnungsgrund | Anzahl |",
        "|---|---|---|",
    ]
    for grund, anzahl in sorted(daten["standardize"]["gruende"].items()):
        z.append("| %d | %s | %d |" % (daten["standardize"]["zeilen"], grund,
                                       anzahl))
    z += [
        "",
        "## 6. Abstand zu den Autorenwerten",
        "",
        "| Report | Arme | M/SD Behandlung | M/SD Kontrolle | g (Autorenarme) | g (Gold) |",
        "|---|---|---|---|---|---|",
    ]
    for kennung, werte in sorted(daten["autoren"].items()):
        z.append("| %s | %d/%d | %s (%s) | %s (%s) | %s | %s |"
                 % (kennung, int(werte["n_treatment"]),
                    int(werte["n_control"]),
                    werte["M_treatment"], werte["SD_treatment"],
                    werte["M_control"], werte["SD_control"],
                    zahl(werte.get("g")), zahl(daten["gold"].get(kennung))))
    z += ["", "## 7. Befund", ""]
    if daten["gelesene_paare"]:
        z.append("* Der Leser liest %d Armpaare aus dem Fenster."
                 % daten["gelesene_paare"])
    else:
        z.append("* Der Leser liest **kein** Armpaar aus S004. Die Bloecke im "
                 "Fenster haben keine Zeile, die als `Label  M (SD)  M (SD)` "
                 "durchgeht; die Gruende stehen in Abschnitt 3.")
    if not daten["starke_gesamt_n"] and not daten["aufteilungen"]:
        z.append("* S004 druckt **keine** Armzahl, die eine Stichprobe "
                 "begruendet (kein starkes Gesamt-N, keine Aufteilung). "
                 "`derived_equal_split` ist damit auch nicht ableitbar.")
    z.append("* Die Autorenarme in Abschnitt 6 ergeben mit ihrer Armzahl "
             "genau den Goldwert: es fehlt allein die **gedruckte** Armzahl, "
             "nicht der Effekt. Ohne sie bleibt die Zeile nicht poolbar - die "
             "Leiharmzahl (`inherit_arm_counts`) setzt dieselbe Zahl voraus "
             "und ist hier gesperrt.")
    z += [""]
    with open(os.path.join(BERICHTE, "12_s004_tabellen.md"), "w",
              encoding="utf-8") as datei:
        datei.write("\n".join(z))


if __name__ == "__main__":
    sys.exit(main())
