"""E24: Leistungs- und Fehlerdiagnose des eingefrorenen Modellpfads V23b + E17.

Kein Modellaufruf, kein Netz. Gelesen wird ausschliesslich der vorhandene Stand
`v31_exp17/predictions_e17_kombi.jsonl`; Gold und Scorer bleiben unveraendert.
Der Kopfzahlenabgleich laeuft ueber den echten Scorer, die Zellklassifikation
ueber eine Nachbildung derselben Greedy-Regel.

Arbeitspakete:
  WP1  Stand dokumentieren (Hashes, Modell, Parameter, Abdeckung)
  WP2  Precision, Recall, F1, TP/FP/FN gesamt, je Feld, je Arm, je Record,
       zusaetzlich auf den E23-Mengen (436 Vollketten, 428 belastbar)
  WP3  jede FP- und FN-Zelle einer Ursache zuordnen, Mehrfachursachen als Liste
  WP4  Ursachen nach F1-Wirkung sortieren (kontrafaktische Obergrenze)

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e24_audit.py
    PYTHONIOENCODING=utf-8 python .../e24_audit.py --pruefen
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
V35 = BASIS / "v35_exp22"
V36 = BASIS / "v36_exp23"
V31 = BASIS / "v31_exp17"
V23 = BASIS / "v23_twopass"
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(V35))
sys.path.insert(0, str(V36))

import e22_bench as e22  # noqa: E402
import e23_audit as e23  # noqa: E402
from research_agent.harness_v3.evaluation import (  # noqa: E402
    arm_of, load_jsonl, merge_predictions, score_cells, zahl)

PRED = V31 / "predictions_e17_kombi.jsonl"
BASELINE = V23 / "predictions_v23b_dev379.jsonl"
FILTER = V31 / "predictions_e17_filter.jsonl"
COVERAGE = V31 / "predictions_e17_coverage.jsonl"
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
SCORER = REPO / "research_agent/harness_v3/evaluation.py"
METRIKEN = BENCH / "metriken_20261121.py"
TWOPASS = V23 / "v23_two_pass.py"
TWOPASS_JSON = V23 / "v23_two_pass.json"
VALIDIERUNG = V36 / "e23_validierung.jsonl"
AUDIT = V36 / "e23_audit.jsonl"

ZELLEN = HIER / "e24_zellen.jsonl"
BEFUNDE = HIER / "e24_befunde.json"
TOL = 1e-6


def kind(field: str) -> str:
    return e22.kind_von(field)


def wert(cell: Dict[str, Any]) -> Optional[float]:
    return zahl(cell.get("value"))


def matchen(gold: List[Dict[str, Any]], preds: List[Dict[str, Any]]) -> Tuple[Set[int], List[int], List[int]]:
    """Wie der Scorer: je Vorhersagezelle der erste passende Goldwert."""
    used: Set[int] = set()
    frei: List[int] = []
    for pi, p in enumerate(preds):
        pv, pf, pa = wert(p), str(p.get("field") or ""), arm_of(p)
        for gi, g in enumerate(gold):
            if gi in used:
                continue
            if str(g.get("field") or "") != pf or arm_of(g) != pa:
                continue
            gv = wert(g)
            if gv is not None and pv is not None and abs(gv - pv) <= TOL:
                used.add(gi)
                break
        else:
            frei.append(pi)
    offen = [gi for gi in range(len(gold)) if gi not in used]
    return used, frei, offen


def kenn(c: Counter) -> Dict[str, Any]:
    tp, fp, fn = c["tp"], c["fp"], c["fn"]
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4),
            "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruefen", action="store_true")
    args = ap.parse_args()
    if args.pruefen:
        daten = [json.loads(z) for z in ZELLEN.read_text(encoding="utf-8").splitlines() if z.strip()]
        b = json.loads(BEFUNDE.read_text(encoding="utf-8"))
        summen = (sum(1 for z in daten if z["status"] == "tp"),
                  sum(1 for z in daten if z["status"] == "fp"),
                  sum(1 for z in daten if z["status"] == "fn"))
        soll = (b["wp2"]["gesamt"]["tp"], b["wp2"]["gesamt"]["fp"], b["wp2"]["gesamt"]["fn"])
        pruef = {
            "jede_zelle_ein_status": all(z.get("status") in ("tp", "fp", "fn") for z in daten),
            "summen_stimmen": summen == soll,
            "scorer_gleich": b["wp2"]["gesamt"]["tp"] == b["wp2"]["scorer_abgleich"]["tp"]
                             and b["wp2"]["gesamt"]["fp"] == b["wp2"]["scorer_abgleich"]["fp"]
                             and b["wp2"]["gesamt"]["fn"] == b["wp2"]["scorer_abgleich"]["fn"],
            "jede_fp_fn_mit_ursache": all(z.get("ursachen") for z in daten if z["status"] in ("fp", "fn")),
            "prediction_unveraendert": e22.sha256_datei(PRED) == b["wp1"]["hashes"]["predictions_kombi"],
        }
        out = {"pruefungen": pruef, "bestanden": all(pruef.values())}
        (HIER / "e24_pruefung.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0

    records = e22.lade_records()
    preds = merge_predictions(load_jsonl(PRED))
    docs: Dict[str, str] = {}
    for record in records:
        doc = e22.doc_id(record)
        if doc not in docs:
            docs[doc] = e22.dokument_text(record)
    audit = {(z["record_id"], z["field"], z["arm"]): z
             for z in map(json.loads, AUDIT.read_text(encoding="utf-8").splitlines())}
    bestaetigt = {(z["record_id"], z["field"]) for z in
                  map(json.loads, VALIDIERUNG.read_text(encoding="utf-8").splitlines())
                  if z["urteil"] == "bestaetigt"}

    zweipass = json.loads(TWOPASS_JSON.read_text(encoding="utf-8"))
    alle_zellen = [c for r in preds.values() for c in ((r.get("predicted") or {}).get("cells") or [])]
    scorer_e2e = score_cells(records, preds)["end_to_end"]
    wp1 = {
        "hashes": {
            "predictions_kombi": e22.sha256_datei(PRED),
            "predictions_v23b": e22.sha256_datei(BASELINE),
            "predictions_filter": e22.sha256_datei(FILTER),
            "predictions_coverage": e22.sha256_datei(COVERAGE),
            "v23_two_pass_py": e22.sha256_datei(TWOPASS),
            "scorer": e22.sha256_datei(SCORER),
            "metriken": e22.sha256_datei(METRIKEN),
            "records": e22.sha256_datei(RECORDS),
        },
        "modell": zweipass.get("modell"), "temperatur": zweipass.get("temperatur"),
        "zweck": zweipass.get("zweck"), "records_laut_lauf": zweipass.get("records"),
        "records_gelesen": len(records),
        "records_mit_vorhersagezellen": sum(
            1 for r in preds.values() if ((r.get("predicted") or {}).get("cells") or [])),
        "vorhersagezellen": len(alle_zellen),
        "kopfzahlen": {k: scorer_e2e[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")},
        "hinweis_evidenz": "Die Predictions speichern nur field, arm und value; "
                           "Zeitpunkt, Evidenzstelle und Promptantwort sind nicht enthalten.",
    }

    zeilen: List[Dict[str, Any]] = []
    feld_c: Dict[str, Counter] = defaultdict(Counter)
    arm_c: Dict[str, Counter] = defaultdict(Counter)
    rec_c: Dict[str, Counter] = defaultdict(Counter)
    fp_ursachen: Counter = Counter()
    fn_ursachen: Counter = Counter()
    mehrfach: Counter = Counter()

    for record in records:
        rid = str(record["record_id"])
        doc = e22.doc_id(record)
        text = docs.get(doc, "")
        gold = [c for c in (record.get("gold") or {}).get("cells") or [] if wert(c) is not None]
        if not gold:
            continue
        pz = [c for c in ((preds.get(rid) or {}).get("predicted") or {}).get("cells") or []
              if wert(c) is not None]
        used, fp_idx, fn_idx = matchen(gold, pz)
        dok = e23.Dokument(record)
        aliase = dok.aliase

        for gi, g in enumerate(gold):
            f, a, v = str(g.get("field") or ""), arm_of(g), wert(g)
            status = "tp" if gi in used else "fn"
            zeile = {
                "record_id": rid, "dokument_id": doc, "field": f, "arm": a,
                "kind": kind(f), "gold": v, "status": status,
                "e23_klasse": (audit.get((rid, f, a)) or {}).get("klasse", ""),
                "e23_arm_art": (audit.get((rid, f, a)) or {}).get("arm_art", ""),
                "validiert": (rid, f) in bestaetigt,
                "ursachen": [], "pred_wert": None,
            }
            if status == "fn":
                partner = [p for p in pz if wert(p) is not None and abs(wert(p) - v) <= TOL]
                ursachen: List[str] = []
                if any(arm_of(p) != a and kind(str(p.get("field") or "")) == kind(f) for p in partner):
                    ursachen.append("als_fp_anderer_arm")
                if any(kind(str(p.get("field") or "")) == kind(f) and arm_of(p) == a
                       for p in partner):
                    ursachen.append("als_fp_gleicher_schluessel")
                if any(kind(str(p.get("field") or "")) != kind(f) for p in partner):
                    ursachen.append("als_fp_andere_feldart")
                if not pz:
                    ursachen.append("record_ohne_vorhersage")
                elif not im_dokument(text, v):
                    ursachen.append("gold_nicht_im_dokument")
                elif not partner:
                    orte = fundorte(dok, v)
                    if any(o["art"] == "tabelle" for o in orte):
                        ursachen.append("wert_in_tabelle_nicht_extrahiert")
                    elif any(o["art"] == "kopf_n" for o in orte):
                        ursachen.append("wert_im_spaltenkopf_nicht_extrahiert")
                    else:
                        ursachen.append("wert_nur_fliess_text_nicht_extrahiert")
                if not ursachen:
                    ursachen.append("sonstiges")
                zeile["ursachen"] = ursachen
                fn_ursachen.update(ursachen)
                mehrfach[len(ursachen)] += 1
            zeilen.append(zeile)
            feld_c[f][status] += 1
            arm_c[a][status] += 1
            rec_c[rid][status] += 1

        for pi in fp_idx:
            p = pz[pi]
            f, a, v = str(p.get("field") or ""), arm_of(p), wert(p)
            ursachen = []
            if any(str(g.get("field") or "") == f and arm_of(g) == a
                   and abs((wert(g) or 0) - (v or 0)) <= TOL
                   for gi, g in enumerate(gold) if gi in used):
                ursachen.append("doppelte_ausgabe")
            if any(gi not in used and wert(g) is not None and abs(wert(g) - (v or 0)) <= TOL
                   and kind(str(g.get("field") or "")) == kind(f) and arm_of(g) != a
                   for gi, g in enumerate(gold)):
                ursachen.append("arm_vertauscht")
            if any(gi not in used and wert(g) is not None and abs(wert(g) - (v or 0)) <= TOL
                   and arm_of(g) == a and kind(str(g.get("field") or "")) != kind(f)
                   for gi, g in enumerate(gold)):
                ursachen.append("feldart_verwechselt")
            if not ursachen and any(gi not in used and wert(g) is not None
                                    and abs(wert(g) - (v or 0)) <= TOL
                                    for gi, g in enumerate(gold)):
                ursachen.append("fremde_goldzelle")
            if not ursachen:
                ursachen.append(fp_ursache(fundorte(dok, v), aliase, a))
            if not ursachen:
                ursachen.append("sonstiges")
            zeilen.append({
                "record_id": rid, "dokument_id": doc, "field": f, "arm": a,
                "kind": kind(f), "gold": None, "status": "fp",
                "e23_klasse": "", "e23_arm_art": "", "validiert": False,
                "ursachen": ursachen, "pred_wert": v,
            })
            fp_ursachen.update(ursachen)
            mehrfach[len(ursachen)] += 1
            feld_c[f]["fp"] += 1
            arm_c[a]["fp"] += 1
            rec_c[rid]["fp"] += 1

    gesamt = Counter()
    for c in feld_c.values():
        gesamt.update(c)
    wp2: Dict[str, Any] = {
        "gesamt": kenn(gesamt),
        "scorer_abgleich": {k: scorer_e2e[k] for k in ("tp", "fp", "fn", "f1")},
        "feld": {f: kenn(c) for f, c in sorted(feld_c.items())},
        "arm": {a: kenn(c) for a, c in sorted(arm_c.items())},
        "records": {r: kenn(c) for r, c in sorted(rec_c.items())},
    }
    rec_werte = list(wp2["records"].values())
    wp2["record_ebene"] = {
        "records_mit_gold": len(rec_werte),
        "records_perfekt": sum(1 for r in rec_werte if r["fp"] == 0 and r["fn"] == 0),
        "records_ohne_treffer": sum(1 for r in rec_werte if r["tp"] == 0),
        "records_ohne_vorhersagezelle": sum(1 for r in rec_werte if r["tp"] + r["fp"] == 0),
        "mittlerer_record_f1": round(sum(r["f1"] for r in rec_werte) / len(rec_werte), 4),
    }

    mengen_def = {
        "e23_vollkette_436": lambda z: z["e23_klasse"].startswith(("A_", "B_")),
        "e23_belastbar_428": lambda z: z["e23_klasse"].startswith(("A_", "B_"))
                                     and z["e23_arm_art"] != "ausschluss",
        "validiert_bestaetigt": lambda z: z["validiert"],
        "e23_wert_fehlt_D": lambda z: z["e23_klasse"] == "D_wert_fehlt",
        "e23_arm_fehlt_C": lambda z: z["e23_klasse"] == "C_arm_fehlt",
        "e23_zeitpunkt_E": lambda z: z["e23_klasse"].startswith("E_"),
    }
    wp2["mengen"] = {}
    for name, bedingung in mengen_def.items():
        gold_teil = [z for z in zeilen if z["status"] in ("tp", "fn") and bedingung(z)]
        schluessel = {(z["record_id"], z["field"]) for z in gold_teil}
        c = Counter(z["status"] for z in gold_teil)
        c["fp"] = sum(1 for z in zeilen if z["status"] == "fp"
                      and (z["record_id"], z["field"]) in schluessel)
        wp2["mengen"][name] = kenn(c)

    wp3 = {
        "fp_ursachen": dict(sorted(fp_ursachen.items())),
        "fn_ursachen": dict(sorted(fn_ursachen.items())),
        "mehrfachursachen": dict(sorted(mehrfach.items())),
        "fp_gesamt": gesamt["fp"], "fn_gesamt": gesamt["fn"],
    }

    tp0, fp0, fn0 = gesamt["tp"], gesamt["fp"], gesamt["fn"]
    basis_f1 = scorer_e2e["f1"] or 0.0

    def f1_von(tp: int, fp: int, fn: int) -> float:
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        return 2 * p * r / (p + r) if p + r else 0.0

    wirkung = {}
    for name, n in fn_ursachen.items():
        f1 = f1_von(tp0 + n, fp0, fn0 - n)
        wirkung[f"fn:{name}"] = {"zellen": n, "f1_obergrenze": round(f1, 4),
                                 "delta_f1": round(f1 - basis_f1, 4),
                                 "anteil": round(n / fn0, 4) if fn0 else 0.0}
    for name, n in fp_ursachen.items():
        f1 = f1_von(tp0, fp0 - n, fn0)
        wirkung[f"fp:{name}"] = {"zellen": n, "f1_obergrenze": round(f1, 4),
                                 "delta_f1": round(f1 - basis_f1, 4),
                                 "anteil": round(n / fp0, 4) if fp0 else 0.0}
    wp4 = {"ranking": dict(sorted(wirkung.items(), key=lambda kv: -kv[1]["delta_f1"]))}

    with ZELLEN.open("w", encoding="utf-8") as fh:
        for z in zeilen:
            fh.write(json.dumps(z, ensure_ascii=False) + "\n")

    ergebnis = {"wp1": wp1, "wp2": wp2, "wp3": wp3, "wp4": wp4,
                "sha256": e22.sha_json(zeilen)}
    BEFUNDE.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"gesamt": wp2["gesamt"], "scorer": wp2["scorer_abgleich"],
                      "mengen": wp2["mengen"], "record_ebene": wp2["record_ebene"]},
                     ensure_ascii=False, indent=1))
    print(json.dumps(wp3, ensure_ascii=False, indent=1))
    print(json.dumps(list(wp4["ranking"].items())[:8], ensure_ascii=False, indent=1))
    return 0


def im_dokument(text: str, v: Optional[float]) -> bool:
    if v is None or not text:
        return False
    return any(abs(z - v) <= TOL for z in e23.strenge_zahlen(text))


TOTAL_LABEL = re.compile(r"\b(total|overall|all\s+patients|whole|combined|entire|sum)\b", re.I)


def fundorte(dok: "e23.Dokument", v: Optional[float]) -> List[Dict[str, Any]]:
    """Wo steht die Zahl? Tabellenzelle mit Kopf/Zeile, sonst Satz."""
    if v is None:
        return []
    aus: List[Dict[str, Any]] = []
    for tabelle in dok.parsed.tables:
        for zi, zeile in enumerate(tabelle.rows):
            label = next((c.text for c in zeile if c.text), "")
            for si, zelle in enumerate(zeile):
                if si == 0 or not zelle.text:
                    continue
                if not any(abs(z - v) <= TOL for z in e23.strenge_zahlen(zelle.text)):
                    continue
                aus.append({"art": "tabelle", "tabelle": tabelle.table_id, "zeile": zi,
                            "spalte": si, "kopf": tabelle.header[si] if si < len(tabelle.header) else "",
                            "reihe": label, "zelle": zelle.text[:80]})
        for si, header in enumerate(tabelle.header):
            treffer = re.search(r"\bn\s*=\s*(\d+)", header or "", re.I)
            if treffer and abs(float(treffer.group(1)) - v) <= TOL:
                aus.append({"art": "kopf_n", "tabelle": tabelle.table_id,
                            "kopf": header[:120], "reihe": "", "spalte": si, "zeile": -1})
    if not aus:
        for _offset, satz in dok.saetze:
            if any(abs(z - v) <= TOL for z in e23.strenge_zahlen(satz)):
                aus.append({"art": "satz", "satz": satz[:200]})
    return aus


def fp_ursache(orte: List[Dict[str, Any]], aliase: Dict[str, Any], ziel_arm: str) -> str:
    """Ursache einer Vorhersage, deren Wert in keiner Goldzelle steht."""
    if not orte:
        return "wert_nicht_im_dokument"
    if all(o["art"] == "satz" for o in orte):
        return "wert_nur_fliess_text"
    for o in orte:
        if o["art"] == "kopf_n":
            return "zahl_aus_spaltenkopf_n"
        text = o.get("kopf", "") + " " + o.get("reihe", "")
        if TOTAL_LABEL.search(text):
            return "wert_aus_totalzeile"
        arme = e22.genannte_arme(text, aliase)
        if arme and ziel_arm not in arme:
            return "wert_in_anderer_armspalte"
    return "wert_aus_anderer_zeile_oder_spalte"


if __name__ == "__main__":
    raise SystemExit(main())
