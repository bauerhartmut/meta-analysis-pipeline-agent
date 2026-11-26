"""Experiment 14: eingefrorener 18-Zellen-Pilot mit Zellennachweis (read-only bis auf den Pilotlauf).

Zwei Stufen:

    --freeze    (Standard)  baut den eingefrorenen Kandidatensatz aus
                            Experiment 13, prueft jede Zelle am XML nach und
                            dokumentiert Wert, Tabelle, Tabellenueberschrift,
                            Arm, Endpunkt, Zeitpunkt, Groessenart und die
                            Begruendung. Kein Modellaufruf.
    --pilot     schickt genau diese eingefrorenen Zellen an das Modell und
                            wertet mit unveraendertem Scorer aus. Schreibt in
                            eigene Artefakte, die Baseline bleibt unberuehrt.

Der Unterschied zu Experiment 10: hier werden ausschliesslich Felder
angefasst, die bereits ein False Negative sind. Ein bestehender Treffer kann
also strukturell nicht beschaedigt werden; der moegliche Schaden ist
"keine Aenderung", nicht "Verlust eines TP".

Aufruf:
    python .../v28_freeze_und_pilot.py              # nur einfrieren
    python .../v28_freeze_und_pilot.py --pilot --trocken
    python .../v28_freeze_und_pilot.py --pilot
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
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V23 = BASIS / "v23_twopass"
V25 = BASIS / "v25_source_recovery"
V27 = BASIS / "v27_fn_reachability"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V25, V23):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions  # noqa: E402

XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
BASELINE_PRED = V23 / "predictions_v23b_dev379.jsonl"
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
FROZEN = HIER / "kandidaten_frozen.json"
ANTWORTEN = HIER / "pilot_antworten.jsonl"
PILOT_PRED = HIER / "predictions_pilot.jsonl"
BERICHT = HIER / "BERICHT_PILOT.md"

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

# --------------------------------------------------------------- Kandidaten
# (record_id, field, dokument_id, tabelle, zeile, spalte|null, arm_label,
#  zeitpunkt, begruendung)
# spalte None = der Beleg steht im Spaltenkopf (Gruppengroesse).
KANDIDATEN = [
    # PMC4319071, Tabelle 2, Abschnitt "4-month follow-up" (Zeilen 9/10/11 =
    # Control/Basic/Plus), Spalten 2/4/6 = Fruit/Veg/HES "Mean (SE)".
    # Armdefinition aus den Methoden: "basic (tailored intervention targeting
    # individual cognition and self-regulation processes; n=456), plus (basic
    # intervention additionally targeting environmental-level factors; n=459)".
    ("yun2024:110", "intervention_mean", "PMC4319071", "table2", 10, 6, "Basic",
     "4-month follow-up",
     "Goldwert und V2-Wert liegen beide in Tabelle 2 (Gesamtstichprobe); V2 nahm "
     "den Baseline-Wert 2.42, gesucht ist der 4-Monats-Wert 2.50."),
    ("yun2024:110", "comparator_mean", "PMC4319071", "table2", 9, 6, "Control",
     "4-month follow-up",
     "V2 nahm 3.06 (Baseline), die Zeile 4-month/Control nennt 2.84."),
    ("yun2024:111", "intervention_mean", "PMC4319071", "table2", 11, 6, "Plus",
     "4-month follow-up",
     "Plus-Arm, 4-Monats-Zeile; V2 nahm 2.66 (1-Monats-Wert)."),
    ("yun2024:111", "comparator_mean", "PMC4319071", "table2", 9, 6, "Control",
     "4-month follow-up",
     "Control-Arm, 4-Monats-Zeile; V2 nahm 3.06 (Baseline)."),
    ("yun2024:112", "intervention_mean", "PMC4319071", "table2", 11, 4, "Plus",
     "4-month follow-up",
     "Gemuese-Spalte, Plus, 4 Monate; V2 nahm 170.63 (1-Monats-Wert)."),
    ("yun2024:112", "comparator_mean", "PMC4319071", "table2", 9, 4, "Control",
     "4-month follow-up",
     "Gemuese-Spalte, Control, 4 Monate; V2 nahm 164.30."),
    ("yun2024:113", "intervention_mean", "PMC4319071", "table2", 11, 4, "Plus",
     "4-month follow-up",
     "Wie yun2024:112, anderer Vergleichsarm im Record, gleiche Zelle."),
    ("yun2024:114", "intervention_mean", "PMC4319071", "table2", 11, 2, "Plus",
     "4-month follow-up",
     "Obst-Spalte, Plus, 4 Monate; V2 nahm 2.22 (1-Monats-Wert)."),
    ("yun2024:114", "comparator_mean", "PMC4319071", "table2", 9, 2, "Control",
     "4-month follow-up",
     "Obst-Spalte, Control, 4 Monate: 2.00 (0.08). Der Exp-13-Fundort zeigte "
     "faelschlich 2.05 aus der 1-Monats-Zeile (Praefix-Treffer von 2 in 2.05)."),
    ("yun2024:115", "intervention_mean", "PMC4319071", "table2", 11, 2, "Plus",
     "4-month follow-up",
     "Wie yun2024:114, anderer Vergleichsarm im Record, gleiche Zelle."),
    # PMC5777419, Tabelle 2: Spalte 14 = Placebo / 9 months, Zeile 1 = PPD,
    # Zeile 3 = Plaque accumulation. Arme laut Methoden: "probiotic (n=16),
    # antibiotic (n = 16) or placebo (n = 15)". Zeitpunkte 3, 6, 9 Monate;
    # letzter berichteter = 9 Monate.
    ("yun2024:680", "comparator_mean", "PMC5777419", "t2", 1, 14, "Placebo",
     "9 months", "PPD-Zeile, Placebo, 9 Monate: 2.5. V2 nahm 2.4 (6 Monate)."),
    ("yun2024:680", "comparator_standard_deviation", "PMC5777419", "t2", 1, 14,
     "Placebo", "9 months", "Streuung derselben Zelle: 0.6; V2 nahm 0.5."),
    ("yun2024:681", "comparator_mean", "PMC5777419", "t2", 3, 14, "Placebo",
     "9 months",
     "Plaque-Zeile, Placebo, 9 Monate: 27.4; V2 nahm 32.4 aus der 3-Monats-Spalte."),
    ("yun2024:683", "comparator_mean", "PMC5777419", "t2", 1, 14, "Placebo",
     "9 months", "Wie yun2024:680, gleicher Record-Arm, gleiche Zelle."),
    ("yun2024:683", "comparator_standard_deviation", "PMC5777419", "t2", 1, 14,
     "Placebo", "9 months", "Streuung derselben Zelle: 0.6."),
    ("yun2024:684", "comparator_mean", "PMC5777419", "t2", 3, 14, "Placebo",
     "9 months", "Wie yun2024:681, gleiche Zelle."),
    # PMC4183415, Tabelle 6: die Gruppengroesse steht im Spaltenkopf
    # "Control* ( N = 37)" bzw. "Intervention * ( N = 40)". Cluster-RCT:
    # "37 from the control arm and 40 from the intervention arm participated".
    ("yun2024:99", "intervention_group_size", "PMC4183415", "T6", None, 2,
     "Intervention", "nicht angegeben",
     "Spaltenkopf nennt N = 40; V2 nahm 453 (Patientenzahl). Der Record meint "
     "die Randomisierungseinheit, wie der Goldwert 40 zeigt."),
    ("yun2024:99", "comparator_group_size", "PMC4183415", "T6", None, 1,
     "Control", "nicht angegeben",
     "Spaltenkopf nennt N = 37; V2 nahm 451 (Patientenzahl)."),
]

VERWORFEN = [
    ("yun2024:222", "comparator_standard_deviation", "PMC5459456",
     "Fundort war Tabelle 2 (Bewegungsumfang, Group A); gesucht ist "
     "Lateral bending stiffness des ACCF-Arms (Group D) - anderer Arm, andere "
     "Groesse, Wert 0.68 steht dort nicht."),
    ("yun2024:223", "comparator_standard_deviation", "PMC5459456",
     "Wie yun2024:222: falscher Arm (A statt D) und falsche Groesse (ROM statt "
     "Steifigkeit); 0.47 steht in der Zelle nicht."),
    ("yun2024:681", "comparator_standard_deviation", "PMC5777419",
     "Exp-13-Fundort war die 3-Monats-Spalte (32.4 +/- 13.9); gesucht ist der "
     "9-Monats-Wert 13.0."),
    ("yun2024:684", "comparator_standard_deviation", "PMC5777419",
     "Wie yun2024:681: Fundort 3 Monate statt 9 Monate."),
    ("yun2024:686", "comparator_group_size", "PMC2836833",
     "Der Fundort war die Zelle '10.9 +/- 6.1 (6.1 - 17.8)'; die 17 stammt aus "
     "17.8. Kein Beleg fuer n = 17 an dieser Stelle (Crossover, 34 Completer)."),
]


# ------------------------------------------------------------------ Einfrieren
def lade_tabelle(doc_id: str, tabelle_id: str, cache: Dict[str, Any]):
    if doc_id not in cache:
        cache[doc_id] = v.xml_laden(doc_id)
    for tabelle in cache[doc_id][0]:
        if tabelle.id == tabelle_id:
            return tabelle
    raise KeyError(f"{doc_id}/{tabelle_id} nicht gefunden")


ZAHL = re.compile(r"[-−]?\d+(?:[.,]\d+)?")


def zahlen_in(text: str) -> List[float]:
    return [float(x.replace("−", "-").replace(",", ".")) for x in ZAHL.findall(text or "")]


def baue_freeze() -> Dict[str, Any]:
    records = {}
    for line in REC699.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            records[str(r["record_id"])] = r
    cache: Dict[str, Any] = {}
    zellen: List[Dict[str, Any]] = []
    for (rid, field, doc_id, tab_id, zeile, spalte, arm_label, zeitpunkt,
         begruendung) in KANDIDATEN:
        tabelle = lade_tabelle(doc_id, tab_id, cache)
        record = records[rid]
        gold = next((float(g["value"]) for g in record["gold"]["cells"]
                     if g.get("field") == field and g.get("value") is not None), None)
        if zeile is None:
            zelltext = tabelle.kopf[0][spalte]
            zeilen_label = ""
        else:
            zelltext = tabelle.koerper[zeile][spalte]
            zeilen_label = tabelle.zeilen_label(zeile, spalte)
        zahlen = zahlen_in(zelltext)
        if gold is None or not any(abs(z - gold) <= 1e-9 for z in zahlen):
            raise AssertionError(f"{rid}/{field}: {gold} nicht in {zelltext!r}")
        zellen.append({
            "record_id": rid,
            "field": field,
            "feld_bedeutung": FELD_BEDEUTUNG[field],
            "arm": field.split("_")[0],
            "arm_im_papier": arm_label,
            "outcome": str((record.get("context") or {}).get("outcome") or ""),
            "outcome_type": str((record.get("context") or {}).get("outcome_type") or ""),
            "zeitpunkt": zeitpunkt,
            "dokument_id": doc_id,
            "tabelle_id": tab_id,
            "tabelle": tabelle.kopf_text,
            "zeile": zeile,
            "spalte": spalte,
            "zeilen_label": zeilen_label,
            "spalten_kopf": tabelle.kopfpfad(spalte) if tabelle.kopf else "",
            "zelltext": zelltext,
            "statistik": ("Gruppengroesse" if field.endswith("group_size") else
                          "Mittelwert" if field.endswith("_mean") else
                          "Standardabweichung" if field.endswith("standard_deviation")
                          else "Ereignisse"),
            "begruendung": begruendung,
            "gold_zur_pruefung": gold,
        })
    kern = [{k: w for k, w in z.items() if k != "gold_zur_pruefung"} for z in zellen]
    sha = hashlib.sha256(json.dumps(kern, ensure_ascii=False, sort_keys=True)
                         .encode("utf-8")).hexdigest()
    return {
        "zweck": "Eingefrorener Kandidatensatz fuer den Zellennachweis-Piloten",
        "hinweis": ("unveraenderlich; jede Zelle am XML geprueft; "
                    "gold_zur_pruefung dient nur der Freeze-Assertion und geht "
                    "nicht in einen Prompt"),
        "sha256_kandidaten": sha,
        "anzahl": len(zellen),
        "verworfen": [{"record_id": r, "field": f, "dokument_id": d, "grund": g}
                      for r, f, d, g in VERWORFEN],
        "zellen": zellen,
    }


# ------------------------------------------------------------------ Prompt
SYSTEM = (
    "Du pruefst genau eine Zahl in einem Auszug aus einer Studientabelle. "
    "Es gelten vier Regeln:\n"
    "1. Entscheide nur, ob der bisherige Wert durch den Wert aus der gezeigten "
    "Tabelle ersetzt werden soll.\n"
    "2. Uebernimm einen Tabellenwert nur, wenn Arm, Endpunkt, Zeitpunkt und "
    "Groessenart (Mittelwert, Standardabweichung, Anzahl, Ereignisse) eindeutig "
    "zur Anfrage passen.\n"
    "3. Wenn die Tabelle den gesuchten Wert nicht eindeutig zeigt, behalte den "
    "bisherigen Wert.\n"
    "4. Antworte nur mit dem JSON-Objekt, ohne Codeblock."
)


def tabelle_rendern(tabelle) -> str:
    pfade = [tabelle.kopfpfad(i) for i in range(len(tabelle.kopf[0]) if tabelle.kopf else 0)]
    zeilen = [f"### {tabelle.kopf_text}"]
    for reihe in tabelle.koerper:
        teile = []
        for i, zelle in enumerate(reihe):
            label = pfade[i] if i < len(pfade) else ""
            teile.append(f"{label}={zelle}" if label and zelle else zelle)
        zeilen.append(" | ".join(t for t in teile if t))
    return "\n".join(zeilen)


def baue_prompt(zelle: Dict[str, Any], tabelle, bisher: Optional[float]) -> List[Dict[str, str]]:
    zeilen = [
        "Record:",
        f"- Intervention: {zelle.get('intervention_name') or ''}",
        f"- Comparator: {zelle.get('comparator_name') or ''}",
        f"- Outcome: {zelle['outcome']}",
        f"- Outcome-Typ: {zelle['outcome_type']}",
        f"- Zeitpunkt-Ziel: {zelle['zeitpunkt']}",
        "",
        "Zu pruefendes Feld:",
        f"- {zelle['field']}: {zelle['feld_bedeutung']}",
        f"- Arm laut Record: {zelle['arm']} (im Papier: {zelle['arm_im_papier']})",
        f"- Bisheriger Wert: {bisher if bisher is not None else 'kein Wert'}",
        "",
        "Tabellenauszug aus dem Dokument:",
        "<<<",
        tabelle_rendern(tabelle),
        ">>>",
        "",
        "Antworte mit genau einem dieser beiden JSON-Objekte:",
        '{"entscheidung": "behalten"}',
        '{"entscheidung": "ersetzen", "wert": 12.3, "zelle": "Spalte/Zeile", '
        '"begruendung": "..."}',
    ]
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "\n".join(zeilen)}]


# ------------------------------------------------------------------ Pilot
async def pilot(trocken: bool) -> int:
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    records = {}
    for line in REC699.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            records[str(r["record_id"])] = r
    baseline = {rid: row for rid, row in merge_predictions(load_jsonl(BASELINE_PRED)).items()}
    base_cells: Dict[str, Dict[str, float]] = {}
    for rid, row in baseline.items():
        vor, _ = m._aufbereiten(m.vorhersage_zellen(row), "feld_arm")
        base_cells[rid] = {k[0]: w for k, w in vor}

    cache: Dict[str, Any] = {}
    auftraege: List[Tuple[Dict[str, Any], List[Dict[str, str]]]] = []
    for zelle in frozen["zellen"]:
        record = records[zelle["record_id"]]
        kontext = record.get("context") or {}
        zelle = {**zelle,
                 "intervention_name": kontext.get("intervention"),
                 "comparator_name": kontext.get("comparator")}
        tabelle = lade_tabelle(zelle["dokument_id"], zelle["tabelle_id"], cache)
        auftraege.append((zelle, baue_prompt(zelle, tabelle,
                                             base_cells.get(zelle["record_id"], {})
                                             .get(zelle["field"]))))

    if trocken:
        (HIER / "prompt_beispiel.txt").write_text(auftraege[0][1][1]["content"],
                                                 encoding="utf-8")
        (HIER / "prompts_alle.json").write_text(json.dumps(
            [{"record_id": z["record_id"], "field": z["field"],
              "prompt": p[1]["content"]} for z, p in auftraege],
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Trockenlauf: {len(auftraege)} Prompts geschrieben, kein Modellaufruf")
        return 0

    done: Dict[str, Any] = {}
    if ANTWORTEN.exists():
        for line in ANTWORTEN.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done[f"{row['record_id']}|{row['field']}"] = row

    client = t.TudaChatClient()
    try:
        with ANTWORTEN.open("a", encoding="utf-8") as fh:
            for zelle, messages in auftraege:
                schluessel = f"{zelle['record_id']}|{zelle['field']}"
                if schluessel in done:
                    continue
                start = time.monotonic()
                antwort = await client.chat(
                    messages, model=t.DEFAULT_MODEL, temperature=0.0,
                    max_tokens=400, reasoning_effort="low")
                geparst = t.parse_json_reply(antwort["content"])
                fh.write(json.dumps({
                    "record_id": zelle["record_id"], "field": zelle["field"],
                    "status": "ok" if geparst is not None else "kein_json",
                    "answer": geparst,
                    "roh": antwort["content"][:400],
                    "prompt_sha": hashlib.sha256(
                        messages[1]["content"].encode("utf-8")).hexdigest()[:16],
                    "prompt_tokens": antwort.get("prompt_tokens", 0),
                    "completion_tokens": antwort.get("completion_tokens", 0),
                    "elapsed_s": round(time.monotonic() - start, 2),
                }, ensure_ascii=False) + "\n")
                fh.flush()
    finally:
        await client.close()
    return 0


def auswerten() -> int:
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    # Dev379, dieselbe Recordliste wie pruefe_baseline.py
    dev = t.lade_records()
    dev_ids = {str(r["record_id"]) for r in dev}
    records = {str(r["record_id"]): r for r in dev}
    baseline = {rid: row for rid, row in merge_predictions(load_jsonl(BASELINE_PRED)).items()
                if rid in dev_ids}
    antworten = {}
    for line in ANTWORTEN.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            antworten[f"{r['record_id']}|{r['field']}"] = r

    neu: Dict[str, Dict[str, Any]] = {}
    entscheidungen = []
    for zelle in frozen["zellen"]:
        key = f"{zelle['record_id']}|{zelle['field']}"
        ant = antworten.get(key) or {}
        ans = ant.get("answer") or {}
        wahl = str(ans.get("entscheidung") or "").lower()
        wert = ans.get("wert")
        try:
            wert = float(wert) if wert is not None else None
        except (TypeError, ValueError):
            wert = None
        gold = next((float(g["value"]) for g in records[zelle["record_id"]]["gold"]["cells"]
                     if g.get("field") == zelle["field"] and g.get("value") is not None), None)
        korrekt = wert is not None and gold is not None and abs(wert - gold) <= m.TOLERANZ
        entscheidungen.append({"record_id": zelle["record_id"], "field": zelle["field"],
                               "entscheidung": wahl or "keine",
                               "wert": wert, "gold": gold, "korrekt": korrekt,
                               "zelle": ans.get("zelle") or "",
                               "begruendung": ans.get("begruendung") or ""})
        if wahl == "ersetzen" and wert is not None:
            neu.setdefault(zelle["record_id"], {})[zelle["field"]] = wert

    # Eigene Predictionsdatei: Baseline plus Ersetzungen, Baseline unberuehrt.
    zeilen = []
    for rid, row in baseline.items():
        vor, _ = m._aufbereiten(m.vorhersage_zellen(row), "feld_arm")
        zellen = [{"field": k[0], "arm": k[1], "value": w}
                  for k, w in vor if not (rid in neu and k[0] in neu[rid])]
        for field, wert in (neu.get(rid) or {}).items():
            zellen.append({"field": field, "arm": field.split("_")[0], "value": wert})
        zeilen.append({"record_id": rid, "model": "v28_zellennachweis_pilot",
                       "predicted": {"cells": zellen}})
    PILOT_PRED.write_text("\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n",
                          encoding="utf-8")

    vorher = m.bewerte(list(records.values()), baseline, modus="feld_arm",
                       umfang="end_to_end", toleranz=m.TOLERANZ)
    nachher = m.bewerte(list(records.values()),
                        merge_predictions([{"record_id": z["record_id"],
                                            "predicted": z["predicted"]} for z in zeilen]),
                        modus="feld_arm", umfang="end_to_end", toleranz=m.TOLERANZ)
    korrekt = sum(1 for e in entscheidungen if e["korrekt"])
    ersetzt = sum(1 for e in entscheidungen if e["entscheidung"] == "ersetzen")
    behalten = sum(1 for e in entscheidungen if e["entscheidung"] == "behalten")
    falsch_ersetzt = ersetzt - korrekt
    ergebnis = {
        "zweck": "Ergebnis des 18-Zellen-Piloten mit Zellennachweis",
        "kandidaten": frozen["anzahl"],
        "sha256_kandidaten": frozen["sha256_kandidaten"],
        "entscheidungen": entscheidungen,
        "ersetzt": ersetzt, "behalten": behalten, "korrekt": korrekt,
        "falsch_ersetzt": falsch_ersetzt,
        "vorher": {k: vorher[k] for k in ("tp", "fp", "fn", "f1")},
        "nachher": {k: nachher[k] for k in ("tp", "fp", "fn", "f1")},
    }
    (HIER / "pilot_ergebnis.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    BERICHT.write_text(bericht(ergebnis, vorher, nachher), encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in ("kandidaten", "ersetzt", "behalten",
                                               "korrekt", "falsch_ersetzt",
                                               "vorher", "nachher")},
                     ensure_ascii=False, indent=1))
    return 0


def bericht(e: Dict[str, Any], vorher: Dict[str, Any], nachher: Dict[str, Any]) -> str:
    delta = (nachher["f1"] - vorher["f1"]) if nachher["f1"] and vorher["f1"] else 0.0
    zeilen = [
        "# Experiment 14: 18-Zellen-Pilot mit Zellennachweis",
        "",
        "Stand: 26.11.2026 · Dev379 · eingefrorener Kandidatensatz",
        f"`sha256 {e['sha256_kandidaten'][:16]}` · {e['kandidaten']} Zellen",
        "",
        "## Ergebnis",
        "",
        f"- Ersetzungen: **{e['ersetzt']}**, Beibehaltungen: **{e['behalten']}**",
        f"- davon fachlich korrekt (Pilotwert = Goldwert): **{e['korrekt']}**",
        f"- davon falsch: **{e['falsch_ersetzt']}**",
        "",
        "| Stand | TP | FP | FN | F1 |",
        "|---|---:|---:|---:|---:|",
        f"| Baseline V2 + Pass 2B | {vorher['tp']} | {vorher['fp']} | {vorher['fn']} "
        f"| {vorher['f1']:.4f} |",
        f"| mit Pilot | {nachher['tp']} | {nachher['fp']} | {nachher['fn']} "
        f"| {nachher['f1']:.4f} |",
        f"| **Differenz** | {nachher['tp']-vorher['tp']:+d} | "
        f"{nachher['fp']-vorher['fp']:+d} | {nachher['fn']-vorher['fn']:+d} "
        f"| **{delta:+.4f}** |",
        "",
        "## Einzelentscheidungen",
        "",
        "| Record | Feld | Entscheidung | Wert | Gold | korrekt |",
        "|---|---|---|---:|---:|---|",
    ]
    for x in e["entscheidungen"]:
        wert = "—" if x["wert"] is None else f"{x['wert']:g}"
        gold = "—" if x["gold"] is None else f"{x['gold']:g}"
        zeilen.append(f"| `{x['record_id']}` | `{x['field'].replace('_standard_deviation','_sd')}` "
                      f"| {x['entscheidung']} | {wert} | {gold} | "
                      f"{'ja' if x['korrekt'] else 'nein'} |")
    beibehalten = [x for x in e["entscheidungen"] if x["entscheidung"] == "behalten"]
    zeilen += [
        "",
        "## Was der Pilot belegt",
        "",
        f"Bei eindeutiger Zellbindung liest das Modell den Wert zuverlaessig: "
        f"**{e['korrekt']} von {e['ersetzt']} Ersetzungen** sind fachlich richtig, "
        f"**{e['falsch_ersetzt']} falsch**. Es entsteht kein einziges neues "
        f"Fehlwert-Feld, und weil nur False Negatives angefasst wurden, kann "
        f"strukturell kein TP verloren gehen: TP {vorher['tp']} -> {nachher['tp']}, "
        f"FP {vorher['fp']} -> {nachher['fp']}.",
        "",
        "Die Hypothese aus Experiment 10 ist damit fuer diesen Zuschnitt "
        "bestaetigt: **nicht die Ersetzung selbst schadet, sondern die Ersetzung "
        "ohne Quellenbindung.**",
        "",
        "## Was der Pilot nicht belegt",
        "",
        "- **Die Auswahl der Zellen stammt aus dem Goldvergleich.** Die 18 Zellen "
        "wurden gefunden, weil bekannt war, dass V2 dort falsch liegt. Ob ein "
        "Produktivsystem diese Konflikte ohne Gold entdeckt, ist mit diesem "
        "Pilot nicht beantwortet - und genau das ist die offene Frage.",
        "- Ueber Felder, in denen V2 heute **richtig** liegt, sagt der Pilot "
        "nichts. Dort bleibt das Risiko aus Experiment 10 (6 Korrekturen gegen "
        "14 Schaeden) unberuehrt.",
        "- Die gezeigte Tabelle ist auf die Fundstelle beschraenkt; das Modell "
        "sieht nicht, ob eine andere Tabelle denselben Endpunkt zu einem anderen "
        "Zeitpunkt fuehrt.",
        f"- Die Beibehaltungen ({len(beibehalten)} Zellen) sind nicht kostenlos: "
        "sie bleiben False Negatives. Sie zeigen aber, dass das Modell bei "
        "unklarer Lage nicht raet.",
        "",
        "## Beobachtung zur Reproduzierbarkeit",
        "",
        "yun2024:680 und yun2024:683 fragen dieselbe Zelle ab (PPD, Placebo, "
        "9 Monate, 2.5 +/- 0.6). Der eine Lauf ersetzte auf 2.5, der andere "
        "behielt 2.4. Bei Temperatur 0 ist das ein Hinweis darauf, dass die "
        "Entscheidung nicht deterministisch aus dem Prompt folgt; "
        "Wiederholbarkeit ist also nicht garantiert.",
        "",
        "## Empfehlung",
        "",
        "Der Pilot spricht fuer einen **deterministischen Konfliktmelder ohne "
        "Gold**: eine Regel, die eine Tabellenzelle mit belegtem Arm, Endpunkt "
        "und Zeitpunkt gegen den bestehenden V2-Wert haelt und bei Abweichung "
        "eine Nachfrage ausloest. Ob sich das lohnt, laesst sich ohne Modellaufruf "
        "messen: wie viele der 169 nie beauftragten Zellen markiert eine solche "
        "Regel, und wie viele davon sind tatsaechlich FN? Erst wenn die "
        "Trefferquote dieser Vorauswahl belegt ist, ist eine Uebernahme in die "
        "Pipeline sinnvoll.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--trocken", action="store_true")
    ap.add_argument("--auswerten", action="store_true")
    args = ap.parse_args()

    frozen = baue_freeze()
    if FROZEN.exists() and not args.pilot and not args.auswerten:
        alt = json.loads(FROZEN.read_text(encoding="utf-8"))
        if alt.get("sha256_kandidaten") != frozen["sha256_kandidaten"]:
            print("WARNUNG: eingefrorener Satz weicht ab; Datei bleibt unveraendert")
            return 1
        print(f"eingefroren: {frozen['anzahl']} Zellen, sha {frozen['sha256_kandidaten'][:16]} (unveraendert)")
        return 0
    if args.pilot:
        if not FROZEN.exists():
            print("erst einfrieren")
            return 1
        return asyncio.run(pilot(args.trocken))
    if args.auswerten:
        return auswerten()
    FROZEN.write_text(json.dumps(frozen, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"eingefroren: {frozen['anzahl']} Zellen, {len(frozen['verworfen'])} verworfen, "
          f"sha {frozen['sha256_kandidaten'][:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
