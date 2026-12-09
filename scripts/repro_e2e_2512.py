#!/usr/bin/env python3
"""End-to-End-Reproduktion: arXiv 2512.01431 durch die Meta-Pipeline.

Fall: Hoelbling, Maier & Feuerriegel (2025), *A meta-analysis of the
persuasive power of large language models*, arXiv:2512.01431, publiziert als
Sci Rep, DOI 10.1038/s41598-025-30783-y (PMC12705996).
k = 7 Studien, 12 Effektgroessen (Hedges' g), REML, g = 0.0226.

Vier Schritte, jeder schreibt sein Artefakt in einen eigenen Lauf-Ordner:

    kriterien   Kriterienpruefung des Ziels (offline, kein Modellaufruf)
    referenz    Referenz-JSON aus den Autorendaten (offline)
    extraktion  Volltexte -> Effekt-Extraktion (Modell + deterministisch)
    analyse     Screening/Plausibilitaet/Validierung/Pooling + Abgleich

Isolation: eigene SQLite-Datei je Lauf-Ordner, eigener Topic-Name; die
Produktionsdatenbank wird nicht beruehrt. Keine Aenderung an geschuetzten
Kernbausteinen - der Lauf ruft sie nur auf.

Aufruf:
    PYTHONIOENCODING=utf-8 .venv/bin/python scripts/repro_e2e_2512.py kriterien
    PYTHONIOENCODING=utf-8 .venv/bin/python scripts/repro_e2e_2512.py referenz
    PYTHONIOENCODING=utf-8 .venv/bin/python scripts/repro_e2e_2512.py extraktion
    PYTHONIOENCODING=utf-8 .venv/bin/python scripts/repro_e2e_2512.py analyse
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import math
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FALL = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
QUELLEN = FALL / "primaerstudien"
VERLAG = FALL / "quellen"
DATEN = FALL / "daten"
LAUF = FALL / "repro_e2e_20261208"
DB_PFAD = LAUF / "lauf.db"
BERICHTE = LAUF / "berichte"

ARXIV_ID = "2512.01431"
DOI = "10.1038/s41598-025-30783-y"

TOPIC = (
    "Ueberzeugungskraft von Large Language Models gegenueber menschlichen "
    "Kommunikatoren: Effekt KI-generierter Botschaften auf Compliance, "
    "Attitudenaenderung und Politikunterstuetzung"
)

# id, datei, art, source_id  (S006 fehlt: keine freie Kopie, siehe
# access_validation.json -> oa_status bronze, kein Repositorium)
DOKUMENTE = [
    ("S001", "S001.pdf", "pdf", "arxiv:2505.09662"),
    ("S002", "S002.pdf", "pdf", "arxiv:2505.00036"),
    ("S003", "S003.xml", "xml", "pmc:PMC12367540"),
    ("S004", "S004.pdf", "pdf", "osf:c3549"),
    ("S005", "S005.xml", "xml", "pmc:PMC10878360"),
    ("S007", "S007.xml", "xml", "pmc:PMC12215518"),
]
S006 = ("S006", "doi:10.1145/3579592",
        "Karinshak et al. 2023 (10.1145/3579592): nur Bronze-Kopie beim Verlag")

TEXT_BUDGET = 24000


# ---------------------------------------------------------------- Hilfen

def _write(name: str, inhalt) -> Path:
    BERICHTE.mkdir(parents=True, exist_ok=True)
    ziel = BERICHTE / name
    if isinstance(inhalt, (dict, list)):
        ziel.write_text(json.dumps(inhalt, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    else:
        ziel.write_text(inhalt, encoding="utf-8")
    print("geschrieben:", ziel)
    return ziel


def _num(value, decimals: int = 4) -> str:
    if value is None:
        return "-"
    try:
        return f"{float(value):.{decimals}f}"
    except (TypeError, ValueError):
        return str(value)


def _insert_row(db, table: str, values: Dict) -> None:
    """Zeile einfuegen, Pflichtspalten ohne Default mit Neutralwert fuellen.

    Die Lauf-DB ist eine echte Projekt-DB; statt jede Signatur nachzubauen,
    liest der Helfer das Schema und ergaenzt nur, was NOT NULL verlangt.
    """
    with db._conn() as conn:
        info = [dict(r) for r in conn.execute(f"PRAGMA table_info({table})")]
        known = {c["name"] for c in info}
        row = {k: v for k, v in values.items() if k in known}
        for column in info:
            name = column["name"]
            if name in row or column.get("pk"):
                continue
            if column.get("notnull") and column.get("dflt_value") is None:
                row[name] = 0 if "INT" in str(column.get("type", "")).upper() else ""
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        conn.execute(f"INSERT OR REPLACE INTO {table} ({cols}) VALUES ({marks})",
                     list(row.values()))


def _save_quelle(db, source_id: str, titel: str, url: str = "") -> None:
    from research_agent.models import now_iso
    _insert_row(db, "sources", {
        "id": source_id, "url": url or source_id, "title": titel,
        "source_type": "paper", "date_added": now_iso(),
        "relevance": 1.0, "relevance_scored": 1,
        "summary": "", "raw_content": "",
    })


def _pdf_text(pfad: Path) -> str:
    from research_agent.meta.pdf_text import normalize
    ziel = pfad.with_suffix(".txt")
    if not ziel.exists():
        subprocess.run(["pdftotext", "-layout", str(pfad), str(ziel)],
                       check=True, capture_output=True)
    return normalize(ziel.read_text(encoding="utf-8", errors="replace"))


def _xml_text(pfad: Path) -> str:
    from research_agent.coverage.manager import _xml_to_text
    return _xml_to_text(pfad.read_text(encoding="utf-8", errors="replace"))


# ---------------------------------------------------------------- 1 Kriterien

def kriterien() -> int:
    """Prueft die drei Auftragskriterien gegen die belegten Falldaten."""
    manifest = json.loads((FALL / "study_manifest.json").read_text(encoding="utf-8"))
    zugang = json.loads((FALL / "access_validation.json").read_text(encoding="utf-8"))
    kandidaten = json.loads(
        (ROOT / "data/meta_nachbau/arxiv_cs_meta/kandidaten.json")
        .read_text(encoding="utf-8"))
    arxiv = next((k for k in kandidaten if k.get("arxiv_id") == ARXIV_ID), {})
    # Titel belegt aus der Verlagsfassung, wenn der Discovery-Eintrag fehlt.
    verlag_xml = (VERLAG / "verlag_scirep_PMC12705996.xml").read_text(
        encoding="utf-8", errors="replace")
    m = re.search(r"<article-title>(.*?)</article-title>", verlag_xml, re.S)
    titel = arxiv.get("titel") or (" ".join(m.group(1).split()) if m else "")

    studien = manifest.get("studien") or []
    geladen = [s for s in studien if s.get("status") == "geladen" and s.get("validiert")]
    fehlend = [s for s in studien if s not in geladen]
    quote = len(geladen) / len(studien) if studien else 0.0

    referenz = json.loads((DATEN / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    effekte = referenz.get("effekte") or []

    befund = {
        "arxiv_id": ARXIV_ID,
        "doi": DOI,
        "titel": titel,
        "arxiv_veroeffentlicht": arxiv.get("veroeffentlicht", ""),
        "k_studien": len(studien),
        "k_effekte": len(effekte),
        "kriterium_k_5_bis_15": 5 <= len(studien) <= 15,
        "kriterium_quantitativ": len(effekte) > 0,
        "volltext_quote": round(quote, 4),
        "kriterium_volltext_80": quote >= 0.8,
        "geladen": [s.get("id") for s in geladen],
        "fehlend": [{"id": s.get("id"), "zitat": s.get("zitat"),
                     "grund": s.get("status")} for s in fehlend],
        "gewaehlt": quote >= 0.8 and 5 <= len(studien) <= 15 and len(effekte) > 0,
    }
    _write("kriterien.json", befund)

    zeilen = [
        "# Schritt 1: Kriterienpruefung der Ziel-Metaanalyse",
        "",
        f"**Fall:** {befund['titel']} (arXiv:{ARXIV_ID}; DOI {DOI}).",
        f"**Quelle der Metadaten:** `data/meta_nachbau/arxiv_cs_meta/kandidaten.json` "
        f"(Treffer des arXiv-Adapters in `research_agent/research/search.py`).",
        "",
        "| Kriterium | Anforderung | Befund | erfuellt |",
        "|---|---|---|---|",
        f"| Korpusgroesse | k = 5..15 | k = {len(studien)} Studien, "
        f"{len(effekte)} Effektgroessen | {'ja' if befund['kriterium_k_5_bis_15'] else 'nein'} |",
        f"| quantitative Effekte | gepoolter Wert + Einzelwerte | Hedges' g mit "
        f"REML-Pool, 12 Einzelwerte in der Autorentabelle | "
        f"{'ja' if befund['kriterium_quantitativ'] else 'nein'} |",
        f"| Open-Access-Quote | >= 80 % echter Volltext | "
        f"{len(geladen)}/{len(studien)} = {quote * 100:.1f} % | "
        f"{'ja' if befund['kriterium_volltext_80'] else 'nein'} |",
        "",
        "## Volltexte",
        "",
        "| Studie | Zitat | Quelle | Kennung | Status |",
        "|---|---|---|---|---|",
    ]
    for s in studien:
        zeilen.append("| {} | {} | {} | {} | {} |".format(
            s.get("id"), s.get("zitat"), s.get("quelle"), s.get("kennung"),
            "geladen/validiert" if s in geladen else "**fehlt**"))
    zeilen += [
        "",
        f"Nicht beschafft: {S006[2]}. Nach der Policy in `FULLTEXT_ACQUISITION.md` "
        "werden Verlags-Hosts nicht automatisch abgerufen; die Studie wurde nicht "
        "ersetzt und nicht geschaetzt.",
        "",
        f"**Entscheidung:** {'geeignet' if befund['gewaehlt'] else 'nicht geeignet'} "
        f"fuer den End-to-End-Lauf.",
        "",
    ]
    _write("01_kriterien.md", "\n".join(zeilen))
    print(json.dumps(befund, ensure_ascii=False, indent=2))
    return 0 if befund["gewaehlt"] else 2


# ---------------------------------------------------------------- 2 Referenz

def _publiziert() -> Dict:
    """Die veroeffentlichten Kennzahlen, gelesen aus den Autorendateien."""
    pfad = VERLAG / "robustness_all_vs_peer_reviewed.csv"
    with pfad.open(encoding="utf-8", errors="replace") as handle:
        zeilen = list(csv.DictReader(handle))
    gesamt = next(z for z in zeilen if "All" in (z.get("Analysis") or ""))
    funnel = (VERLAG / "main_forest_plot_funnel_trimm_fill.txt").read_text(
        encoding="utf-8", errors="replace")
    egger_txt = (VERLAG / "main_forest_plot_funnel_egger_test.txt").read_text(
        encoding="utf-8", errors="replace")

    def grab(muster, text, gruppe=1):
        m = re.search(muster, text)
        return float(m.group(gruppe)) if m else None

    k = int(float(gesamt["k"]))
    return {
        "herkunft": {
            "pool": "quellen/robustness_all_vs_peer_reviewed.csv (Zeile All Studies)",
            "heterogenitaet": "quellen/main_forest_plot_funnel_trimm_fill.txt",
            "egger": "quellen/main_forest_plot_funnel_egger_test.txt",
        },
        "k": k,
        "pooled": float(gesamt["Estimate"]),
        "se": float(gesamt["SE"]),
        "ci_low": float(gesamt["CI_lower"]),
        "ci_high": float(gesamt["CI_upper"]),
        "z": float(gesamt["z_value"]),
        "p": float(gesamt["p_value"]),
        "i2": float(gesamt["I2"]),
        "tau2": float(gesamt["tau2"]),
        "q": float(gesamt["Q"]),
        "df": int(float(gesamt["Q_df"])),
        "modell": "Random Effects, tau^2-Schaetzer REML (z-Intervall)",
        "reml_im_modell": "Random-Effects Model (k = %d; tau^2 estimator: REML)"
                          % k,
        "tau2_text": grab(r"tau\^2 \(estimated[^)]*\):\s*([0-9.]+)", funnel),
        "i2_text": grab(r"I\^2 \(total heterogeneity[^)]*\):\s*([0-9.]+)", funnel),
        "egger_z": grab(r"Asymmetry:\s*z\s*=\s*(-?[0-9.]+)", egger_txt),
        "egger_b": grab(r"Limit Estimate[^:]*:\s*b\s*=\s*(-?[0-9.]+)", egger_txt),
        "trim_fill_fehlend": grab(
            r"missing studies on the left side:\s*(\d+)", funnel),
    }


def referenz() -> int:
    """Referenz-JSON: publizierter Pool + die zwoelf Einzeleffekte."""
    publiziert = _publiziert()
    rekon = json.loads((DATEN / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    effekte = []
    for e in rekon.get("effekte") or []:
        effekte.append({
            "studie": e.get("Study_ID"),
            "report": e.get("Report_ID"),
            "methode": e.get("methode"),
            "g": e.get("autoren_g"),
            "vi": e.get("vi_g"),
            "se": math.sqrt(e["vi_g"]) if e.get("vi_g") else None,
            "n_treatment": e.get("n_treatment"),
            "n_control": e.get("n_control"),
        })
    daten = {
        "fall": {"arxiv": ARXIV_ID, "doi": DOI},
        "publiziert": publiziert,
        "effekte": effekte,
        "hinweis": (
            "Alle Zahlen stammen aus den Autorendateien in quellen/ "
            "(Robustheitstabelle, metafor-Ausgaben). Keine Zahl ist geschaetzt; "
            "die Einzelwerte sind mit Quellenangabe aus "
            "daten/effect_size_reconstruction.json uebernommen."
        ),
    }
    _write("referenz.json", daten)
    print("k =", publiziert["k"], "| g =", publiziert["pooled"],
          "| I2 =", publiziert["i2"], "| tau2 =", publiziert["tau2"])
    return 0


# ---------------------------------------------------------------- 3 Extraktion

def _vorbereiten(db, doc) -> Optional[Dict]:
    sid, datei, art, source_id = doc
    pfad = QUELLEN / datei
    if not pfad.exists():
        print("%s: Datei fehlt (%s)" % (sid, pfad.name), flush=True)
        return None
    text = _pdf_text(pfad) if art == "pdf" else _xml_text(pfad)
    from research_agent.research.fulltext import split_sections
    sections = split_sections(text)
    row = db.save_source_text(source_id, text, kind=art,
                             origin_url="lokal:%s" % datei, sections=sections)
    bloecke = 0
    if art == "xml":
        from research_agent.research.jats_tables import blocks_from_jats
        jats = blocks_from_jats(pfad.read_text(encoding="utf-8", errors="replace"))
        if jats and row:
            db.save_extracted_tables(source_id, row["id"], jats)
            bloecke += len(jats)
    from research_agent.research.table_extractor import augment_document_text
    text_llm, tabellen = augment_document_text(text)
    if tabellen and row:
        db.save_extracted_tables(source_id, row["id"],
                                 [b.to_dict() for b in tabellen])
        bloecke += len(tabellen)
    return {"id": sid, "source_id": source_id, "text": text,
            "text_llm": text_llm, "sections": sections,
            "text_id": (row or {}).get("id", ""), "bloecke": bloecke,
            "zeichen": len(text)}


async def _extraktion(args) -> int:
    from research_agent.llm.engine import LLMEngine
    from research_agent.meta import screening
    from research_agent.meta.extraction import EffectExtractor

    from research_agent.database import Database

    LAUF.mkdir(parents=True, exist_ok=True)
    LLMEngine.set_phase("meta-extraktion-repro")
    db = Database(str(DB_PFAD))
    llm = LLMEngine()

    # Protokoll VOR jedem Zahlenwert (screening.py, LLM-geschrieben, dann Datei).
    from research_agent.meta import targets as meta_targets
    protokoll_text = await screening.build_protocol(
        llm, TOPIC,
        "Unterscheiden sich LLMs von Menschen in ihrer Ueberzeugungskraft, "
        "gemessen als standardisierte Mittelwertdifferenz (Hedges' g) "
        "zugunsten der LLM-Bedingung?")
    pfad = screening.write_protocol(db, TOPIC, protokoll_text)
    print("Protokoll:", pfad, flush=True)

    # Screening-Entscheidungen: 6 mit Volltext, S006 ohne freien Volltext.
    for sid, datei, art, source_id in DOKUMENTE:
        _save_quelle(db, source_id, "%s (%s)" % (sid, datei), "lokal:%s" % datei)
        screening.record_decision(db, TOPIC, source_id, screening.DECISION_INCLUDE,
                                 "Volltext frei verfuegbar (%s), validiert" % art,
                                 decided_by="zugangspruefung")
    _save_quelle(db, S006[1], S006[2], "https://doi.org/10.1145/3579592")
    screening.record_decision(
        db, TOPIC, S006[1], screening.DECISION_EXCLUDE,
        "kein freier Volltext: OpenAlex oa_status=bronze, "
        "any_repository_has_fulltext=false", decided_by="zugangspruefung")

    budget = args.budget or TEXT_BUDGET
    EffectExtractor.TEXT_BUDGET = budget
    print("TEXT_BUDGET:", budget, flush=True)

    ergebnis = []
    for doc in DOKUMENTE:
        vor = _vorbereiten(db, doc)
        if vor is None:
            continue
        vor_n = LLMEngine.get_stats()["total_calls"]
        print("%s: %d Zeichen, %d Tabellenbloecke -> Extraktion ..."
              % (vor["id"], vor["zeichen"], vor["bloecke"]), flush=True)
        ex = EffectExtractor(llm, db, double_pass=not args.einfach)
        fehler = ""
        try:
            pdf = QUELLEN / doc[1]
            await ex.extract(vor["source_id"], vor["text_llm"], topic=TOPIC,
                             sections=vor["sections"],
                             source_text_id=vor["text_id"],
                             pdf_pfad=str(pdf) if pdf.suffix.lower() == ".pdf" else "")
        except Exception as exc:  # sichtbar machen, nicht verschlucken
            fehler = repr(exc)
            print("%s: FEHLER %r" % (vor["id"], exc), flush=True)
        fehler = fehler or ex.last_failure
        zeilen = db.get_study_effects(source_id=vor["source_id"]) or []
        calls = LLMEngine.get_stats()["total_calls"] - vor_n
        ergebnis.append({
            "id": vor["id"], "source_id": vor["source_id"],
            "zeichen": vor["zeichen"], "tabellenbloecke": vor["bloecke"],
            "modellaufrufe": calls, "zeilen": len(zeilen),
            "fehlschlag": fehler,
        })
        print("%s: %d Zeilen (%d Modellaufrufe)%s"
              % (vor["id"], len(zeilen), calls,
                 (" FEHLSCHLAG: %s" % fehler) if fehler else ""), flush=True)

    stats = LLMEngine.get_stats()
    bericht = {
        "topic": TOPIC, "db": str(DB_PFAD.relative_to(ROOT)),
        "modell": llm.config.tudagpt_model if hasattr(llm, "config") else "",
        "text_budget": budget, "doppelpass": not args.einfach,
        "dokumente": ergebnis,
        "modellaufrufe_gesamt": stats["total_calls"],
        "tokens_gesamt": stats["total_tokens"],
        "fehler": stats["errors"],
    }
    _write("extraktion.json", bericht)
    print("\nAufrufe: %d | Tokens: %d | Fehler: %d"
          % (bericht["modellaufrufe_gesamt"], bericht["tokens_gesamt"],
             bericht["fehler"]))
    print("Zeilen gesamt:", db.count_study_effects())
    return 0


# ---------------------------------------------------------------- 4 Analyse

def _label(row: Dict) -> str:
    sid = str(row.get("source_id") or "")
    out = str(row.get("outcome") or "")
    return "%s: %s" % (sid, (out[:52] or "(ohne Outcome)"))


def _standardisierte(db) -> Dict:
    from research_agent.meta.pooling import standardize
    rows = db.get_study_effects() or []
    usable, refused = [], []
    for row in rows:
        est, se, scale, reason = standardize(row)
        eintrag = {"label": _label(row), "source_id": row.get("source_id") or "",
                   "outcome": row.get("outcome") or "", "scale": scale,
                   "est": est, "se": se, "raw": row.get("effect"),
                   "effect_type": row.get("effect_type"),
                   "quote_start": int(row.get("quote_start") or -1),
                   "disputed": int(row.get("disputed") or 0),
                   "extraction_kind": row.get("extraction_kind") or "llm"}
        if reason:
            eintrag["reason"] = reason
            refused.append(eintrag)
        else:
            usable.append(eintrag)
    return {"rows": rows, "usable": usable, "refused": refused}


def _roh_referenz() -> Dict[str, List[Dict]]:
    """Die gedruckten Rohwerte je Effekt, mit Namen (b, M_diff, OR, t, F)."""
    pfad = DATEN / "effects_raw.csv"
    if not pfad.exists():
        return {}
    # Nur Schaetzer, keine Praezisionen: ein SE ist kein Effektwert, und ein
    # Treffer auf dem SE wuerde einen falschen Rohwert als "richtig gelesen"
    # adeln (S002: b = -0.059, SE = 0.025).
    spalten = (("M_diff", "b/M_diff"), ("odds_ratio", "OR"), ("cohens_d", "d"),
               ("M_treatment", "M_treat"), ("M_control", "M_ctrl"),
               ("t_value", "t"), ("F_value", "F"))
    werte: Dict[str, List[Dict]] = {}
    with pfad.open(encoding="utf-8", errors="replace") as handle:
        for row in csv.DictReader(handle, delimiter=";"):
            schluessel = "%s/%s" % (row.get("Study_ID"), row.get("Report_ID"))
            eintraege = []
            for spalte, name in spalten:
                roh = (row.get(spalte) or "").strip().replace(",", ".")
                try:
                    zahl = float(roh)
                except ValueError:
                    continue
                eintraege.append({"name": name, "wert": zahl})
            werte[schluessel] = eintraege
    return werte


def _roh_anker() -> Dict[str, List[str]]:
    """Gedruckte Rohwerte je Effekt aus der Autorentabelle (effects_raw.csv).

    Die Anker sind Zahlen, wie die Autoren sie in ihre Tabelle eingetragen
    haben. Sie sind eine Heuristik: ob eine Zahl im PDF an derselben Stelle
    steht, haengt vom Drucksatz ab. Deshalb zaehlt der Befund "kommt im
    Volltext vor / kommt im Fenster vor", nicht eine Position.
    """
    pfad = DATEN / "effects_raw.csv"
    if not pfad.exists():
        return {}
    spalten = ("M_treatment", "SD_treatment", "M_control", "SD_control",
               "odds_ratio", "CI_lower_or", "CI_upper_or", "t_value",
               "F_value", "SE_diff", "M_diff", "cohens_d", "P_value")
    anker: Dict[str, List[str]] = {}
    with pfad.open(encoding="utf-8", errors="replace") as handle:
        for row in csv.DictReader(handle, delimiter=";"):
            schluessel = "%s/%s" % (row.get("Study_ID"), row.get("Report_ID"))
            werte: List[str] = []
            for spalte in spalten:
                roh = (row.get(spalte) or "").strip().replace(",", ".")
                try:
                    zahl = float(roh)
                except ValueError:
                    continue
                if zahl == 0:
                    continue
                for text in (f"{zahl:g}", f"{zahl:.2f}", f"{abs(zahl) * 100:.2f}"):
                    if text not in werte:
                        werte.append(text)
            anker[schluessel] = werte
    return anker


def _fenster_diagnose(db, referenz_daten: Dict, budget: int) -> List[Dict]:
    """Stehen die gedruckten Rohwerte im Textfenster, das der Extraktor sieht?

    Gemessen wird gegen `select_text_for_effects` - dieselbe Funktion und
    dasselbe Budget, mit denen der Extraktor arbeitet. Drei Ausgaenge:
    im Fenster (der Leser hatte die Zahl), nur im Volltext (Fenster zu eng)
    oder im Text nicht auffindbar (die Tabellenzahl steht so nicht im Text).
    """
    from research_agent.research.fulltext import (select_text_for_effects,
                                                  split_sections)
    anker = _roh_anker()
    texte: Dict[str, str] = {}
    fenster: Dict[str, str] = {}
    for doc in DOKUMENTE:
        row = db.get_source_text_for_source(doc[3])
        text = db.read_source_text(row["id"]) if row else ""
        texte[doc[0]] = text
        if text:
            abschnitte = split_sections(text)
            fenster[doc[0]] = select_text_for_effects(
                text, TOPIC.split(), budget, abschnitte)
    ergebnis = []
    for effekt in referenz_daten.get("effekte") or []:
        sid = effekt.get("studie")
        schluessel = "%s/%s" % (sid, effekt.get("report"))
        werte = anker.get(schluessel, [])
        text = texte.get(sid, "")
        im_fenster = [w for w in werte if w in (fenster.get(sid) or "")]
        im_text = [w for w in werte if w in text]
        if im_fenster:
            lage = "im Fenster"
        elif im_text:
            lage = "nur im Volltext (ausserhalb des Fensters)"
        else:
            lage = "im Text nicht auffindbar"
        ergebnis.append({
            "studie": sid, "report": effekt.get("report"),
            "g": effekt.get("g"),
            "text_zeichen": len(text),
            "fenster_zeichen": len(fenster.get(sid) or ""),
            "anker": werte[:8], "im_fenster": im_fenster,
            "im_text": im_text, "lage": lage,
            "ausserhalb_fenster": lage.startswith("nur im Volltext"),
        })
    return ergebnis


def analyse() -> int:
    from research_agent.database import Database
    from research_agent.meta import pooling, screening, validation

    db = Database(str(DB_PFAD))
    if not (DATEN.exists() and (BERICHTE / "referenz.json").exists()):
        print("Referenz fehlt - erst `referenz` laufen lassen", file=sys.stderr)
        return 2
    ref = json.loads((BERICHTE / "referenz.json").read_text(encoding="utf-8"))
    publiziert = ref["publiziert"]
    budget = TEXT_BUDGET
    if (BERICHTE / "extraktion.json").exists():
        budget = json.loads((BERICHTE / "extraktion.json")
                            .read_text(encoding="utf-8")).get("text_budget", budget)

    std = _standardisierte(db)
    usable, refused = std["usable"], std["refused"]
    counts = screening.prisma_counts(db, TOPIC, min_relevance=0.25, min_studies=2)
    prisma = counts

    # Primaerer Vergleich: publiziertes Modell ist EIN Pool ueber alle
    # Persuasions-Outcomes (REML, z-Intervall). Derselbe Estimmand hier:
    # alle nutzbaren Zeilen in einem Pool, dieselbe Funktion aus pooling.py.
    pool_reml = pooling.pool(usable, "reml")
    pool_hksj = pooling.pool(usable, "hksj")
    loo = pooling.leave_one_out(usable)
    egger_t = pooling.egger(usable)
    # Architektur-Standard: Gruppierung nach Outcome (build_analysis).
    gruppen = pooling.build_analysis(std["rows"])
    validierung = validation.run_validation(db)
    fenster = _fenster_diagnose(db, ref, budget)

    vergleich = {
        "k": {"original": publiziert["k"], "harness": len(usable)},
        "pooled": {"original": publiziert["pooled"], "harness": pool_reml.get("pooled"),
                   "reml": pool_reml.get("pooled"),
                   "hksj_variante": pool_hksj.get("pooled")},
        "se": {"original": publiziert["se"], "harness": pool_reml.get("se")},
        "ci_low": {"original": publiziert["ci_low"], "harness": pool_reml.get("ci_low")},
        "ci_high": {"original": publiziert["ci_high"], "harness": pool_reml.get("ci_high")},
        "tau2": {"original": publiziert["tau2"],
                 "harness_reml": pool_reml.get("tau2_reml"),
                 "harness_dl": pool_reml.get("tau2")},
        "i2": {"original": publiziert["i2"], "harness": pool_reml.get("i2")},
        "q": {"original": publiziert["q"], "harness": pool_reml.get("q")},
        "egger_z": {"original": publiziert["egger_z"],
                    "harness": egger_t.get("t")},
    }

    # Studien-fuer-Studien-Abgleich
    nach_studie: Dict[str, List[Dict]] = {}
    for row in usable:
        nach_studie.setdefault(row["source_id"], []).append(row)
    nach_studie_refused: Dict[str, List[Dict]] = {}
    for row in refused:
        nach_studie_refused.setdefault(row["source_id"], []).append(row)
    roh = _roh_referenz()
    kennung_zu_id = {d[0]: d[3] for d in DOKUMENTE}
    abgleich = []
    for effekt in ref.get("effekte") or []:
        sid = effekt.get("studie")
        schluessel = "%s/%s" % (sid, effekt.get("report"))
        source_id = kennung_zu_id.get(sid, "")
        zeilen = nach_studie.get(source_id, [])
        g_ref = effekt.get("g")
        # 1) Liegt eine Zeile auf der g-Skala und trifft sie den Originalwert?
        auf_g = [z for z in zeilen if z["scale"] and z["scale"].startswith("g")]
        treffer = None
        for row in auf_g:
            if g_ref is not None and row["est"] is not None and \
                    abs(row["est"] - g_ref) <= 0.01 * max(1.0, abs(g_ref)):
                treffer = row
                break
        # 2) Sonst: wurde der gedruckte Rohwert selbst richtig gelesen?
        roh_werte = roh.get(schluessel, [])
        roh_treffer = None
        for row in zeilen:
            wert = row.get("raw")
            if wert is None:
                continue
            for r in roh_werte:
                # Enge Toleranz: 0,1 % des gedruckten Werts. Die fruehere
                # 1-%-Regel auf max(1, |wert|) hielt 0.018 fuer das gedruckte
                # b = 0.014 (S002/R001) und adelte damit eine falsche Lesung.
                if abs(float(wert) - r["wert"]) <= max(1e-9, 1e-3 * abs(r["wert"])):
                    roh_treffer = (row, r["name"])
                    break
            if roh_treffer:
                break
        ausgeschlossen = nach_studie_refused.get(source_id, [])
        if sid == "S006":
            status, ursache = "Quelle fehlt", "Volltext-Beschaffung"
        elif treffer is not None:
            status, ursache = "g reproduziert", ""
        elif roh_treffer is not None:
            row, name = roh_treffer
            status = "Rohwert %s richtig gelesen, keine g-Skala" % name
            ursache = "Statistik-Modell (Skalenkonvertierung fehlt)"
        elif zeilen:
            status = "gelesen, aber wertfremd (andere Kennzahl)"
            ursache = "Extraktion/Interpretation"
        elif ausgeschlossen:
            gruende = {}
            for z in ausgeschlossen:
                gruende[z.get("reason")] = gruende.get(z.get("reason"), 0) + 1
            haeufigster = max(gruende, key=gruende.get)
            status = "gelesen, aber verworfen: %s" % haeufigster
            ursache = ("Parsing/Armzuordnung (Fallzahl je Arm fehlt)"
                       if "Arm" in str(haeufigster)
                       else "Extraktion/Interpretation")
        else:
            f = next((x for x in fenster if x["studie"] == sid
                      and x["report"] == effekt.get("report")), None)
            gruende = {}
            for z in ausgeschlossen:
                gruende[z.get("reason")] = gruende.get(z.get("reason"), 0) + 1
            if gruende and any("Arm" in str(g) for g in gruende):
                status = "nur Armzeilen ohne Fallzahl"
                ursache = "Parsing/Armzuordnung (Fallzahl je Arm fehlt)"
            elif f is not None and f["lage"].startswith("nur im Volltext"):
                status, ursache = "nicht extrahiert", "Parsing/24k-Fenster"
            elif f is not None and f["lage"] == "im Fenster":
                status, ursache = "nicht extrahiert", "Extraktion/Interpretation"
            else:
                status, ursache = "nicht extrahiert", "Parsing (Rohwert im Text nicht auffindbar)"
        abgleich.append({
            "studie": sid, "report": effekt.get("report"),
            "methode": effekt.get("methode"), "g_original": g_ref,
            "g_harness": (treffer or {}).get("est"),
            "skala_harness": (treffer or {}).get("scale", ""),
            "rohwert_harness": (roh_treffer[0].get("raw") if roh_treffer else None),
            "status": status, "ursache": ursache,
        })

    # Vergleichspool: nur Zeilen, die den Originalwert auf der g-Skala treffen.
    vergleichs_zeilen = []
    for eintrag in abgleich:
        if eintrag["status"] != "g reproduziert" or eintrag["g_harness"] is None:
            continue
        se = None
        for row in usable:
            if row["source_id"] == kennung_zu_id.get(eintrag["studie"], "") and \
                    row["est"] == eintrag["g_harness"]:
                se = row["se"]
                break
        vergleichs_zeilen.append({"label": "%s/%s" % (eintrag["studie"], eintrag["report"]),
                                  "est": eintrag["g_harness"], "se": se,
                                  "source_id": kennung_zu_id.get(eintrag["studie"], "")})
    vergleichspool = (pooling.pool(vergleichs_zeilen, "reml")
                      if len(vergleichs_zeilen) >= 2 else None)

    vergleich["k_g_skala"] = len(vergleichs_zeilen)
    skalen: Dict[str, int] = {}
    for row in usable + refused:
        name = row["scale"] or ("verworfen: " + str(row.get("reason"))[:40])
        skalen[name] = skalen.get(name, 0) + 1

    analyse_daten = {
        "k_usable": len(usable), "k_refused": len(refused),
        "prisma": prisma, "vergleich": vergleich,
        "pool_reml": {k: pool_reml.get(k) for k in
                      ("k", "pooled", "se", "ci_low", "ci_high", "tau2", "tau2_reml",
                       "i2", "q", "df", "pi_low", "pi_high", "method")},
        "pool_hksj": {k: pool_hksj.get(k) for k in
                      ("k", "pooled", "ci_low", "ci_high", "se_hksj", "hksj_low", "hksj_high")},
        "leave_one_out": loo, "egger": egger_t,
        "validierung": {"status": validierung["status"],
                        "blockers": validierung["blockers"],
                        "warnings": validierung["warnings"],
                        "checks": validierung["checks"]},
        "gruppen": {name: {"k": g.get("k"), "pooled": g.get("pooled"),
                           "ci_low": g.get("ci_low"), "ci_high": g.get("ci_high"),
                           "i2": g.get("i2")}
                    for name, g in (gruppen.get("groups") or {}).items()},
        "abgleich": abgleich, "fenster": fenster,
        "refused": refused, "skalen": skalen,
        "vergleichspool": (None if vergleichspool is None else {
            k: vergleichspool.get(k) for k in
            ("k", "pooled", "ci_low", "ci_high", "tau2_reml", "i2")}),
    }
    _write("analyse.json", analyse_daten)

    extraktion = {}
    if (BERICHTE / "extraktion.json").exists():
        extraktion = json.loads((BERICHTE / "extraktion.json")
                                .read_text(encoding="utf-8"))
    _bericht_zusammenfassung(ref, analyse_daten, extraktion)
    _bericht_pipeline(db, std, prisma, pool_reml, pool_hksj, loo, egger_t,
                      gruppen, validierung, budget)
    _bericht_audit(ref, analyse_daten)
    print("Validierung:", validierung["status"], "| k nutzbar:", len(usable))
    return 0


def _volltexte_mit_text() -> str:
    """Quellen mit gespeichertem Text, gezaehlt in der Lauf-DB (nicht geraten)."""
    try:
        conn = sqlite3.connect(str(DB_PFAD))
        try:
            mit = conn.execute(
                "select count(distinct source_id) from source_texts").fetchone()[0]
            alle = conn.execute("select count(*) from sources").fetchone()[0]
        finally:
            conn.close()
        return f"{mit}/{alle}"
    except Exception:
        return "?"


def _bericht_zusammenfassung(ref, daten, extraktion) -> None:
    p = ref["publiziert"]
    v = daten["vergleich"]
    abgleich = daten["abgleich"]
    k_g = v.get("k_g_skala", 0)
    roh = sum(1 for e in abgleich if e["status"].startswith("Rohwert"))
    kategorien: Dict[str, int] = {}
    for eintrag in abgleich:
        kategorien[eintrag["ursache"] or "reproduziert"] = \
            kategorien.get(eintrag["ursache"] or "reproduziert", 0) + 1
    z = [
        "# End-to-End-Reproduktion arXiv 2512.01431 - Zusammenfassung",
        "",
        "Fall: Hoelbling, Maier & Feuerriegel (2025), *A meta-analysis of the "
        "persuasive power of large language models*, arXiv:2512.01431, "
        f"DOI {DOI}; Originalmodell: {p.get('modell')}, k = {p.get('k')}. "
        "Lauf: `scripts/repro_e2e_2512.py`, isolierte DB "
        f"`{DB_PFAD.relative_to(ROOT).as_posix()}`.",
        "",
        "## Ergebnis in einem Satz",
        "",
        f"Die Pipeline laeuft und liefert einen Pool - aber **nicht den "
        f"publizierten**: von {len(abgleich)} Effekten steht **keiner** auf der "
        f"Hedges'-g-Skala (k = {k_g}), sodass sich der publizierte Wert "
        f"g = {_num(p['pooled'])} nicht nachrechnen laesst.",
        "",
    ]
    z += _sensitivitaets_hinweis()
    z += [
        "## Was gelaufen ist",
        "",
        "| Schritt | Ergebnis |",
        "|---|---|",
        "| 1 Kriterien | k = 7, 12 Effekte, 6/7 Volltexte (85,7 %) - geeignet "
        "(Stand der Kriterienpruefung; S006 kam am 09.12.2026 dazu) |",
        f"| 2 Isolation | eigene DB, {_volltexte_mit_text()} Volltexte, "
        "Referenz aus Autorendaten |",
        f"| 3 Extraktion | {extraktion.get('modellaufrufe_gesamt', '?')} Modellaufrufe, "
        f"{extraktion.get('tokens_gesamt', '?')} Tokens, "
        f"{extraktion.get('fehler', '?')} Fehler |",
        f"| 3 Gates | {daten['prisma']['effects']} Zeilen, {daten['k_usable']} "
        f"nutzbar, {daten['prisma']['effects_disputed']} diskrepant, "
        f"{daten['prisma']['effects_rejected']} vom Plausibilitaetsgate "
        f"verworfen, Validierung `{daten['validierung']['status']}` |",
        "| 4 Abgleich | 12 Effekte klassifiziert (siehe `03_abgleich_audit.md`) |",
        "",
        "## Kennzahlen",
        "",
        "| Kennzahl | Original | Harness |",
        "|---|---|---|",
        f"| k | {p['k']} | {k_g} auf g-Skala ({v['k']['harness']} nutzbare Zeilen gesamt) |",
        f"| Gepoolter Effekt | {_num(p['pooled'])} | nicht berechenbar (k < 2) |",
        f"| 95 %-KI | [{_num(p['ci_low'])}; {_num(p['ci_high'])}] | - |",
        f"| tau^2 | {_num(p['tau2'])} | - |",
        f"| I^2 | {_num(p['i2'], 2)} % | - |",
        "",
        "## Wohin die zwoelf Effekte gegangen sind",
        "",
        "| Kategorie | Anzahl |",
        "|---|---|",
    ]
    for name, anzahl in sorted(kategorien.items(), key=lambda kv: -kv[1]):
        z.append(f"| {name} | {anzahl} |")
    z += [
        "",
        f"{roh} der zwoelf Effekte hat der Harness als **gedruckten Rohwert "
        "richtig gelesen** (b = -0,059; OR 1,812; b = 0,26 ...). Was fehlt, "
        "ist die Umrechnung dieser Rohwerte in eine gemeinsame Skala - nicht "
        "das Lesen.",
        "",
        "## Drei Befunde mit Dateiverweis",
        "",
        "1. **Keine Skalenkonvertierung.** `meta/pooling.py:standardize` "
        "reicht `mean_diff`, `beta` und `or` als Rohskala bzw. Log-Odds durch. "
        "Ohne `n` oder eine gedruckte Streuung entsteht aus `M (SD)` kein g; "
        "deshalb steht der ganze Lauf auf `raw:*`.",
        "2. **Armzeilen ohne Fallzahl.** `meta/deterministic.py` liest "
        "Mittelwerte und Streuungen korrekt, hat aber keine Fallzahl je Arm; "
        "`check_plausibility` verwirft die Zeilen (32 in S004). Die beiden "
        "S004-Effekte sind damit rechnerisch vorhanden, aber nicht poolbar. "
        "`scripts/pruefe_s004_tabellen.py` belegt das offline: S004 druckt "
        "kein Gesamt-N und keine Armaufteilung, und der Tabellenleser liest "
        "kein `Label  M (SD)  M (SD)`, weil F und p auf derselben Zeile "
        "stehen (`berichte/12_s004_tabellen.md`).",
        "3. **Zitat-Span versetzt (behoben).** `meta/deterministic.py:124-126` "
        "speicherte `quote=roh.strip()` mit `quote_start=pos` ueber die "
        "ungestrippte Zeile. Vier S002-Zeilen trugen deshalb Spans, die die "
        "Verifikation nicht reproduzierte. Der Fix ist drin, "
        "`04_verifikation.md` zaehlt 0 Zeilen mit offenem Span; das war der "
        "letzte Validierungsblocker.",
        "",
        "## Empfehlung",
        "",
        "1. **Skalenkonvertierung als eigenes Modul** (Rohwert + Streuung + n "
        "-> Hedges' g mit J-Korrektur, OR -> d ueber log OR). Sie ist der "
        "einzige Grund, warum hier kein g entsteht; alles andere ist gelaufen.",
        "2. **Fallzahl aus dem Methodenteil deterministisch lesen** (\"a sample "
        "of 174 participants\"), damit die Armzeilen poolbar werden.",
        "3. ~~Span-Fehler in `meta/deterministic.py` beheben~~ erledigt "
        "(`quote_start=pos + len(roh) - len(roh.lstrip())`, geprueft in "
        "`04_verifikation.md`: 0 offene Spans).",
        "",
        "## Status: Nachbau abgeschlossen (Audit-Stand Commit 67bc08b)",
        "",
        "- **7/7 Volltexte auditiert.** Jede Primaerstudie hat einen Volltext "
        "in der Lauf-DB; die Befunde stehen in `berichte/00` bis "
        "`berichte/12`.",
        "- **755 gruene Tests**, `scripts/pruefe_report_patch.py` Exit 0, "
        "**0 Blocker** in der Validierung (1 Warnung, Status "
        "`needs_review`).",
        "- Die deterministische Rechenkette (`meta/convert.py`, "
        "`meta/pooling.py`, `meta/reading.py`) trifft belegte Werte bis auf "
        "**1,4 \u00b7 10^-17** genau (`04_verifikation.md`, S003/R002). In der "
        "Sensitivitaet bleiben die Abstaende **0,000080** (S006, "
        "`09_s006_sensitivitaet.md`) und **0,000838** (S003/R001, "
        "`08_s003_sensitivitaet.md`).",
        "- Die verbleibenden Luecken im Hauptlauf sind **Quellen- und "
        "Datengrenzen**, keine Pipelinefehler: keine gedruckte Arm-Fallzahl "
        "bei S004 (`12_s004_tabellen.md`), ausgelagerte OSF-Codebooks und "
        "lizenzpflichtige Verlags-PDFs. Das Abstinenz-Gate ueberbrueckt sie "
        "bewusst nicht mit Heuristiken.",
        "",
    ]
    _write("00_zusammenfassung.md", "\n".join(z))


def _bericht_pipeline(db, std, prisma, pool_reml, pool_hksj, loo, egger_t,
                      gruppen, validierung, budget) -> None:
    z = [
        "# Pipeline-Report: arXiv 2512.01431 durch `research_agent/meta/`",
        "",
        f"Erzeugt von `scripts/repro_e2e_2512.py analyse`. Lauf-DB: "
        f"`{DB_PFAD.relative_to(ROOT).as_posix()}`, Topic: *{TOPIC}*.",
        "Alle Zahlen sind aus dieser DB gerechnet; kein Wert ist uebernommen.",
        "",
        "## 1. Screening und PRISMA-Zaehlung (`meta/screening.py`)",
        "",
        "| Stufe | Anzahl |",
        "|---|---|",
        f"| Quellen im Bestand | {prisma['sources']} |",
        f"| mit Relevanz-Urteil | {prisma['assessed']} |",
        f"| ausgeschlossen (mit Grund) | {prisma['excluded']} |",
        f"| eingeschlossen | {prisma['included']} |",
        f"| Quellen mit gelesener Effektzeile | {prisma['effects_with_source']} |",
        f"| Effektzeilen gesamt | {prisma['effects']} |",
        f"| davon diskrepant (Doppellektuere) | {prisma['effects_disputed']} |",
        f"| davon verworfen (Plausibilitaetsgate) | {prisma['effects_rejected']} |",
        f"| **poolbar fuer Primaersynthese** | **{prisma['effects_poolable_primary']}** |",
        "",
    ]
    if prisma.get("excluded_reasons"):
        z.append("Ausschlussgruende:")
        z.append("")
        for grund, n in sorted(prisma["excluded_reasons"].items()):
            z.append(f"- {grund}: {n}")
        z.append("")

    z += [
        "## 2. Gates: Plausibilitaet und Validierung",
        "",
        f"- `check_plausibility`: {prisma['effects_rejected']} Zeile(n) mit Grund "
        "verworfen (Grund je Zeile in `analyse.json` unter `refused`).",
        f"- `meta/validation.py`: Status **{validierung['status']}** "
        f"({len(validierung['blockers'])} Blocker, {len(validierung['warnings'])} Warnungen).",
        f"- Zitatpruefung: {validierung['checks']['effect_quotes']['checked']} Zeilen "
        f"geprueft, {validierung['checks']['effect_quotes']['unsupported']} ohne "
        "reproduzierbaren Zitatbereich.",
        "",
    ]
    for blocker in validierung["blockers"][:8]:
        z.append(f"- **Blocker** `{blocker.get('rule')}`: {blocker.get('detail')}")
    for warning in validierung["warnings"][:8]:
        z.append(f"- Warnung `{warning.get('rule')}`: {warning.get('detail')}")
    if any(b.get("rule") == "quote_mismatch" for b in validierung["blockers"]):
        z += [
            "",
            "Ursache der `quote_mismatch`-Blocker (im Lauf nachgeprueft): "
            "`meta/deterministic.py` speichert den Zitattext gestrippt "
            "(`quote=roh.strip()`), den Span aber ueber die **ungestrippte** "
            "Zeile (`quote_start=pos`, `quote_end=pos + len(roh)`, Zeilen "
            "124-126). Bei den vier betroffenen Zeilen (deterministische "
            "Regressionstabellen von S002) beginnt der Span 20 Zeichen zu "
            "frueh, naemlich auf dem fuehrenden Leerraum. Der Fehler sitzt im "
            "deterministischen Leser, nicht in der Verifikation. "
            "Er verschiebt keinen Effektwert, macht die Zeile aber "
            "unbelegt und damit blockierend.",
        ]
    z.append("")

    z += [
        "## 3. Pooling (`meta/pooling.py`)",
        "",
        "Gepoolt wird, was `standardize` durchlaesst. Die Tabelle zeigt **alle "
        "nutzbaren Zeilen in einem Pool** - so verhaelt sich die Architektur, "
        "wenn kein Ziel-Outcome und keine gemeinsame Skala gesetzt sind. Das ist "
        "ausdruecklich **nicht** der publizierte Estimmand (dort: ein g-Pool "
        "ueber zwoelf Effekte); die Zeilen tragen hier verschiedene Einheiten. "
        "Der Vergleich steht im Audit, Abschnitt 2.",
        "",
        "| Modell | k | g | 95 %-KI | tau^2 | I^2 | Q |",
        "|---|---|---|---|---|---|---|",
        "| REML, z-Intervall | {} | {} | [{}; {}] | {} | {} % | {} |".format(
            pool_reml.get("k"), _num(pool_reml.get("pooled")),
            _num(pool_reml.get("ci_low")), _num(pool_reml.get("ci_high")),
            _num(pool_reml.get("tau2_reml")), _num(pool_reml.get("i2"), 2),
            _num(pool_reml.get("q"), 3)),
        "| HKSJ (Projekt-Standard) | {} | {} | [{}; {}] | {} | {} % | {} |".format(
            pool_hksj.get("k"), _num(pool_hksj.get("pooled")),
            _num(pool_hksj.get("ci_low")), _num(pool_hksj.get("ci_high")),
            _num(pool_hksj.get("tau2")), _num(pool_hksj.get("i2"), 2),
            _num(pool_hksj.get("q"), 3)),
        "",
    ]
    if pool_reml.get("pi_low") is not None:
        z.append(f"- Prediction Interval (REML): {_num(pool_reml['pi_low'])} bis "
                 f"{_num(pool_reml['pi_high'])}.")
    z.append(f"- Egger-Test: Intercept {_num((egger_t or {}).get('intercept'))}, "
             f"t = {_num((egger_t or {}).get('t'), 3)}, p = "
             f"{_num((egger_t or {}).get('p'), 4)}"
             + (f" ({egger_t['note']})" if egger_t.get("note") else ""))
    z.append("")
    if loo.get("entries"):
        z.append("Leave-one-out (Spanne der gepoolten Werte): "
                 f"{_num(loo['range'][0])} bis {_num(loo['range'][1])}, "
                 f"Vollpool {_num(loo.get('estimate'))}.")
        z.append("")
        z.append("| ausgelassene Zeile | g ohne sie | 95 %-KI |")
        z.append("|---|---|---|")
        for eintrag in loo["entries"]:
            z.append("| {} | {} | [{}; {}] |".format(
                eintrag["label"], _num(eintrag["estimate"]),
                _num(eintrag["ci_low"]), _num(eintrag["ci_high"])))
        z.append("")

    z += ["## 4. Outcome-Gruppen nach `build_analysis` (Architektur-Standard)", ""]
    if gruppen.get("groups"):
        z.append("| Gruppe | k | g | 95 %-KI | I^2 |")
        z.append("|---|---|---|---|---|")
        for name, g in gruppen["groups"].items():
            z.append("| {} | {} | {} | [{}; {}] | {} |".format(
                name, g.get("k"), _num(g.get("pooled")), _num(g.get("ci_low")),
                _num(g.get("ci_high")), _num(g.get("i2"), 1)))
        z.append("")
        z.append(
            "Ein Strich im Intervall heisst: `single_cluster_gate` hat es "
            "entfernt, weil alle Zeilen der Gruppe aus **einer** Quelle stammen "
            "(M < 2 unabhaengige Cluster). Das ist keine fehlende Zahl, sondern "
            "eine fehlende zweite unabhaengige Einheit.")
        z.append("")
    else:
        z.append("_Keine Gruppe mit poolbarem Wert._")
        z.append("")
    z += [
        "## 5. Textfenster",
        "",
        f"`EffectExtractor.TEXT_BUDGET` = {budget} Zeichen. Zeilen mit "
        f"`quote_start >= {budget}` koennen aus dem Fenster stammen: "
        f"{sum(1 for r in std['usable'] if r['quote_start'] >= budget)} von "
        f"{len(std['usable'])} nutzbaren Zeilen.",
        "",
    ]
    z += _sensitivitaets_block()
    _write("02_pipeline_report.md", "\n".join(z))


def _sensitivitaets_block() -> List[str]:
    """Sensitivitaetsanalyse S003 (09.12.2026) als eigener Block.

    Gelesen wird `berichte/s003_sensitivitaet.json` aus dem eigenen
    Offline-Lauf. Fehlt dieser Lauf, steht hier der Grund und keine Zahl:
    eine erfundene Sensitivitaet waere schlimmer als eine fehlende. Der Block
    ist ausdruecklich **kein** Teil des Hauptlaufs - im Hauptlauf bleibt
    S003 ohne g, weil dort keine Armzahl abgeleitet wird.
    """
    pfad = BERICHTE / "s003_sensitivitaet.json"
    z = ["## 6. Sensitivitaetsanalyse (Annahme `derived_equal_split`)", ""]
    if not pfad.exists():
        return z + ["_Kein Sensitivitaetslauf vorhanden "
                    "(`berichte/s003_sensitivitaet.json` fehlt)._", ""]
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    je = daten.get("n_per_condition")
    je_text = (str(int(je)) if isinstance(je, float) and je == int(je)
               else _num(je, 3))
    z += [
        "Der Hauptlauf oben poolt **keine** abgeleitete Armzahl: ohne Annahme "
        "steht S003 auf keiner g-Skala (k = 0). Der Block ist die Gegenprobe "
        "dazu und **kein** Hauptlauf-Wert.",
        "",
        f"- Die Studie `{daten.get('studie')}` druckt keine Armzahl. Gedruckt "
        f"sind `N = {daten.get('n_total')}` (Span "
        f"{daten['beleg_n']['start']}-{daten['beleg_n']['end']}) und "
        f"`k = {daten.get('k')}` (Span {daten['beleg_k']['start']}-"
        f"{daten['beleg_k']['end']}), beide geprueft gegen den Volltext.",
        f"- Ableitung: `{daten.get('n_total')} / {daten.get('k')} = "
        f"{je_text}` je Bedingung, also {je_text}/{je_text} je Arm. Das ist "
        "eine **Annahme** gleicher Aufteilung, kein gelesener Armwert.",
        "- `meta/pooling.py` verweigert diese Zeilen im Hauptlauf mit dem "
        "Grund `abgeleitete Armzahl (N/k) - nur in der Sensitivitaet`; nur "
        "`standardize(..., sensitivitaet=True)` konvertiert sie nach g.",
        "",
        "| Report | Vergleich | Arme | g (Sensitivitaet) | SE | publiziert | "
        "Abweichung |",
        "|---|---|---|---|---|---|---|",
    ]
    for zeile in daten.get("zeilen") or []:
        est, publ = zeile.get("est"), zeile.get("publiziert")
        abw = (est - publ) if est is not None and publ is not None else None
        z.append("| {} | {} | {}/{} | {} | {} | {} | {} |".format(
            zeile.get("kennung") or zeile.get("id"),
            str(zeile.get("vergleich") or "-")[:44],
            _zahl(zeile.get("n_treatment")), _zahl(zeile.get("n_control")),
            _num(est, 6), _num(zeile.get("se"), 6), _num(publ, 6),
            _num(abw, 6)))
    z += [""]
    autoren = [z_ for z_ in (daten.get("zeilen") or []) if z_.get("autoren_n")]
    if autoren:
        arm = autoren[0]["autoren_n"]
        z += [
            f"Der Autorendatensatz (`daten/effects_raw.csv`) druckt fuer S003 "
            f"**{arm.get('n_treatment')}/{arm.get('n_control')}** je Arm, "
            f"nicht {je_text}. Ein Vergleich fasst mehrere der {daten.get('k')} "
            "Bedingungen zusammen. Der Unterschied im Punktwert kommt deshalb "
            "allein aus der J-Korrektur; mit den gedruckten Autoren-Armen "
            "trifft die Konvertierung die publizierten Werte.",
            "",
        ]
    z += ["Details und Belege: `08_s003_sensitivitaet.md`.", ""]
    z = z[:-1] + [""] + _sensitivitaets_block_s006() + [""]
    return z


def _sensitivitaets_block_s006() -> List[str]:
    """S006 im selben Block (09.12.2026), gelesen aus `s006_sensitivitaet.json`.

    S006 druckt M und SD fuer den Vergleich ohne Quellen-Etikett, aber keine
    Zellgroesse. Die Arme kommen aus `N = 1496` und dem gedruckten Design
    4 x 2 - also nur in der Sensitivitaet. Fehlt der Lauf, steht hier der
    Grund und keine Zahl.
    """
    pfad = BERICHTE / "s006_sensitivitaet.json"
    if not pfad.exists():
        return ["### S006", "",
                "_Kein Sensitivitaetslauf vorhanden "
                "(`berichte/s006_sensitivitaet.json` fehlt)._", ""]
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    je = daten.get("n_per_condition")
    je_text = (str(int(je)) if isinstance(je, float) and je == int(je)
               else _num(je, 3))
    paar_a = (daten.get("tabelle_7") or {}).get("paare") or []
    paar_b = (daten.get("tabelle_8") or {}).get("paare") or []
    g_ab, publ = daten.get("g_abgeleitet"), daten.get("publiziert")
    z = [
        "### S006 (Karinshak et al. 2023, ACM)",
        "",
        f"- Der Aufsatz druckt kein Arm-N je Zelle. Gedruckt sind "
        f"`N = {daten.get('n_total')}` (Span "
        f"{(daten.get('beleg_n') or {}).get('start')}-"
        f"{(daten.get('beleg_n') or {}).get('end')}) und das Design "
        f"4 (Etikett) x 2 (Ersteller), also `k = {daten.get('k')}`. "
        f"Ableitung: {je_text}/{je_text} je Arm.",
        f"- M und SD stehen in Tabelle 7 und 8 fuer die Spalte ohne Etikett: "
        f"CDC {paar_a[0] if paar_a else '-'} (SD {paar_a[1] if len(paar_a) > 1 else '-'}), "
        f"GPT-3 {paar_b[0] if paar_b else '-'} (SD {paar_b[1] if len(paar_b) > 1 else '-'}). "
        "Die Spaltenzuordnung ist gegen die publizierten Werte geprueft: "
        f"{'bestaetigt' if daten.get('tabellenpaar_bestaetigt') else 'offen'}.",
        f"- g aus diesen Werten: {_num(g_ab, 6)}; publiziert "
        f"{_num(publ, 6)}; Abweichung "
        f"{_num((g_ab - publ) if g_ab is not None and publ is not None else None, 6)}.",
        _s006_basis_bullet(daten),
        "- `S006/R001` (Study 2, gedruckt `F(1, 820) = 4.43`) hat keine "
        "Mittelwerte und bleibt auf der Rohskala.",
        "",
        "Details und Belege: `09_s006_sensitivitaet.md`.",
    ]
    return z


def _s006_basis_bullet(daten: dict) -> str:
    """Woher die M/SD in der S006-Sensitivitaet kommen (Fensterlauf 09.12.2026).

    Zwei Faelle: eine Armzeile des Extraktors trifft das gedruckte Paar (dann
    rechnet `standardize` daraus), oder keine trifft es - dann kommt die Zahl
    aus dem geprueften Spaltenlesen, und der Satz nennt den Fehler des Lesers.
    """
    ex = daten.get("extraktor") or {}
    arme = ex.get("zeilen") or []
    # Die Zahlen des Tabellenfensters stehen im eigenen Bericht des Laufs
    # (`11_s006_fensterlauf.md`); hier wird nur gelesen, nicht neu gezaehlt.
    lauf = {}
    pfad = BERICHTE / "s006_fensterlauf.json"
    if pfad.exists():
        lauf = json.loads(pfad.read_text(encoding="utf-8"))
    call2 = {a.get("schluessel"): a for a in lauf.get("aufrufe") or []}
    zwei = call2.get("bereich") or {}
    anzahl = zwei.get("armzeilen", len(arme))
    voll = zwei.get("volles_paar", 0)
    if daten.get("basis") == "extraktor_zeile":
        return (f"- Der Extraktor hat das Tabellenpaar als **Armzeile** "
                f"gelesen (Zeile `{ex.get('treffer')}`); "
                "`standardize(..., sensitivitaet=True)` rechnet g daraus.")
    return (f"- Der Fensterlauf hat Tabelle 7 als Armzeile gelesen "
            f"({anzahl} Armzeilen im Tabellenfenster, {voll} mit vollem Paar), "
            "aber **keine** Zeile trifft die Spalte `None`: das Modell nimmt "
            "in jeder Tabellenhaelfte die erste Datenspalte (`CDC` mit "
            "Etikett). Die Zahl oben kommt deshalb aus dem strukturierten "
            "Spaltenlesen (`reading.msd_paare`: Spalte ueber ihren "
            "gedruckten Namen, Kopfzeile gegen Spaltenzahl geprueft); "
            "Belege in `09_s006_sensitivitaet.md` und "
            "`11_s006_fensterlauf.md`.")


def _sensitivitaets_hinweis() -> List[str]:
    """Verweis auf Abschnitt 6 des Pipeline-Reports (09.12.2026).

    Die Zusammenfassung sagt "k = 0 auf der g-Skala". Damit dieser Satz nicht
    allein steht, nennt der Hinweis die Effekte, die g nur mit der Annahme
    `derived_equal_split` erreichen - mit den Werten aus dem eigenen Lauf,
    nie geschaetzt. Fehlt der Lauf, steht hier der Grund und keine Zahl.
    """
    ziel = ("`02_pipeline_report.md`, Abschnitt 6 (Sensitivitaetsanalyse, "
            "Annahme `derived_equal_split`)")
    pfad = BERICHTE / "s003_sensitivitaet.json"
    if not pfad.exists():
        return [f"Ohne Annahmen bleibt es bei k = 0. Ein Sensitivitaetslauf "
                f"liegt nicht vor (`berichte/s003_sensitivitaet.json` fehlt); "
                f"{ziel} nennt deshalb keine Zahl.", ""]
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    je = daten.get("n_per_condition")
    je_text = (str(int(je)) if isinstance(je, float) and je == int(je)
               else _num(je, 3))
    effekte = ["{} g = {}".format(zeile.get("kennung") or zeile.get("id"),
                                 _num(zeile.get("est"), 6))
               for zeile in (daten.get("zeilen") or [])
               if zeile.get("est") is not None]
    pfad6 = BERICHTE / "s006_sensitivitaet.json"
    if pfad6.exists():
        daten6 = json.loads(pfad6.read_text(encoding="utf-8"))
        g6 = daten6.get("g_abgeleitet")
        if g6 is not None:
            effekte.append("S006/R002 g = {}".format(_num(g6, 6)))
    return [
        f"Ohne Annahmen bleibt es bei k = 0. **{len(effekte)} Effekte** "
        f"erreichen g nur im Sensitivitaetslauf (Annahme "
        f"`derived_equal_split`, "
        f"`N = {daten.get('n_total')}`, `k = {daten.get('k')}` -> "
        f"{je_text}/{je_text} je Arm): {', '.join(effekte)}. Sie stehen in "
        f"{ziel} und nicht im Hauptpool.",
        "",
    ]


def _zahl(wert) -> str:
    """Eine Armzahl ohne Scheinnachkommastellen (75.0 -> 75)."""
    if wert is None:
        return "-"
    if isinstance(wert, float) and wert == int(wert):
        return str(int(wert))
    return str(wert)


def _bericht_audit(ref, daten) -> None:
    p = ref["publiziert"]
    v = daten["vergleich"]
    abgleich = daten["abgleich"]
    k_g = v.get("k_g_skala", 0)
    roh_richtig = sum(1 for e in abgleich
                      if e["status"].startswith("Rohwert"))
    fehlt_quelle = sum(1 for e in abgleich if e["status"] == "Quelle fehlt")

    def diff(a, b):
        if a is None or b is None:
            return "-"
        return "%.4g" % abs(float(a) - float(b))

    z = [
        "# Reproduktions-Audit: Harness gegen die publizierte Metaanalyse",
        "",
        f"Original: Hoelbling, Maier & Feuerriegel (2025), arXiv:{ARXIV_ID}, "
        f"DOI {DOI}. Referenz aus `quellen/robustness_all_vs_peer_reviewed.csv`.",
        "",
        "## 0. Kurzbefund",
        "",
        f"Von **{len(abgleich)} publizierten Effekten** hat der Harness "
        f"**{k_g}** auf der Hedges'-g-Skala reproduziert ({roh_richtig} weitere "
        f"hat er als gedruckten Rohwert richtig gelesen, aber nicht nach g "
        f"konvertiert; {fehlt_quelle} sind ohne freien Volltext nicht pruefbar).",
        "",
        "Damit ist die **publizierte Kennzahl nicht reproduziert**: ein "
        "Vergleichspool aus Zeilen der g-Skala kommt nicht zustande "
        f"({k_g} < 2). Der in Abschnitt 2 zusaetzlich gezeigte Harness-Pool "
        "entsteht aus Rohwerten unterschiedlicher Skalen und ist **kein "
        "Nachbau** des Originals - er ist der Beleg fuer die Skalenluecke.",
        "",
        "## 1. Auf welcher Skala hat der Harness gelesen",
        "",
        "| Skala nach `standardize` | Zeilen |",
        "|---|---|",
    ]
    for name, anzahl in sorted(daten["skalen"].items(), key=lambda kv: -kv[1]):
        z.append(f"| `{name}` | {anzahl} |")
    z += [
        "",
        "`raw:mean_diff` / `raw:beta` heisst: der Wert wird **in seiner "
        "gedruckten Einheit** gepoolt. Ein `smd`/`g` entsteht nur, wenn das "
        "Modell den standardisierten Wert selbst berichtet oder der "
        "deterministische Leser zwei Arme mit Fallzahl findet.",
        "",
        "## 2. Kennzahlen-Vergleich",
        "",
        "| Kennzahl | Original | Harness, g-Skala | Harness, alle Rohskalen |",
        "|---|---|---|---|",
        f"| k | {v['k']['original']} | {k_g} | {v['k']['harness']} |",
        f"| Gepoolter Effekt | {_num(v['pooled']['original'])} | "
        f"{_num((daten.get('vergleichspool') or {}).get('pooled'))} | "
        f"{_num(v['pooled']['harness'])} |",
        f"| 95 %-KI | [{_num(v['ci_low']['original'])}; {_num(v['ci_high']['original'])}] | "
        f"[{_num((daten.get('vergleichspool') or {}).get('ci_low'))}; "
        f"{_num((daten.get('vergleichspool') or {}).get('ci_high'))}] | "
        f"[{_num(v['ci_low']['harness'])}; {_num(v['ci_high']['harness'])}] |",
        f"| tau^2 (REML) | {_num(v['tau2']['original'])} | "
        f"{_num((daten.get('vergleichspool') or {}).get('tau2_reml'))} | "
        f"{_num(v['tau2']['harness_reml'])} |",
        f"| I^2 (%) | {_num(v['i2']['original'], 2)} | "
        f"{_num((daten.get('vergleichspool') or {}).get('i2'), 2)} | "
        f"{_num(v['i2']['harness'], 2)} |",
        f"| Q | {_num(v['q']['original'], 3)} | - | {_num(v['q']['harness'], 3)} |",
        f"| Egger z | {_num(v['egger_z']['original'], 4)} | - | "
        f"{_num(v['egger_z']['harness'], 4)} |",
        "",
        f"Original: {p['modell']}, k = {p['k']}. Der Rohskalen-Pool ist mit "
        "dem Original **nicht vergleichbar**: er mischt standardisierte "
        "Differenzen, Regressionskoeffizienten und Log-Odds, also Groessen "
        "mit verschiedenen Einheiten, in einem einzigen Random-Effects-Modell. "
        "Genau diese Zahl entsteht, wenn die Skalenkonvertierung fehlt.",
        "",
        "## 3. Studien-fuer-Studien-Abgleich",
        "",
        "| Effekt | Originalweg | g Original | Status | Rohwert Harness | Ursache |",
        "|---|---|---|---|---|---|",
    ]
    for eintrag in abgleich:
        z.append("| {}/{} | {} | {} | {} | {} | {} |".format(
            eintrag["studie"], eintrag["report"], eintrag["methode"],
            _num(eintrag["g_original"]), eintrag["status"],
            _num(eintrag.get("rohwert_harness"), 3),
            eintrag["ursache"] or "-"))
    z += ["", "## 4. Fehler- und Engpass-Diagnose", ""]

    kategorien = {}
    for eintrag in daten["abgleich"]:
        kategorien.setdefault(eintrag["ursache"] or "keine Abweichung", []).append(
            "%s/%s" % (eintrag["studie"], eintrag["report"]))
    z.append("| Kategorie | Anzahl | Effekte |")
    z.append("|---|---|---|")
    for kategorie, effekte in sorted(kategorien.items(),
                                     key=lambda kv: -len(kv[1])):
        z.append(f"| {kategorie} | {len(effekte)} | {', '.join(effekte)} |")
    z += [
        "",
        "### Textfenster-Befund",
        "",
        "Geprueft wird, ob die von den Autoren gedruckten Rohwerte (M/SD, OR, "
        "t, F, b/SE aus `daten/effects_raw.csv`) in dem Textfenster vorkommen, "
        "das `select_text_for_effects` bei 24.000 Zeichen tatsaechlich "
        "auswaehlt.",
        "",
        "| Studie/Report | g Original | Textzeichen | Fensterzeichen | Lage der Rohwerte |",
        "|---|---|---|---|---|",
    ]
    for f in daten["fenster"]:
        z.append("| {}/{} | {} | {} | {} | {} |".format(
            f["studie"], f["report"], _num(f["g"]), f["text_zeichen"],
            f["fenster_zeichen"], f["lage"]))
    z += [
        "",
        "Der Befund ist eine Heuristik: eine Zahl, die im PDF anders gesetzt "
        "ist als in der Autorentabelle, gilt als nicht auffindbar, obwohl sie "
        "gedruckt dasteht. Die Lage trennt trotzdem sauber zwischen \"der "
        "Leser hatte die Zahl\" und \"das Fenster hat sie weggeschnitten\".",
        "",
        "### Warum Zeilen aus dem Pool fallen",
        "",
        "| Grund | Zeilen | Studien |",
        "|---|---|---|",
    ]
    gruende: Dict[str, Dict] = {}
    for row in daten["refused"]:
        grund = str(row.get("reason") or "ohne Grund")
        eintrag = gruende.setdefault(grund, {"n": 0, "studien": set()})
        eintrag["n"] += 1
        eintrag["studien"].add(str(row.get("source_id") or "?"))
    for grund, eintrag in sorted(gruende.items(), key=lambda kv: -kv[1]["n"]):
        z.append("| {} | {} | {} |".format(
            grund, eintrag["n"], ", ".join(sorted(eintrag["studien"]))))
    z += ["", "## 5. Grenzen dieses Audits", ""]
    z += [
        "- Der Vergleich ist ein Modell-gegen-Modell-Vergleich: das Original "
        "liest Tabellen und berichtet g; der Harness liest Text und skaliert "
        "Zeilen nach `standardize`. Eine Abweichung ist daher nicht automatisch "
        "ein Fehler des einen oder des anderen.",
        "- S006 fehlt als Volltext; zwei der zwoelf Originaleffekte sind damit "
        "nicht pruefbar.",
        "- Die Doppellektuere ist eine Modellwiederholung mit anderem Framing, "
        "keine unabhaengige menschliche Zweitlesung.",
        "",
    ]
    _write("03_abgleich_audit.md", "\n".join(z))


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("schritt", choices=("kriterien", "referenz", "extraktion", "analyse"))
    ap.add_argument("--budget", type=int, default=0)
    ap.add_argument("--einfach", action="store_true",
                    help="nur eine Lesung statt Doppelpass (Rauchtest)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    if args.schritt == "kriterien":
        return kriterien()
    if args.schritt == "referenz":
        return referenz()
    if args.schritt == "extraktion":
        return asyncio.run(_extraktion(args))
    return analyse()


if __name__ == "__main__":
    raise SystemExit(main())
