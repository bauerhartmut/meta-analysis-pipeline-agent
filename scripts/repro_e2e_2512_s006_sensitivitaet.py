"""Sensitivitaetslauf S006: abgeleitete Armzahl (N/k = 1496/8 = 187/187).

Read-only auf einer Kopie der Lauf-DB. Kein Modell, kein Netz. Grundlage sind
zwei gedruckte Groessen (Gesamt-N und Design) und zwei gedruckte Tabellenpaare,
gelesen von `reading.msd_paare` ueber den Spaltennamen `None` und das
Zeilenlabel `Msg. Eff.`. Die Aufteilung 187/187 ist eine **Annahme**
(`n_source='derived_equal_split'`), kein gelesener Armwert.

Der Hauptlauf verweigert diese Zeile; nur `sensitivitaet=True` konvertiert sie
nach Hedges' g. Verglichen wird gegen den publizierten Wert der Autoren
(`effects_raw.csv` / Goldaudit: g = 0.195395169 mit 222/221).

Ergebnis: berichte/09_s006_sensitivitaet.md, berichte/s006_sensitivitaet.json.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from research_agent.database import Database                        # noqa: E402
from research_agent.meta import reading                             # noqa: E402
from research_agent.meta.convert import g_from_means, g_from_t       # noqa: E402
from research_agent.meta.pooling import standardize                  # noqa: E402
from research_agent.meta.studies import (ensure_study_schema,        # noqa: E402
                                         get_study_sample,
                                         link_publication_to_study,
                                         register_publication,
                                         register_study,
                                         set_study_sample)

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
KOPIE = os.path.join(LAUF, "lauf_s006.db")
BERICHT = os.path.join(LAUF, "berichte", "09_s006_sensitivitaet.md")
JSON_PFAD = os.path.join(LAUF, "berichte", "s006_sensitivitaet.json")
ROHDATEN = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten",
                        "effects_raw.csv")
DATEN = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten")
GOLD = os.path.join("data", "meta_nachbau", "phase13_goldaudit",
                    "gold_referenz_v2.json")
QUELLE = "doi:10.1145/3579592"
STUDIE = "S006"

# Die beiden gedruckten Groessen: je ein Belegzitat, das woertlich im Text stehen
# muss. `k` folgt aus dem gedruckten Design 4 x 2.
BELEG_N = ("The final sample size was 1496", 1496)
BELEG_K = ("We used a 4 (labeled source: CDC, Doctor, GPT-3, control) by 2 "
           "(actual source: CDC vs. GPT-3) between-subjects experimental design",
           8)

# Die M/SD-Paare liest `reading.msd_paare` (09.12.2026): Spalte ueber ihren
# gedruckten Namen, Zeile ueber ihr Label, jede Zahl mit verifiziertem Span.
SPALTE = "None"
ZEILENLABEL = "Msg. Eff."

# Die Zeile der Doppellektuere, die den Vergleich ohne Etikett traegt.
ZEILE_R002 = "bf7926fd7d25"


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


def quelle_text(db: Database) -> tuple[str, str]:
    zeile = db.get_source_text_for_source(QUELLE)
    return (db.read_source_text(zeile["id"]) if zeile else ""), (
        zeile["id"] if zeile else "")


def spanne(text: str, quote: str) -> dict:
    stelle = text.find(quote)
    return {"quote": quote, "start": stelle,
            "end": stelle + len(quote) if stelle >= 0 else -1,
            "ok": stelle >= 0 and text[stelle:stelle + len(quote)] == quote}


def _haelfte(paar: dict, text: str) -> dict:
    """Eine Tabellenhaelfte aus `reading.msd_paare` in der alten Berichtsform."""
    kopf = paar.get("header") or {}
    kopf_ok = (bool(kopf.get("quote"))
               and text[kopf.get("start", -1):kopf.get("end", -1)]
               == kopf.get("quote"))
    return {"zeile": paar["quote"], "start": paar["start"],
            "end": paar["end"],
            "span_ok": text[paar["start"]:paar["end"]] == paar["quote"],
            "kopf_gefunden": kopf_ok, "kopf": kopf.get("quote", ""),
            "paare": (paar["m"], paar["sd"]), "spalte": SPALTE,
            "herkunft": "reading.msd_paare", "block": paar["block"],
            "blocktitel": paar.get("blocktitel") or "",
            # Nur der Titel direkt vor der Kopfzeile benennt die Haelfte
            # (S006: `Actual GPT-3 Labeled`); davor steht die Nachbartabelle.
            "vorspann": _vorspann_titel(paar.get("vorspann") or "")}


def _vorspann_titel(roh: str) -> str:
    """Der Titel direkt vor der Kopfzeile, ohne die Zeilen der Nachbartabelle."""
    text = " ".join(str(roh or "").split())
    stelle = text.rfind("Actual")
    if stelle >= 0:
        return text[stelle:][:60]
    return text[-60:]


def _bedingung(titel: str) -> str:
    """Welche Bedingung ein gedruckter Blocktitel nennt - oder keine."""
    if re.search(r"gpt", titel or "", re.I):
        return "treatment"
    if re.search(r"\bcdc\b", titel or "", re.I):
        return "control"
    return ""


def spaltenhaelften(text: str) -> dict:
    """Beide Tabellenhaelften ueber den gedruckten Spaltennamen lesen.

    Erwartet genau zwei Bloecke mit der Spalte `None` und der Zeile
    `Msg. Eff.`; die Bedingung jeder Haelfte steht in ihrem Blocktitel oder
    Vorspann (`Actual GPT-3 Labeled`). Fehlt eine Haelfte, ist die Zuordnung
    offen - dann wird nicht gerechnet.
    """
    spalte = reading.msd_paare(text, SPALTE, ZEILENLABEL)
    haelften: dict = {}
    gruende = [spalte["grund"]] if spalte["grund"] else []
    for paar in spalte["paare"]:
        # Zuerst der gedruckte Blocktitel, dann der Vorspann davor. Der Titel
        # der zweiten Haelfte steht in S006 nicht auf der Kopfzeile, sondern
        # in den Zeilen davor (`Actual GPT-3 Labeled`).
        art = _bedingung(paar.get("blocktitel") or "")
        if not art:
            art = _bedingung(paar.get("vorspann") or "")
        if not art:
            gruende.append("Block %d nennt keine Bedingung" % paar["block"])
            continue
        if art in haelften:
            gruende.append("Bedingung '%s' steht zweimal" % art)
            continue
        haelften[art] = _haelfte(paar, text)
    if len(spalte["paare"]) != 2:
        gruende.append("%d M/SD-Paare statt 2" % len(spalte["paare"]))
    if set(haelften) != {"control", "treatment"}:
        gefunden = ", ".join(sorted(haelften)) or "keine"
        gruende.append("Haelften unvollstaendig (%s)" % gefunden)
    return {"spalte": spalte, "haelften": haelften, "t7": haelften.get("control"),
            "t8": haelften.get("treatment"),
            "grund": "; ".join(g for g in gruende if g)}


def extraktor_zeilen(paar_cdc: list, paar_gpt3: list) -> dict:
    """Armzeilen des Extraktors aus dem Fensterlauf, gegen das Paar geprueft.

    Der Fensterlauf (11_s006_fensterlauf.md) hat Tabelle 7 als Zeile mit
    `arm1_*`/`arm2_*` gelesen. Geprueft wird jede dieser Zeilen gegen das
    gedruckte Paar der Spalte `None` - (3.42, 1.01) fuer CDC und (3.61, 0.93)
    fuer GPT-3. Trifft eine Zeile das Paar, ist sie die Basis der Umrechnung;
    sonst bleibt es beim geprueften Spaltenlesen, und der Grund nennt den
    Unterschied (das Modell hat die Spalte `CDC` gelesen, nicht `None`).
    """
    aus = {"dateien": [], "zeilen": [], "treffer": "", "grund": ""}
    gesehen = set()
    for name in ("s006_extraktion.json", "s006_extraktion_bereich.json"):
        pfad = os.path.join(DATEN, name)
        if not os.path.exists(pfad):
            continue
        with open(pfad, encoding="utf-8") as datei:
            daten = json.load(datei)
        aus["dateien"].append(name)
        for zeile in daten.get("zeilen") or []:
            if zeile.get("arm1_mean") is None and zeile.get("arm2_mean") is None:
                continue
            if int(zeile.get("quote_start") or -1) < 0:
                continue
            if zeile.get("id") in gesehen:
                continue      # dasselbe Artefakt listet die Zeile zweimal
            gesehen.add(zeile.get("id"))
            arm1 = [zeile.get("arm1_mean"), zeile.get("arm1_sd")]
            arm2 = [zeile.get("arm2_mean"), zeile.get("arm2_sd")]
            eintrag = {
                "datei": name, "id": zeile.get("id"),
                "outcome": zeile.get("outcome"),
                "comparison": zeile.get("comparison"),
                "arm1_label": zeile.get("arm1_label"), "arm1": arm1,
                "arm2_label": zeile.get("arm2_label"), "arm2": arm2,
                "quote_start": zeile.get("quote_start"),
                "quote_end": zeile.get("quote_end"),
                "paar_ok": ((arm1 == paar_cdc and arm2 == paar_gpt3)
                            or (arm1 == paar_gpt3 and arm2 == paar_cdc)) if (
                                paar_cdc and paar_gpt3) else False,
            }
            aus["zeilen"].append(eintrag)
            if eintrag["paar_ok"] and not aus["treffer"]:
                aus["treffer"] = zeile["id"]
    if not aus["zeilen"]:
        aus["grund"] = "keine Armzeile mit verifiziertem Spann im Artefakt"
    elif not aus["treffer"]:
        aus["grund"] = ("keine Armzeile traegt das gedruckte Paar "
                        "(CDC %s / GPT-3 %s)" % (paar_cdc, paar_gpt3))
    return aus


def autoren() -> dict:
    """Publizierte Arme und g der Studie aus dem Autorendatensatz."""
    aus = {}
    with open(ROHDATEN, encoding="utf-8-sig", newline="") as datei:
        import csv
        for zeile in csv.DictReader(datei, delimiter=";"):
            if (zeile.get("Study_ID") or "").strip() != STUDIE:
                continue
            bericht = "S006/" + (zeile.get("Report_ID") or "").strip()
            try:
                aus[bericht] = {
                    "n_total": int(float(zeile.get("n_total") or 0)),
                    "n_treatment": int(float(zeile.get("n_treatment") or 0)),
                    "n_control": int(float(zeile.get("n_control") or 0)),
                    "M_treatment": float(zeile.get("M_treatment") or 0),
                    "SD_treatment": float(zeile.get("SD_treatment") or 0),
                    "M_control": float(zeile.get("M_control") or 0),
                    "SD_control": float(zeile.get("SD_control") or 0),
                    "t_value": float(zeile.get("t_value") or 0),
                }
            except ValueError:
                continue
    return aus


def gold() -> dict:
    with open(GOLD, encoding="utf-8") as datei:
        daten = json.load(datei)
    aus = {}
    for satz in daten.get("effekte") or []:
        if str(satz.get("id", "")).startswith("S006/"):
            aus[str(satz["id"])] = satz.get("gold_g_korrigiert",
                                            satz.get("gold_g"))
    return aus


def zahl(wert, stellen: int = 6) -> str:
    if wert is None:
        return "-"
    if isinstance(wert, float):
        return ("%." + str(stellen) + "f") % wert
    return str(wert)


def main() -> int:
    db = kopiere_db()
    try:
        text, text_id = quelle_text(db)
        if not text:
            print("FEHLER: kein Volltext fuer %s" % QUELLE)
            return 1
        beleg_n = spanne(text, BELEG_N[0])
        beleg_k = spanne(text, BELEG_K[0])
        print("Volltext %d Zeichen (Textzeile %s)" % (len(text), text_id))
        print("N-Beleg: %s (%d-%d) | k-Beleg: %s (%d-%d)"
              % (beleg_n["ok"], beleg_n["start"], beleg_n["end"],
                 beleg_k["ok"], beleg_k["start"], beleg_k["end"]))
        if not (beleg_n["ok"] and beleg_k["ok"]):
            print("Ergebnis: keine Ableitung - Beleg fehlt.")
            return 1

        n_total, k = BELEG_N[1], BELEG_K[1]
        je = n_total / k
        print("Ableitung: %d / %d = %s je Bedingung, also %s/%s je Arm"
              % (n_total, k, zahl(je, 3), zahl(je, 3), zahl(je, 3)))

        # Die Tabellenpaare strukturiert lesen und gegen die publizierten
        # Werte pruefen.
        leser = spaltenhaelften(text)
        print("Spaltenleser: %d Bloecke, %d Paare, Grund: %s"
              % (leser["spalte"]["bloecke"], len(leser["spalte"]["paare"]),
                 leser["grund"] or "kein Grund"))
        if not (leser["t7"] and leser["t8"]):
            print("Ergebnis: Spaltenleser nicht eindeutig - keine Ableitung.")
            return 1
        t7, t8 = leser["t7"], leser["t8"]
        arms = autoren()
        r002 = arms.get("S006/R002", {})
        erwartet = (r002.get("M_control"), r002.get("SD_control"))
        erwartet_t = (r002.get("M_treatment"), r002.get("SD_treatment"))
        print("Tabelle 7 (CDC ohne Etikett): %s | Tabelle 8 (GPT-3 ohne "
              "Etikett): %s" % (t7["paare"], t8["paare"]))
        print("Autoren: M/SD Kontrolle %s, Behandlung %s" % (erwartet,
                                                             erwartet_t))
        paar_ok = (t7["span_ok"] and t8["span_ok"] and t7["paare"] == erwartet
                   and t8["paare"] == erwartet_t)

        ensure_study_schema(db)
        register_study(db, STUDIE, design="RCT",
                       setting="Online-Befragung (Amazon Mechanical Turk)")
        register_publication(db, "pub:" + QUELLE, doi="10.1145/3579592",
                             source_id=QUELLE)
        link_publication_to_study(db, "pub:" + QUELLE, STUDIE,
                                  "einzige Quelle der Studie")
        gesetzt = set_study_sample(
            db, STUDIE, n_total=n_total, quote=beleg_n["quote"],
            quote_start=beleg_n["start"], quote_end=beleg_n["end"],
            reason=("N gedruckt, k folgt aus dem gedruckten Design 4 x 2; die "
                    "gleiche Aufteilung ist eine Annahme"),
            n_source="derived_equal_split", k_gruppen=k,
            k_quote=beleg_k["quote"], k_start=beleg_k["start"],
            k_end=beleg_k["end"])
        studie = get_study_sample(db, STUDIE)
        print("Studie gesetzt: %s n_total=%s n_k=%s n_per_condition=%s "
              "n_source=%s" % (gesetzt, studie["n_total"], studie["n_k"],
                               studie["n_per_condition"], studie["n_source"]))

        # Was der Extraktor im Tabellenfenster als Armzeile gelesen hat.
        extraktor = extraktor_zeilen(list(t7["paare"] or []),
                                     list(t8["paare"] or []))
        print("Extraktor-Armzeilen: %d, Treffer fuer R002: %s"
              % (len(extraktor["zeilen"]), extraktor["treffer"] or "nein"))

        # Gate: nur die Zielzeile bekommt die Arme - die Trefferzeile des
        # Extraktors, sonst die Zeile des t-Tests (Rohskala).
        vorher = {z["id"]: z for z in db.get_study_effects(source_id=QUELLE)}
        ziel_id = extraktor["treffer"]
        if not ziel_id and ZEILE_R002 in vorher:
            ziel_id = ZEILE_R002
        nur_ids = [ziel_id] if ziel_id else []
        haupt = reading.inherit_arm_counts(db, STUDIE, dry_run=True,
                                           sensitivitaet=False,
                                           nur_ids=nur_ids)
        sens = reading.inherit_arm_counts(db, STUDIE, dry_run=False,
                                          sensitivitaet=True,
                                          nur_ids=nur_ids)
        lesen = {z["id"]: z for z in db.get_study_effects(source_id=QUELLE)}
        zeile = lesen.get(ziel_id) or vorher.get(ziel_id) or {}
        haupt_est, _, _, haupt_grund = standardize(zeile)
        sens_est, sens_se, sens_skala, sens_grund = standardize(
            zeile, sensitivitaet=True)

        # Umrechnung aus den gedruckten Tabellenwerten mit der Ableitung.
        g_abgeleitet = g_from_means(t8["paare"][0], t8["paare"][1], je,
                                    t7["paare"][0], t7["paare"][1], je)
        g_autoren = g_from_means(
            r002.get("M_treatment"), r002.get("SD_treatment"),
            r002.get("n_treatment"), r002.get("M_control"),
            r002.get("SD_control"), r002.get("n_control"))
        g_t = (g_from_t(abs(r002.get("t_value") or 0), r002.get("n_treatment"),
                        r002.get("n_control")) if r002.get("t_value")
               else None)
        print("g abgeleitet (187/187): %s | g Autorenarme: %s | g aus t: %s"
              % (zahl(g_abgeleitet.g if g_abgeleitet else None),
                 zahl(g_autoren.g if g_autoren else None),
                 zahl(g_t.g if g_t else None)))

        daten = {
            "quelle": QUELLE, "studie": STUDIE, "textzeile": text_id,
            "volltext_zeichen": len(text),
            "beleg_n": beleg_n, "beleg_k": beleg_k,
            "n_total": n_total, "k": k, "n_per_condition": je,
            "tabelle_7": t7, "tabelle_8": t8,
            "tabellenpaar_bestaetigt": paar_ok,
            "spaltenleser": {"spalte": SPALTE, "zeile": ZEILENLABEL,
                             "bloecke": leser["spalte"]["bloecke"],
                             "paare": len(leser["spalte"]["paare"]),
                             "grund": leser["spalte"]["grund"],
                             "herkunft": "meta/reading.py:msd_paare"},
            "autoren_arme": r002,
            "hauptlauf_gate": haupt["gate"],
            "sensitivitaet_gate": sens["gate"],
            "sensitivitaet_geschrieben": sens["geschrieben"],
            "ziel_id": ziel_id,
            "basis": ("extraktor_zeile" if extraktor["treffer"]
                      else "tabelle_spalte"),
            "extraktor": extraktor,
            "zeile": {
                "id": ziel_id,
                "outcome": zeile.get("outcome"),
                "vergleich": zeile.get("comparison"),
                "effect_type": zeile.get("effect_type"),
                "effect": zeile.get("effect"),
                "raw_value": zeile.get("raw_value"),
                "arm1_mean": zeile.get("arm1_mean"),
                "arm1_sd": zeile.get("arm1_sd"),
                "arm2_mean": zeile.get("arm2_mean"),
                "arm2_sd": zeile.get("arm2_sd"),
                "quote": str(zeile.get("quote") or "")[:200],
                "n_treatment": zeile.get("n_treatment"),
                "n_control": zeile.get("n_control"),
                "n_source": zeile.get("n_source"),
                "hauptlauf_grund": haupt_grund,
                "hauptlauf_est": haupt_est,
                "sens_est": sens_est, "sens_se": sens_se,
                "sens_skala": sens_skala, "sens_grund": sens_grund,
            },
            "g_abgeleitet": g_abgeleitet.g if g_abgeleitet else None,
            "se_abgeleitet": g_abgeleitet.se if g_abgeleitet else None,
            "g_autorenarme": g_autoren.g if g_autoren else None,
            "se_autorenarme": g_autoren.se if g_autoren else None,
            "g_aus_t": g_t.g if g_t else None,
            "publiziert": gold().get("S006/R002"),
            "publiziert_r001": gold().get("S006/R001"),
            "zeilen_gesamt": len(lesen),
        }
        with open(JSON_PFAD, "w", encoding="utf-8") as datei:
            json.dump(daten, datei, ensure_ascii=False, indent=1)
        schreibe_bericht(daten)
        abw = (daten["g_abgeleitet"] - daten["publiziert"]
               if daten["g_abgeleitet"] is not None
               and daten["publiziert"] is not None else None)
        print("Abweichung zum publizierten g: %s" % zahl(abw))
        print("Bericht: %s" % BERICHT)
        return 0
    finally:
        aufraeumen()


def schreibe_bericht(daten: dict) -> None:
    z = [
        "# Sensitivitaet S006: abgeleitete Armzahl (1496 / 8 = 187)",
        "",
        "Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Die",
        "Armzahl ist aus einem gedruckten Gesamt-N und einem gedruckten Design",
        "gerechnet (`n_source='derived_equal_split'`), nicht gelesen. Der",
        "Hauptlauf verweigert diese Zeile.",
        "",
        "## 1. Die Belege im Volltext",
        "",
        "| Groesse | Wert | Zitat | Span |",
        "|---|---|---|---|",
        "| Gesamt-N | %d | `%s` | %d-%d, Span ok: %s |"
        % (daten["n_total"], kurz(daten["beleg_n"]["quote"]),
           daten["beleg_n"]["start"], daten["beleg_n"]["end"],
           "ja" if daten["beleg_n"]["ok"] else "nein"),
        "| Bedingungszahl k | %d | `%s` | %d-%d, Span ok: %s |"
        % (daten["k"], kurz(daten["beleg_k"]["quote"]),
           daten["beleg_k"]["start"], daten["beleg_k"]["end"],
           "ja" if daten["beleg_k"]["ok"] else "nein"),
        "",
        "`k` folgt aus dem gedruckten Design 4 (Etikett) x 2 (Ersteller). Die",
        "Gleichheit der Zellen ist die Annahme, die den Lauf zur Sensitivitaet",
        "macht.",
        "",
        "## 2. Die gedruckten M/SD-Paare",
        "",
        ("Gelesen von `reading.msd_paare` (Spalte `%s`, Zeile `%s`): die "
         "Spalte wird ueber ihren gedruckten Namen gewaehlt, nicht ueber "
         "ihre Position. Die Kopfzeile zaehlt die `M SD`-Paare und "
         "vergleicht sie mit der Zahl der belegten Labels; passt das "
         "nicht, wird der Block abgelehnt."
         % ((daten.get("spaltenleser") or {}).get("spalte", "-"),
            (daten.get("spaltenleser") or {}).get("zeile", "-"))),
        "",
        "| Tabelle | gedruckte Zeile | Spalte | Paar (M, SD) | Span ok | Kopf ok |",
        "|---|---|---|---|---|---|",
        "| Table 7 (CDC erstellt) | `%s` | %s | %s | %s | %s |"
        % (daten["tabelle_7"]["zeile"], daten["tabelle_7"]["spalte"],
           daten["tabelle_7"]["paare"],
           "ja" if daten["tabelle_7"]["span_ok"] else "nein",
           "ja" if daten["tabelle_7"].get("kopf_gefunden") else "nein"),
        "| Table 8 (GPT-3 erstellt) | `%s` | %s | %s | %s | %s |"
        % (daten["tabelle_8"]["zeile"], daten["tabelle_8"]["spalte"],
           daten["tabelle_8"]["paare"],
           "ja" if daten["tabelle_8"]["span_ok"] else "nein",
           "ja" if daten["tabelle_8"].get("kopf_gefunden") else "nein"),
        "",
        ("Welche Haelfte welche Bedingung ist, steht im gedruckten "
         "Blocktitel (`%s` bzw. `%s`). Die Zuordnung ist gegen die "
         "publizierten Werte des Autorendatensatzes geprueft (M/SD "
         "Kontrolle %s, Behandlung %s): %s."
         % (kurz(daten["tabelle_7"].get("blocktitel")
                or daten["tabelle_7"].get("vorspann") or "-", 40),
            kurz(daten["tabelle_8"].get("blocktitel")
                or daten["tabelle_8"].get("vorspann") or "-", 40),
            daten["autoren_arme"].get("M_control"),
            daten["autoren_arme"].get("M_treatment"),
            "ja" if daten["tabellenpaar_bestaetigt"] else "nein")),
        "",
        "## 3. Gate und Umrechnung",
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
        "`inherit_arm_counts` hat %d Zeile(n) mit %s/%s Armen geschrieben."
        % (daten["sensitivitaet_geschrieben"],
           zahl(daten["sensitivitaet_gate"]["n_treatment"]),
           zahl(daten["sensitivitaet_gate"]["n_control"])),
        "",
        "| Weg | Arme | g | SE | Abweichung zum publizierten g |",
        "|---|---|---|---|---|",
    ]
    for name, gwert, sewert, arme in (
            ("Tabellenwerte, abgeleitete Arme", daten["g_abgeleitet"],
             daten["se_abgeleitet"], "187/187"),
            ("Tabellenwerte, Autorenarme", daten["g_autorenarme"],
             daten["se_autorenarme"],
             "%s/%s" % (daten["autoren_arme"].get("n_treatment"),
                        daten["autoren_arme"].get("n_control"))),
            ("aus gedrucktem t(441)", daten["g_aus_t"], None, "222/221")):
        abw = (gwert - daten["publiziert"]
               if gwert is not None and daten["publiziert"] is not None
               else None)
        z.append("| %s | %s | %s | %s | %s |"
                 % (name, arme, zahl(gwert), zahl(sewert), zahl(abw)))
    z += [
        "",
        "Publizierter Referenzwert (`gold_referenz_v2.json`, reproduziert aus",
        "`effects_raw.csv`): g = %s." % zahl(daten["publiziert"], 9),
        "",
    ]
    z += _abschnitt_extraktor(daten)
    z += [
        "",
        "## 5. Was offen bleibt",
        "",
        "* S006/R001 (Study 2, gedruckt `F(1, 820) = 4.43`) hat keine",
        "  Mittelwerte im Text und bleibt auf der Rohskala",
        "  (publiziertes g = %s, nicht reproduzierbar)." % zahl(
              daten["publiziert_r001"], 9),
        "* Die Autoren rechnen mit 222/221 fuer diesen Vergleich, das Papier",
        "  druckt fuer Study 3 insgesamt 1496. Beides ist gedruckt bzw.",
        "  dokumentiert; die Zahlen beschreiben verschiedene Stichproben des",
        "  Experiments, nicht denselben Datensatz.",
        "* Ein Vergleich der Tabelle trug den Beispieltext des Prompts "
        "(`by sleep diaries`) - das Modell hat ihn uebernommen. Der Prompt "
        "nennt seit 09.12.2026 kein Beispielinstrument mehr; beide Laeufe "
        "liefen mit der alten Fassung, die Zeile ist im Bericht genannt.",
        "* Ein Pool ueber beide Zeilen waere ein Pool aus einer Quelle",
        "  (`single_cluster_gate`) und steht hier nicht.",
        "",
    ]
    with open(BERICHT, "w", encoding="utf-8") as datei:
        datei.write("\n".join(z))


def _abschnitt_extraktor(daten: dict) -> list:
    """Abschnitt 4: was der Fensterlauf als Armzeile gelesen hat (09.12.2026)."""
    ex = daten.get("extraktor") or {}
    treffer = bool(ex.get("treffer"))
    z = ["## 4. Was die Extraktion gelesen hat", ""]
    z.append(
        "Der Fensterlauf (2 Aufrufe, `11_s006_fensterlauf.md`) hat Tabelle 7 "
        "als Zeile mit Armwerten gelesen. %s"
        % ("Mindestens eine Armzeile trifft das gedruckte Paar - sie ist die "
           "Basis der Umrechnung in Abschnitt 3." if treffer else
           "**Keine** Armzeile trifft das gedruckte Paar der Spalte `None`; "
           "die M/SD in Abschnitt 3 kommen deshalb aus dem strukturierten "
           "Spaltenlesen (`reading.msd_paare`, Spans unten)."))
    z.append("")
    if ex.get("zeilen"):
        z += ["| Extraktor-Zeile | Ergebnis | Vergleich | Arm 1 (M, SD) | "
              "Arm 2 (M, SD) | trifft R002 |",
              "|---|---|---|---|---|---|"]
        for e in ex["zeilen"]:
            z.append("| `%s` | %s | %s | %s %s (%s) | %s %s (%s) | %s |" % (
                e.get("id"), e.get("outcome"), kurz(e.get("comparison")),
                e.get("arm1_label") or "-", zahl((e.get("arm1") or [None])[0], 2),
                zahl((e.get("arm1") or [None, None])[1], 2),
                e.get("arm2_label") or "-", zahl((e.get("arm2") or [None])[0], 2),
                zahl((e.get("arm2") or [None, None])[1], 2),
                "ja" if e.get("paar_ok") else "nein"))
        z.append("")
    if ex.get("grund"):
        z += ["Grund: %s." % ex["grund"], ""]
    if not treffer:
        z += [
            "Der Extraktor hat die Tabelle also **gelesen** - die Armwerte "
            "stehen mit verifiziertem Spann in der DB -, aber die **Spalte** "
            "ist falsch: er nimmt in jeder Tabellenhaelfte die erste "
            "Datenspalte (`CDC` mit Etikett) statt der Spalte `None`. Ein "
            "falsches Paar ist kein Beleg; die Rechnung bleibt beim "
            "strukturierten Spaltenlesen (`reading.msd_paare`), dessen "
            "Paar die Autorenwerte trifft.",
            "",
        ]
    z += [
        "Zielzeile dieser Sensitivitaet:",
        "",
        "| Feld | Wert |",
        "|---|---|",
        "| Zeile | `%s` |" % daten["zeile"]["id"],
        "| Ergebnis | %s |" % daten["zeile"]["outcome"],
        "| Vergleich | %s |" % daten["zeile"]["vergleich"],
        "| `effect_type` | %s |" % daten["zeile"]["effect_type"],
        "| `effect` | %s |" % zahl(daten["zeile"]["effect"]),
        "| `raw_value` | %s |" % zahl(daten["zeile"]["raw_value"]),
        "| Arm 1 | %s (%s) |" % (zahl(daten["zeile"].get("arm1_mean"), 2),
                                zahl(daten["zeile"].get("arm1_sd"), 2)),
        "| Arm 2 | %s (%s) |" % (zahl(daten["zeile"].get("arm2_mean"), 2),
                                zahl(daten["zeile"].get("arm2_sd"), 2)),
        "| Zitat | `%s` |" % kurz(daten["zeile"]["quote"]),
        "| Hauptlauf | %s |" % ("verweigert: " + daten["zeile"]["hauptlauf_grund"]
                                if daten["zeile"]["hauptlauf_grund"]
                                else "erlaubt"),
        "| Sensitivitaet | g = %s, SE = %s (%s) %s |"
        % (zahl(daten["zeile"]["sens_est"]), zahl(daten["zeile"]["sens_se"]),
           daten["zeile"]["sens_skala"] or "-",
           daten["zeile"]["sens_grund"] or ""),
    ]
    return z


def kurz(text: str, laenge: int = 90) -> str:
    zusammen = " ".join(str(text or "").split())
    return (zusammen if len(zusammen) <= laenge
            else zusammen[:laenge - 3] + "...")


if __name__ == "__main__":
    sys.exit(main())
