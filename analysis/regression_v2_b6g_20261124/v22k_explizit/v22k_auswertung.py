"""V2.2-K, Auswertung: V2 gespeichert (OFF-stored), OFF-Wiederholung, ON.

Scorer-konform (Feld+Arm, TOL 1e-6, `bilanz`): Records ohne numerisches Gold
werden wie in `score_cells` uebersprungen, ihre Zellen zaehlen nicht als FP.
"""
from __future__ import annotations
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import sys

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import (
    bilanz, cell_key, gold_cells, load_jsonl, merge_predictions, prediction_cells, status_cells, zahl,
)

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
STORED = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
OFF = REPO / "public_benchmark/extended_benchmark/runs/v22k_off/predictions.jsonl"
ON = REPO / "public_benchmark/extended_benchmark/runs/v22k_on/predictions.jsonl"
V22I = REPO / "analysis/regression_v2_b6g_20261124/v22i_obergrenze/v22i_obergrenze.json"


def kurz(text: str, n: int = 300) -> str:
    return re.sub(r"\s+", " ", text or "").strip()[-n:]


def gs_key(cell: dict) -> str:
    return cell_key(cell)


def main() -> int:
    records = {str(r["record_id"]): r for r in load_jsonl(RECORDS_FILE)}
    stored = merge_predictions(load_jsonl(STORED))
    off = {str(z["record_id"]): z for z in load_jsonl(OFF)}
    on = {str(z["record_id"]): z for z in load_jsonl(ON)}
    v22i = json.loads(V22I.read_text(encoding="utf-8"))
    gruppen = {
        "kandidaten": [x["record_id"] for x in v22i["b_kandidaten"]["liste"]],
        "k1": [x["record_id"] for x in v22i["c_k1"]["liste"]],
        "k2": [x["record_id"] for x in v22i["d_k2"]["liste"]],
    }
    gruppe_von = {rid: name for name, ids in gruppen.items() for rid in ids}
    dok = {rid: (records[rid].get("document") or {}).get("id") or "?" for rid in gruppe_von}

    def bilanz_von(rid: str, row: dict | None) -> tuple[int, int, bool]:
        rec = records[rid]
        gold = [c for c in gold_cells(rec) if zahl(c.get("value")) is not None]
        if not gold:
            return 0, 0, False
        tp, fp = bilanz(rec, status_cells(rec, row))
        return tp, fp, True

    laeufe = {"off_stored": stored, "off_wdh": {k: v for k, v in off.items()}, "on": {k: v for k, v in on.items()}}
    summen = {name: {"tp": 0, "fp": 0} for name in laeufe}
    je_gruppe = {g: {name: {"tp": 0, "fp": 0} for name in laeufe} for g in gruppen}

    for rid in gruppe_von:
        for name, quelle in laeufe.items():
            tp, fp, bewertbar = bilanz_von(rid, quelle.get(rid))
            if not bewertbar:
                continue
            summen[name]["tp"] += tp
            summen[name]["fp"] += fp
            je_gruppe[gruppe_von[rid]][name]["tp"] += tp
            je_gruppe[gruppe_von[rid]][name]["fp"] += fp

    # Dieselbe Bilanz getrennt nach Dev379 und disjunkt320.
    dev = {str(r["record_id"]) for r in json.loads(
        (REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json").read_text(encoding="utf-8"))["runs"]}
    je_split: dict = {}
    for split_name in ("dev379", "disjunkt320"):
        ids_split = [rid for rid in gruppe_von if (rid in dev) == (split_name == "dev379")]
        block = {}
        for g in list(gruppen) + ["gesamt"]:
            ids_g = [rid for rid in ids_split if g == "gesamt" or gruppe_von[rid] == g]
            werte = {}
            for name, quelle in laeufe.items():
                tp = fp = 0
                for rid in ids_g:
                    t, f, bewertbar = bilanz_von(rid, quelle.get(rid))
                    if bewertbar:
                        tp += t
                        fp += f
                werte[name] = {"tp": tp, "fp": fp, "records": len(ids_g)}
            werte["dtp"] = werte["on"]["tp"] - max(werte["off_stored"]["tp"], werte["off_wdh"]["tp"])
            werte["dfp"] = werte["on"]["fp"] - min(werte["off_stored"]["fp"], werte["off_wdh"]["fp"])
            block[g] = werte
        je_split[split_name] = block

    # Wer verliert in K1 TP gegenueber beiden OFF-Laeufen (Zahlen je Record).
    k1_verlust = []
    for rid in gruppen["k1"]:
        tp_stored, _, b1 = bilanz_von(rid, laeufe["off_stored"].get(rid))
        tp_wdh, _, b2 = bilanz_von(rid, laeufe["off_wdh"].get(rid))
        tp_on, _, b3 = bilanz_von(rid, laeufe["on"].get(rid))
        if not (b1 and b2 and b3):
            continue
        if tp_on < min(tp_stored, tp_wdh):
            k1_verlust.append({
                "record_id": rid, "split": "dev379" if rid in dev else "disjunkt320",
                "tp_stored": tp_stored, "tp_wdh": tp_wdh, "tp_on": tp_on,
                "gold": len([c for c in gold_cells(records[rid]) if zahl(c.get("value")) is not None]),
                "on_finish": (laeufe["on"].get(rid) or {}).get("finish_reason"),
                "on_zellen": len(prediction_cells(laeufe["on"].get(rid))),
            })

    delta = {}
    for g in list(gruppen) + ["gesamt"]:
        quelle = summen if g == "gesamt" else je_gruppe[g]
        dtp = quelle["on"]["tp"] - max(quelle["off_stored"]["tp"], quelle["off_wdh"]["tp"])
        dfp = quelle["on"]["fp"] - min(quelle["off_stored"]["fp"], quelle["off_wdh"]["fp"])
        delta[g] = {"dtp": dtp, "dfp": dfp,
                    "praezision": (dtp / (dtp + dfp)) if (dtp + dfp) > 0 else None}

    # group_size-Zellen, die NUR in ON stehen
    kandidaten_zellen = []
    for rid in gruppen["kandidaten"]:
        off_keys = {gs_key(c) for name in ("off_stored", "off_wdh") for c in prediction_cells(laeufe[name].get(rid))}
        for stat in status_cells(records[rid], on.get(rid)):
            if not stat["field"].endswith("group_size"):
                continue
            if gs_key(stat) in off_keys:
                continue
            kandidaten_zellen.append({
                "record_id": rid, "dokument": dok[rid], "feld": stat["field"],
                "arm": stat["arm"], "wert": stat["value"], "status": stat["status"],
                "gold": [zahl(c.get("value")) for c in gold_cells(records[rid]) if cell_key(c) == gs_key(stat)],
            })

    dokumente_mit_tp = {k["dokument"] for k in kandidaten_zellen if k["status"] == "tp"}

    # Tor 4: neue length-Abbrueche und neue Leerzeilen in ON
    def leer(row: dict | None) -> bool:
        return not prediction_cells(row)

    neue_length = [
        rid for rid in gruppe_von
        if str((on.get(rid) or {}).get("finish_reason") or "") == "length"
        and all(str((laeufe[n].get(rid) or {}).get("finish_reason") or "") != "length"
                for n in ("off_stored", "off_wdh"))
    ]
    neue_leer = [
        rid for rid in gruppe_von
        if leer(on.get(rid)) and not leer(laeufe["off_stored"].get(rid)) and not leer(laeufe["off_wdh"].get(rid))
    ]

    # Streuung OFF-stored vs OFF-Wiederholung
    def keyset(row: dict | None) -> set:
        return {gs_key(c) for c in prediction_cells(row)}

    streuung = {
        "records_unterschiedliche_zellmenge": [
            rid for rid in gruppe_von if keyset(laeufe["off_stored"].get(rid)) != keyset(laeufe["off_wdh"].get(rid))
        ],
    }
    streuung["anzahl"] = len(streuung["records_unterschiedliche_zellmenge"])

    # Kandidaten, bei denen ON group_size weiterhin weglaesst
    offen = []
    for rid in gruppen["kandidaten"]:
        gold_gs = {cell_key(c) for c in gold_cells(records[rid]) if str(cell_key(c)[0]).endswith("group_size")}
        on_gs = {gs_key(c) for c in prediction_cells(on.get(rid)) if str(c.get("field") or "").endswith("group_size")}
        fehlt = sorted(gold_gs - on_gs)
        if not fehlt:
            continue
        offen.append({
            "record_id": rid, "dokument": dok[rid], "fehlende_felder": fehlt,
            "on_zellen": len(prediction_cells(on.get(rid))),
            "on_reasoning": kurz((on.get(rid) or {}).get("reasoning_text")),
            "off_reasoning": kurz((laeufe["off_wdh"].get(rid) or {}).get("reasoning_text")),
            "on_rchars": (on.get(rid) or {}).get("reasoning_chars"),
            "off_rchars": (laeufe["off_wdh"].get(rid) or {}).get("reasoning_chars"),
        })

    versionen = {
        "off_stored": dict(Counter(str((stored.get(r) or {}).get("prompt_version")) for r in gruppe_von)),
        "off_wdh": dict(Counter(str((off.get(r) or {}).get("prompt_version")) for r in gruppe_von)),
        "on": dict(Counter(str((on.get(r) or {}).get("prompt_version")) for r in gruppe_von)),
    }
    fehler = {name: dict(Counter(str((q.get(r) or {}).get("fehlerklasse") or "ok") for r in gruppe_von))
              for name, q in laeufe.items()}

    res = {
        "summen": summen, "je_gruppe": je_gruppe, "je_split": je_split, "delta": delta,
        "k1_verlust": k1_verlust,
        "kandidaten_zellen_nur_on": kandidaten_zellen,
        "dokumente_mit_tp_gewinn": sorted(dokumente_mit_tp),
        "tor": {
            "1_dtp_positiv_dokumente": len(dokumente_mit_tp),
            "2_praezision_gesamt": delta["gesamt"]["praezision"],
            "3_k1_tp_on": je_gruppe["k1"]["on"]["tp"],
            "3_k1_off_min": min(je_gruppe["k1"]["off_stored"]["tp"], je_gruppe["k1"]["off_wdh"]["tp"]),
            "4_neue_length": neue_length,
            "4_neue_leerzeilen": neue_leer,
        },
        "streuung": streuung,
        "kandidaten_offen": offen,
        "versionen": versionen,
        "fehlerklassen": fehler,
    }
    (OUT / "v22k_auswertung.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({k: res[k] for k in ("summen", "je_gruppe", "je_split", "delta", "k1_verlust",
                                          "tor", "streuung", "versionen", "fehlerklassen")},
                     ensure_ascii=False, indent=2))
    print("Kandidaten-Zellen nur ON:", len(kandidaten_zellen))
    for k in kandidaten_zellen:
        print(" ", k["record_id"], k["dokument"], k["feld"], k["wert"], k["status"], "gold", k["gold"])
    print("Offen (ON ohne group_size):", len(offen))
    for o in offen:
        print(" ", o["record_id"], o["dokument"], o["fehlende_felder"], o["on_zellen"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
