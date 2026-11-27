"""Experiment 17, Phase 5: Kennzahlen je Feld, Arm und Dokument.

Liest die vier Predictionsstaende und bilanzielt sie mit derselben
Greedy-Zuordnung wie der Scorer (Feld+Arm, Toleranz 1e-6). Records ohne
bewertbares Gold werden wie im Scorer uebersprungen, damit die Summe der
Feldbilanzen exakt 1127/273/344 ergibt.

Kein Modellaufruf, keine Aenderung an Eingaben. Ausgabe:
`e17_kennzahlen.json`.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e17_kennzahlen.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V23 = BASIS / "v23_twopass"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V23):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v23_two_pass as t  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl  # noqa: E402

STAENDE = {
    "baseline": V23 / "predictions_v23b_dev379.jsonl",
    "filter": HIER / "predictions_e17_filter.jsonl",
    "coverage": HIER / "predictions_e17_coverage.jsonl",
    "kombi": HIER / "predictions_e17_kombi.jsonl",
}


def bilanz(records: List[Dict[str, Any]], pfad: Path) -> Dict[str, Any]:
    preds = {str(r["record_id"]): r for r in load_jsonl(str(pfad))}
    gesamt = Counter()
    feld: Dict[str, Counter] = defaultdict(Counter)
    arm: Dict[str, Counter] = defaultdict(Counter)
    dokument: Dict[str, Counter] = defaultdict(Counter)
    for record in records:
        rid = str(record["record_id"])
        doc = str((record.get("document") or {}).get("id") or "?")
        gold = [c for c in m.gold_zellen(record) if m.zahl(c.get("value")) is not None]
        if not gold:
            continue
        vor, _ = m._aufbereiten(m.vorhersage_zellen(preds.get(rid)), "feld_arm")
        gkeys = set()
        used = [False] * len(vor)
        for zelle in gold:
            soll = m.zahl(zelle["value"])
            key = m.schluessel(zelle, "feld_arm")
            gkeys.add(key)
            treffer = None
            for i, (vk, wert) in enumerate(vor):
                if used[i] or vk != key:
                    continue
                if abs(wert - soll) <= m.TOLERANZ:
                    treffer = i
                    break
            ziel = "tp" if treffer is not None else "fn"
            if treffer is not None:
                used[treffer] = True
            for raum in (gesamt, feld[key[0]], arm[key[1]], dokument[doc]):
                raum[ziel] += 1
        for i, (key, _) in enumerate(vor):
            if used[i]:
                continue
            for raum in (gesamt, feld[key[0]], arm[key[1]], dokument[doc]):
                raum["fp"] += 1

    def f1(c: Counter) -> float:
        tp, fp, fn = c["tp"], c["fp"], c["fn"]
        return round(2 * tp / (2 * tp + fp + fn), 4) if tp else 0.0

    def tabelle(raum: Dict[str, Counter]) -> Dict[str, Any]:
        return {name: {"tp": c["tp"], "fp": c["fp"], "fn": c["fn"], "f1": f1(c)}
                for name, c in sorted(raum.items())}

    return {
        "gesamt": {"tp": gesamt["tp"], "fp": gesamt["fp"], "fn": gesamt["fn"],
                   "f1": f1(gesamt)},
        "feld": tabelle(feld),
        "arm": tabelle(arm),
        "dokument": tabelle(dokument),
    }


def main() -> int:
    records = t.lade_records()
    aus = {name: bilanz(records, pfad) for name, pfad in STAENDE.items() if pfad.exists()}
    (HIER / "e17_kennzahlen.json").write_text(
        json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, d in aus.items():
        g = d["gesamt"]
        print(f"{name:9s} TP {g['tp']:4d}  FP {g['fp']:3d}  FN {g['fn']:3d}  F1 {g['f1']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
