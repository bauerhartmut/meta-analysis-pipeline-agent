"""Experiment 17: F1 ueber 0,80 - Baseline sichern, Filter, Kandidaten, Coverage.

Vier offline Phasen, kein Modellaufruf, kein Netz:

  1  Baseline einfrieren: SHA256 der Eingaben, Kennzahlen exakt reproduzieren,
     die Differenz 273 (Scorer) gegen 280 (Feldzaehlung) aufklaeren.
  2  V2.1-Outcome-Filter auf die vollstaendige Baseline anwenden, jede
     entfernte Zelle protokollieren, vorher/nachher messen.
  3  Diagnosefehler in `v23_bericht.im_text` ist behoben; die 169 nie
     beauftragten FN werden neu bewertet und goldfrei klassifiziert
     (A gebundene Alternative, B Zeitpunkt offen, C Niveau/Change,
     D Arm, E kein Beleg). Kandidatenliste mit SHA256 einfrieren.
  4  Coverage-Pass offline: Kandidatenrecall, eindeutige deterministische
     Ersetzung, Ranking-Top-1 und Orakel-Obergrenze messen. Keine
     Modellaufrufe; die Entscheidungsschicht bleibt offen.

Regeln: Gold, Scorer, Baseline und alle bestehenden Ergebnisdateien bleiben
unveraendert. Jede Ausgabe landet neu in diesem Verzeichnis. Gold wird erst
nach dem Einfrieren zur Bewertung gelesen, nie zur Auswahl.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e17_exp17.py
    PYTHONIOENCODING=utf-8 python .../e17_exp17.py --phase 2
"""

from __future__ import annotations

import argparse
import hashlib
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
V27 = BASIS / "v27_fn_reachability"
V29 = BASIS / "v29_fn_recovery"

for pfad in (REPO, REPO / "public_benchmark", REPO / "public_benchmark/extended_benchmark",
             BENCH, V22Q, V23, V25, V27, V29):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402
import v23_bericht as b  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v25  # noqa: E402
import v29_recovery as v29  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions, score_cells  # noqa: E402
from yun_full.validator import outcome_filter_minimal  # noqa: E402

BASELINE_PRED = V23 / "predictions_v23b_dev379.jsonl"
V2_PRED = BENCH / "predictions_nachzug_20261122.jsonl"
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
SCORER = REPO / "research_agent/harness_v3/evaluation.py"
METRIKEN = BENCH / "metriken_20261121.py"
VALIDATOR = REPO / "public_benchmark/extended_benchmark/yun_full/validator.py"

FROZEN = HIER / "kandidaten_e17_frozen.json"
BEWERTUNG = HIER / "kandidaten_e17_bewertung.jsonl"
FILTER_PRED = HIER / "predictions_e17_filter.jsonl"
COVERAGE_PRED = HIER / "predictions_e17_coverage.jsonl"
KOMBI_PRED = HIER / "predictions_e17_kombi.jsonl"

FELD_ARM = ("intervention", "comparator")


# ------------------------------------------------------------------ Helfer
def sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def json_sha(obj: Any) -> str:
    roh = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def lade_baseline(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    ids = {str(r["record_id"]) for r in records}
    return {rid: row for rid, row
            in merge_predictions(load_jsonl(BASELINE_PRED)).items() if rid in ids}


def zellen(row: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not row:
        return []
    return list(((row.get("predicted") or {}).get("cells")) or [])


def bilanz(preds: Dict[str, Dict[str, Any]], records: List[Dict[str, Any]]) -> Dict[str, Any]:
    e2e = score_cells(records, preds)["end_to_end"]
    return {k: e2e[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}


def gold_werte(record: Dict[str, Any]) -> Dict[Tuple[str, str], float]:
    aus: Dict[Tuple[str, str], float] = {}
    for zelle in m.gold_zellen(record):
        wert = m.zahl(zelle.get("value"))
        if wert is None:
            continue
        feld = str(zelle.get("field") or "")
        arm = str(zelle.get("arm") or feld.split("_")[0])
        aus[(feld, arm)] = float(wert)
    return aus


def markdown_texte(records: List[Dict[str, Any]]) -> Dict[str, str]:
    aus: Dict[str, str] = {}
    for record in records:
        meta = record.get("document") or {}
        doc_id = str(meta.get("id") or "")
        if doc_id in aus:
            continue
        pfad = Path(str(meta.get("path") or ""))
        aus[doc_id] = pfad.read_text(encoding="utf-8", errors="replace") if pfad.exists() else ""
    return aus


# ------------------------------------------------------------- Phase 1
def phase1(records: List[Dict[str, Any]], baseline: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    print("== Phase 1: Baseline einfrieren ==")
    dateien = {
        "baseline_predictions": BASELINE_PRED,
        "v2_predictions": V2_PRED,
        "records": RECORDS_FILE,
        "scorer": SCORER,
        "metriken": METRIKEN,
        "validator": VALIDATOR,
        "v23_two_pass": V23 / "v23_two_pass.py",
    }
    hashes = {name: sha256(pfad) for name, pfad in dateien.items()}

    ist = bilanz(baseline, records)
    soll = {"tp": 1127, "fp": 273, "fn": 344}
    for key, wert in soll.items():
        if ist[key] != wert:
            raise SystemExit(f"Baseline weicht ab: {key}={ist[key]} statt {wert}")

    goldzellen = 0
    vorhersagezellen = 0
    ohne_gold_zellen = 0
    ohne_gold_records = 0
    for record in records:
        rid = str(record["record_id"])
        gold = [c for c in m.gold_zellen(record) if m.zahl(c.get("value")) is not None]
        zahlen = [c for c in zellen(baseline.get(rid)) if m.zahl(c.get("value")) is not None]
        goldzellen += len(gold)
        vorhersagezellen += len(zahlen)
        if not gold:
            ohne_gold_records += 1
            ohne_gold_zellen += len(zahlen)

    ergebnis = {
        "phase": 1,
        "records": len(records),
        "hashes": hashes,
        "kennzahlen": ist,
        "goldzellen": goldzellen,
        "vorhersagezellen": vorhersagezellen,
        "fp_scorer": ist["fp"],
        "fp_feldzaehlung": ist["fp"] + ohne_gold_zellen,
        "records_ohne_bewertbares_gold": ohne_gold_records,
        "zellen_in_diesen_records": ohne_gold_zellen,
        "erklaerung_fp_differenz": (
            f"Der Scorer zaehlt {ohne_gold_zellen} Vorhersagezellen aus "
            f"{ohne_gold_records} Records ohne bewertbares Gold separat "
            "(zellen_ohne_gold) und nicht als FP. Die Feldzaehlung ueber alle "
            "Records ergibt daher 280 statt 273; die Differenz ist kein Rundungsfehler."
        ),
        "baseline_sha256": hashes["baseline_predictions"],
    }
    (HIER / "e17_baseline_freeze.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  TP/FP/FN {ist['tp']}/{ist['fp']}/{ist['fn']}  F1 {ist['f1']:.4f}")
    print(f"  FP-Differenz: {ohne_gold_zellen} Zellen in {ohne_gold_records} goldfreien Records")
    return ergebnis


# ------------------------------------------------------------- Phase 2
def phase2(records: List[Dict[str, Any]], baseline: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    print("== Phase 2: Outcome-Filter auf vollstaendiger Baseline ==")
    nach: Dict[str, Dict[str, Any]] = {}
    log: List[Dict[str, Any]] = []
    for record in records:
        rid = str(record["record_id"])
        gold = gold_werte(record)
        zellen_vor: List[Dict[str, Any]] = []
        for zelle in zellen(baseline.get(rid)):
            wert = m.zahl(zelle.get("value"))
            if wert is None:
                continue
            feld = str(zelle.get("field") or "")
            arm = str(zelle.get("arm") or feld.split("_")[0])
            zellen_vor.append({"field": feld, "arm": arm, "value": float(wert)})
        behalten, entfernt = outcome_filter_minimal(record, zellen_vor)
        for zelle in entfernt:
            key = (zelle["field"], zelle["arm"])
            soll = gold.get(key)
            log.append({
                "record_id": rid,
                "field": zelle["field"],
                "arm": zelle["arm"],
                "wert": zelle["value"],
                "outcome_type": str(((record.get("context") or {}).get("outcome_type")) or ""),
                "war_tp": bool(soll is not None and abs(soll - zelle["value"]) <= m.TOLERANZ),
                "gold": soll,
            })
        row = {"record_id": rid, "model": "e17_filter", "predicted": {"cells": behalten}}
        nach[rid] = row
        with FILTER_PRED.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    vorher = bilanz(baseline, records)
    nachher = bilanz(nach, records)
    ergebnis = {
        "phase": 2,
        "entfernt": len(log),
        "entfernt_tp": sum(1 for z in log if z["war_tp"]),
        "entfernt_fp": sum(1 for z in log if not z["war_tp"]),
        "records_betroffen": len({z["record_id"] for z in log}),
        "vorher": vorher,
        "nachher": nachher,
        "delta": {k: round(nachher[k] - vorher[k], 6)
                  for k in ("tp", "fp", "fn", "precision", "recall", "f1")},
        "tor": "PASS" if (nachher["tp"] == vorher["tp"] and nachher["f1"] > vorher["f1"]) else "FAIL",
        "log": str(HIER / "e17_filter_log.jsonl"),
        "predictions": str(FILTER_PRED),
    }
    with (HIER / "e17_filter_log.jsonl").open("w", encoding="utf-8") as fh:
        for zeile in log:
            fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
    (HIER / "e17_filter.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  entfernt {len(log)} ({ergebnis['entfernt_tp']} TP, "
          f"{ergebnis['entfernt_fp']} FP)  F1 {vorher['f1']:.4f} -> {nachher['f1']:.4f}")
    return ergebnis


# ------------------------------------------------------------- Phase 3
def kandidaten_fuer(record: Dict[str, Any], field: str,
                    tabellen: List[Dict[str, Any]], lexikon: q.ArmLexikon) -> List[Dict[str, Any]]:
    """Alle strukturell moeglichen Zellen einer Tabelle fuer ein Feld.

    Bewusst weiter als der Binder aus Experiment 15: auch Change-Spalten,
    andere Arme und nicht datierte Zellen werden erfasst und markiert, damit
    die Klasse aus der Abweichung entsteht und nicht aus dem Filter.
    """
    arm = field.split("_")[0]
    anderer = "comparator" if arm == "intervention" else "intervention"
    if field.endswith("_mean"):
        art = "mean"
    elif field.endswith("_standard_deviation"):
        art = "sd"
    elif field.endswith("_group_size"):
        art = "n"
    else:
        art = "events"
    terms = q.outcome_terms(record)
    noetig = q.erforderliche_ueberlappung(terms)

    aus: List[Dict[str, Any]] = []
    for tabelle in tabellen:
        pfade, caption = tabelle["pfade"], tabelle["caption"]
        bekannt = [z for z in
                   ([v29.zeitpunkt_tage(p) for p in pfade]
                    + [v29.zeitpunkt_tage(z[0]) for z in tabelle["zeilen"] if z])
                   if z is not None]
        letzter = max(bekannt) if bekannt else None
        mehrere = len(set(bekannt)) > 1
        for zeilen_nr, zeile in enumerate(tabelle["zeilen"]):
            for spalte in range(min(len(pfade), len(zeile))):
                kopf = pfade[spalte]
                if not kopf or v29.KEINE_MESSGROESSE.search(kopf):
                    continue
                label = v29.zeilen_label(zeile, spalte)
                if not label:
                    continue
                if not (v29.GROESSE_KOPF[art].search(kopf)
                        or v29.GROESSE_KOPF[art].search(label)):
                    continue
                arme = lexikon.arms_of(kopf) | lexikon.arms_of(label)
                if arm in arme:
                    rolle = "ziel"
                elif anderer in arme:
                    rolle = "anderer"
                else:
                    rolle = "unklar"
                text = zeile[spalte]
                if art == "n":
                    treffer = re.search(r"\bn\s*=\s*(\d+)", kopf, re.I)
                    wert = float(treffer.group(1)) if treffer else v29.zellwert(text, field)
                else:
                    wert = v29.zellwert(text, field)
                if wert is None:
                    continue
                zeit = v29.zeitpunkt_tage(kopf)
                if zeit is None:
                    zeit = v29.zeitpunkt_tage(label)
                aus.append({
                    "tabelle": f"{tabelle['id']} {caption}".strip()[:160],
                    "zeile": zeilen_nr,
                    "spalte": spalte,
                    "kopf": kopf[:160],
                    "label": label[:160],
                    "zelltext": (text or "")[:120],
                    "wert": float(wert),
                    "rolle": rolle,
                    "change": bool(v29.AENDERUNG.search(kopf) or v29.AENDERUNG.search(label)),
                    "ueberlappung": q.zeilen_ueberlappung(
                        record, terms, " ".join((kopf, caption, label))),
                    "ueberlappung_noetig": noetig,
                    "mehrere_zeitpunkte": mehrere,
                    "zeitpunkt": zeit,
                    "letzter_zeitpunkt": letzter,
                })
    for k in aus:
        k["overlap_ok"] = k["ueberlappung"] >= k["ueberlappung_noetig"]
        k["zeit_ok"] = (not k["mehrere_zeitpunkte"]) or (
            k["zeitpunkt"] is not None and k["zeitpunkt"] == k["letzter_zeitpunkt"])
    return aus


def klassifiziere(record: Dict[str, Any], field: str, kand: List[Dict[str, Any]],
                  v2_wert: float) -> Tuple[str, List[Dict[str, Any]], Dict[str, Any]]:
    """Goldfreie Klasse und die Untermenge, die ein Pass anbieten wuerde."""
    ziel = [k for k in kand if k["rolle"] == "ziel" and k["overlap_ok"]]
    stark = [k for k in ziel if not k["change"] and k["zeit_ok"]]
    change = [k for k in ziel if k["change"]]
    zeit_offen = [k for k in ziel if not k["change"] and not k["zeit_ok"]]
    anderer = [k for k in kand if k["rolle"] == "anderer" and k["overlap_ok"] and not k["change"]]

    werte_stark = {round(k["wert"], 9) for k in stark}
    werte_change = {round(k["wert"], 9) for k in change}
    if stark and change and werte_stark != werte_change:
        klasse = "C"
    elif stark:
        klasse = "A"
    elif change:
        klasse = "C"
    elif zeit_offen:
        klasse = "B"
    elif anderer:
        klasse = "D"
    else:
        klasse = "E"

    angebot: List[Dict[str, Any]] = []
    if klasse == "A":
        angebot = stark
    elif klasse == "C":
        angebot = stark + change
    elif klasse == "B":
        angebot = zeit_offen
    elif klasse == "D":
        angebot = anderer
    zusatz = {
        "n_stark": len(stark),
        "n_change": len(change),
        "n_zeit_offen": len(zeit_offen),
        "n_anderer_arm": len(anderer),
        "v2_wert": v2_wert,
    }
    return klasse, angebot, zusatz


def phase3(records: List[Dict[str, Any]], baseline: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    print("== Phase 3: Kandidatenbasis der 169 neu bewerten ==")
    zeilen = [json.loads(z) for z in
              (V27 / "fn_zellen_v27.jsonl").read_text(encoding="utf-8").splitlines() if z.strip()]
    offen = [z for z in zeilen if z.get("nicht_beauftragt")]
    if len(offen) != 169:
        raise SystemExit(f"erwartet 169 nie beauftragte FN, gefunden {len(offen)}")

    md = markdown_texte(records)
    dokumente = t.dokumente_laden(records)
    by_id = {str(r["record_id"]): r for r in records}
    xml_cache: Dict[str, List[Dict[str, Any]]] = {}
    lexika: Dict[str, q.ArmLexikon] = {}

    umschlag: Counter = Counter()
    flips: List[Dict[str, Any]] = []
    frozen: List[Dict[str, Any]] = []
    for zelle in offen:
        rid = str(zelle["record_id"])
        record = by_id[rid]
        doc_id = str((record.get("document") or {}).get("id") or "")
        field = str(zelle["field"])
        v2_wert = float(zelle["v2_wert"]) if zelle.get("v2_wert") is not None else None

        alt = bool(zelle.get("im_markdown"))
        neu = b.im_text(float(zelle["wert"]), md.get(doc_id, ""))
        if alt != neu:
            flips.append({"record_id": rid, "field": field, "wert": zelle["wert"],
                          "alt": alt, "neu": neu})
        umschlag["im_markdown_alt" if alt else "nicht_alt"] += 1
        umschlag["im_markdown_neu" if neu else "nicht_neu"] += 1

        if doc_id not in xml_cache:
            xml_cache[doc_id] = v29.tabellen_aus_xml(v25.xml_laden(doc_id)[0])
            lexika[doc_id] = q.ArmLexikon(record, dokumente[doc_id])
        kand = kandidaten_fuer(record, field, xml_cache[doc_id], lexika[doc_id])
        if v2_wert is None:
            klasse, angebot, zusatz = "E", [], {"n_stark": 0, "n_change": 0,
                                                "n_zeit_offen": 0, "n_anderer_arm": 0,
                                                "v2_wert": None}
        else:
            klasse, angebot, zusatz = klassifiziere(record, field, kand, v2_wert)
        umschlag[f"klasse_{klasse}"] += 1

        werte = sorted({round(k["wert"], 9) for k in angebot})
        frozen.append({
            "record_id": rid,
            "dokument_id": doc_id,
            "field": field,
            "v2_wert": v2_wert,
            "klasse": klasse,
            "werte": werte,
            "kandidaten": [
                {k: v for k, v in cand.items() if k != "wert"} | {"wert": round(cand["wert"], 9)}
                for cand in angebot
            ],
            **zusatz,
        })

    frozen.sort(key=lambda z: (z["record_id"], z["field"]))
    inhalt = {
        "zweck": "Experiment 17: goldfreie Kandidatenbasis der 169 nie beauftragten FN",
        "stand": "2026-11-27",
        "regel": "Klassen A/B/C/D/E nach struktureller Zellbindung aus JATS-XML; "
                 "kein Gold, kein Modell, keine freie Zahl.",
        "zellen": frozen,
    }
    (FROZEN).write_text(json.dumps(inhalt, ensure_ascii=False, indent=1), encoding="utf-8")
    freeze_sha = json_sha(inhalt["zellen"])

    # Bewertung erst nach dem Einfrieren: Gold nur zur Messung.
    gold_by_id = {str(r["record_id"]): gold_werte(r) for r in records}
    with BEWERTUNG.open("w", encoding="utf-8") as fh:
        for zeile in frozen:
            gold_record = gold_by_id.get(zeile["record_id"], {})
            key = (zeile["field"], zeile["field"].split("_")[0])
            soll = gold_record.get(key)
            if soll is None:
                soll = next((w for (f, _), w in gold_record.items() if f == zeile["field"]), None)
            werte = {round(w, 9) for w in zeile["werte"]}
            treffer = soll is not None and round(soll, 9) in werte
            fh.write(json.dumps({**zeile, "gold": soll, "gold_im_angebot": treffer},
                                ensure_ascii=False) + "\n")

    ergebnis = {
        "phase": 3,
        "zellen": len(frozen),
        "klassen": {k: umschlag[f"klasse_{k}"] for k in "ABCDE"},
        "klassen_mit_kandidaten": sum(1 for z in frozen if z["werte"]),
        "im_markdown_alt": umschlag["im_markdown_alt"],
        "im_markdown_neu": umschlag["im_markdown_neu"],
        "flips": flips,
        "flips_anzahl": len(flips),
        "frozen": str(FROZEN),
        "frozen_sha256": freeze_sha,
        "bewertung": str(BEWERTUNG),
        "regex_selbsttest": {
            "2_in_2.05": b.im_text(2.0, "mean 2.05 mg"),
            "2_in_2": b.im_text(2.0, "mean 2 mg"),
            "17_in_17.8": b.im_text(17.0, "n = 17.8"),
            "17_in_17": b.im_text(17.0, "n = 17 patients"),
        },
    }
    test = ergebnis["regex_selbsttest"]
    if test["2_in_2.05"] or test["17_in_17.8"] or not test["2_in_2"] or not test["17_in_17"]:
        raise SystemExit(f"Regex-Selbsttest fehlgeschlagen: {test}")
    (HIER / "e17_kandidaten.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Klassen {ergebnis['klassen']}")
    print(f"  Markdown-Belege alt {ergebnis['im_markdown_alt']} -> neu "
          f"{ergebnis['im_markdown_neu']} ({len(flips)} Wechsel)")
    print(f"  Freeze sha256 {freeze_sha[:16]}")
    return ergebnis


# ------------------------------------------------------------- Phase 4
def phase4(records: List[Dict[str, Any]], baseline: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    print("== Phase 4: Coverage-Pass offline ==")
    zeilen = [json.loads(z) for z in BEWERTUNG.read_text(encoding="utf-8").splitlines() if z.strip()]
    nach: Dict[str, Dict[str, Any]] = {}
    ersetzt = 0
    ersetzt_richtig = 0
    ersetzt_falsch = 0
    top1_richtig = 0
    top1_falsch = 0
    top1_mehrdeutig = 0
    gold_im_angebot = 0
    for record in records:
        rid = str(record["record_id"])
        zellen_row = []
        for zelle in zellen(baseline.get(rid)):
            wert = m.zahl(zelle.get("value"))
            if wert is None:
                continue
            feld = str(zelle.get("field") or "")
            zellen_row.append({"field": feld,
                               "arm": str(zelle.get("arm") or feld.split("_")[0]),
                               "value": float(wert)})
        row = {"record_id": rid, "model": "e17_coverage", "predicted": {"cells": zellen_row}}
        nach[rid] = row

    for zeile in zeilen:
        if zeile["gold_im_angebot"]:
            gold_im_angebot += 1
        if not zeile["werte"]:
            continue
        # Regelbasierendes Ranking (B3): Arm, Outcome, Zeitpunkt, Zelltext,
        # keine Change-Spalte. Bei Gleichstand bleibt die Baseline stehen.
        rang: Dict[float, int] = defaultdict(int)
        for kand in zeile["kandidaten"]:
            punkte = 0
            punkte += 3 if kand["rolle"] == "ziel" else 0
            punkte += 2 if kand.get("overlap_ok") else 0
            punkte += 2 if kand.get("zeit_ok") else 0
            punkte += 2 if re.search(r"\d", kand.get("zelltext") or "") else 0
            punkte -= 3 if kand.get("change") else 0
            punkte += 1 if any(v29.GROESSE_KOPF[a].search(kand["kopf"])
                               for a in ("mean", "sd", "n", "events")) else 0
            rang[round(kand["wert"], 9)] = max(rang[round(kand["wert"], 9)], punkte)
        best = max(rang.values()) if rang else 0
        spitze = [w for w, p in rang.items() if p == best]
        if len(spitze) == 1:
            soll = zeile["gold"]
            if soll is not None and abs(soll - spitze[0]) <= m.TOLERANZ:
                top1_richtig += 1
            else:
                top1_falsch += 1
        else:
            top1_mehrdeutig += 1

        if zeile["klasse"] != "A" or len(zeile["werte"]) != 1:
            continue
        neu = zeile["werte"][0]
        if abs(neu - zeile["v2_wert"]) <= m.TOLERANZ:
            continue
        for zelle in nach[zeile["record_id"]]["predicted"]["cells"]:
            if zelle["field"] == zeile["field"] and abs(zelle["value"] - zeile["v2_wert"]) <= m.TOLERANZ:
                zelle["value"] = neu
                ersetzt += 1
                if zeile["gold"] is not None and abs(neu - zeile["gold"]) <= m.TOLERANZ:
                    ersetzt_richtig += 1
                else:
                    ersetzt_falsch += 1
                break

    # Kombination Filter + Coverage: Filter zuerst, dann dieselben
    # deterministischen Ersetzungen auf den verbleibenden Zellen.
    kombi: Dict[str, Dict[str, Any]] = {}
    for record in records:
        rid = str(record["record_id"])
        behalten, _ = outcome_filter_minimal(record, nach[rid]["predicted"]["cells"])
        kombi[rid] = {"record_id": rid, "model": "e17_kombi",
                      "predicted": {"cells": behalten}}
    for zeile in zeilen:
        if zeile["klasse"] != "A" or len(zeile["werte"]) != 1:
            continue
        if zeile["v2_wert"] is None or abs(zeile["werte"][0] - zeile["v2_wert"]) <= m.TOLERANZ:
            continue
        for zelle in kombi[zeile["record_id"]]["predicted"]["cells"]:
            if zelle["field"] == zeile["field"] and abs(zelle["value"] - zeile["v2_wert"]) <= m.TOLERANZ:
                zelle["value"] = zeile["werte"][0]
                break
    with KOMBI_PRED.open("w", encoding="utf-8") as fh:
        for rid in sorted(kombi):
            fh.write(json.dumps(kombi[rid], ensure_ascii=False) + "\n")

    vorher = bilanz(baseline, records)
    nachher = bilanz(nach, records)
    kombi_bilanz = bilanz(kombi, records)
    k_max = gold_im_angebot
    ergebnis = {
        "phase": 4,
        "zellen": len(zeilen),
        "mit_kandidat": sum(1 for z in zeilen if z["werte"]),
        "gold_im_angebot": gold_im_angebot,
        "quote_gold_im_angebot": round(gold_im_angebot / len(zeilen), 4),
        "deterministisch_ersetzt": ersetzt,
        "davon_richtig": ersetzt_richtig,
        "davon_falsch": ersetzt_falsch,
        "top1_eindeutig_richtig": top1_richtig,
        "top1_eindeutig_falsch": top1_falsch,
        "top1_mehrdeutig": top1_mehrdeutig,
        "vorher": vorher,
        "nachher": nachher,
        "kombi": kombi_bilanz,
        "kombi_predictions": str(KOMBI_PRED),
        "orakel_obergrenze_f1": round(
            (2 * vorher["tp"] + 2 * k_max)
            / (2 * vorher["tp"] + vorher["fp"] + vorher["fn"]), 4),
        "ziel_22_erreichbar": k_max >= 22,
        "predictions": str(COVERAGE_PRED),
    }
    with COVERAGE_PRED.open("w", encoding="utf-8") as fh:
        for rid in sorted(nach):
            fh.write(json.dumps(nach[rid], ensure_ascii=False) + "\n")

    (HIER / "e17_coverage.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Kandidat {ergebnis['mit_kandidat']}/{len(zeilen)}, Gold im Angebot "
          f"{gold_im_angebot} (Obergrenze F1 {ergebnis['orakel_obergrenze_f1']:.4f})")
    print(f"  deterministisch {ersetzt}: {ersetzt_richtig} richtig / {ersetzt_falsch} falsch")
    print(f"  F1 {vorher['f1']:.4f} -> {nachher['f1']:.4f}")
    return ergebnis


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("1", "2", "3", "4", "alle"), default="alle")
    args = ap.parse_args()
    records = t.lade_records()
    baseline = lade_baseline(records)
    if args.phase in ("1", "alle"):
        phase1(records, baseline)
    if args.phase in ("2", "alle"):
        if FILTER_PRED.exists():
            FILTER_PRED.unlink()
        phase2(records, baseline)
    if args.phase in ("3", "alle"):
        phase3(records, baseline)
    if args.phase in ("4", "alle"):
        phase4(records, baseline)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
