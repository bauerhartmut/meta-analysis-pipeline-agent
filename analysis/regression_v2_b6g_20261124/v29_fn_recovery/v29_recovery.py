"""Experiment 15: Automated FN Recovery (deterministisch, ohne Modell, ohne Gold).

Ziel: mehr korrekte Extraktionen erzeugen, ohne bereits korrekte Werte zu
zerstoeren. Der Pass liest ausschliesslich Zellen aus der bestehenden
Tabellenextraktion und uebernimmt nur, was strukturell eindeutig ist.

Zwei Quellen, identische Regeln:
  xml  - v25.XmlTabelle (colspan/rowspan aus dem JATS-XML, exakte Kopfpfade)
  md   - v4-Dokumentmodell (Markdown; Kopfzeilen ohne Spanngruppen)

Zwei Modi:
  fehlend  - fuellt nur Felder, fuer die die Baseline keinen Wert hat
             (V2-Werte bleiben unberuehrt, wie fuer Experiment 15 gefordert)
  konflikt - ersetzt einen vorhandenen Wert, wenn genau eine strukturell
             gebundene Zelle ihm widerspricht

Regeln fuer eine Zelle:
  * Arm: Spaltenkopf oder Zeilenbeschriftung,
  * Endpunkt: Ueberlappung mit dem Studienkontext (Spalte, Zeile, Caption),
  * Messgroesse: mean/sd/n/events im Kopf oder in der Zeile, keine
    Veraenderungs- und keine Vergleichsspalte (p, OR, CI),
  * Zeitpunkt: nennt die Tabelle mehrere, muss die Zelle den letzten
    berichteten Zeitpunkt selbst tragen (Kopf oder Zeile) - sonst Ablehnung,
  * Wert: woertlich aus der Zelle; die Gruppengroesse aus "n = X" im Kopf.

Uebernommen wird nur, wenn alle Kandidaten denselben Wert liefern.
Mehrdeutigkeit wird nicht erzwungen.

Aufruf:
    python .../v29_recovery.py --messen              # Kennzahlen, nichts schreiben
    python .../v29_recovery.py --modus fehlend       # anwenden + bewerten
    python .../v29_recovery.py --modus konflikt
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V23 = BASIS / "v23_twopass"
V22Q = BASIS / "v22q_tabellenbewusst"
V25 = BASIS / "v25_source_recovery"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V22Q, V23, V25):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v25  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions  # noqa: E402

BASELINE_PRED = V23 / "predictions_v23b_dev379.jsonl"
PRED_OUT = HIER / "predictions_v29.jsonl"
BELEGE = HIER / "belege_v29.jsonl"
ERGEBNIS = HIER / "v29_recovery.json"

GROESSE_KOPF = {
    "mean": re.compile(r"\bmeans?\b|average", re.I),
    "sd": re.compile(r"\bs\.?d\.?\b|standard deviation|\bse\b|standard error", re.I),
    "n": re.compile(r"\bn\s*=|number of|participants|patients|subjects", re.I),
    "events": re.compile(r"\bevents?\b|\bn\s*\(%\)", re.I),
}
AENDERUNG = re.compile(r"\b(change|changes|delta|difference|diff|adjusted)\b", re.I)
KEINE_MESSGROESSE = re.compile(
    r"\bp\s*val|\bp\s*[=<]|odds ratio|\bOR\b|\bRR\b|\bHR\b|95\s*%|\bCI\b"
    r"|^\s*(p|p value)\s*$", re.I)
ZEIT_MUSTER = re.compile(
    r"\b(baseline|pre|post|week|weeks|month|months|day|days|year|years|"
    r"follow[- ]?up)\b\s*(\d+)?", re.I)
EINHEIT_TAGE = {"day": 1, "days": 1, "week": 7, "weeks": 7,
                "month": 30, "months": 30, "year": 365, "years": 365}
ZAHL = re.compile(r"[-−]?\d+(?:[.,]\d+)?")
ZAHL_REIN = re.compile(r"^[-−]?\d+(?:[.,]\d+)?$")


# --------------------------------------------------------------- Zellwerte
def werte(text: str) -> List[float]:
    return [float(x) for x in
            ZAHL.findall((text or "").replace("−", "-").replace(",", "."))]


def zellwert(text: str, field: str) -> Optional[float]:
    """Der zur Feldart passende Zahlenwert einer Zelle, woertlich entnommen."""
    if not text or not ZAHL.search(text):
        return None
    if re.match(r"^\s*n\s*=", text, re.I) and not field.endswith("_group_size"):
        return None
    zahlen = werte(text)
    if not zahlen:
        return None
    if field.endswith("_mean"):
        return zahlen[0]
    if field.endswith("_standard_deviation"):
        return zahlen[1] if len(zahlen) > 1 else None
    if field.endswith("_group_size"):
        treffer = re.search(r"\bn\s*=\s*(\d+)", text, re.I)
        if treffer:
            return float(treffer.group(1))
        return zahlen[0] if float(zahlen[0]).is_integer() else None
    if field.endswith("_events"):
        return zahlen[0] if float(zahlen[0]).is_integer() else None
    return None


def zeitpunkt_tage(text: str) -> Optional[int]:
    lowered = (text or "").lower()
    if re.search(r"\bbaseline\b", lowered):
        return 0
    treffer = ZEIT_MUSTER.search(lowered)
    if not treffer:
        return None
    wort, zahl_ = treffer.group(1).lower(), treffer.group(2)
    if wort in EINHEIT_TAGE and zahl_:
        return EINHEIT_TAGE[wort] * int(zahl_)
    return None


# --------------------------------------------------------------- Tabellen
def tabellen_aus_v4(document: Any) -> List[Dict[str, Any]]:
    """Normierte Tabellen aus dem v4-Dokumentmodell (Markdown)."""
    aus: List[Dict[str, Any]] = []
    for index, tabelle in enumerate(getattr(document, "tables", [])):
        pfade = q.pfade_fuer_tabelle(tabelle)
        breite = max([len(r) for r in tabelle.rows] + [0])
        if not pfade or len(pfade) != breite:
            continue  # Spaltenzuordnung nicht vertrauenswuerdig
        aus.append({
            "index": index,
            "id": getattr(tabelle, "label", "") or "",
            "caption": tabelle.caption or "",
            "pfade": [" / ".join(dict.fromkeys(p)) for p in pfade],
            "zeilen": [[z.text for z in reihe] for reihe in tabelle.rows],
        })
    return aus


def tabellen_aus_xml(tabellen: List[v25.XmlTabelle]) -> List[Dict[str, Any]]:
    """Normierte Tabellen aus den JATS-XML-Tabellen (exakte Spans)."""
    aus: List[Dict[str, Any]] = []
    for index, tabelle in enumerate(tabellen, 1):
        if not tabelle.kopf or not tabelle.koerper:
            continue
        breite = max(len(z) for z in tabelle.koerper)
        aus.append({
            "index": index,
            "id": tabelle.label or "",
            "caption": tabelle.caption or "",
            "pfade": [tabelle.kopfpfad(s) for s in range(breite)],
            "zeilen": tabelle.koerper,
        })
    return aus


def zeilen_label(zeile: List[str], spalte: int) -> str:
    teile = [text for text in zeile[:max(1, spalte)]
             if text and not ZAHL_REIN.match(text.strip())]
    return " / ".join(dict.fromkeys(teile))


# --------------------------------------------------------------- Bindung
def binde(record: Dict[str, Any], tabellen: List[Dict[str, Any]], field: str,
          lexikon: q.ArmLexikon) -> List[Dict[str, Any]]:
    """Alle strukturell passenden Zellen fuer ein Feld."""
    arm = field.split("_")[0]
    art = ("mean" if field.endswith("_mean") else
           "sd" if field.endswith("_standard_deviation") else
           "n" if field.endswith("_group_size") else "events")
    terms = q.outcome_terms(record)
    noetig = q.erforderliche_ueberlappung(terms)

    kandidaten: List[Dict[str, Any]] = []
    for tabelle in tabellen:
        pfade, caption = tabelle["pfade"], tabelle["caption"]
        bekannt = [z for z in
                   ([zeitpunkt_tage(p) for p in pfade]
                    + [zeitpunkt_tage(z[0]) for z in tabelle["zeilen"] if z])
                   if z is not None]
        letzter = max(bekannt) if bekannt else None
        mehrere = len(set(bekannt)) > 1

        for zeilen_nr, zeile in enumerate(tabelle["zeilen"]):
            for spalte in range(min(len(pfade), len(zeile))):
                kopf = pfade[spalte]
                if not kopf or AENDERUNG.search(kopf) or KEINE_MESSGROESSE.search(kopf):
                    continue
                label = zeilen_label(zeile, spalte)
                if not label or AENDERUNG.search(label):
                    continue
                if not (lexikon.arms_of(kopf) == {arm}
                        or lexikon.arms_of(label) == {arm}):
                    continue
                if not (GROESSE_KOPF[art].search(kopf)
                        or GROESSE_KOPF[art].search(label)):
                    continue
                if q.zeilen_ueberlappung(record, terms,
                                         " ".join((kopf, caption, label))) < noetig:
                    continue
                zeit = zeitpunkt_tage(kopf)
                if zeit is None:
                    zeit = zeitpunkt_tage(label)
                if mehrere and (zeit is None or zeit != letzter):
                    continue  # Zelle nicht sicher datiert
                text = zeile[spalte]
                if art == "n":
                    treffer = re.search(r"\bn\s*=\s*(\d+)", kopf, re.I)
                    wert = float(treffer.group(1)) if treffer else None
                else:
                    wert = zellwert(text, field)
                if wert is None:
                    continue
                kandidaten.append({
                    "tabelle_index": tabelle["index"],
                    "zeile_index": zeilen_nr,
                    "spalte_index": spalte,
                    "tabelle": f"{tabelle['id']} {caption}".strip()[:200],
                    "zeilen_label": label[:160],
                    "spalten_kopf": kopf[:160],
                    "zelltext": (text or "")[:120],
                    "zeitpunkt_tage": zeit if zeit is not None else letzter,
                    "wert": wert,
                })
    return kandidaten


def einheitlich(kandidaten: List[Dict[str, Any]]) -> Optional[float]:
    if not kandidaten:
        return None
    werte_ = {round(k["wert"], 9) for k in kandidaten}
    return kandidaten[0]["wert"] if len(werte_) == 1 else None


# --------------------------------------------------------------- Ablauf
def lade_gold(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    return {str(r["record_id"]): {g.get("field"): float(g["value"])
                                  for g in ((r.get("gold") or {}).get("cells") or [])
                                  if g.get("value") is not None}
            for r in records}


def baue(records: List[Dict[str, Any]], baseline: Dict[str, Any],
         quelle: str) -> Tuple[Dict[str, Dict[str, float]], Dict[str, int],
                               List[Dict[str, Any]], Dict[str, Any]]:
    dokumente = t.dokumente_laden(records)
    neu: Dict[str, Dict[str, float]] = defaultdict(dict)
    belege: List[Dict[str, Any]] = []
    zaehler = Counter()
    mehrdeutig = Counter()
    for record in records:
        rid = str(record["record_id"])
        document = dokumente[str((record.get("document") or {}).get("id") or "")]
        if quelle == "md":
            tabellen = tabellen_aus_v4(document)
        else:
            tabellen = tabellen_aus_xml(v25.xml_laden(str(record["document"]["id"]))[0])
        # Das Armlexikon ist dokumentweit (Titel, Kontext) und haengt nicht an
        # der Tabellenquelle.
        lexikon = q.ArmLexikon(record, document)
        vor, _ = m._aufbereiten(m.vorhersage_zellen(baseline[rid]), "feld_arm")
        bekannt = {k[0]: w for k, w in vor}
        for field in t.anwendbar(record):
            kandidaten = binde(record, tabellen, field, lexikon)
            wert = einheitlich(kandidaten)
            if field in bekannt:
                zaehler["hat_wert"] += 1
                if wert is None or abs(wert - bekannt[field]) <= m.TOLERANZ:
                    continue
                zaehler["konflikt"] += 1
            else:
                zaehler["fehlt"] += 1
                if wert is None:
                    zaehler["keine_eindeutige_zelle"] += 1
                    continue
                zaehler["fuellbar"] += 1
            neu[rid][field] = wert
            if len(kandidaten) > 1:
                mehrdeutig[field] += 1
            belege.append({"record_id": rid, "field": field, "wert": wert,
                           "vorher": bekannt.get(field),
                           "kandidaten": len(kandidaten), **kandidaten[0]})
    return neu, dict(zaehler), belege, dict(mehrdeutig)


def wende_an(baseline: Dict[str, Any], neu: Dict[str, Dict[str, float]],
             modus: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    zeilen, nach = [], {}
    for rid, row in baseline.items():
        vor, _ = m._aufbereiten(m.vorhersage_zellen(row), "feld_arm")
        zellen = {k[0]: {"field": k[0], "arm": k[1], "value": w} for k, w in vor}
        for field, wert in (neu.get(rid) or {}).items():
            if field in zellen and modus != "konflikt":
                continue
            if field not in zellen and modus == "konflikt":
                continue
            zellen[field] = {"field": field, "arm": field.split("_")[0], "value": wert}
        zellen = list(zellen.values())
        zeilen.append({"record_id": rid, "model": f"v29_{modus}",
                       "predicted": {"cells": zellen}})
        nach[rid] = {"predicted": {"cells": zellen}}
    return zeilen, nach


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--messen", action="store_true")
    ap.add_argument("--quelle", choices=("xml", "md"), default="xml")
    ap.add_argument("--modus", choices=("fehlend", "konflikt"), default="fehlend")
    args = ap.parse_args()

    records = t.lade_records()
    ids = {str(r["record_id"]) for r in records}
    baseline = {rid: row for rid, row
                in merge_predictions(load_jsonl(BASELINE_PRED)).items() if rid in ids}
    gold = lade_gold(records)

    neu, zaehler, belege, mehrdeutig = baue(records, baseline, args.quelle)
    for b in belege:
        soll = gold.get(b["record_id"], {}).get(b["field"])
        b["im_gold"] = soll is not None
        b["korrekt"] = soll is not None and abs(soll - b["wert"]) <= m.TOLERANZ

    ergebnis: Dict[str, Any] = {"quelle": args.quelle, "zaehler": zaehler,
                                "mehrdeutige_felder": mehrdeutig,
                                "vorher": None, "modi": {}}
    vorher = m.bewerte(records, baseline, modus="feld_arm",
                       umfang="end_to_end", toleranz=m.TOLERANZ)
    ergebnis["vorher"] = {k: vorher[k] for k in ("tp", "fp", "fn", "f1")}

    for modus in ("fehlend", "konflikt"):
        zeilen, nach = wende_an(baseline, neu, modus)
        werte_ = m.bewerte(records, nach, modus="feld_arm",
                           umfang="end_to_end", toleranz=m.TOLERANZ)
        betroffen = [b for b in belege
                     if (b["vorher"] is None) == (modus == "fehlend")]
        ergebnis["modi"][modus] = {
            "aenderungen": len(betroffen),
            "richtig": sum(b["korrekt"] for b in betroffen),
            "falsch": sum(not b["korrekt"] for b in betroffen),
            "precision": round(sum(b["korrekt"] for b in betroffen) / len(betroffen), 4)
            if betroffen else None,
            "nachher": {k: werte_[k] for k in ("tp", "fp", "fn", "f1")},
        }

    if args.messen:
        print(json.dumps({k: ergebnis[k] for k in
                          ("quelle", "zaehler", "mehrdeutige_felder", "vorher", "modi")},
                         ensure_ascii=False, indent=1))
        return 0

    zeilen, _ = wende_an(baseline, neu, args.modus)
    PRED_OUT.write_text("\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n",
                        encoding="utf-8")
    BELEGE.write_text("\n".join(json.dumps(b, ensure_ascii=False) for b in belege) + "\n",
                      encoding="utf-8")
    ergebnis["modus"] = args.modus
    ERGEBNIS.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ergebnis["modi"][args.modus], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
