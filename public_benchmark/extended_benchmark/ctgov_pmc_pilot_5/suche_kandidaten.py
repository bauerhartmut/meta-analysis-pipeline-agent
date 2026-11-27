#!/usr/bin/env python3
"""Sucht 5 geeignete RCTs in ClinicalTrials.gov v2 und Europe PMC.

Kein Modellaufruf. Ablauf je Studie:

1. CT.gov: ``hasResults``, primäres Outcome mit zwei zuordenbaren Armen
   (EXPERIMENTAL vs. PLACEBO/ACTIVE_COMPARATOR) und maschinenlesbaren Werten:
   dichotom (``COUNT_OF_PARTICIPANTS`` + ``denoms``) oder kontinuierlich
   (``MEAN`` + ``STANDARD_DEVIATION`` + ``denoms``).
2. Referenz vom Typ ``RESULT`` mit PMID.
3. Europe PMC: ``EXT_ID:<PMID> AND OPEN_ACCESS:Y`` -> PMCID, dann
   ``fullTextXML`` lokal nach ``xml/<PMCID>.xml``.
4. Gate: mindestens eine ``table-wrap``; jeder Goldwert steht wörtlich im XML;
   je Wert wird vermerkt, ob er in einer Tabelle oder im Fließtext steht.

Ergebnis: ``kandidaten.jsonl`` (ein Datensatz je Studie, mit Belegstellen) und
``kandidaten_meta.json`` (Zählung, Gate-Ergebnis, Auswahl).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
XML_DIR = HERE / "xml"

from research_agent.coverage.manager import _xml_to_text  # noqa: E402
CTGOV = "https://clinicaltrials.gov/api/v2/studies"
EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
EPMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
QUERY = (
    "AREA[HasResults]true AND AREA[StudyType]INTERVENTIONAL "
    "AND AREA[ReferenceType]RESULT"
)
UA = {"User-Agent": "AIResearch-pilot/1.0 (research use)"}


def get(url: str, timeout: float = 60.0) -> bytes:
    request = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def get_json(url: str) -> dict[str, Any]:
    return json.loads(get(url).decode("utf-8", "replace"))


def normalise(text: str) -> str:
    return (
        html.unescape(text)
        .replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u2009", " ")
        .replace("\u00a0", " ")
    )


def value_variants(value: float) -> list[str]:
    """Exakte Schreibweisen eines Goldwerts — ohne Rundung.

    Frühere Fassung erzeugte auch ``f"{value:.0f}"``; damit „fand“ 0.66 jedes
    „1“ im Text und das Gate war wertlos. Hier bleibt nur die kürzeste exakte
    Schreibweise plus typografische Varianten (Dezimalkomma, Mittelpunkt,
    typografisches Minus).
    """
    basis = f"{value:g}"
    out = [basis, basis.replace(".", ","), basis.replace(".", "·")]
    if basis.startswith("-"):
        out += [basis.replace("-", "−"), basis.replace("-", "–")]
    seen: list[str] = []
    for item in out:
        if item not in seen:
            seen.append(item)
    return seen


def text_blocks(xml_text: str) -> tuple[str, str, list[tuple[str, str]]]:
    """(Tabelle, Fliesstext, [(table_id, Tabellentext)]) aus dem JATS-XML."""
    tables: list[tuple[str, str]] = []
    without_tables = xml_text
    for index, match in enumerate(
        re.finditer(r"<table-wrap\b[\s\S]*?</table-wrap>", xml_text, re.I), start=1
    ):
        block = match.group(0)
        label = re.search(r"<label>([\s\S]*?)</label>", block)
        table_id = normalise(re.sub(r"<[^>]+>", " ", label.group(1))).strip() if label else f"table_{index}"
        tables.append((table_id or f"table_{index}", normalise(re.sub(r"<[^>]+>", " ", block))))
    without_tables = re.sub(r"<table-wrap\b[\s\S]*?</table-wrap>", " ", xml_text, flags=re.I)
    prose = normalise(re.sub(r"<[^>]+>", " ", without_tables))
    prose = re.sub(r"\s+", " ", prose)
    return normalise(xml_text), prose, tables


def jats_table_labels(xml_text: str) -> list[str]:
    labels = []
    for match in re.finditer(r"<table-wrap\b[\s\S]*?</table-wrap>", xml_text, re.I):
        label = re.search(r"<label>([\s\S]*?)</label>", match.group(0))
        if label:
            labels.append(normalise(re.sub(r"<[^>]+>", " ", label.group(1))).strip())
    return labels


def arm_map(study: dict[str, Any]) -> list[dict[str, Any]]:
    """Protokollarme mit Label, Typ und allen Namen, unter denen sie auftreten."""
    arms = (
        study.get("protocolSection", {})
        .get("armsInterventionsModule", {})
        .get("armGroups", [])
    )
    out = []
    for arm in arms:
        names = []
        for name in arm.get("interventionNames") or []:
            names.append(str(name).split(":", 1)[-1].strip())
        out.append({
            "label": str(arm.get("label") or "").strip(),
            "type": str(arm.get("type") or ""),
            "names": [n for n in names if n],
            "description": str(arm.get("description") or "").strip(),
        })
    return out


def _common_run(a: str, b: str) -> int:
    """Länge der längsten gemeinsamen Zeichenkette (klein geschrieben)."""
    a, b = a.lower().strip(), b.lower().strip()
    if not a or not b:
        return 0
    best = 0
    for start in range(len(a)):
        for end in range(len(a), start + best, -1):
            if a[start:end] in b:
                best = max(best, end - start)
                break
    return best


def resolve_arm(group_title: str, arms: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Eindeutiger Protokollarm zu einem Outcome-Gruppentitel.

    Nur wenn genau ein Arm den klar längsten gemeinsamen Namensteil trägt
    (mindestens 6 Zeichen und deutlich vor dem zweiten), wird zugeordnet —
    sonst bleibt die Gruppe ungebunden und die Studie fällt aus der Auswahl.
    """
    scored = []
    for arm in arms:
        names = [arm["label"], *arm["names"], arm["description"]]
        score = max((_common_run(group_title, name) for name in names if name), default=0)
        scored.append((score, arm))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    if not scored or scored[0][0] < 6:
        return None
    if len(scored) > 1 and scored[1][0] >= scored[0][0]:
        return None
    return scored[0][1]


def arm_type_for(group_title: str, arms: list[dict[str, Any]]) -> str:
    arm = resolve_arm(group_title, arms)
    return arm["type"] if arm else ""


def measure_values(outcome: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """{groupId: {n, events|mean, sd}} aus den Messungen eines Outcomes."""
    groups = {str(g.get("id")): g for g in outcome.get("groups") or []}
    denoms = {}
    for denom in outcome.get("denoms") or []:
        for count in denom.get("counts") or []:
            gid = str(count.get("groupId"))
            try:
                denoms[gid] = float(str(count.get("value")).replace(",", "."))
            except (TypeError, ValueError):
                continue
    out: dict[str, dict[str, Any]] = {}
    for gid in groups:
        out[gid] = {"n": denoms.get(gid), "group_title": str(groups[gid].get("title") or "")}
    for klass in outcome.get("classes") or []:
        for category in klass.get("categories") or []:
            for measurement in category.get("measurements") or []:
                gid = str(measurement.get("groupId"))
                if gid not in out:
                    continue
                try:
                    value = float(str(measurement.get("value")).replace(",", "."))
                except (TypeError, ValueError):
                    continue
                spread = measurement.get("spread")
                try:
                    out[gid]["spread"] = float(str(spread).replace(",", ".")) if spread is not None else None
                except (TypeError, ValueError):
                    out[gid]["spread"] = None
                out[gid]["value"] = value
    return out


def pick_arm_pair(outcome: dict[str, Any], arms: list[dict[str, Any]]) -> Optional[tuple[dict, dict]]:
    values = measure_values(outcome)
    candidates = [(gid, data) for gid, data in values.items() if data.get("n") and data.get("value") is not None]
    for kind in ("PLACEBO_COMPARATOR", "ACTIVE_COMPARATOR", "NO_INTERVENTION", "OTHER"):
        experimental = [d for d in candidates if arm_type_for(d[1]["group_title"], arms) == "EXPERIMENTAL"]
        comparator = [d for d in candidates if arm_type_for(d[1]["group_title"], arms) == kind]
        if experimental and comparator:
            return experimental[0], comparator[0]
    return None


def outcome_gold(outcome: dict[str, Any], pair: tuple[dict, dict]) -> Optional[list[dict[str, Any]]]:
    (_, intervention), (_, comparator) = pair
    gold = [
        {"field": "intervention_group_size", "arm": "intervention", "value": intervention["n"]},
        {"field": "comparator_group_size", "arm": "comparator", "value": comparator["n"]},
    ]
    # CT.gov liefert die Typen in Title Case ("Standard Deviation"); die
    # API-Doku schreibt sie in Grossbuchstaben. Vergleich daher normalisiert.
    param = str(outcome.get("paramType") or "").upper().replace(" ", "_")
    dispersion = str(outcome.get("dispersionType") or "").upper().replace(" ", "_")
    if param == "COUNT_OF_PARTICIPANTS":
        gold += [
            {"field": "intervention_events", "arm": "intervention", "value": intervention["value"]},
            {"field": "comparator_events", "arm": "comparator", "value": comparator["value"]},
        ]
        return gold
    if param == "MEAN" and dispersion == "STANDARD_DEVIATION" and intervention.get("spread") is not None:
        gold += [
            {"field": "intervention_mean", "arm": "intervention", "value": intervention["value"]},
            {"field": "intervention_standard_deviation", "arm": "intervention", "value": intervention["spread"]},
            {"field": "comparator_mean", "arm": "comparator", "value": comparator["value"]},
            {"field": "comparator_standard_deviation", "arm": "comparator", "value": comparator["spread"]},
        ]
        return gold
    return None


def arm_designation(
    group_title: str, arm: Optional[dict[str, Any]], doc_text: str
) -> tuple[str, str]:
    """Bezeichnung des Arms, die im Dokument wirklich vorkommt.

    Reihenfolge: Gruppentitel, Titel ohne ``Stage n:``/``Arm n:``-Präfix,
    Interventionsnamen aus dem Protokoll, Arm-Label, Beschreibung. Der erste
    Treffer im Dokumenttext gewinnt; ohne Treffer bleibt der Arm unbenannt und
    die Studie fällt aus der Auswahl.
    """
    candidates: list[tuple[str, str]] = [(group_title, "gruppentitel")]
    stripped = re.sub(r"^(?:stage\s*\d+\s*:\s*|arm\s*\d+\s*:\s*)", "", group_title, flags=re.I).strip()
    if stripped and stripped != group_title:
        candidates.append((stripped, "titel_ohne_praefix"))
    if arm:
        for name in arm.get("names") or []:
            candidates.append((str(name), "interventionsname"))
        if arm.get("label"):
            candidates.append((str(arm["label"]), "arm_label"))
        if arm.get("description"):
            candidates.append((str(arm["description"]), "beschreibung"))
    lowered = doc_text.lower()
    for value, source in candidates:
        value = value.strip()
        if len(value) >= 4 and value.lower() in lowered:
            return value, source
    return "", ""


def find_gold(gold: list[dict[str, Any]], xml_text: str) -> list[dict[str, Any]]:
    _, prose, tables = text_blocks(xml_text)
    belege = []
    for cell in gold:
        variants = value_variants(float(cell["value"]))
        in_table = ""
        for table_id, table_text in tables:
            if any(v in table_text for v in variants):
                in_table = table_id
                break
        in_prose = any(v in prose for v in variants)
        belege.append({
            **cell,
            "im_text": bool(in_table) or in_prose,
            "stelle": "tabelle" if in_table else ("fliess text" if in_prose else ""),
            "tabelle": in_table,
        })
    return belege


PMCID_CACHE = HERE / "epmc_pmcid_cache.json"


def epmc_pmcids(pmids: list[str]) -> dict[str, str]:
    """PMID -> PMCID in einem Aufruf je 40 PMIDs (Europe PMC, OPEN_ACCESS:Y)."""
    cache: dict[str, str] = {}
    if PMCID_CACHE.exists():
        cache = json.loads(PMCID_CACHE.read_text(encoding="utf-8"))
    offen = [pmid for pmid in pmids if pmid not in cache]
    for start in range(0, len(offen), 40):
        chunk = offen[start:start + 40]
        query = "(" + " OR ".join(f"EXT_ID:{pmid}" for pmid in chunk) + ") AND OPEN_ACCESS:Y"
        params = urllib.parse.urlencode({"query": query, "format": "json", "pageSize": 100})
        payload = get_json(f"{EPMC_SEARCH}?{params}")
        gefunden = {
            str(hit.get("pmid")): str(hit.get("pmcid"))
            for hit in (payload.get("resultList") or {}).get("result") or []
            if hit.get("pmcid")
        }
        for pmid in chunk:
            cache[pmid] = gefunden.get(pmid, "")
        PMCID_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Europe PMC: {len(cache)} PMIDs aufgelöst", flush=True)
    return cache


def xml_for(pmcid: str) -> str:
    target = XML_DIR / f"{pmcid}.xml"
    if target.exists():
        return target.read_text(encoding="utf-8", errors="replace")
    raw = get(EPMC_XML.format(pmcid=pmcid)).decode("utf-8", "replace")
    target.write_text(raw, encoding="utf-8")
    time.sleep(0.4)
    return raw


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=3)
    parser.add_argument("--page-size", type=int, default=100)
    parser.add_argument("--max-pruefen", type=int, default=40,
                        help="wie viele CT.gov-Studien bis zum XML-Abgleich geprüft werden")
    parser.add_argument("--out", type=Path, default=HERE / "kandidaten.jsonl")
    args = parser.parse_args()
    XML_DIR.mkdir(parents=True, exist_ok=True)

    studies: list[dict[str, Any]] = []
    token = ""
    for _ in range(args.pages):
        params = {"filter.overallStatus": "COMPLETED", "query.term": QUERY, "pageSize": args.page_size}
        if token:
            params["pageToken"] = token
        payload = get_json(f"{CTGOV}?{urllib.parse.urlencode(params)}")
        studies.extend(payload.get("studies") or [])
        token = str(payload.get("nextPageToken") or "")
        print(f"CT.gov: {len(studies)} Studien geladen", flush=True)
        if not token:
            break

    # Phase 1: CT.gov-Vorfilter (nur CT.gov im Netz)
    vorpruefung: list[dict[str, Any]] = []
    verworfen: list[dict[str, str]] = []
    for study in studies:
        nct = str(study.get("protocolSection", {}).get("identificationModule", {}).get("nctId") or "")
        if not study.get("hasResults"):
            verworfen.append({"nct": nct, "grund": "kein hasResults"})
            continue
        references = study.get("protocolSection", {}).get("referencesModule", {}).get("references") or []
        pmid = next((str(r.get("pmid")) for r in references
                     if str(r.get("type") or "").upper() == "RESULT" and r.get("pmid")), "")
        if not pmid:
            verworfen.append({"nct": nct, "grund": "keine RESULT-Referenz mit PMID"})
            continue
        arms = arm_map(study)
        outcomes = (study.get("resultsSection", {}).get("outcomeMeasuresModule") or {}).get("outcomeMeasures") or []
        gewaehlt = None
        for outcome in outcomes:
            if str(outcome.get("type") or "") != "PRIMARY":
                continue
            pair = pick_arm_pair(outcome, arms)
            if not pair:
                continue
            gold = outcome_gold(outcome, pair)
            if not gold:
                continue
            gewaehlt = (outcome, pair, gold)
            break
        if not gewaehlt:
            verworfen.append({"nct": nct, "grund": "kein primäres Outcome mit zwei Armen und Werten"})
            continue
        vorpruefung.append({
            "study": study, "nct": nct, "pmid": pmid, "arms": arms,
            "outcome": gewaehlt[0], "pair": gewaehlt[1], "gold": gewaehlt[2],
        })
    print(f"{len(vorpruefung)} Studien mit maschinenlesbarem Gold", flush=True)

    # Phase 2: PMIDs gebündelt zu PMCIDs (Europe PMC, OPEN_ACCESS:Y)
    pmcid_map = epmc_pmcids(sorted({eintrag["pmid"] for eintrag in vorpruefung}))

    # Phase 3: XML laden und Gate prüfen
    geprueft = 0
    kandidaten: list[dict[str, Any]] = []
    for eintrag in vorpruefung:
        if geprueft >= args.max_pruefen:
            break
        geprueft += 1
        study = eintrag["study"]
        nct = eintrag["nct"]
        pmid = eintrag["pmid"]
        arms = eintrag["arms"]
        outcome = eintrag["outcome"]
        pair = eintrag["pair"]
        gold = eintrag["gold"]
        try:
            pmcid = pmcid_map.get(pmid, "")
            if not pmcid:
                verworfen.append({"nct": nct, "grund": f"kein Open-Access-PMCID zu PMID {pmid}"})
                continue
            xml_text = xml_for(pmcid)
        except Exception as error:  # noqa: BLE001 - Netzfehler ist ein Befund
            verworfen.append({"nct": nct, "grund": f"Europe PMC: {type(error).__name__}: {error}"})
            continue
        tables = jats_table_labels(xml_text)
        if not tables:
            verworfen.append({"nct": nct, "grund": "JATS ohne table-wrap"})
            continue
        doc_text = _xml_to_text(xml_text)
        intervention_name, intervention_source = arm_designation(
            pair[0][1]["group_title"], resolve_arm(pair[0][1]["group_title"], arms), doc_text
        )
        comparator_name, comparator_source = arm_designation(
            pair[1][1]["group_title"], resolve_arm(pair[1][1]["group_title"], arms), doc_text
        )
        if not intervention_name or not comparator_name:
            verworfen.append({
                "nct": nct,
                "grund": (
                    "Armname nicht im Dokument: "
                    f"{pair[0][1]['group_title']!r} / {pair[1][1]['group_title']!r}"
                ),
            })
            continue
        belege = find_gold(gold, xml_text)
        fehlend = [b["field"] for b in belege if not b["im_text"]]
        if fehlend:
            verworfen.append({"nct": nct, "grund": f"Goldwert nicht wörtlich im XML: {fehlend}"})
            continue
        param = str(outcome.get("paramType") or "")
        kandidaten.append({
            "nct": nct,
            "pmid": pmid,
            "pmcid": pmcid,
            "title": study["protocolSection"]["identificationModule"].get("briefTitle", ""),
            "outcome": outcome.get("title", ""),
            "param_type": param,
            "dispersion": str(outcome.get("dispersionType") or "").upper().replace(" ", "_"),
            "unit": outcome.get("unitOfMeasure", ""),
            "time_frame": outcome.get("timeFrame", ""),
            "population": outcome.get("populationDescription", ""),
            "arms": {
                "intervention": intervention_name,
                "comparator": comparator_name,
                "intervention_titel": pair[0][1]["group_title"],
                "comparator_titel": pair[1][1]["group_title"],
                "intervention_quelle": intervention_source,
                "comparator_quelle": comparator_source,
                "intervention_type": arm_type_for(pair[0][1]["group_title"], arms),
                "comparator_type": arm_type_for(pair[1][1]["group_title"], arms),
                "intervention_arm": resolve_arm(pair[0][1]["group_title"], arms),
                "comparator_arm": resolve_arm(pair[1][1]["group_title"], arms),
            },
            "gold": gold,
            "belege": belege,
            "stellen": {
                "tabelle": sum(1 for b in belege if b["stelle"] == "tabelle"),
                "fliess_text": sum(1 for b in belege if b["stelle"] == "fliess text"),
            },
            "jats_tabellen": tables,
            "xml_bytes": len(xml_text.encode("utf-8")),
            "outcome_typ": "binary" if param == "COUNT_OF_PARTICIPANTS" else "continuous",
            "ctgov_groups": [
                {"id": gid, "titel": data["group_title"], "n": data["n"],
                 "wert": data.get("value"), "streuung": data.get("spread")}
                for gid, data in measure_values(outcome).items()
            ],
        })
        print(
            f"OK {nct} {pmcid}: {len(gold)} Goldzellen, "
            f"{kandidaten[-1]['stellen']['tabelle']} in Tabellen, "
            f"{kandidaten[-1]['stellen']['fliess_text']} im Text",
            flush=True,
        )

    args.out.write_text(
        "".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kandidaten),
        encoding="utf-8",
    )
    meta = {
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "query": QUERY,
        "ctgov_studies_geladen": len(studies),
        "bis_xml_geprueft": geprueft,
        "kandidaten": len(kandidaten),
        "dichotom": sum(1 for k in kandidaten if k["outcome_typ"] == "binary"),
        "kontinuierlich": sum(1 for k in kandidaten if k["outcome_typ"] == "continuous"),
        "mit_tabellenbeleg": sum(1 for k in kandidaten if k["stellen"]["tabelle"] > 0),
        "nur_fliess_text": sum(1 for k in kandidaten if k["stellen"]["tabelle"] == 0),
        "verworfen": verworfen,
    }
    (HERE / "kandidaten_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\n{len(kandidaten)} Kandidaten -> {args.out.name}")
    print(json.dumps({k: meta[k] for k in ("dichotom", "kontinuierlich", "mit_tabellenbeleg", "nur_fliess_text")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
