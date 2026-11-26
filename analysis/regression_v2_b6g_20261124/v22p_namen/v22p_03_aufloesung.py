"""P3b/P3c-Lauf: Registernamen gegen Tabellenkandidaten aufloesen.

Je Dokument werden alle Registerfelder (intervention, comparator, outcome aller
Records) gegen die Namenskandidaten des Dokuments geprueft. Ausgabe
`v22p_03_aufloesung.json`: alle Zuordnungen, Kennzahlen, Konflikte.
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, sammle, tabellenkandidaten  # noqa: E402
from extended_benchmark.zuordnung.namensaufloesung import loese_dokument_auf  # noqa: E402
from extended_benchmark.evaluation import kennzahlen  # noqa: E402


def main() -> int:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    records_je_dokument: dict[str, list[dict]] = {}
    for r in kontext["kontext"]:
        records_je_dokument.setdefault(r["dokument"], []).append(r)

    alle: list[dict] = []
    je_dokument: dict[str, dict] = {}
    for dok_id in sorted(records_je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        kandidaten_nach_tabelle = {}
        for tabelle in dokument.tabellen:
            kandidaten_nach_tabelle[tabelle.tabelle_id] = sammle(
                tabellenkandidaten(baue_graph(tabelle)))

        # Registertexte je Feld eindeutig sammeln: ein Dokument nennt denselben
        # Arm in mehreren Records gleich.
        felder: dict[str, list[str]] = {"intervention": [], "comparator": [], "outcome": []}
        for r in records_je_dokument[dok_id]:
            for feld in felder:
                text = (r.get(feld) or "").strip()
                if text and text not in felder[feld]:
                    felder[feld].append(text)

        zuordnungen = loese_dokument_auf(felder, kandidaten_nach_tabelle, dok_id)
        alle.extend(z.als_dict() for z in zuordnungen)
        je_dokument[dok_id] = kennzahlen([z.als_dict() for z in zuordnungen])

    gesamt = kennzahlen(alle, records=len(kontext["kontext"]))
    gesamt["dokumente"] = len(je_dokument)
    gesamt["je_dokument"] = {d: {"arm_anchor_coverage": k["arm_anchor_coverage"],
                                 "outcome_anchor_coverage": k["outcome_anchor_coverage"],
                                 "status": k["status"]} for d, k in je_dokument.items()}
    konflikte = [z for z in alle if z["status"] == "invalid"]
    gesamt["konflikte"] = len(konflikte)
    gesamt["konfliktarten"] = dict(Counter(
        "verschmelzung" if "auch fuer" in z["konflikt"] else "aufspaltung"
        for z in konflikte))
    (OUT / "v22p_03_aufloesung.json").write_text(
        json.dumps({"kennzahlen": gesamt, "zuordnungen": alle}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    print(json.dumps({k: gesamt[k] for k in (
        "zuordnungen", "status", "arm_anchor_coverage", "outcome_anchor_coverage",
        "name_resolution_precision", "false_merge_rate", "ambiguity_rate",
        "arme_gebunden", "arme", "outcomes_gebunden", "outcomes", "konflikte",
        "konfliktarten", "starke_signale")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
