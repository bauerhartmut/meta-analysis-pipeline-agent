#!/usr/bin/env python3
"""Phase 2: breiter Kandidatenpool aus CT.gov/PMC, ohne Lösbarkeitsfilter.

Der Unterschied zum Pilot-Werkzeug: hier wird **nicht** geprüft, ob ein
Goldwert im Volltext vorkommt, ob Armnamen im Text stehen oder ob eine
Ergebniszeile existiert. Solche Kriterien entscheiden über die Lösbarkeit und
gehören in das Audit (Phase 3), nicht in die Auswahl. Aufgenommen wird nur, was
strukturell auswertbar ist:

* CT.gov mit ``hasResults`` und einer RESULT-Referenz mit PMID,
* genau zwei Protokollarme (ein EXPERIMENTAL, ein Vergleichsarm),
* mindestens ein primäres Outcome mit maschinenlesbaren Werten
  (``COUNT_OF_PARTICIPANTS`` oder ``MEAN`` + ``STANDARD_DEVIATION``),
* Open-Access-Volltext in Europe PMC (PMCID vorhanden).

Jede geprüfte Studie landet mit Status und Ausschlussgrund in
``pool_alle.jsonl``; die aufnahmefähigen zusätzlich in ``pool_kandidaten.jsonl``.
Die Zufallsstichprobe (``stichprobe.json``) ist über den Seed reproduzierbar.

Aufruf::

    python baue_pool.py --pages 12 --stichprobe 30 --seed 20261127
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import urllib.parse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parent
PILOT = BENCH / "extended_benchmark" / "ctgov_pmc_pilot_5"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(PILOT))

from suche_kandidaten import (  # noqa: E402
    arm_map,
    arm_type_for,
    epmc_pmcids,
    get_json,
    measure_values,
    outcome_gold,
    pick_arm_pair,
    QUERY,
    CTGOV,
)

ALLE = HERE / "pool_alle.jsonl"
KANDIDATEN = HERE / "pool_kandidaten.jsonl"
STICHPROBE = HERE / "stichprobe.json"
META = HERE / "pool_meta.json"

# Die fünf Pilotstudien sind Entwicklungsmaterial, keine unabhängige Stichprobe.
PILOT_NCTS = {
    "NCT00940589", "NCT02391584", "NCT03006978", "NCT03217136", "NCT03476460",
    "NCT01059799", "NCT02784704", "NCT03309020", "NCT03461276", "NCT02788188",
}

VERGLEICHSARM = ("PLACEBO_COMPARATOR", "ACTIVE_COMPARATOR", "NO_INTERVENTION", "OTHER")


def studien_laden(pages: int, page_size: int) -> list[dict[str, Any]]:
    studies: list[dict[str, Any]] = []
    token = ""
    for _ in range(pages):
        params = {"filter.overallStatus": "COMPLETED", "query.term": QUERY, "pageSize": page_size}
        if token:
            params["pageToken"] = token
        payload = get_json(f"{CTGOV}?{urllib.parse.urlencode(params)}")
        studies.extend(payload.get("studies") or [])
        token = str(payload.get("nextPageToken") or "")
        print(f"CT.gov: {len(studies)} Studien geladen", flush=True)
        if not token:
            break
    return studies


def design(study: dict[str, Any]) -> dict[str, Any]:
    proto = study.get("protocolSection", {})
    design_module = proto.get("designModule") or {}
    enrollment = design_module.get("enrollmentInfo") or {}
    return {
        "study_type": design_module.get("studyType", ""),
        "phases": design_module.get("phases") or [],
        "allocation": design_module.get("designInfo", {}).get("allocation", "") if design_module.get("designInfo") else "",
        "masking": design_module.get("designInfo", {}).get("maskingInfo", {}).get("masking", "") if design_module.get("designInfo") else "",
        "enrollment": enrollment.get("count"),
        "enrollment_type": enrollment.get("type", ""),
    }


def publiziert(study: dict[str, Any]) -> list[dict[str, Any]]:
    refs = (study.get("protocolSection", {}).get("referencesModule") or {}).get("references") or []
    return [
        {"type": r.get("type", ""), "pmid": r.get("pmid", ""), "citation": r.get("citation", "")}
        for r in refs
        if r.get("pmid") or r.get("citation")
    ]


def primaere_outcomes(study: dict[str, Any]) -> list[dict[str, Any]]:
    outcomes = (study.get("resultsSection", {}).get("outcomeMeasuresModule") or {}).get("outcomeMeasures") or []
    out = []
    for outcome in outcomes:
        if str(outcome.get("type") or "") != "PRIMARY":
            continue
        out.append({
            "title": outcome.get("title", ""),
            "param_type": str(outcome.get("paramType") or "").upper().replace(" ", "_"),
            "dispersion": str(outcome.get("dispersionType") or "").upper().replace(" ", "_"),
            "unit": outcome.get("unitOfMeasure", ""),
            "time_frame": outcome.get("timeFrame", ""),
            "population": outcome.get("populationDescription", ""),
            "groups": [
                {"titel": data["group_title"], "n": data["n"], "wert": data.get("value"), "streuung": data.get("spread")}
                for data in measure_values(outcome).values()
            ],
        })
    return out


def pruefe(study: dict[str, Any]) -> dict[str, Any]:
    """Strukturelle Prüfung; liefert den Pool-Eintrag mit Status und Grund."""
    proto = study.get("protocolSection", {})
    nct = str((proto.get("identificationModule") or {}).get("nctId") or "")
    arms = arm_map(study)
    referenzen = publiziert(study)
    pmid = next((str(r["pmid"]) for r in referenzen if str(r["type"]).upper() == "RESULT" and r["pmid"]), "")
    outcomes = primaere_outcomes(study)

    eintrag: dict[str, Any] = {
        "nct": nct,
        "titel": (proto.get("identificationModule") or {}).get("briefTitle", ""),
        "design": design(study),
        "arme": [{"label": a["label"], "type": a["type"]} for a in arms],
        "n_arme": len(arms),
        "primary_outcomes": outcomes,
        "pmid": pmid,
        "referenzen": referenzen,
        "status": "",
        "grund": "",
    }

    if not study.get("hasResults"):
        eintrag.update(status="ausgeschlossen", grund="kein hasResults")
        return eintrag
    if not pmid:
        eintrag.update(status="ausgeschlossen", grund="keine RESULT-Referenz mit PMID")
        return eintrag
    if len(arms) != 2:
        eintrag.update(status="ausgeschlossen", grund=f"{len(arms)} Protokollarme statt 2")
        return eintrag
    typen = {a["type"] for a in arms}
    if "EXPERIMENTAL" not in typen or not (typen & set(VERGLEICHSARM)):
        eintrag.update(status="ausgeschlossen", grund=f"Armtypen ohne Vergleich: {sorted(typen)}")
        return eintrag

    gewaehlt = None
    for outcome in (study.get("resultsSection", {}).get("outcomeMeasuresModule") or {}).get("outcomeMeasures") or []:
        if str(outcome.get("type") or "") != "PRIMARY":
            continue
        pair = pick_arm_pair(outcome, arms)
        if not pair:
            continue
        gold = outcome_gold(outcome, pair)
        if not gold:
            continue
        gewaehlt = {
            "outcome": outcome.get("title", ""),
            "time_frame": outcome.get("timeFrame", ""),
            "unit": outcome.get("unitOfMeasure", ""),
            "population": outcome.get("populationDescription", ""),
            "param_type": str(outcome.get("paramType") or "").upper().replace(" ", "_"),
            "dispersion": str(outcome.get("dispersionType") or "").upper().replace(" ", "_"),
            "arm_titel": [pair[0][1]["group_title"], pair[1][1]["group_title"]],
            "arm_typen": [arm_type_for(pair[0][1]["group_title"], arms), arm_type_for(pair[1][1]["group_title"], arms)],
            "gold": gold,
        }
        break
    if not gewaehlt:
        eintrag.update(status="ausgeschlossen", grund="kein primäres Outcome mit zwei Armen und maschinenlesbaren Werten")
        return eintrag

    eintrag.update(status="kandidat", grund="", outcome=gewaehlt)
    return eintrag


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=12)
    parser.add_argument("--page-size", type=int, default=100)
    parser.add_argument("--stichprobe", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261127)
    args = parser.parse_args()

    studies = studien_laden(args.pages, args.page_size)
    eintraege = [pruefe(study) for study in studies]

    kandidaten = [e for e in eintraege if e["status"] == "kandidat"]
    # PMCID für alle Kandidaten bündeln (Europe PMC, OPEN_ACCESS:Y)
    pmcid_map = epmc_pmcids(sorted({e["pmid"] for e in kandidaten}))
    for eintrag in kandidaten:
        eintrag["pmcid"] = pmcid_map.get(eintrag["pmid"], "")
        if not eintrag["pmcid"]:
            eintrag["status"] = "ausgeschlossen"
            eintrag["grund"] = f"kein Open-Access-PMCID zu PMID {eintrag['pmid']}"
    kandidaten = [e for e in kandidaten if e["status"] == "kandidat"]

    ausgeschlossen = [e for e in eintraege if e["status"] != "kandidat"]
    gruende = Counter(
        (e["grund"].split(" statt ")[0] + " statt 2" if "statt 2" in e["grund"] else e["grund"])
        for e in ausgeschlossen
    )

    kandidaten.sort(key=lambda e: (e["nct"], e["pmcid"]))
    pool = [e for e in kandidaten if e["nct"] not in PILOT_NCTS]
    rng = random.Random(args.seed)
    gezogen = rng.sample(pool, min(args.stichprobe, len(pool)))
    gezogen.sort(key=lambda e: e["nct"])

    ALLE.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in eintraege), encoding="utf-8")
    KANDIDATEN.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in kandidaten), encoding="utf-8")
    STICHPROBE.write_text(json.dumps({
        "seed": args.seed,
        "verfahren": "random.Random(seed).sample auf alphabetisch sortiertem Kandidatenpool ohne Pilotstudien",
        "pool_nach_pilotausschluss": len(pool),
        "zielgroesse": args.stichprobe,
        "gezogen": len(gezogen),
        "pilot_ausgeschlossen": sorted(PILOT_NCTS),
        "studien": [
            {"nct": e["nct"], "pmcid": e["pmcid"], "pmid": e["pmid"], "outcome": e["outcome"]["outcome"]}
            for e in gezogen
        ],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    META.write_text(json.dumps({
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "query": QUERY,
        "ctgov_geladen": len(studies),
        "kandidaten": len(kandidaten),
        "ausgeschlossen": len(ausgeschlossen),
        "ausschlussgruende": dict(gruende.most_common()),
        "dichotom": sum(1 for e in kandidaten if e["outcome"]["param_type"] == "COUNT_OF_PARTICIPANTS"),
        "kontinuierlich": sum(1 for e in kandidaten if e["outcome"]["param_type"] == "MEAN"),
        "seiten": args.pages,
        "seed": args.seed,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"\ngeladen {len(studies)} | Kandidaten {len(kandidaten)} | ausgeschlossen {len(ausgeschlossen)}")
    print(f"Ausschlussgründe: {dict(gruende.most_common())}")
    print(f"Stichprobe: {len(gezogen)} von {len(pool)} (Seed {args.seed})")
    for e in gezogen:
        print(f"  {e['nct']} {e['pmcid']} {e['outcome']['param_type']:22s} {e['outcome']['outcome'][:70]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
