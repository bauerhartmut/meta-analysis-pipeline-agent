"""Quellenuebergreifende Extraktion mit Modellzuordnung (Experiment 8).

Frage: Findet eine Pipeline, die Tabellen **und** Prosa als gleichberechtigte
Kandidatenquellen nutzt und die semantische Zuordnung einem Modell ueberlaesst,
mehr korrekte Zellen als V2 - ohne unverhaeltnismaessig viele False Positives?

Architektur (wie beauftragt):

    Stufe 1  Quellen        Tabellen, Prosa, Fussnoten und Armkontext aus dem
                            Dokumentmodell; belegte Stellen, keine Freitextsuche.
    Stufe 2  Kandidaten     Strukturelle Tabellenzellen und Prosazahlen, jede
                            mit Quelle. Keine Arm- oder Zeitpunktfilterung -
                            das ist Aufgabe der naechsten Stufe.
    Stufe 3  Semantik       Ein Modellaufruf je Record ordnet genau einen
                            Kandidaten je Feld zu (oder keinen). Es darf keine
                            Zahl erfinden: die Antwort nennt nur Kandidaten-IDs.
    Stufe 4  Validierung    Python prueft Existenz, Wertgleichheit, Plausibi-
                            litaet (SE ist nicht SD, Prozent ist kein Zaehler,
                            Ereignisse <= Gruppengroesse, Zaehler ganzzahlig).
    Stufe 5  Auswahl        Eine Zelle je Feld; Ablehnungen bleiben protokolliert.

V2 wird nicht als Evidenz verwendet. Die Kandidaten stammen ausschliesslich aus
den Quelldokumenten; V2 dient nur als Vergleichsmassstab. Gold, Matching,
Scorer und Test-Split bleiben unveraendert.

Gemessen wird getrennt: Candidate Recall (Pool), Candidate Recall (im Prompt),
Key Recall (Modellzuordnung), Cell Recall und F1 (validiert). Jede Quelle wird
einzeln gezaehlt; Tokens, Dauer und Modellkennung stehen je Record im Protokoll.

Aufruf:
    python .../v22r_crosssource.py --limit 40        # Pilot, Dev379
    python .../v22r_crosssource.py --alle            # voller Dev379-Lauf
    python .../v22r_crosssource.py --limit 5 --trocken
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
V22Q = REPO / "analysis/regression_v2_b6g_20261124/v22q_tabellenbewusst"
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2 = (REPO / "public_benchmark/extended_benchmark/analysis"
      "/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl")
RESOLUTION = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
BENCH = (REPO / "public_benchmark/extended_benchmark/analysis"
         "/benchmark_recovery_20261121")

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(V22Q))

from research_agent.harness_v4.document.build import build_document  # noqa: E402
from research_agent.harness_v4.retrieval.index import _without_tables  # noqa: E402
from research_agent.harness_v3.model_run import (  # noqa: E402
    DEFAULT_MODEL,
    TudaChatClient,
    parse_json_reply,
)
from research_agent.harness_v3.schema import FIELD_KIND, FIELDS  # noqa: E402
from metriken_20261121 import TOLERANZ, arm_von, bewerte, zahl  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402

ERWARTET_V2 = (1086, 261, 385)
ZIELFELDER = tuple(FIELDS)
MAX_KANDIDATEN = 140
MAX_TABELLE_PROMPT = 100
MAX_PROSA_PROMPT = 40
MAX_TABELLENZEILEN = 60
MAX_ARMKONTEXT = 6
MAX_ZELLEN_PRO_ZEILE = 6

SYSTEM = (
    "Du ordnest Zahlen aus klinischen Studienberichten den Feldern eines "
    "Extraktionsschemas zu. Es gelten fuenf Regeln:\n"
    "1. Du waehlst ausschliesslich aus der Kandidatenliste. Erfinde keine Zahl "
    "und keine Quelle.\n"
    "2. Nenne je Feld hoechstens eine Kandidaten-ID. Passt kein Kandidat, "
    "laesst du das Feld weg oder setzt null.\n"
    "3. Achte auf Arm, Zeitpunkt und Groessenart. Tabellenlabels koennen anders "
    "heissen als die Armenamen des Records; der Armkontext hilft bei der "
    "Zuordnung. 'Mean change' ist keine Baseline-Messung. SE und CI sind keine "
    "Standardabweichung. Prozentwerte sind keine Ereigniszahlen.\n"
    "4. Fuelle jedes Feld, fuer das ein Kandidat eindeutig passt. Ein Kandidat "
    "gehoert nur dann zu einem Feld, wenn Outcome, Arm und Groessenart "
    "zusammenpassen. Bei echter Mehrdeutigkeit: Feld offen lassen.\n"
    "5. Antworte nur mit dem JSON-Objekt, ohne Codeblock und ohne Erklaerung."
)

FELD_BEDEUTUNG = {
    "intervention_group_size": "Anzahl Personen im Interventionsarm",
    "intervention_events": "Anzahl Ereignisse im Interventionsarm",
    "intervention_mean": "Mittelwert des Endpunkts im Interventionsarm",
    "intervention_standard_deviation": "Standardabweichung im Interventionsarm",
    "comparator_group_size": "Anzahl Personen im Vergleichsarm",
    "comparator_events": "Anzahl Ereignisse im Vergleichsarm",
    "comparator_mean": "Mittelwert des Endpunkts im Vergleichsarm",
    "comparator_standard_deviation": "Standardabweichung im Vergleichsarm",
}


# ------------------------------------------------------------------ Kandidaten
def _overlap(record: Dict[str, Any], terms: Set[str], text: str) -> int:
    return q.zeilen_ueberlappung(record, terms, text)


def typ_hinweis(header: str, zeile: str, index: int, anzahl: int,
                zelle: str = "") -> str:
    """Strukturelle Typangabe einer Zahl - nur was im Kopf/der Zeile steht.

    Die Typangabe ersetzt keine Semantik: sie sagt dem Leser, ob die Zahl
    laut Kopf ein CI-Rand, ein p-Wert, ein Prozentwert, eine Aenderung oder
    die Streuung einer Klammerform ist.
    """
    text = f"{header} {zeile}".lower()
    paired = anzahl > 1 and ("(" in zelle or "±" in zelle)
    if re.search(r"\bp\s*[-– ]?value|\bp\s*[=<>]", text):
        return "p_wert"
    # Klammerform vor Prozent und Streuung: in "Mean (95% CI)" ist die erste
    # Zahl der Mittelwert, in "% (SD)" die erste Zahl der Mittelwert in
    # Prozentpunkten und die zweite die Streuung.
    if re.search(r"\b(95\s*%\s*ci|confidence interval|\bci\b)", text):
        if paired:
            return "mittelwert_mit_ci" if index == 0 else "ci_rand"
        return "ci"
    if re.search(r"\b(se|s\.e\.?|standard error)\b", text):
        if paired:
            return "mittelwert" if index == 0 else "standardfehler"
        return "standardfehler"
    if re.search(r"\bsd\b|s\.d\.|\bstandard deviation\b|±", text):
        if paired:
            return "streuung_wert2" if index == 1 else "mit_streuung_wert1"
        return "streuung"
    if re.search(r"\b(change|changes|difference|delta)\b", text):
        return "aenderung"
    # "n (%)": erste Zahl ist der Zaehler, zweite der Anteil.
    if re.search(r"\bn\s*\(\s*%\s*\)|no\.?\s*\(\s*%\s*\)", text):
        return "zaehler" if index == 0 else "prozent"
    if "%" in header or "percent" in header.lower():
        return "prozent"
    if re.search(r"mean|average", text):
        return "mittelwert"
    if re.search(r"\b(events?|cases?|deaths?|responders?)\b", text):
        return "ereignis"
    if q.COUNT_RE.search(text):
        return "anzahl"
    return "unbekannt"


def tabellen_kandidaten(
    record: Dict[str, Any], document: Any, breit: bool = False,
) -> Tuple[List[Dict[str, Any]], int]:
    """Alle Zahlen aus Tabellenstellen, die den Endpunkt lokal beruehren.

    Auswahl der Stellen ist absichtlich breit: Zeilenlabel, Spaltenkopf oder
    Caption muessen den Endpunkt nennen. Die Armzuordnung passiert nicht hier.
    """
    terms = q.outcome_terms(record)
    out: List[Dict[str, Any]] = []
    zeilen_gesamt = 0
    for table_index, table in enumerate(document.tables, start=1):
        caption = f"{table.label} {table.caption}".strip()
        caption_overlap = _overlap(record, terms, caption)
        pfade = q.pfade_fuer_tabelle(table)
        zeilen: List[Tuple[int, int, Any]] = []
        for row_index, row in enumerate(table.rows):
            if not row:
                continue
            row_label = (" / ".join(row[0].row_path) if row[0].row_path
                         else " ".join(cell.text for cell in row[:2] if cell.text))
            row_overlap = _overlap(record, terms, row_label)
            header_overlap = max(
                (_overlap(record, terms, " / ".join(pfade[col]))
                 for col in range(1, min(len(row), len(pfade)))), default=0)
            # Zeile und Spaltenkopf sind lokale Belege; die Caption gilt nur
            # als Zusatz, sonst zieht eine Tabellenueberschrift wie "efficacy
            # differences" jede Zeile der Tabelle in die Auswahl.
            score = row_overlap * 2 + header_overlap + (1 if caption_overlap else 0)
            if score <= 0 and not breit:
                continue
            zeilen.append((score, row_index, row))
        zeilen.sort(key=lambda item: (-item[0], item[1]))
        for score, row_index, row in zeilen[:MAX_TABELLENZEILEN]:
            zeilen_gesamt += 1
            row_label = (" / ".join(row[0].row_path) if row[0].row_path
                         else " ".join(cell.text for cell in row[:2] if cell.text))
            for col_index, cell in enumerate(row):
                if col_index == 0 and len(row) > 1:
                    continue
                if col_index >= len(pfade):
                    continue
                header = " / ".join(pfade[col_index])
                values = q.numbers(cell.text)
                if not values:
                    continue
                text = f"{row_label} | {header} | {cell.text}"
                for index, (raw, value) in enumerate(values[:MAX_ZELLEN_PRO_ZEILE]):
                    out.append({
                        "quelle": "tabelle",
                        "wert": value,
                        "roh": raw,
                        "typ": typ_hinweis(f"{header} {caption}", row_label, index,
                                            len(values), cell.text),
                        "rang": score,
                        "stelle": f"{table.table_id}/row:{row_index:02d}/col:{col_index:02d}",
                        "zeile": row_label[:160],
                        "kopf": header[:160],
                        "caption": caption[:180],
                        "text": text[:280],
                        "zeitpunkt": q.timepoint_from(f"{header} {caption} {row_label}")[0],
                    })
    return out, zeilen_gesamt


def prosa_kandidaten(
    record: Dict[str, Any], document: Any, breit: bool = False,
) -> List[Dict[str, Any]]:
    """Zahlen aus Prosa, satzweise; Tabellenbereiche sind maskiert.

    Drei belegte Aufnahmebedingungen, damit Prosa nicht hinter der Tabelle
    zurueckfaellt:
      * der Satz nennt den Endpunkt,
      * die Abschnittsueberschrift nennt ihn (dann gilt der ganze Abschnitt),
      * der Satz nennt einen Armnamen und eine Zahl (Gruppengroessen stehen
        oft nur in Methoden oder Fussnoten).
    """
    terms = q.outcome_terms(record)
    context = record.get("context") or {}
    arm_aliases = [q.arm_lexicon(str(context.get("intervention") or "")),
                   q.arm_lexicon(str(context.get("comparator") or ""))]
    required = q.erforderliche_ueberlappung(terms)
    out: List[Dict[str, Any]] = []
    gesehen: Set[Tuple[float, str]] = set()
    for section in document.sections:
        prose = _without_tables(document, section.text,
                                section.char_start, section.char_end)
        heading_overlap = _overlap(record, terms, section.heading or "")
        for sentence in re.split(r"(?<=[.!?])\s+", prose):
            sentence = sentence.strip()
            if len(sentence) < 20 or not q.NUMBER_RE.search(sentence):
                continue
            overlap = _overlap(record, terms, sentence)
            arm_hit = any(alias and len(alias & set(q.tokens(sentence))) >= 1
                          and re.search(r"\bn\s*[=:]\s*\d|\b\d+\s+(?:patients|participants)",
                                        sentence, re.I)
                          for alias in arm_aliases)
            if overlap <= 0 and heading_overlap < required and not arm_hit and not breit:
                continue
            for raw, value in q.numbers(sentence):
                key = (round(value, 6), sentence[:120])
                if key in gesehen:
                    continue
                gesehen.add(key)
                out.append({
                    "quelle": "prosa",
                    "wert": value,
                    "roh": raw,
                    # Prosa: der Satz nennt oft mehrere Groessen; eine
                    # Typangabe waere hier eine Behauptung ueber die falsche
                    # Zahl. Deshalb ohne Typ - das Modell entscheidet.
                    "typ": "prosa",
                    "rang": max(overlap, heading_overlap) + (1 if arm_hit else 0),
                    "stelle": f"{section.source_id}#satz",
                    "zeile": "",
                    "kopf": section.heading or "",
                    "caption": "",
                    "text": sentence[:300],
                    "zeitpunkt": q.timepoint_from(sentence)[0],
                    "overlap": overlap,
                })
    out.sort(key=lambda item: (-item.get("overlap", 0),))
    return out


def armkontext(record: Dict[str, Any], document: Any) -> List[str]:
    """Belegte Saetze, die einen Armnamen des Records nennen (max. 6)."""
    context = record.get("context") or {}
    names = [str(context.get("intervention") or ""),
             str(context.get("comparator") or "")]
    aliases = [q.arm_lexicon(name) for name in names]
    sentences: List[str] = []
    for section in document.sections:
        for sentence in re.split(r"(?<=[.!?])\s+", section.text):
            lowered = sentence.lower()
            if len(sentence) > 300:
                continue
            hit = any(
                alias and len(alias & set(q.tokens(sentence))) >= min(2, len(alias))
                for alias in aliases
            )
            if not hit:
                continue
            if any(name and len(name) > 4 and name.lower()[:20] in lowered
                   for name in names):
                hit = True
            if hit:
                sentences.append(sentence.strip()[:300])
            if len(sentences) >= MAX_ARMKONTEXT:
                break
        if len(sentences) >= MAX_ARMKONTEXT:
            break
    return sentences


def kandidaten_pool(
    record: Dict[str, Any], document: Any, breit: bool = False,
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    tabelle, zeilen = tabellen_kandidaten(record, document, breit)
    prosa = prosa_kandidaten(record, document, breit)
    pool = tabelle + prosa
    seen: Set[Tuple[str, str, float]] = set()
    deduped: List[Dict[str, Any]] = []
    for candidate in pool:
        key = (candidate["quelle"], candidate["stelle"], round(candidate["wert"], 6))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(candidate)
    return deduped, {"tabellen_zeilen": zeilen, "tabelle": len(tabelle),
                     "prosa": len(prosa), "pool": len(deduped)}


NICHT_ZIEL_TYPEN = {"ci_rand", "ci", "p_wert", "aenderung", "prozent"}


def prompt_kandidaten(pool: Sequence[Dict[str, Any]],
                      maximum: int = MAX_KANDIDATEN) -> List[Dict[str, Any]]:
    """Pool auf Promptgroesse begrenzen, nach lokalem Bezug sortiert.

    Tabellen und Prosa haben getrennte Kontingente, damit eine lange Tabelle
    die Prosa nicht verdraengt. Innerhalb eines Kontingents entscheidet der
    Rang (Zeilenbezug vor Caption), dann die Dokumentreihenfolge. Typen, die
    kein Zielwert sein koennen (CI-Rand, p-Wert, Prozentanteil, Aenderung),
    belegen keinen Platz - sie wuerden die Validierung ohnehin verwerfen.
    """
    nutzbar = [c for c in pool if str(c.get("typ") or "") not in NICHT_ZIEL_TYPEN]
    tabelle_cap = max(1, int(maximum * MAX_TABELLE_PROMPT / MAX_KANDIDATEN))
    prosa_cap = max(1, maximum - tabelle_cap)
    tabelle = sorted((c for c in nutzbar if c["quelle"] == "tabelle"),
                     key=lambda c: (-c.get("rang", 0), c["stelle"]))[:tabelle_cap]
    prosa = sorted((c for c in nutzbar if c["quelle"] == "prosa"),
                   key=lambda c: (-c.get("rang", 0), c["stelle"]))[:prosa_cap]
    return tabelle + prosa


def baue_prompt(record: Dict[str, Any], document: Any,
                kandidaten: Sequence[Dict[str, Any]],
                kontext: Sequence[str]) -> Tuple[List[Dict[str, str]], List[Dict[str, Any]]]:
    context = record.get("context") or {}
    zeilen = [
        "Record:",
        f"- Intervention: {context.get('intervention') or ''}",
        f"- Comparator: {context.get('comparator') or ''}",
        f"- Outcome: {context.get('outcome') or ''}",
        f"- Outcome-Typ: {context.get('outcome_type') or ''}",
        f"- Zeitpunkt-Ziel: {(record.get('timepoint') or {}).get('target') or 'nicht angegeben'}",
        "",
        "Felder:",
    ]
    for field in ZIELFELDER:
        zeilen.append(f"- {field}: {FELD_BEDEUTUNG[field]}")
    if kontext:
        zeilen += ["", "Armkontext (woertliche Saetze aus dem Dokument):"]
        zeilen += [f"- {sentence}" for sentence in kontext]
    zeilen += ["", "Kandidaten (ID | Quelle | Wert | Kontext):"]
    for index, candidate in enumerate(kandidaten, start=1):
        label = f"C{index:03d}"
        candidate["id"] = label
        if candidate["quelle"] == "tabelle":
            detail = (f"Tabelle {candidate['caption']} || Zeile: {candidate['zeile']} "
                      f"|| Kopf: {candidate['kopf']} || Zelle: {candidate['roh']}")
        else:
            detail = f"Abschnitt {candidate['kopf']} || {candidate['text']}"
        zeilen.append(
            f"{label} | {candidate['quelle']} | Typ: {candidate.get('typ', '')} "
            f"| {candidate['roh']} | {detail}")
    zeilen += [
        "",
        "Antworte mit genau diesem JSON:",
        '{"cells": {"intervention_mean": {"candidate_id": "C001"}, ...}}',
        "Fuelle alle acht Felder, fuer die ein Kandidat passt; nicht passende "
        "Felder laesst du weg. Keine anderen Schluessel, keine freien Zahlen.",
        "Pruefe vor der Ausgabe je Feld: (1) nennt die Stelle den Endpunkt? "
        "(2) ist es der richtige Arm? (3) ist es die richtige Groessenart? "
        "(4) ist es ein Messwert und keine Aenderung, kein p-Wert, kein CI-Rand?",
    ]
    user = "\n".join(zeilen)
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": user}], list(kandidaten)


# --------------------------------------------------------------- Validierung
def validiere(
    antwort: Any, kandidaten: Sequence[Dict[str, Any]],
    record: Dict[str, Any],
) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
    """Modellantwort -> Zellen. Nur Kandidaten-IDs, keine freien Zahlen."""
    by_id = {c["id"]: c for c in kandidaten}
    cells: Dict[str, Dict[str, Any]] = {}
    abgelehnt: List[Dict[str, Any]] = []
    if not isinstance(antwort, dict):
        return cells, [{"grund": "antwort_kein_objekt"}]
    raw_cells = antwort.get("cells")
    if not isinstance(raw_cells, dict):
        raw_cells = {k: v for k, v in antwort.items() if k in ZIELFELDER}
    for field, value in raw_cells.items():
        if field not in ZIELFELDER:
            abgelehnt.append({"feld": field, "grund": "unbekanntes_feld"})
            continue
        if value in (None, "", {}):
            continue
        candidate_id = ""
        if isinstance(value, dict):
            candidate_id = str(value.get("candidate_id") or value.get("id") or "")
            free_value = value.get("value")
            if free_value is not None:
                abgelehnt.append({"feld": field, "grund": "freie_zahl_ignoriert",
                                  "wert": free_value})
        else:
            candidate_id = str(value)
        candidate = by_id.get(candidate_id)
        if candidate is None:
            abgelehnt.append({"feld": field, "grund": "kandidat_unbekannt",
                              "id": candidate_id[:20]})
            continue
        number = float(candidate["wert"])
        kind = FIELD_KIND[field]
        if kind in ("group_size", "events"):
            if abs(number - round(number)) > 1e-9 or number < 0:
                abgelehnt.append({"feld": field, "grund": "zaehler_nicht_ganzzahlig",
                                  "wert": number})
                continue
        if kind == "sd" and number < 0:
            abgelehnt.append({"feld": field, "grund": "streuung_negativ",
                              "wert": number})
            continue
        if kind == "mean" and re.search(r"\bchange|difference|delta\b",
                                        f"{candidate['kopf']} {candidate['zeile']}",
                                        re.I):
            abgelehnt.append({"feld": field, "grund": "aenderungswert_als_mittelwert",
                              "wert": number})
            continue
        if str(candidate.get("typ") or "") in {
                "ci_rand", "p_wert", "standardfehler", "prozent", "aenderung"}:
            abgelehnt.append({"feld": field, "grund": "typ_kein_zielwert",
                              "typ": candidate.get("typ"), "wert": number})
            continue
        if field in cells:
            abgelehnt.append({"feld": field, "grund": "doppelte_zuordnung",
                              "wert": number})
            continue
        cells[field] = {"field": field, "arm": arm_von({"field": field}),
                        "value": number, "candidate_id": candidate_id,
                        "quelle": candidate["quelle"], "stelle": candidate["stelle"],
                        "zeitpunkt": candidate.get("zeitpunkt", ""),
                        "roh": candidate["roh"]}
    # Ereignisse <= Gruppengroesse, wenn beide zugeordnet sind.
    for arm in ("intervention", "comparator"):
        events = cells.get(f"{arm}_events")
        size = cells.get(f"{arm}_group_size")
        if events and size and events["value"] > size["value"]:
            abgelehnt.append({"feld": f"{arm}_events", "grund": "ereignisse_ueber_gruppengroesse",
                              "wert": events["value"]})
            cells.pop(f"{arm}_events", None)
    return cells, abgelehnt


def selbsttest() -> int:
    kandidaten = [
        {"id": "C001", "wert": 12.4, "roh": "12.4", "quelle": "tabelle",
         "stelle": "t1", "kopf": "Mean (SD)", "zeile": "Anxiety", "zeitpunkt": ""},
        {"id": "C002", "wert": 3.1, "roh": "3.1", "quelle": "tabelle",
         "stelle": "t1", "kopf": "Mean (SD)", "zeile": "Anxiety", "zeitpunkt": ""},
        {"id": "C003", "wert": 4.0, "roh": "4", "quelle": "tabelle",
         "stelle": "t2", "kopf": "Mean change", "zeile": "Anxiety", "zeitpunkt": ""},
    ]
    record = {"record_id": "t", "context": {}}
    cells, abgelehnt = validiere({"cells": {
        "intervention_mean": {"candidate_id": "C001"},
        "intervention_standard_deviation": {"candidate_id": "C002"},
        "comparator_mean": {"candidate_id": "C999"}}}, kandidaten, record)
    assert cells["intervention_mean"]["value"] == 12.4
    assert cells["intervention_standard_deviation"]["value"] == 3.1
    assert any(a["grund"] == "kandidat_unbekannt" for a in abgelehnt), abgelehnt
    # Aenderungswert wird als Mittelwert abgelehnt.
    cells, abgelehnt = validiere(
        {"cells": {"intervention_mean": {"candidate_id": "C003"}}},
        kandidaten, record)
    assert not cells and any(a["grund"] == "aenderungswert_als_mittelwert"
                             for a in abgelehnt), abgelehnt
    # Freie Zahl ohne Kandidat wird ignoriert, nicht uebernommen.
    cells, abgelehnt = validiere(
        {"cells": {"comparator_mean": {"value": 99.9}}}, kandidaten, record)
    assert not cells and any(a["grund"] == "kandidat_unbekannt" for a in abgelehnt)
    return 4


# --------------------------------------------------------------------- Laeufe
def lade_records() -> List[Dict[str, Any]]:
    alle = {}
    for line in REC699.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            alle[record["record_id"]] = record
    runs = json.loads(RESOLUTION.read_text(encoding="utf-8"))["runs"]
    ids = [str(run.get("record_id")) for run in runs]
    return [alle[i] for i in ids if i in alle]


def lade_v2() -> Dict[str, Dict[str, Any]]:
    preds = {}
    for line in V2.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            preds[record["record_id"]] = record
    return preds


def waehle_pilot(records: Sequence[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    """Dokumentgestreut statt erste N: je Dokument ein Record je Runde."""
    by_doc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for record in records:
        by_doc[str((record.get("document") or {}).get("id") or "")].append(record)
    chosen: List[Dict[str, Any]] = []
    runde = 0
    while len(chosen) < limit:
        added = False
        for doc_id in sorted(by_doc):
            if runde < len(by_doc[doc_id]) and len(chosen) < limit:
                chosen.append(by_doc[doc_id][runde])
                added = True
        if not added:
            break
        runde += 1
    return chosen


def dokumente_laden(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    cache: Dict[str, Any] = {}
    for record in records:
        meta = record.get("document") or {}
        document_id = str(meta.get("id") or "")
        if document_id in cache:
            continue
        path = Path(str(meta.get("path") or ""))
        text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        cache[document_id] = build_document(text, document_id, path=str(path))
    return cache


def stufen_metriken(
    records: Sequence[Dict[str, Any]],
    pools: Dict[str, List[Dict[str, Any]]],
    prompts: Dict[str, List[Dict[str, Any]]],
    cells: Dict[str, Dict[str, Dict[str, Any]]],
) -> Dict[str, Any]:
    total = 0
    pool_hit = prompt_hit = key_hit = 0
    for record in records:
        rid = str(record["record_id"])
        pool = pools.get(rid, [])
        offered = prompts.get(rid, [])
        assigned = cells.get(rid, {})
        for gold in ((record.get("gold") or {}).get("cells") or []):
            value = zahl(gold.get("value"))
            if value is None:
                continue
            field = str(gold.get("field") or "")
            total += 1
            pool_hit += int(any(abs(c["wert"] - value) <= TOLERANZ for c in pool))
            prompt_hit += int(any(abs(c["wert"] - value) <= TOLERANZ for c in offered))
            key_hit += int(field in assigned
                           and abs(assigned[field]["value"] - value) <= TOLERANZ)
    def block(hit: int) -> Dict[str, Any]:
        return {"hits": hit, "gold": total,
                "share": round(hit / total, 6) if total else None}
    return {"gold_cells": total, "pool_recall": block(pool_hit),
            "prompt_recall": block(prompt_hit), "key_recall": block(key_hit)}


async def laufe(
    records: Sequence[Dict[str, Any]], dokumente: Dict[str, Any],
    *, modell: str, trocken: bool, antwort_datei: Path, breit: bool = False,
    maximum: int = MAX_KANDIDATEN,
) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, List[Dict[str, Any]]],
           Dict[str, Dict[str, Dict[str, Any]]], List[Dict[str, Any]]]:
    pools: Dict[str, List[Dict[str, Any]]] = {}
    prompts: Dict[str, List[Dict[str, Any]]] = {}
    cells: Dict[str, Dict[str, Dict[str, Any]]] = {}
    protokoll: List[Dict[str, Any]] = []
    done: Dict[str, Any] = {}
    if antwort_datei.exists():
        for line in antwort_datei.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done[row["record_id"]] = row
    client = None if trocken else TudaChatClient()
    try:
        with antwort_datei.open("a", encoding="utf-8") as handle:
            for position, record in enumerate(records, start=1):
                rid = str(record["record_id"])
                document = dokumente[str((record.get("document") or {}).get("id") or "")]
                pool, volumen = kandidaten_pool(record, document, breit)
                offered = prompt_kandidaten(pool, maximum=maximum)
                messages, offered = baue_prompt(
                    record, document, list(offered), armkontext(record, document))
                pools[rid] = pool
                prompts[rid] = offered
                if trocken:
                    if position == 1:
                        Path(OUT / "prompt_trocken.txt").write_text(
                            messages[1]["content"], encoding="utf-8")
                    protokoll.append({"record_id": rid, "status": "trocken", **volumen,
                                      "prompt_kandidaten": len(offered)})
                    continue
                if rid in done:
                    antwort = done[rid].get("answer")
                    tokens = done[rid]
                else:
                    started = time.monotonic()
                    response = await client.chat(
                        messages, model=modell, temperature=0.0,
                        max_tokens=2000, reasoning_effort="low")
                    antwort = parse_json_reply(response["content"])
                    tokens = {
                        "record_id": rid, "status": "ok" if antwort is not None else "kein_json",
                        "answer": antwort, "model": modell,
                        "prompt_sha": hashlib.sha256(
                            messages[1]["content"].encode("utf-8")).hexdigest()[:16],
                        "prompt_tokens": response.get("prompt_tokens", 0),
                        "completion_tokens": response.get("completion_tokens", 0),
                        "reasoning_tokens": response.get("reasoning_tokens", 0),
                        "elapsed_s": round(time.monotonic() - started, 2),
                        "finish_reason": response.get("finish_reason", ""),
                        "kandidaten": len(offered),
                    }
                    handle.write(json.dumps(tokens, ensure_ascii=False) + "\n")
                    handle.flush()
                cells[rid], abgelehnt = validiere(antwort, offered, record)
                protokoll.append({
                    "record_id": rid, "status": tokens.get("status", ""),
                    **volumen, "prompt_kandidaten": len(offered),
                    "prompt_tokens": tokens.get("prompt_tokens", 0),
                    "completion_tokens": tokens.get("completion_tokens", 0),
                    "reasoning_tokens": tokens.get("reasoning_tokens", 0),
                    "elapsed_s": tokens.get("elapsed_s", 0.0),
                    "zugeordnet": len(cells[rid]),
                    "abgelehnt": abgelehnt,
                })
    finally:
        if client is not None:
            await client.close()
    return pools, prompts, cells, protokoll


def feld_bilanz(records: Sequence[Dict[str, Any]], preds: Dict[str, Dict[str, Any]]
                ) -> Dict[str, Dict[str, Any]]:
    rows: Dict[str, Dict[str, int]] = {field: {"tp": 0, "fp": 0, "fn": 0}
                                       for field in ZIELFELDER}
    for record in records:
        rid = str(record["record_id"])
        gold = [g for g in ((record.get("gold") or {}).get("cells") or [])
                if zahl(g.get("value")) is not None]
        vor = [c for c in ((preds.get(rid) or {}).get("predicted") or {}).get("cells") or []
               if zahl(c.get("value")) is not None]
        used = [False] * len(vor)
        for g in gold:
            field = str(g.get("field") or "")
            value = zahl(g.get("value"))
            hit = None
            for index, c in enumerate(vor):
                if used[index] or str(c.get("field")) != field:
                    continue
                if abs(zahl(c.get("value")) - value) <= TOLERANZ:
                    hit = index
                    break
            if hit is None:
                if field in rows:
                    rows[field]["fn"] += 1
            else:
                used[hit] = True
                if field in rows:
                    rows[field]["tp"] += 1
        for index, c in enumerate(vor):
            if used[index]:
                continue
            field = str(c.get("field") or "")
            if field in rows:
                rows[field]["fp"] += 1
    out = {}
    for field, row in rows.items():
        tp, fp, fn = row["tp"], row["fp"], row["fn"]
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = (2 * precision * recall / (precision + recall)
              if precision is not None and recall is not None and precision + recall else None)
        out[field] = {**row,
                      "precision": round(precision, 4) if precision is not None else None,
                      "recall": round(recall, 4) if recall is not None else None,
                      "f1": round(f1, 4) if f1 is not None else None}
    return out


def gepaart(records: Sequence[Dict[str, Any]], neu: Dict[str, Dict[str, Any]],
            alt: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    def treffer(record: Dict[str, Any], preds: Dict[str, Dict[str, Any]]) -> Set[Tuple[str, float]]:
        rid = str(record["record_id"])
        vor = [c for c in ((preds.get(rid) or {}).get("predicted") or {}).get("cells") or []
               if zahl(c.get("value")) is not None]
        used = [False] * len(vor)
        hits: Set[Tuple[str, float]] = set()
        for g in ((record.get("gold") or {}).get("cells") or []):
            value = zahl(g.get("value"))
            if value is None:
                continue
            field = str(g.get("field") or "")
            for index, c in enumerate(vor):
                if used[index] or str(c.get("field")) != field:
                    continue
                if abs(zahl(c.get("value")) - value) <= TOLERANZ:
                    used[index] = True
                    hits.add((field, value))
                    break
        return hits

    gewinne = verluste = 0
    beispiele: List[Dict[str, Any]] = []
    for record in records:
        a = treffer(record, neu)
        b = treffer(record, alt)
        gewinne += len(a - b)
        verluste += len(b - a)
        for field, value in sorted(a - b)[:2]:
            beispiele.append({"record_id": record["record_id"], "feld": field,
                              "wert": value, "art": "gewinn"})
        for field, value in sorted(b - a)[:2]:
            beispiele.append({"record_id": record["record_id"], "feld": field,
                              "wert": value, "art": "verlust"})
    return {"gewinne": gewinne, "verluste": verluste, "netto": gewinne - verluste,
            "beispiele": beispiele[:40]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--alle", action="store_true")
    parser.add_argument("--trocken", action="store_true")
    parser.add_argument("--breit", action="store_true",
                        help="alle Zahlen als Kandidaten, nur sortiert statt gefiltert")
    parser.add_argument("--prompt-max", type=int, default=MAX_KANDIDATEN)
    parser.add_argument("--modell", default=DEFAULT_MODEL)
    parser.add_argument("--ausgabe", default="")
    args = parser.parse_args()

    faelle = selbsttest()
    records = lade_records()
    if args.limit:
        records = waehle_pilot(records, args.limit)
    elif not args.alle:
        parser.error("ohne --alle oder --limit kein Lauf (Kosten)")
    v2 = lade_v2()
    dokumente = dokumente_laden(records)
    stempel = args.ausgabe or ("trocken" if args.trocken else f"n{len(records)}")
    antwort_datei = OUT / f"answers_v22r_{stempel}.jsonl"

    gestartet = time.monotonic()
    pools, prompts, cells, protokoll = asyncio.run(laefe_wrapper(
        records, dokumente, args.modell, args.trocken, antwort_datei, args.breit,
        args.prompt_max))

    predictions: Dict[str, Dict[str, Any]] = {}
    for record in records:
        rid = str(record["record_id"])
        predictions[rid] = {"record_id": rid, "model": "v22r_crosssource",
                            "predicted": {"cells": list(cells.get(rid, {}).values())}}
    pred_path = OUT / f"predictions_v22r_{stempel}.jsonl"
    pred_path.write_text("".join(
        json.dumps(predictions[rid], ensure_ascii=False) + "\n" for rid in predictions),
        encoding="utf-8")

    # Vergleich auf derselben Teilmenge.
    subset_v2 = {rid: v2[rid] for rid in predictions if rid in v2}
    bilanz_v2 = bewerte(records, subset_v2, modus="feld_arm",
                        umfang="end_to_end", toleranz=TOLERANZ)
    bilanz_neu = bewerte(records, predictions, modus="feld_arm",
                         umfang="end_to_end", toleranz=TOLERANZ)
    stufen = stufen_metriken(records, pools, prompts, cells)
    felder = feld_bilanz(records, predictions)
    vergleich = gepaart(records, predictions, subset_v2)

    tokens = [row.get("prompt_tokens", 0) for row in protokoll]
    completion = [row.get("completion_tokens", 0) for row in protokoll]
    reasoning = [row.get("reasoning_tokens", 0) for row in protokoll]
    dauer = round(time.monotonic() - gestartet, 2)
    antworten = [row for row in protokoll if row.get("status") in ("ok", "kein_json")]
    ergebnis = {
        "zweck": "Quellenuebergreifende Extraktion mit Modellzuordnung (Experiment 8)",
        "hinweis": ("Kandidaten stammen ausschliesslich aus den Quelldokumenten; V2 ist "
                    "nur Vergleichsmassstab. Gold, Matching, Scorer und Test-Split "
                    "unveraendert. Die Modellantwort nennt nur Kandidaten-IDs; freie "
                    "Zahlen werden verworfen."),
        "selbsttest_faelle": faelle,
        "records": len(records),
        "dokumente": len(dokumente),
        "trocken": args.trocken,
        "modell": args.modell,
        "bilanz_v2_teilmenge": {k: bilanz_v2[k] for k in
                                ("tp", "fp", "fn", "precision", "recall", "f1")},
        "bilanz_v22r": {k: bilanz_neu[k] for k in
                        ("tp", "fp", "fn", "precision", "recall", "f1")},
        "stufen": stufen,
        "felder": felder,
        "vergleich_zu_v2": vergleich,
        "quelle": {
            "pool": sum(len(pool) for pool in pools.values()),
            "prompt": sum(len(prompt) for prompt in prompts.values()),
            "je_record_pool": round(sum(len(p) for p in pools.values()) / max(1, len(records)), 1),
            "je_record_prompt": round(sum(len(p) for p in prompts.values()) / max(1, len(records)), 1),
        },
        "kosten": {
            "modellaufrufe": len(antworten),
            "prompt_tokens": sum(tokens),
            "completion_tokens": sum(completion),
            "reasoning_tokens": sum(reasoning),
            "tokens_je_record": round(sum(tokens) / max(1, len(records)), 1),
            "sekunden": dauer,
            "sekunden_je_record": round(dauer / max(1, len(records)), 2),
        },
        "protokoll": protokoll,
        "predictions_sha256": hashlib.sha256(pred_path.read_bytes()).hexdigest(),
    }
    suffix = "" if args.alle else f"_{stempel}"
    json_path = OUT / f"v22r_crosssource{suffix}.json"
    json_path.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("protokoll", "felder")}, ensure_ascii=False, indent=1))
    print("felder:", json.dumps(felder, ensure_ascii=False))
    return 0


async def laefe_wrapper(records, dokumente, modell, trocken, antwort_datei,
                        breit=False, maximum=MAX_KANDIDATEN):
    return await laufe(records, dokumente, modell=modell, trocken=trocken,
                       antwort_datei=antwort_datei, breit=breit, maximum=maximum)


if __name__ == "__main__":
    raise SystemExit(main())
