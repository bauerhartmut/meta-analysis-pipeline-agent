"""P4d: Auswertung des Audits und Wirkung auf P2/P3.

Liest Klassifikation, P2-Zuordnungen und die P3-Aufloesung. Read-only; es wird
nichts korrigiert und keine Bindung neu erzeugt.
"""
from __future__ import annotations
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
P2_JSONL = REPO / "public_benchmark/extended_benchmark/runs/v22p_02_zuordnung.jsonl"
P3_AUFLOESUNG = REPO / "analysis/regression_v2_b6g_20261124/v22p_namen/v22p_03_aufloesung.json"
P3_ABDECKUNG = REPO / "analysis/regression_v2_b6g_20261124/v22p_namen/v22p_03_abdeckung.json"

ANKER = ("yun2024:110", "yun2024:111", "yun2024:112", "yun2024:113", "yun2024:114",
         "yun2024:115", "yun2024:202", "yun2024:203", "yun2024:205", "yun2024:206",
         "yun2024:207")


def anteil(teil: int, ganzes: int) -> float:
    return round(teil / ganzes, 4) if ganzes else 0.0


def main() -> int:
    audit = json.loads((OUT / "v22p_04_klassifikation.json").read_text(encoding="utf-8"))
    befunde = audit["befunde"]
    je_record = {b["record_id"]: b for b in befunde}
    status = Counter(b["status"] for b in befunde)
    arm_status = Counter(b["arm"]["status"] for b in befunde)
    outcome_status = Counter(b["outcome"]["status"] for b in befunde)
    p2_befunde = [b for b in befunde if b["in_p2"]]

    vertauschungen = Counter(b["arm"]["vertauschung"] for b in befunde
                             if b["arm"]["vertauschung"])
    ohne_kontrolle = [b for b in befunde if not b["arm"]["kontrolle_im_register"]]
    weitere_arme = sum(1 for b in befunde if "weiteren Arm" in b["arm"]["begruendung"])

    # P2-Bindungen je Record
    p2_gebunden: Counter = Counter()
    with P2_JSONL.open(encoding="utf-8") as fh:
        for zeile in fh:
            z = json.loads(zeile)
            if z["status"] == "bound":
                p2_gebunden[z["record_id"]] += 1
    p2_kreuz = Counter()
    for record_id, anzahl in p2_gebunden.items():
        befund = je_record.get(record_id)
        p2_kreuz[befund["status"] if befund else "nicht_auditiert"] += anzahl

    # P3: gebundene Namensaufloesungen je Dokument und ihre Auditlage
    p3 = json.loads(P3_AUFLOESUNG.read_text(encoding="utf-8"))
    p3_bound = [z for z in p3["zuordnungen"] if z["status"] == "bound"]
    p3_dokumente = {z["dokument"] for z in p3_bound}
    p3_in_audit = [z for z in p3_bound if z["dokument"] in {b["dokument"] for b in befunde}]
    p3_nach_audit = Counter()
    for z in p3_in_audit:
        betroffen = [b for b in p2_befunde if b["dokument"] == z["dokument"]]
        rang = {b["status"] for b in betroffen}
        if "structural_difference" in rang:
            p3_nach_audit["dokument_mit_strukturunterschied"] += 1
        elif betroffen:
            p3_nach_audit["dokument_konsistent_oder_namensabweichung"] += 1
        else:
            p3_nach_audit["dokument_ohne_p2_record"] += 1

    abdeckung = json.loads(P3_ABDECKUNG.read_text(encoding="utf-8"))["p3"]["status"]
    anker_status = {a: je_record[a]["status"] for a in ANKER if a in je_record}

    ergebnis = {
        "zweck": "P4d: Anteile, Vertauschungen, Wirkung auf P2/P3",
        "auditmenge": {
            "records": len(befunde),
            "records_in_p2": len(p2_befunde),
            "dokumente": len({b["dokument"] for b in befunde}),
        },
        "anteile": {
            "consistent": anteil(status.get("consistent", 0), len(befunde)),
            "naming_difference": anteil(status.get("naming_difference", 0), len(befunde)),
            "structural_difference": anteil(status.get("structural_difference", 0), len(befunde)),
            "conflicting": anteil(status.get("conflicting", 0), len(befunde)),
            "insufficient_evidence": anteil(status.get("insufficient_evidence", 0), len(befunde)),
        },
        "status": dict(status),
        "status_p2_menge": dict(Counter(b["status"] for b in p2_befunde)),
        "dimension_arm": dict(arm_status),
        "dimension_outcome": dict(outcome_status),
        "vertauschungen": dict(vertauschungen),
        "register_ohne_kontrollarm": len(ohne_kontrolle),
        "register_ohne_kontrollarm_beispiele": [
            {"record_id": b["record_id"], "dokument": b["dokument"],
             "comparator": b["arm"]["register"][1] if len(b["arm"]["register"]) > 1 else ""}
            for b in ohne_kontrolle[:10]],
        "records_mit_weitere_arme": weitere_arme,
        "records_mit_beiden_armen_belegt": sum(
            1 for b in befunde
            if len({t["feld"] for t in b["arm"]["treffer"]
                    if any(s["stark"] for s in t["signale"])}) == 2),
        "p2_bindungen_je_audit_status": dict(p2_kreuz),
        "p2_bindungen_gesamt": sum(p2_gebunden.values()),
        "p3_namensbindungen": {
            "gesamt": len(p3_bound),
            "dokumente": len(p3_dokumente),
            "in_auditmenge": len(p3_in_audit),
            "lage": dict(p3_nach_audit),
            "zellbindungen_status": abdeckung,
        },
        "anker_20_audit_status": anker_status,
    }
    (OUT / "v22p_04_auswertung.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in (
        "auditmenge", "anteile", "status_p2_menge", "dimension_arm", "dimension_outcome",
        "vertauschungen", "records_mit_weitere_arme", "p2_bindungen_je_audit_status",
        "p3_namensbindungen", "anker_20_audit_status")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
