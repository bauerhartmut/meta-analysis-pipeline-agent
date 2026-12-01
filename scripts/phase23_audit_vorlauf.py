#!/usr/bin/env python3
"""Phase 23: Lesender Audit vor dem ersten Modellaufruf.

Prueft die sechs Fragen, die vor der Freigabe beantwortet sein muessen:

1. Sind die vier vertragsfaehigen Effekte unabhaengig bewertbar?
2. Sind die Goldreferenzen fuer A und B identisch?
3. Sind die Bedingungen bis auf Prompt und Vertragsinformation identisch?
4. Werden Antworten, Kandidaten und Validatorentscheidungen getrennt abgelegt?
5. Kann die Auswertung Goldwerte in Modellantworten einschleusen?
6. Ist der Bericht gegen nachtraegliche Regeländerungen abgesichert?

Das Skript ruft kein Modell auf. Es schreibt `eingefroren.json` (Hashliste
fuer den Runner-Preflight), `audit_vorlauf.json` und `audit_vorlauf.md`.
"""

from __future__ import annotations

import ast
import asyncio
import copy
import hashlib
import inspect
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from phase22_kern import (BASIS, STATISTIK, lade_schema, lade_v4,  # noqa: E402
                          vertrag_bauen)
from phase23_auswertung import (caption_ist_tabellenreferenz, klassifiziere,  # noqa: E402
                                lade_gold, pdf_vorhanden, quelle_belegbar,
                                tabellen_id_exakt, tabellenzeile_belegt,
                                zeitpunkt_pflicht)
from phase23_blind import gold_tokens, treffer as blind_treffer  # noqa: E402
from phase23_prompts import prompt_b_bauen, sha  # noqa: E402
import phase23_lauf as lauf  # noqa: E402
import phase23_plan as plan  # noqa: E402
import phase19_vision as p19  # noqa: E402

ZIEL = BASIS / "phase23_vergleich"
PRUEFUNGEN: list[dict] = []


def pruefe(kennung: str, frage: str, ok: bool, befund: str,
           evidenz=None) -> bool:
    PRUEFUNGEN.append({
        "kennung": kennung, "frage": frage,
        "status": "bestanden" if ok else "fehlgeschlagen",
        "befund": befund, "evidenz": evidenz,
    })
    return ok


def sha_datei(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def kand(feld: str, wert, spalte: str, einheit: str = "1-5",
         tabelle: str | None = "Table 2", zeile: str = "Policy Support",
         zeitpunkt: str | None = "post", herkunft: str = "berichtet") -> dict:
    return {"id": f"S004#{feld}#{spalte}", "effekt": "S004/R001", "feld": feld,
            "statistik": STATISTIK.get(feld, "unbekannt"), "wert": wert,
            "einheit": einheit, "tabelle": tabelle, "zeile": zeile,
            "spalte": spalte, "zeitpunkt": zeitpunkt, "herkunft": herkunft}


def s004_satz(m_treatment: float = 4.17, tabelle: str | None = "Table 2",
              zeitpunkt: str | None = "post") -> list[dict]:
    """Ein vollstaendiger, kohaerenter S004/R001-Satz mit den Goldwerten."""
    return [
        kand("M_treatment", m_treatment, "AI M (SD)", tabelle=tabelle,
             zeitpunkt=zeitpunkt),
        kand("SD_treatment", 0.62, "AI M (SD)", tabelle=tabelle,
             zeitpunkt=zeitpunkt),
        kand("n_treatment", 174, "AI M (SD)", einheit="n", tabelle=tabelle,
             zeitpunkt=zeitpunkt),
        kand("M_control", 4.21, "Human M (SD)", tabelle=tabelle,
             zeitpunkt=zeitpunkt),
        kand("SD_control", 0.51, "Human M (SD)", tabelle=tabelle,
             zeitpunkt=zeitpunkt),
        kand("n_control", 174, "Human M (SD)", einheit="n", tabelle=tabelle,
             zeitpunkt=zeitpunkt),
    ]


def ast_bewerte_calls() -> tuple[bool, int, bool]:
    baum = ast.parse((ROOT / "scripts" / "phase23_lauf.py").read_text(encoding="utf-8"))
    echt = next(n for n in ast.walk(baum)
                if isinstance(n, ast.AsyncFunctionDef) and n.name == "echt")
    zuweisung = any(
        isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "gold" for t in n.targets)
        and isinstance(n.value, ast.Subscript)
        for n in ast.walk(echt))
    calls = [n for n in ast.walk(echt)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
             and n.func.id == "bewerte"]
    args_ok = all(len(c.args) == 5 and isinstance(c.args[4], ast.Name)
                  and c.args[4].id == "gold" for c in calls)
    return zuweisung, len(calls), args_ok


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v4, schema = lade_v4(), lade_schema()
    gold = lade_gold()
    vertraege = {i: vertrag_bauen(i, e, schema.get(i)) for i, e in v4["effekte"].items()}
    vertragsfaehig = [i for i, v in vertraege.items() if v["vollstaendig"]]
    run_effekte = [e[0] for e in lauf.EFFEKTE]
    pdfs = {i: pdf_vorhanden(i) for i in vertraege}
    studien = sorted({i.split("/")[0] for i in vertragsfaehig})
    run_studien = sorted({i.split("/")[0] for i in run_effekte})

    # 1. Stichprobe und Unabhaengigkeit -------------------------------------
    ok = (set(vertragsfaehig) == {"S001/R001", "S004/R001", "S007/R001", "S007/R002"}
          and run_effekte == ["S001/R001", "S004/R001"]
          and pdfs["S001/R001"] and pdfs["S004/R001"]
          and not pdfs["S007/R001"] and not pdfs["S007/R002"]
          and len(studien) == 3 and len(run_studien) == 2)
    pruefe("1a", "Sind die vier vertragsfaehigen Effekte unabhaengig bewertbar?",
           ok,
           "Jeder Effekt hat einen eigenen Vertrag und eine eigene Goldzeile und "
           "ist separat bewertbar; S001/S004 im Vision-Lauf, S007 nicht. Die vier "
           "Effekte sind aber keine vier unabhaengigen Studien: drei Studien, "
           "S007 zweimal. Der Lauf umfasst n=2 aus zwei Studien.",
           {"vertragsfaehig": vertragsfaehig, "pdf": pdfs, "studien": studien,
            "lauf": run_effekte, "lauf_studien": run_studien})

    s007 = v4["effekte"]["S007/R001"]
    abgeleitet = (s007.get("komponenten") or {}).get("_wert_abgeleitet") or ""
    s007_ok = (not pdfs["S007/R001"]
               and "SE_diff" in abgeleitet and "CI" in abgeleitet
               and vertraege["S007/R001"]["zulaessige_herkunft"] == ["berichtet"])
    pruefe("1b", "Ist S007 ein gleichwertiger vierter Effekt?",
           s007_ok,
           "Nein. S007 hat kein PDF, und SE_diff ist aus dem 95%-CI abgeleitet; "
           "der Validator akzeptiert nur `berichtet`. S007 ist kein einfacher "
           "vierter Effekt, sondern eine andere Extraktionsaufgabe.",
           {"pdf": pdfs["S007/R001"], "abgeleitet": abgeleitet,
            "zulaessige_herkunft": vertraege["S007/R001"]["zulaessige_herkunft"]})

    s001_s004_ok = all(quelle_belegbar(vertraege[i], gold[i]) for i in run_effekte)
    pruefe("1c", "Traegt die Quelle die zwei Lauf-Effekte?",
           s001_s004_ok,
           "S001/R001 und S004/R001 haben alle Pflichtfelder in der Goldzeile; "
           "beide PDFs sind vorhanden.",
           {i: all(gold[i].get(f) for f in vertraege[i]["benoetigt"])
            for i in run_effekte})

    # 2. Goldidentitaet ------------------------------------------------------
    gold_hash = sha_datei("data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv")
    zuweisung, n_calls, args_ok = ast_bewerte_calls()
    pruefe("2a", "Sind die Goldreferenzen fuer A und B identisch?",
           zuweisung and n_calls == 2 and args_ok,
           "Der Runner liest je Effekt genau eine Goldzeile (`gold = ALLE_GOLD[ident]`) "
           "und uebergibt dieselbe Zeile an beide bewerte-Aufrufe.",
           {"gold_zuweisung": zuweisung, "bewerte_aufrufe": n_calls,
            "gleiche_goldvariable": args_ok,
            "effects_raw_sha256": gold_hash})

    basis = lauf.bewerte("S004/R001", s004_satz(), vertraege["S004/R001"],
                         "S004.pdf", gold["S004/R001"])
    mut = dict(gold["S004/R001"])
    mut["M_treatment"] = "9.99"
    geaendert = lauf.bewerte("S004/R001", s004_satz(), vertraege["S004/R001"],
                             "S004.pdf", mut)
    stabil = (basis["auswahl"] == geaendert["auswahl"]
              and basis["freigabe"] == geaendert["freigabe"]
              and basis["codes"] == geaendert["codes"]
              and basis["effekt"] == geaendert["effekt"]
              and basis["kandidaten"] == geaendert["kandidaten"])
    pruefe("2b", "Beeinflusst Gold die Konstruktion?",
           stabil and basis["klasse"] != geaendert["klasse"],
           "Eine manipulierte Goldzeile aendert nur die Bewertung, nicht Auswahl, "
           "Freigabe, Codes, Effekt oder Kandidaten.",
           {"klasse_original": basis["klasse"], "klasse_manipuliert": geaendert["klasse"],
            "effekt": basis["effekt"]})

    # 3. Bedingungen ---------------------------------------------------------
    plan_daten = json.loads((ZIEL / "plan.json").read_text(encoding="utf-8"))
    plan_b1 = {a["effekt"]: a for a in plan_daten["aufrufe"] if a["id"].endswith("#B1")}
    prompt_ok, prompt_details = True, {}
    for ident in run_effekte:
        pb = prompt_b_bauen(ident, vertraege[ident])
        a = plan_b1.get(ident) or {}
        stimmt = a.get("prompt") == pb and a.get("prompt_sha256") == sha(pb)
        prompt_ok = prompt_ok and stimmt
        prompt_details[ident] = {"gleich": stimmt, "sha256": sha(pb),
                                 "plan_sha256": a.get("prompt_sha256")}
    pruefe("3a", "Erzeugen Plan und Runner denselben B1-Prompt?",
           prompt_ok,
           "Beide importieren `prompt_b_bauen` aus `phase23_prompts`; der Plan "
           "protokolliert den instanziierten Prompt samt Hash.",
           prompt_details)

    p19_lauf = {e["id"]: e for e in json.loads(
        (BASIS / "phase19_vision_struktur" / "lauf.json").read_text(encoding="utf-8"))}
    a1_ok, a1_details = True, {}
    for ident in run_effekte:
        h = sha(p19.prompt_a(ident))
        soll = (p19_lauf[ident]["stufe_a"] or {}).get("prompt_sha256")
        a1_ok = a1_ok and h == soll
        a1_details[ident] = {"sha256": h, "phase19": soll}
    pruefe("3b", "Ist Bedingung A der unveraenderte Phase-19-Prompt?",
           a1_ok,
           "Die A1-Hashes stimmen mit den in Phase 19 gespeicherten Prompt-Hashes "
           "ueberein.", a1_details)

    settings_ok = (p19.MODELL == plan.MODELL and p19.TEMPERATUR == plan.TEMPERATUR
                   and p19.MAX_TOKENS == plan.MAX_TOKENS
                   and plan.prompt_b_bauen is lauf.prompt_b_bauen)
    pruefe("3c", "Sind Modell, Temperatur und Promptfunktion identisch?",
           settings_ok,
           "Beide Bedingungen nutzen dasselbe Modell, dieselbe Temperatur, "
           "dieselbe maximale Tokenzahl, dieselbe Seitenrenderung und dieselbe "
           "Promptfunktion. Der Unterschied ist der Promptinhalt: A1 identifiziert "
           "die Struktur, B1 listet Kandidaten zum Vertrag. B hat damit zwei "
           "Kandidatenquellen (B1+B2); das ist die Intervention, kein Messfehler, "
           "muss aber im Bericht stehen.",
           {"modell": p19.MODELL, "temperatur": p19.TEMPERATUR,
            "max_tokens": p19.MAX_TOKENS,
            "promptfunktion_identisch": plan.prompt_b_bauen is lauf.prompt_b_bauen})

    # 4. Getrennte Ablage ----------------------------------------------------
    quelle = (ROOT / "scripts" / "phase23_lauf.py").read_text(encoding="utf-8")
    suffixe = [".prompt.txt", ".antwort.txt", ".kandidaten.json", ".meta.json",
               "ergebnis.json"]
    ablage_ok = all(s in quelle for s in suffixe)
    bewerte_quelle = inspect.getsource(lauf.bewerte)
    keine_schreibenden_bewertungen = "write_text" not in bewerte_quelle
    signatur_ok = list(inspect.signature(lauf.kandidaten_aus_antwort).parameters) == \
        ["ident", "antwort"]
    reihenfolge_ok = (quelle.index('protokoll("A1"') < quelle.index('"A": bewerte')
                      and quelle.index('protokoll("B2"') < quelle.index('"B": bewerte'))
    pruefe("4a", "Werden Antworten, Kandidaten und Entscheidungen getrennt abgelegt?",
           ablage_ok and keine_schreibenden_bewertungen and signatur_ok and reihenfolge_ok,
           "Der Runner schreibt pro Aufruf Prompt, Rohantwort, Kandidaten und Meta "
           "getrennt; die Entscheidung steht in `ergebnis.json`. `bewerte` schreibt "
           "nichts und veraendert keine Kandidaten.",
           {"suffixe": suffixe, "bewerte_schreibt_nicht": keine_schreibenden_bewertungen,
            "kandidaten_signatur": list(inspect.signature(
                lauf.kandidaten_aus_antwort).parameters),
            "protokoll_vor_bewertung": reihenfolge_ok})

    ergebnis_pfad = ZIEL / "ergebnis.json"
    pruefe("4b", "Existiert noch kein Laufergebnis?",
           not ergebnis_pfad.exists(),
           "Vor dem ersten Aufruf darf keine Ergebnisdatei existieren; sonst waere "
           "der Bericht nach dem Lauf geschrieben.",
           {"ergebnis_json": ergebnis_pfad.exists()})

    # 5. Keine Goldinjektion -------------------------------------------------
    roh = (p19_lauf["S001/R001"]["stufe_b"] or {}).get("antwort") or ""
    ks1 = lauf.kandidaten_aus_antwort("S001/R001", roh)
    ks2 = lauf.kandidaten_aus_antwort("S001/R001", roh)
    before = copy.deepcopy(ks1)
    lauf.bewerte("S001/R001", ks1, vertraege["S001/R001"], "S001.pdf",
                 gold["S001/R001"])
    mut2 = dict(gold["S001/R001"])
    mut2["M_control"] = "9.99"
    lauf.bewerte("S001/R001", ks1, vertraege["S001/R001"], "S001.pdf", mut2)
    unveraendert = ks1 == before and ks1 == ks2
    pruefe("5a", "Veraendert die Auswertung die Kandidaten?",
           unveraendert,
           "Zweimaliges Parsen derselben Rohantwort liefert denselben Pool; "
           "`bewerte` veraendert ihn auch mit manipuliertem Gold nicht.",
           {"kandidaten": len(ks1)})

    zeilen = quelle.splitlines()
    blind_vor_frage = True
    for i, zeile in enumerate(zeilen):
        if "await frage_mit_wiederholung" in zeile:
            fenster = "\n".join(zeilen[max(0, i - 3):i])
            blind_vor_frage = blind_vor_frage and "pruefe_blind" in fenster
    blind_aufrufe = sum(1 for z in zeilen if z.strip().startswith("pruefe_blind("))
    pruefe("5b", "Steht der Blindcheck vor jedem Modellaufruf?",
           blind_vor_frage and blind_aufrufe == 4,
           "Vor jedem der vier moeglichen Aufrufe (A1, A2, B1, B2) wird der "
           "instanziierte Prompt gegen die Goldtokens geprueft; bei einem Treffer "
           "bricht der Runner ab.",
           {"pruefe_blind_aufrufe": blind_aufrufe, "reihenfolge": blind_vor_frage})

    blind_prompt = blind_treffer(prompt_b_bauen("S001/R001", vertraege["S001/R001"]),
                                 gold_tokens(gold["S001/R001"]))
    pruefe("5c", "Enthaelt der B1-Prompt Goldwerte?",
           not blind_prompt,
           "Der instanziierte B1-Prompt fuer S001 enthaelt keinen Goldwert.",
           {"treffer": blind_prompt})

    async def retry_probe():
        original = lauf.p19.frage
        calls = {"n": 0}

        async def fake(png, prompt):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("HTTP 429")
            return "ok", {"total_tokens": 1}

        lauf.p19.frage = fake
        try:
            ergebnis = await lauf.frage_mit_wiederholung(
                b"", "prompt", "T", {"versuche": 0}, max_versuche=10)
        finally:
            lauf.p19.frage = original
        return ergebnis, calls["n"]

    async def cap_probe():
        original = lauf.p19.frage

        async def fake(png, prompt):
            raise RuntimeError("HTTP 500")

        lauf.p19.frage = fake
        try:
            await lauf.frage_mit_wiederholung(
                b"", "prompt", "T", {"versuche": 9}, max_versuche=10)
        except RuntimeError:
            return True
        finally:
            lauf.p19.frage = original
        return False

    retry_ergebnis, retry_calls = asyncio.run(retry_probe())
    cap_ok = asyncio.run(cap_probe())
    pruefe("5d", "Wird ein HTTP-Fehler begrenzt wiederholt?",
           retry_ergebnis[0] == "ok" and retry_calls == 2 and cap_ok,
           "Ein Fehler wird einmal wiederholt; die globale Obergrenze von zehn "
           "Versuchen wird eingehalten.",
           {"versuche": retry_calls, "obergrenze_ok": cap_ok})

    # 6. Bericht und Einfrieren ---------------------------------------------
    nachtrag_pfad = ZIEL / "nachtrag_01.md"
    nachtrag = nachtrag_pfad.read_text(encoding="utf-8") if nachtrag_pfad.exists() else ""
    pflicht = ["falsche Freigabe", "Quellenzuordnung", "korrekte Enthaltung",
               "Abdeckung", "Konstruktion", "Klasse 3", "Klasse 1",
               "S007", "drei Studien", "n = 2", "Quelle", "nicht die Antwort"]
    fehlend = [p for p in pflicht if p.lower() not in nachtrag.lower()]
    hash_ok = all(sha_datei(f) in nachtrag for f in
                  ("scripts/phase22_kern.py", "scripts/phase22_tests.py",
                   "scripts/phase23_blind.py"))
    pruefe("6a", "Ist die Vergleichseinheit vor dem Lauf festgelegt?",
           bool(nachtrag) and not fehlend and hash_ok,
           "Nachtrag 01 legt die Prioritaet (falsche Freigabe vor Abdeckung), "
           "die quellenbasierte Klasse 2/4 und die aktuelle Hashliste fest.",
           {"datei": nachtrag_pfad.name, "fehlende_begriffe": fehlend,
            "aktuelle_hashes": hash_ok})

    bericht_pfad = ZIEL / "bericht.md"
    bericht = bericht_pfad.read_text(encoding="utf-8") if bericht_pfad.exists() else ""
    bericht_ok = ("Nachtrag 01" in bericht and "Audit" in bericht
                  and "Klasse 4" in bericht and "0,0" in bericht)
    pruefe("6b", "Ist der Bericht auf den Vorlauf-Audit umgestellt?",
           bericht_ok,
           "Der Bericht verweist auf Nachtrag 01 und den Audit, weist Klasse 4 "
           "mit zwei Effekten und die korrekte Enthaltung mit 0,0 aus.",
           {"bericht": bericht_pfad.name})

    fehlerklassen = json.loads((ZIEL / "fehlerklassen.json").read_text(encoding="utf-8"))
    klassen_ok = (fehlerklassen["klassen"]["2"]["anzahl"] == 0
                  and fehlerklassen["klassen"]["4"]["anzahl"] == 2
                  and fehlerklassen["kennzahlen"]["korrekte_enthaltung"] == 0.0)
    pruefe("6c", "Sind die alten fuenf Klassen korrigiert?",
           klassen_ok,
           "Klasse 2 ist leer; S001/R001 und S004/R001 sind Klasse 4, weil ihre "
           "Quelle die Pflichtfelder traegt. Die korrekte Enthaltung ist 0,0, "
           "nicht 1,0.",
           {"klassen": {k: v["anzahl"] for k, v in fehlerklassen["klassen"].items()},
            "kennzahlen": fehlerklassen["kennzahlen"]})

    trocken = json.loads((ZIEL / "trockenlauf.json").read_text(encoding="utf-8"))
    trocken_ok = all(trocken["effekte"][i]["klasse"] == 4 for i in run_effekte)
    pruefe("6d", "Bestaetigt der Trockenlauf die neue Klassifikation?",
           trocken_ok,
           "Beide Phase-19-Antworten sind Klasse 4: Die Quelle traegt den Effekt, "
           "die Antwort nicht.",
           {i: trocken["effekte"][i]["klasse"] for i in run_effekte})

    # 7. Klassenlogik direkt -------------------------------------------------
    v = vertraege["S004/R001"]
    g = gold["S004/R001"]
    korrekt = lauf.bewerte("S004/R001", s004_satz(), v, "S004.pdf", g)
    falsch = lauf.bewerte("S004/R001", s004_satz(m_treatment=4.18), v, "S004.pdf", g)
    leer = lauf.bewerte("S004/R001", [], v, "S004.pdf", g)
    g_ohne = dict(g)
    g_ohne["SD_control"] = ""
    leer_ohne = lauf.bewerte("S004/R001", [], v, "S004.pdf", g_ohne)
    ohne_tabelle = lauf.bewerte("S004/R001", s004_satz(tabelle=None), v, "S004.pdf", g)
    klasse_5 = klassifiziere(v, {"freigabe": False}, False, True, False, False)
    klasse_1_belegt = klassifiziere(
        v, {"freigabe": True, "tabelle_pruefbar": False}, True, True, True, True)
    klasse_3_offen = klassifiziere(
        v, {"freigabe": True, "tabelle_pruefbar": False}, True, True, True, False)
    klassen_ok = (korrekt["klasse"] == 1 and falsch["klasse"] == 3
                  and leer["klasse"] == 4 and leer_ohne["klasse"] == 2
                  and ohne_tabelle["klasse"] == 3 and klasse_5 == 5
                  and klasse_1_belegt == 1 and klasse_3_offen == 3)
    pruefe("7", "Sind die fuenf Klassen korrekt operationalisiert?",
           klassen_ok,
           "Klasse 1 prueft die ausgewaehlten Werte; ein falscher ausgewaehlter "
           "Wert ergibt Klasse 3. Ohne Antwort und mit belegbarer Quelle ergibt "
           "Klasse 4, ohne Belegbarkeit Klasse 2. Eine Freigabe ohne "
           "Tabellenpruefung ergibt Klasse 3, nicht Klasse 1.",
           {"korrekt": korrekt["klasse"], "falscher_wert": falsch["klasse"],
            "leer": leer["klasse"], "quelle_nicht_belegbar": leer_ohne["klasse"],
            "ohne_tabelle": ohne_tabelle["klasse"], "pdf_fehlt": klasse_5,
            "caption_belegt": klasse_1_belegt, "tabelle_offen": klasse_3_offen})

    paper_satz = "Correspondingly, we did not measure psychological"
    satz_ist_caption = tabellenzeile_belegt("S004.pdf", paper_satz)
    distraktor = s004_satz(tabelle=None) + [
        kand("F_value", 0.34, "AI M (SD)", tabelle=paper_satz)]
    pool_trick = lauf.bewerte("S004/R001", distraktor, v, "S004.pdf", g)
    pruefe("7b", "Kann ein Pool-Satz eine fehlende Tabelle verdecken?",
           (not satz_ist_caption) and pool_trick["klasse"] == 3,
           "Ein beliebiger Paper-Satz ist keine Tabellen-Caption. Sechs korrekte "
           "Werte ohne Tabelle plus ein nicht ausgewaehlter Distraktor mit "
           "Paper-Satz ergeben Klasse 3, nicht Klasse 1.",
           {"satz_ist_caption": satz_ist_caption,
            "klasse": pool_trick["klasse"],
            "tabelle_belegt": pool_trick["tabelle_durch_caption_belegt"]})

    ohne_zeit = lauf.bewerte("S004/R001", s004_satz(zeitpunkt=None),
                             v, "S004.pdf", g)
    unbestimmt = lauf.bewerte("S004/R001", s004_satz(zeitpunkt="unbestimmt"),
                              v, "S004.pdf", g)
    pruefe("7c", "Erzwingt Klasse 1 den gedruckten Zeitpunkt?",
           ohne_zeit["klasse"] == 3 and unbestimmt["klasse"] == 3
           and not zeitpunkt_pflicht("S001/R001")
           and zeitpunkt_pflicht("S004/R001"),
           "S004 druckt `post`; ein fehlender oder unbestimmter Zeitpunkt ist "
           "dort Klasse 3. S001 ist quellenstill und bleibt die dokumentierte "
           "Ausnahme.",
           {"ohne": ohne_zeit["klasse"], "unbestimmt": unbestimmt["klasse"],
            "s001_pflicht": zeitpunkt_pflicht("S001/R001"),
            "s004_pflicht": zeitpunkt_pflicht("S004/R001")})

    satz_tabelle = "Table 2 shows the results of the ANOVA models."
    satz_tab = lauf.bewerte("S004/R001", s004_satz(tabelle=satz_tabelle),
                            v, "S004.pdf", g)
    pruefe("7d", "Ist eine Satz-Tabelle mit Nummer eine Caption?",
           satz_tab["klasse"] == 3,
           "`Table 2 shows...` traegt die richtige Nummer, ist aber keine "
           "gedruckte Caption. Die Auswahlpruefung verlangt Caption-Form.",
           {"klasse": satz_tab["klasse"]})

    exakt = lauf.bewerte("S004/R001", s004_satz(tabelle="Table 2.1"),
                         v, "S004.pdf", g)
    caption_ohne_nummer = caption_ist_tabellenreferenz(
        "Table shows the results of the ANOVA models.")
    pruefe("7e", "Wird `Table 2.1` als `Table 2` akzeptiert?",
           tabellen_id_exakt("Table 2.1") == "2.1"
           and exakt["klasse"] == 3 and not caption_ohne_nummer,
           "Die Untertabelle bleibt in der ID erhalten; `Table 2.1` ist nicht "
           "`Table 2`. `Table shows...` ist ohne Nummer/Punkt keine Caption.",
           {"id": tabellen_id_exakt("Table 2.1"), "klasse": exakt["klasse"],
            "caption_ohne_nummer": caption_ohne_nummer})

    # 8. Hashliste und Einfrieren -------------------------------------------
    dateien = list(lauf.PFLICHT_DATEIEN)
    hashes = {rel: sha_datei(rel) for rel in dateien if (ROOT / rel).exists()}
    (ZIEL / "eingefroren.json").write_text(
        json.dumps({"phase": 23, "status": "vor dem ersten Modellaufruf",
                    "dateien": hashes}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    praereg = (ZIEL / "praeregistrierung.md").read_text(encoding="utf-8")
    alt = {"scripts/phase22_kern.py": "1f76c2f9",
           "scripts/phase22_lauf.py": "181250f1",
           "scripts/phase22_tests.py": "eb5cc2d7",
           "scripts/phase19_vision.py": "434251e0",
           "data/meta_nachbau/phase21_gold_v4/referenz_v4.json": "05d16006",
           "data/meta_nachbau/phase20_definition/definitionen.json": "7c07c2f1",
           "data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv": "8f28e8e0"}
    abweichungen = ""
    for name in ("abweichung_01.md", "abweichung_02.md", "abweichung_03.md",
                 "abweichung_04.md", "nachtrag_01.md"):
        p = ZIEL / name
        if p.exists():
            abweichungen += p.read_text(encoding="utf-8")
    stale, nicht_dokumentiert = [], []
    for rel, kurz in alt.items():
        ist = hashes.get(rel, "")
        if ist.startswith(kurz):
            continue
        stale.append({"datei": rel, "praeregistrierung": kurz, "aktuell": ist[:12]})
        if ist[:12] not in abweichungen and ist not in abweichungen:
            nicht_dokumentiert.append(rel)
    pruefe("8", "Sind die eingefrorenen Hashes aktuell und dokumentiert?",
           not nicht_dokumentiert,
           "Die Praeregistrierung nennt fuer phase22_kern und phase22_tests "
           "aeltere Hashes. Beide sind durch Abweichung 03 bzw. Nachtrag 01 "
           "dokumentiert; alle anderen Hashes stimmen.",
           {"stale": stale, "nicht_dokumentiert": nicht_dokumentiert,
            "eingefroren": "eingefroren.json"})

    teil = ZIEL / "_tmp_eingefroren_teil.json"
    try:
        teil.write_text(json.dumps({"dateien": {
            k: v for k, v in hashes.items() if k != "scripts/phase22_kern.py"}}
        ), encoding="utf-8")
        teil_preflight = lauf.pruefe_eingefroren(teil)
    finally:
        teil.unlink(missing_ok=True)
    preflight = lauf.pruefe_eingefroren()
    pruefe("8b", "Prueft der Runner eine vollstaendige Hashliste?",
           (not preflight) and bool(teil_preflight)
           and set(lauf.PFLICHT_DATEIEN) <= set(hashes),
           "Die Hashliste umfasst Code, Schema, PDFs und Textlayer; eine "
           "Teilmenge ohne phase22_kern wird abgelehnt.",
           {"dateien": len(hashes), "preflight": preflight,
            "teilmenge_abgelehnt": bool(teil_preflight)})

    kaputt = ZIEL / "_tmp_eingefroren_kaputt.json"
    try:
        kaputt.write_text("{kaputt", encoding="utf-8")
        kaputt_befund = lauf.pruefe_eingefroren(kaputt)
    finally:
        kaputt.unlink(missing_ok=True)
    pruefe("8c", "Bricht der Preflight bei kaputtem JSON sauber ab?",
           bool(kaputt_befund),
           "Ein defektes `eingefroren.json` ergibt einen Befund statt eines "
           "Absturzes.",
           {"befund": kaputt_befund})

    # Abschluss --------------------------------------------------------------
    fehler = [p for p in PRUEFUNGEN if p["status"] == "fehlgeschlagen"]
    status = "bestanden" if not fehler else "nicht bestanden"
    out = {"phase": "23-Audit-vor-Lauf", "status": status,
           "zeitpunkt": datetime.now().astimezone().isoformat(timespec="seconds"),
           "pruefungen": PRUEFUNGEN,
           "fehler": [p["kennung"] for p in fehler],
           "hinweis": "Kein Modellaufruf. Dieses Audit ist lesend; es schreibt "
                      "nur die Auditartefakte und eingefroren.json."}
    (ZIEL / "audit_vorlauf.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    zeilen_md = ["# Audit vor dem ersten Modellaufruf — Phase 23", "",
                 f"**Status: {status}** ({len(PRUEFUNGEN) - len(fehler)}"
                 f"/{len(PRUEFUNGEN)} Prüfungen bestanden)", "",
                 "Kein Modellaufruf. Die Prüfung ist lesend; sie belegt die "
                 "Vergleichbarkeit, nicht die Wirksamkeit.", "",
                 "| # | Frage | Status | Befund |", "|---|---|---|---|"]
    for p in PRUEFUNGEN:
        befund = p["befund"].replace("|", "/").replace("\n", " ")
        zeilen_md.append(f"| {p['kennung']} | {p['frage']} | {p['status']} | {befund} |")
    if fehler:
        zeilen_md += ["", "## Offene Befunde", ""]
        for p in fehler:
            zeilen_md.append(f"- **{p['kennung']}**: {p['befund']}")
    zeilen_md += ["", "Die Rohdaten stehen in `audit_vorlauf.json`; die "
                  "Hashliste für den Runner-Preflight in `eingefroren.json`."]
    (ZIEL / "audit_vorlauf.md").write_text("\n".join(zeilen_md) + "\n",
                                           encoding="utf-8")

    for p in PRUEFUNGEN:
        print(f"{p['status']:<13} {p['kennung']:<3} {p['frage']}")
        if p["status"] == "fehlgeschlagen":
            print("   ", p["befund"])
    print(f"\n{status}: {len(PRUEFUNGEN) - len(fehler)}/{len(PRUEFUNGEN)}")
    return 0 if not fehler else 1


if __name__ == "__main__":
    raise SystemExit(main())
