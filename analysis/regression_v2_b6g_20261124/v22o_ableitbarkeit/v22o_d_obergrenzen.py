"""V2.2-O, Teil d: beide F1-Zahlen und die Obergrenzen.

Grundlage sind die belegten V2.0-Summen (Dev 1086/261/385, disjunkt 941/250/361);
TP und FP bleiben unveraendert, nur der Gold-Nenner wird eingeschraenkt. Die
ausgeschlossenen Zellen sind im Audit als FN belegt (Status
`gold_nicht_im_volltext` / `abgeschnitten`); die v22g-Zellen (Klassen C/D/E)
sind ebenfalls Zellen ohne woertlichen Goldbeleg und werden in einer zweiten
Variante mit ausgeschlossen.
"""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
BASIS = {
    "dev379": {"tp": 1086, "fp": 261, "fn": 385},
    "disjunkt320": {"tp": 941, "fp": 250, "fn": 361},
}


def f1(tp: int, fp: int, fn: int) -> float:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def zeile(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "gold": tp + fn, "praezision": round(p, 4),
            "recall": round(r, 4), "f1": round(f1(tp, fp, fn), 6)}


def main() -> int:
    liste = json.loads((OUT / "zellen_liste.json").read_text(encoding="utf-8"))
    a = json.loads((OUT / "v22o_a_quellverlust.json").read_text(encoding="utf-8"))["zeilen"]
    b = json.loads((OUT / "v22o_b_berechenbarkeit.json").read_text(encoding="utf-8"))["zeilen"]
    audit_je_split = Counter(z["split"] for z in liste if z["herkunft"].startswith("audit"))
    v22g_je_split = Counter(z["split"] for z in liste if z["herkunft"] == "v22g")
    xml_only_je_split = Counter(z["split"] for z in a if z["im_xml"] and not z["im_markdown"])
    beides_je_split = Counter(z["split"] for z in a if z["im_xml"] and z["im_markdown"])
    derived_je_split = Counter(z["split"] for z in b if z["status"] == "derived")
    text_je_split = Counter(z["split"] for z in b if z["status"] == "vorhanden_im_text")
    within_je_split = Counter(z["split"] for z in b if z["innerhalb_rundung"] is True)

    ergebnis = {}
    for split, base in BASIS.items():
        tp, fp, fn = base["tp"], base["fp"], base["fn"]
        # Nicht ueberlappende Mengen: XML-only, abgeleitet, "Zahl irgendwo im Text".
        strict = xml_only_je_split[split] + derived_je_split[split]
        weit = strict + beides_je_split[split] + text_je_split[split]
        ergebnis[split] = {
            "zellen_in_liste": audit_je_split[split] + v22g_je_split[split],
            "darunter_audit": audit_je_split[split],
            "darunter_v22g": v22g_je_split[split],
            "gesamt": zeile(tp, fp, fn),
            "nur_woertlich_belegte_zellen": zeile(tp, fp, fn - audit_je_split[split]),
            "woertlich_plus_v22g": zeile(tp, fp, fn - audit_je_split[split] - v22g_je_split[split]),
            "obergrenze_streng": zeile(tp + strict, fp, fn - strict),
            "obergrenze_weit": zeile(tp + weit, fp, fn - weit),
            "beitraege": {"nur_im_xml": xml_only_je_split[split], "derived": derived_je_split[split],
                          "im_xml_und_markdown": beides_je_split[split],
                          "derived_innerhalb": within_je_split[split],
                          "im_text_unsicher": text_je_split[split]},
        }
    ergebnis["hinweis"] = (
        "F1-Varianten kuerzen nur den Gold-Nenner (FN), TP und FP bleiben wie in V2.0. "
        "Die Obergrenzen setzen voraus, dass jede gerettete Zelle ein TP wird, ohne neue FP."
    )
    (OUT / "v22o_d_obergrenzen.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                                                 encoding="utf-8")
    for split in BASIS:
        e = ergebnis[split]
        print(f"\n{split}: {e['zellen_in_liste']} Zellen (audit {e['darunter_audit']}, v22g {e['darunter_v22g']})")
        for name in ("gesamt", "nur_woertlich_belegte_zellen", "woertlich_plus_v22g",
                     "obergrenze_streng", "obergrenze_weit"):
            z = e[name]
            print(f"  {name:32} TP {z['tp']:5} FP {z['fp']:4} FN {z['fn']:4} "
                  f"P {z['praezision']:.4f} R {z['recall']:.4f} F1 {z['f1']:.4f}")
        print("  Beitraege:", e["beitraege"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
