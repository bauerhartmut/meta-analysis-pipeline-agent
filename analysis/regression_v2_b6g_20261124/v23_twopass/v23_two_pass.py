"""Adaptive Two-Pass Extraction (Experiment 9).

V2 bleibt der Extraktionskern. Pass 2 laeuft nur fuer Felder, die V2
offen gelassen hat oder die deterministisch unplausibel sind, und bekommt
den relevanten Dokumentkontext (Abschnitte und Tabellen) statt einer
Kandidatenliste. Das Modell darf Werte frei aus dem Dokument lesen.

Drei Varianten aus denselben Antworten:

    A  Luecken fuellen          nur fehlende Felder ergaenzen
    B  Luecken + Korrekturen    zusaetzlich unplausible V2-Werte ersetzen
    C  Uebereinstimmung         A plus Zellen, die ein zweiter unabhaengiger
                                Lauf identisch liefert (nur bei Deckung)

Keine Evidence-Vetos: die optionale Fundstelle wird protokolliert, aber
nicht als Zulassungsbedingung verwendet. Geprueft werden nur Werteform und
Konsistenz (Zaehler ganzzahlig, Ereignisse <= Gruppengroesse, Streuung >= 0,
Aenderungswert nicht als Mittelwert). Gold, Matching und Scorer bleiben
unveraendert.

Aufruf:
    python .../v23_two_pass.py --limit 40            # Pilot
    python .../v23_two_pass.py --alle                # Dev379
    python .../v23_two_pass.py --alle --lauf 2      # zweiter, unabhaengiger Lauf
    python .../v23_two_pass.py --limit 3 --trocken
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
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2 = (REPO / "public_benchmark/extended_benchmark/analysis"
      "/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl")
RESOLUTION = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
BENCH = (REPO / "public_benchmark/extended_benchmark/analysis"
         "/benchmark_recovery_20261121")
V22Q = REPO / "analysis/regression_v2_b6g_20261124/v22q_tabellenbewusst"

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
from research_agent.harness_v3.evaluation import (  # noqa: E402
    load_jsonl,
    merge_predictions,
    prediction_cells,
    zahl,
)
from metriken_20261121 import TOLERANZ, bewerte  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402

FIELDS = ("intervention_group_size", "intervention_events", "intervention_mean",
          "intervention_standard_deviation", "comparator_group_size",
          "comparator_events", "comparator_mean", "comparator_standard_deviation")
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
KONTEXT_ZEICHEN = 18000
MAX_SEKTIONEN = 40

SYSTEM = (
    "Du extrahierst einzelne Ergebniszahlen aus einem klinischen "
    "Studienbericht. Es gelten vier Regeln:\n"
    "1. Lies den Dokumenttext und die Tabellen. Nenne nur Werte, die dort "
    "stehen; erfinde keine Zahl.\n"
    "2. Extrahiere nur die aufgelisteten Felder. Ein Feld ohne passenden Wert "
    "im Dokument laesst du weg.\n"
    "3. Achte auf Arm, Zeitpunkt und Groessenart. Ein Aenderungswert "
    "(change, delta, difference) ist kein Ausgangsmittelwert. Ein "
    "Standardfehler oder ein CI-Rand ist keine Standardabweichung. Ein "
    "Prozentanteil ist keine Ereigniszahl.\n"
    "4. Antworte nur mit dem JSON-Objekt, ohne Codeblock und ohne Erklaerung."
)


# ------------------------------------------------------------------ Kontext
def _zahl_label(text: str) -> float:
    return float(len(re.findall(r"\d", text)))


def dokumentkontext(record: Dict[str, Any], document: Any,
                    felder: Sequence[str]) -> Tuple[str, Dict[str, int]]:
    """Relevanter Dokumenttext: Abschnitte und Tabellen, nach Bezug sortiert.

    Es wird nichts weggelassen, was den Endpunkt oder einen Arm nennt; erst
    wenn das Budget nicht reicht, entscheidet der Bezug. Tabellen werden als
    Zeilen mit Spaltenpfad gerendert, damit Kopf- und Zeilenzuordnung im Text
    erhalten bleibt.
    """
    terms = q.outcome_terms(record)
    context = record.get("context") or {}
    namen = [str(context.get("intervention") or ""), str(context.get("comparator") or "")]
    aliases = [q.arm_lexicon(name) for name in namen]
    bloecke: List[Tuple[float, int, str]] = []
    order = 0

    for section in document.sections:
        prose = _without_tables(document, section.text,
                               section.char_start, section.char_end).strip()
        if len(prose) < 30:
            continue
        kopf = section.heading or ""
        score = 2.0 * q.zeilen_ueberlappung(record, terms, kopf)
        score += 1.0 * min(3, q.zeilen_ueberlappung(record, terms, prose[:4000]))
        if re.search(r"\b(result|results|findings|outcome|efficacy)\b", kopf, re.I):
            score += 1.0
        tokens = set(q.tokens(prose[:2000]))
        if any(alias and len(alias & tokens) >= 1 for alias in aliases):
            score += 1.0
        if not q.NUMBER_RE.search(prose):
            score -= 1.0
        if len(prose) > 4000:
            prose = prose[:4000] + " [...]"
        text = f"## {kopf}\n{prose}" if kopf else prose
        bloecke.append((score, order, text))
        order += 1

    for table in document.tables:
        caption = f"{table.label} {table.caption}".strip()
        pfade = q.pfade_fuer_tabelle(table)
        zeilen = [f"### Tabelle {caption}"]
        for row in table.rows:
            if not row:
                continue
            zellen = []
            for col, cell in enumerate(row):
                label = " / ".join(pfade[col]) if col < len(pfade) else ""
                zellen.append(f"{label}={cell.text}" if label else cell.text)
            zeilen.append(" | ".join(zellen))
        text = "\n".join(zeilen)
        score = 2.0 * q.zeilen_ueberlappung(record, terms, caption)
        score += min(3, q.zeilen_ueberlappung(record, terms, text[:4000]))
        # Tabellen tragen die Zahlen; sie bekommen Vorrang vor gleich gut
        # bewerteter Prosa, damit das Budget sie nicht verdraengt.
        score += 2.0
        bloecke.append((score, order, text))
        order += 1

    bloecke.sort(key=lambda item: (-item[0], item[1]))
    gewaehlt: List[Tuple[float, int, str]] = []
    used = 0
    for block in bloecke:
        if len(gewaehlt) >= MAX_SEKTIONEN:
            break
        if used + len(block[2]) > KONTEXT_ZEICHEN:
            continue
        gewaehlt.append(block)
        used += len(block[2])
    gewaehlt.sort(key=lambda item: item[1])
    text = "\n\n".join(block[2] for block in gewaehlt)
    return text, {"bloecke": len(bloecke), "gewaehlt": len(gewaehlt),
                  "zeichen": len(text)}


def baue_prompt(record: Dict[str, Any], document: Any,
                fehlend: Sequence[str], unplausibel: Dict[str, float],
                kontext: str) -> List[Dict[str, str]]:
    context = record.get("context") or {}
    zeilen = [
        "Record:",
        f"- Intervention: {context.get('intervention') or ''}",
        f"- Comparator: {context.get('comparator') or ''}",
        f"- Outcome: {context.get('outcome') or ''}",
        f"- Outcome-Typ: {context.get('outcome_type') or ''}",
        f"- Zeitpunkt-Ziel: {(record.get('timepoint') or {}).get('target') or 'nicht angegeben'}",
        "",
        "Zu extrahierende Felder:",
    ]
    for field in fehlend:
        zeilen.append(f"- {field}: {FELD_BEDEUTUNG[field]} (fehlt bisher)")
    for field, wert in unplausibel.items():
        zeilen.append(f"- {field}: {FELD_BEDEUTUNG[field]} "
                      f"(bisheriger Wert {wert:g} ist unplausibel, bitte am Dokument pruefen)")
    zeilen += ["", "Dokument (relevante Abschnitte und Tabellen):", "<<<", kontext, ">>>", ""]
    zeilen += [
        "Antworte mit genau diesem JSON:",
        '{"cells": {"intervention_mean": {"value": 12.3, "stelle": "Tabelle 2, Zeile Anxiety", "sicher": true}}}',
        "Nur Felder aus der Liste. Weitere Schluessel sind unzulaessig. "
        "Die Fundstelle ist optional; sie dient nur der Nachvollziehbarkeit.",
    ]
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "\n".join(zeilen)}]


# ---------------------------------------------------------------- Planung
def anwendbar(record: Dict[str, Any]) -> List[str]:
    """Felder, die der Outcome-Typ ueberhaupt zulaesst."""
    typ = str((record.get("context") or {}).get("outcome_type") or "").lower()
    felder = ["intervention_group_size", "comparator_group_size"]
    if typ == "binary":
        felder += ["intervention_events", "comparator_events"]
    else:
        felder += ["intervention_mean", "intervention_standard_deviation",
                   "comparator_mean", "comparator_standard_deviation"]
    return [f for f in FIELDS if f in felder]


def unplausible(cells: Dict[str, float]) -> Dict[str, float]:
    """Nur deterministisch pruefbare Widersprueche, keine Ermessensurteile."""
    bad: Dict[str, float] = {}
    for field in ("intervention_group_size", "comparator_group_size"):
        if field in cells:
            wert = cells[field]
            if wert <= 0 or abs(wert - round(wert)) > 1e-9:
                bad[field] = wert
    for field in ("intervention_events", "comparator_events"):
        if field in cells:
            wert = cells[field]
            if wert < 0 or abs(wert - round(wert)) > 1e-9:
                bad[field] = wert
    for arm in ("intervention", "comparator"):
        events = cells.get(f"{arm}_events")
        size = cells.get(f"{arm}_group_size")
        if events is not None and size is not None and events > size:
            bad[f"{arm}_events"] = events
    for field in ("intervention_standard_deviation", "comparator_standard_deviation"):
        if field in cells and cells[field] < 0:
            bad[field] = cells[field]
    return bad


def plane(record: Dict[str, Any], cells: Dict[str, float]
          ) -> Tuple[List[str], Dict[str, float]]:
    fehlend = [f for f in anwendbar(record) if f not in cells]
    bad = unplausible(cells)
    return fehlend, bad


# ------------------------------------------------------------- Validierung
def validiere(antwort: Any, erlaubt: Sequence[str],
              bekannt: Dict[str, float]) -> Tuple[Dict[str, Dict[str, Any]],
                                                  List[Dict[str, Any]]]:
    cells: Dict[str, Dict[str, Any]] = {}
    abgelehnt: List[Dict[str, Any]] = []
    if not isinstance(antwort, dict):
        return cells, [{"grund": "antwort_kein_objekt"}]
    roh = antwort.get("cells")
    if not isinstance(roh, dict):
        roh = {k: v for k, v in antwort.items() if k in FIELDS}
    for field, value in roh.items():
        if field not in FIELDS:
            abgelehnt.append({"feld": field, "grund": "unbekanntes_feld"})
            continue
        if field not in erlaubt:
            abgelehnt.append({"feld": field, "grund": "feld_nicht_beauftragt"})
            continue
        if isinstance(value, dict):
            wert = value.get("value")
            stelle = str(value.get("stelle") or "")[:200]
            sicher = value.get("sicher")
        else:
            wert, stelle, sicher = value, "", None
        try:
            nummer = float(wert)
        except (TypeError, ValueError):
            abgelehnt.append({"feld": field, "grund": "kein_zahlenwert"})
            continue
        if not math.isfinite(nummer) or nummer < 0:
            abgelehnt.append({"feld": field, "grund": "wert_negativ_oder_nan",
                              "wert": nummer})
            continue
        if field.endswith(("group_size", "events")):
            if abs(nummer - round(nummer)) > 1e-9:
                abgelehnt.append({"feld": field, "grund": "zaehler_nicht_ganzzahlig",
                                  "wert": nummer})
                continue
        if field.endswith("group_size") and nummer == 0:
            abgelehnt.append({"feld": field, "grund": "gruppengroesse_null"})
            continue
        if field.endswith("standard_deviation") and nummer == 0 and stelle and \
                re.search(r"\bchange|delta|p\s*[=<>]", stelle, re.I):
            abgelehnt.append({"feld": field, "grund": "stelle_keine_streuung"})
            continue
        if field.endswith("_mean") and re.search(
                r"\b(change|changes|delta|difference)\b", stelle, re.I):
            abgelehnt.append({"feld": field, "grund": "aenderungswert_als_mittelwert",
                              "wert": nummer})
            continue
        if field in cells:
            abgelehnt.append({"feld": field, "grund": "doppelt"})
            continue
        cells[field] = {"field": field, "arm": field.split("_")[0],
                        "value": nummer, "stelle": stelle, "sicher": sicher}
    # Ereignisse <= Gruppengroesse gegen den zusammengefuehrten Stand.
    for arm in ("intervention", "comparator"):
        events = cells.get(f"{arm}_events")
        size = cells.get(f"{arm}_group_size")
        if events and size is None and f"{arm}_group_size" in bekannt:
            size = {"value": bekannt[f"{arm}_group_size"]}
        if events and size and events["value"] > size["value"]:
            abgelehnt.append({"feld": f"{arm}_events",
                              "grund": "ereignisse_ueber_gruppengroesse",
                              "wert": events["value"]})
            cells.pop(f"{arm}_events", None)
    return cells, abgelehnt


def selbsttest() -> int:
    bekannt = {"intervention_group_size": 10.0}
    cells, abgelehnt = validiere({"cells": {
        "intervention_mean": {"value": "12.4", "stelle": "Tabelle 1"},
        "intervention_group_size": {"value": 11},
        "comparator_mean": {"value": 1.0}}},
        ["intervention_mean", "intervention_group_size", "intervention_events"], bekannt)
    assert cells["intervention_mean"]["value"] == 12.4
    assert cells["intervention_group_size"]["value"] == 11
    assert any(a["grund"] == "feld_nicht_beauftragt" for a in abgelehnt)
    cells, abgelehnt = validiere({"cells": {
        "comparator_events": {"value": 12, "stelle": "x"}}},
        ["comparator_events"], {"comparator_group_size": 10.0})
    assert not cells and abgelehnt[0]["grund"] == "ereignisse_ueber_gruppengroesse"
    cells, abgelehnt = validiere({"cells": {
        "intervention_mean": {"value": 3.2, "stelle": "mean change from baseline"}}},
        ["intervention_mean"], {})
    assert not cells and abgelehnt[0]["grund"] == "aenderungswert_als_mittelwert"
    cells, abgelehnt = validiere({"cells": {
        "intervention_group_size": {"value": 10.5}}},
        ["intervention_group_size"], {})
    assert not cells and abgelehnt[0]["grund"] == "zaehler_nicht_ganzzahlig"
    return 5


# ---------------------------------------------------------------- Laeufe
def lade_records() -> List[Dict[str, Any]]:
    alle = {}
    for line in REC699.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            alle[record["record_id"]] = record
    runs = json.loads(RESOLUTION.read_text(encoding="utf-8"))["runs"]
    return [alle[str(run["record_id"])] for run in runs if str(run["record_id"]) in alle]


def v2_zellen() -> Dict[str, Dict[str, float]]:
    merged = merge_predictions(load_jsonl(V2))
    out: Dict[str, Dict[str, float]] = {}
    for rid, row in merged.items():
        cells: Dict[str, float] = {}
        for cell in prediction_cells(row):
            wert = zahl(cell.get("value"))
            field = str(cell.get("field") or "")
            if wert is not None and field in FIELDS:
                cells[field] = wert
        out[str(rid)] = cells
    return out


def dokumente_laden(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    cache: Dict[str, Any] = {}
    for record in records:
        meta = record.get("document") or {}
        doc_id = str(meta.get("id") or "")
        if doc_id in cache:
            continue
        path = Path(str(meta.get("path") or ""))
        text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        cache[doc_id] = build_document(text, doc_id, path=str(path))
    return cache


def waehle_pilot(records: Sequence[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    by_doc: Dict[str, List[Dict[str, Any]]] = {}
    for record in records:
        by_doc.setdefault(str((record.get("document") or {}).get("id") or ""), []).append(record)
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


async def laufe(records: Sequence[Dict[str, Any]], dokumente: Dict[str, Any],
                v2: Dict[str, Dict[str, float]], *, modell: str, trocken: bool,
                antwort_datei: Path, temperatur: float, max_tokens: int
                ) -> Tuple[Dict[str, Dict[str, Dict[str, Any]]], List[Dict[str, Any]],
                           Dict[str, str]]:
    cells_je_record: Dict[str, Dict[str, Dict[str, Any]]] = {}
    protokoll: List[Dict[str, Any]] = []
    prompts: Dict[str, str] = {}
    done: Dict[str, Any] = {}
    if antwort_datei.exists():
        for line in antwort_datei.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done[str(row["record_id"])] = row
    client = None if trocken else TudaChatClient()
    try:
        with antwort_datei.open("a", encoding="utf-8") as handle:
            for position, record in enumerate(records, start=1):
                rid = str(record["record_id"])
                document = dokumente[str((record.get("document") or {}).get("id") or "")]
                bekannt = v2.get(rid, {})
                fehlend, bad = plane(record, bekannt)
                if not fehlend and not bad:
                    cells_je_record[rid] = {}
                    protokoll.append({"record_id": rid, "status": "nichts_zu_tun",
                                      "fehlend": [], "unplausibel": {}, "zugeordnet": 0})
                    continue
                kontext, volumen = dokumentkontext(record, document, (fehlend, list(bad)))
                messages = baue_prompt(record, document, fehlend, bad, kontext)
                prompts[rid] = messages[1]["content"]
                if trocken:
                    if position == 1:
                        (OUT / "prompt_trocken.txt").write_text(
                            messages[1]["content"], encoding="utf-8")
                    protokoll.append({"record_id": rid, "status": "trocken",
                                      "fehlend": fehlend, "unplausibel": bad,
                                      **volumen, "prompt_zeichen": len(prompts[rid])})
                    continue
                if rid in done:
                    antwort = done[rid].get("answer")
                    tokens = done[rid]
                else:
                    started = time.monotonic()
                    response = await client.chat(
                        messages, model=modell, temperature=temperatur,
                        max_tokens=max_tokens, reasoning_effort="low")
                    antwort = parse_json_reply(response["content"])
                    tokens = {
                        "record_id": rid,
                        "status": "ok" if antwort is not None else "kein_json",
                        "answer": antwort, "model": modell,
                        "prompt_sha": hashlib.sha256(
                            messages[1]["content"].encode("utf-8")).hexdigest()[:16],
                        "prompt_tokens": response.get("prompt_tokens", 0),
                        "completion_tokens": response.get("completion_tokens", 0),
                        "reasoning_tokens": response.get("reasoning_tokens", 0),
                        "elapsed_s": round(time.monotonic() - started, 2),
                        "finish_reason": response.get("finish_reason", ""),
                        "temperatur": temperatur, "kontext_zeichen": len(kontext),
                    }
                    handle.write(json.dumps(tokens, ensure_ascii=False) + "\n")
                    handle.flush()
                cells, abgelehnt = validiere(antwort, fehlend + list(bad), bekannt)
                cells_je_record[rid] = cells
                protokoll.append({
                    "record_id": rid, "status": tokens.get("status", ""),
                    "fehlend": fehlend, "unplausibel": bad, **volumen,
                    "prompt_zeichen": len(kontext),
                    "prompt_tokens": tokens.get("prompt_tokens", 0),
                    "completion_tokens": tokens.get("completion_tokens", 0),
                    "reasoning_tokens": tokens.get("reasoning_tokens", 0),
                    "elapsed_s": tokens.get("elapsed_s", 0.0),
                    "zugeordnet": len(cells), "abgelehnt": abgelehnt,
                })
    finally:
        if client is not None:
            await client.close()
    return cells_je_record, protokoll, prompts


# --------------------------------------------------------------- Varianten
def zusammenfuehren(v2: Dict[str, Dict[str, float]],
                    neu: Dict[str, Dict[str, Dict[str, Any]]],
                    variante: str,
                    zweit: Optional[Dict[str, Dict[str, Dict[str, Any]]]] = None
                    ) -> Dict[str, Dict[str, Any]]:
    preds: Dict[str, Dict[str, Any]] = {}
    for rid, bekannt in v2.items():
        cells = [{"field": f, "arm": f.split("_")[0], "value": w}
                 for f, w in bekannt.items()]
        bad = unplausible(bekannt)
        for field, cell in (neu.get(rid) or {}).items():
            ersetzt = any(c["field"] == field for c in cells)
            if not ersetzt:
                cells.append({"field": field, "arm": cell["arm"],
                              "value": cell["value"], "stelle": cell["stelle"]})
            elif variante != "A" and field in bad:
                for c in cells:
                    if c["field"] == field:
                        c["value"] = cell["value"]
                        c["stelle"] = cell["stelle"]
        if variante == "C" and zweit is not None:
            for field, cell in (zweit.get(rid) or {}).items():
                partner = (neu.get(rid) or {}).get(field)
                if partner is None:
                    continue
                if abs(partner["value"] - cell["value"]) > TOLERANZ:
                    continue
                vorhanden = next((c for c in cells if c["field"] == field), None)
                if vorhanden is None:
                    cells.append({"field": field, "arm": cell["arm"],
                                  "value": cell["value"], "stelle": cell["stelle"]})
                elif field in bad:
                    vorhanden["value"] = cell["value"]
        preds[rid] = {"record_id": rid, "model": f"v23_two_pass_{variante}",
                      "predicted": {"cells": cells}}
    return preds


def feld_bilanz(records: Sequence[Dict[str, Any]],
                preds: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    rows: Dict[str, Dict[str, int]] = {f: {"tp": 0, "fp": 0, "fn": 0} for f in FIELDS}
    for record in records:
        rid = str(record["record_id"])
        gold = [g for g in ((record.get("gold") or {}).get("cells") or [])
                if zahl(g.get("value")) is not None]
        vor = [c for c in ((preds.get(rid) or {}).get("predicted") or {}).get("cells") or []
               if zahl(c.get("value")) is not None]
        used = [False] * len(vor)
        for g in gold:
            field, value = str(g.get("field") or ""), zahl(g.get("value"))
            hit = next((i for i, c in enumerate(vor)
                        if not used[i] and str(c.get("field")) == field
                        and abs(zahl(c.get("value")) - value) <= TOLERANZ), None)
            if hit is None:
                if field in rows:
                    rows[field]["fn"] += 1
            else:
                used[hit] = True
                if field in rows:
                    rows[field]["tp"] += 1
        for index, c in enumerate(vor):
            if not used[index] and str(c.get("field")) in rows:
                rows[str(c.get("field"))]["fp"] += 1
    out = {}
    for field, row in rows.items():
        tp, fp, fn = row["tp"], row["fp"], row["fn"]
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = (2 * precision * recall / (precision + recall)
              if precision and recall else None)
        out[field] = {**row,
                      "precision": round(precision, 4) if precision is not None else None,
                      "recall": round(recall, 4) if recall is not None else None,
                      "f1": round(f1, 4) if f1 is not None else None}
    return out


def gepaart(records: Sequence[Dict[str, Any]], neu: Dict[str, Dict[str, Any]],
            alt: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    def treffer(record: Dict[str, Any], preds: Dict[str, Dict[str, Any]]):
        rid = str(record["record_id"])
        vor = [c for c in ((preds.get(rid) or {}).get("predicted") or {}).get("cells") or []
               if zahl(c.get("value")) is not None]
        used = [False] * len(vor)
        hits = set()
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
                    hits.add((field, round(value, 6)))
                    break
        return hits

    gewinne = verluste = 0
    beispiele = []
    for record in records:
        a, b = treffer(record, neu), treffer(record, alt)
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


def als_predictions(v2: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, Any]]:
    """V2-Zellen ins Predictions-Format, damit Vergleiche dasselbe Format sehen."""
    return {rid: {"record_id": rid, "model": "v2_referenz",
                  "predicted": {"cells": [
                      {"field": f, "arm": f.split("_")[0], "value": w}
                      for f, w in cells.items()]}}
            for rid, cells in v2.items()}


def bilanz(records, preds) -> Dict[str, Any]:
    b = bewerte(records, preds, modus="feld_arm", umfang="end_to_end",
                toleranz=TOLERANZ)
    return {k: b[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--alle", action="store_true")
    parser.add_argument("--trocken", action="store_true")
    parser.add_argument("--lauf", type=int, default=1, choices=(1, 2))
    parser.add_argument("--temperatur", type=float, default=None)
    parser.add_argument("--max-tokens", type=int, default=900)
    parser.add_argument("--modell", default=DEFAULT_MODEL)
    parser.add_argument("--ausgabe", default="")
    args = parser.parse_args()

    faelle = selbsttest()
    records = lade_records()
    if args.limit:
        records = waehle_pilot(records, args.limit)
    elif not args.alle:
        parser.error("ohne --alle oder --limit kein Lauf (Kosten)")

    v2 = v2_zellen()
    dokumente = dokumente_laden(records)
    stempel = args.ausgabe or ("trocken" if args.trocken else f"n{len(records)}")
    lauf_suffix = "" if args.lauf == 1 else "_lauf2"
    antwort_datei = OUT / f"answers_v23{lauf_suffix}_{stempel}.jsonl"
    temperatur = args.temperatur if args.temperatur is not None else (
        0.0 if args.lauf == 1 else 0.7)

    gestartet = time.monotonic()
    cells, protokoll, prompts = asyncio.run(laefe_wrapper(
        records, dokumente, v2, args.modell, args.trocken, antwort_datei,
        temperatur, args.max_tokens))

    zweit = None
    # Partnerlauf fuer Variante C: bei Lauf 2 ist das der erste Lauf.
    partner_datei = (OUT / f"answers_v23_{stempel}.jsonl" if args.lauf == 2
                     else OUT / f"answers_v23_lauf2_{stempel}.jsonl")
    if partner_datei.exists():
        pfad = partner_datei
        zweit = {}
        for line in pfad.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            rid = str(row["record_id"])
            bekannt = v2.get(rid, {})
            fehlend, bad = plane(records_by_id(records).get(rid, {}), bekannt)
            zweit[rid], _ = validiere(row.get("answer"), fehlend + list(bad), bekannt)

    v2_pred = als_predictions(v2)
    varianten: Dict[str, Dict[str, Any]] = {}
    for variante in ("A", "B"):
        preds = zusammenfuehren(v2, cells, variante)
        pfad = OUT / f"predictions_v23{variante.lower()}{lauf_suffix}_{stempel}.jsonl"
        pfad.write_text("".join(json.dumps(preds[r], ensure_ascii=False) + "\n"
                                for r in preds), encoding="utf-8")
        varianten[variante] = {
            "bilanz": bilanz(records, preds),
            "felder": feld_bilanz(records, preds),
            "gepaart_zu_v2": gepaart(records, preds, v2_pred),
            "predictions_sha256": hashlib.sha256(pfad.read_bytes()).hexdigest(),
        }
        preds_teil = {rid: preds[rid] for rid in
                      (str(r["record_id"]) for r in records) if rid in preds}
        varianten[variante]["bilanz_teilmenge"] = bilanz(records, preds_teil)

    if zweit is not None:
        preds = zusammenfuehren(v2, cells, "C", zweit)
        pfad = OUT / f"predictions_v23c_{stempel}.jsonl"
        pfad.write_text("".join(json.dumps(preds[r], ensure_ascii=False) + "\n"
                                for r in preds), encoding="utf-8")
        varianten["C"] = {
            "bilanz": bilanz(records, preds),
            "felder": feld_bilanz(records, preds),
            "gepaart_zu_v2": gepaart(records, preds, v2_pred),
            "predictions_sha256": hashlib.sha256(pfad.read_bytes()).hexdigest(),
        }

    v2_teil = {rid: row for rid, row in v2_pred.items()
               if rid in {str(r["record_id"]) for r in records}}
    antworten = [r for r in protokoll if r.get("status") in ("ok", "kein_json")]
    ergebnis = {
        "zweck": "Adaptive Two-Pass Extraction (Experiment 9)",
        "hinweis": ("Pass 1 ist die unveraenderte V2-Prediction. Pass 2 extrahiert nur "
                    "fehlende bzw. deterministisch unplausible Felder mit Dokumentkontext; "
                    "keine Kandidatenliste, keine Evidence-Vetos. Gold, Matching, Scorer "
                    "und Test-Split unveraendert."),
        "selbsttest_faelle": faelle,
        "records": len(records),
        "dokumente": len(dokumente),
        "trocken": args.trocken,
        "lauf": args.lauf,
        "temperatur": temperatur,
        "modell": args.modell,
        "bilanz_v2_teilmenge": bilanz(records, v2_teil),
        "varianten": varianten,
        "kosten": {
            "modellaufrufe": len(antworten),
            "prompt_tokens": sum(r.get("prompt_tokens", 0) for r in protokoll),
            "completion_tokens": sum(r.get("completion_tokens", 0) for r in protokoll),
            "reasoning_tokens": sum(r.get("reasoning_tokens", 0) for r in protokoll),
            "sekunden": round(time.monotonic() - gestartet, 2),
            "sekunden_je_record": round((time.monotonic() - gestartet) / max(1, len(records)), 2),
            "prompt_zeichen_je_record": round(
                sum(len(p) for p in prompts.values()) / max(1, len(prompts)), 1),
        },
        "protokoll": protokoll,
    }
    suffix = "" if args.alle else f"_{stempel}"
    json_path = OUT / f"v23_two_pass{suffix}{lauf_suffix}.json"
    json_path.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("protokoll", "varianten")}, ensure_ascii=False, indent=1))
    for name, block in varianten.items():
        print(name, json.dumps({k: block["bilanz"][k]
                                for k in ("tp", "fp", "fn", "precision", "recall", "f1")},
                               ensure_ascii=False),
              "netto", block["gepaart_zu_v2"]["netto"])
    return 0


def records_by_id(records: Sequence[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {str(r["record_id"]): r for r in records}


async def laefe_wrapper(records, dokumente, v2, modell, trocken, antwort_datei,
                        temperatur, max_tokens):
    return await laufe(records, dokumente, v2, modell=modell, trocken=trocken,
                       antwort_datei=antwort_datei, temperatur=temperatur,
                       max_tokens=max_tokens)


if __name__ == "__main__":
    raise SystemExit(main())
