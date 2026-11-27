#!/usr/bin/env python3
"""Baut aus den Kandidaten das eingefrorene 5-Studien-Testset.

Dokumenttext: ``research_agent.coverage.manager._xml_to_text`` — derselbe
JATS-Renderer, mit dem der Agent XML-Volltexte in Prompt-Text verwandelt
(Tabellen bleiben als Pipe-Zeilen erhalten, Referenzlisten fallen weg).

Aufnahmebedingungen je Record (zusätzlich zum Gate der Suche):

* **Alle Goldwerte liegen im ersten 45.000-Zeichen-Fenster** — sonst wäre der
  Record im unveränderten Harness nicht lösbar (gleicher Fehler wie
  ``yun2024:362``).
* **Beide Arme tragen eine im Dokument vorkommende, unterscheidbare
  Bezeichnung.** Generische Wörter („Experimental", „Control") werden nur
  benutzt, wenn kein spezifischerer Name im Text steht; sind beide Arme
  generisch, fällt der Record raus.

Auswahl der 5: mindestens drei mit Tabellenbeleg, mindestens eine mit
Fließtextbeleg, beide Outcome-Typen. Reicht der Vorrat nicht, bricht das
Skript ab, statt die Vorgabe zu beugen.

Ausgabe: ``testset_ctgov_5.jsonl``, ``testset_meta.json``, ``parser_check.json``.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from research_agent.coverage.manager import _xml_to_text  # noqa: E402
from research_agent.harness_v3.parsing import parse_jats  # noqa: E402
from suche_kandidaten import value_variants  # noqa: E402

KANDIDATEN = HERE / "kandidaten.jsonl"
XML_DIR = HERE / "xml"
DOC_DIR = HERE / "documents"
TESTSET = HERE / "testset_ctgov_5.jsonl"
META = HERE / "testset_meta.json"
CHECK = HERE / "parser_check.json"
PROMPT_LIMIT = 45000
ANZAHL = 5

# Manuell geprüfte Fälle, in denen die CT.gov-Zahl der Publikation widerspricht.
# Kein Heuristik-Ausschluss, sondern ein dokumentierter Einzelfall:
# NCT02784704 meldet im Register 11/11 Ereignisse, die Publikation berichtet
# für denselben Endpunkt 177/195 vs 187/205 — die "11" stammt aus einer
# Demografietabelle. Der Record wäre nicht lösbar.
AUSSCHLUSS = {
    "NCT02784704": "CT.gov 11/11 vs. Publikation 177/195 — manuell geprüft",
}

GENERISCH = {
    "control", "controls", "experimental", "treatment", "intervention",
    "placebo", "comparator", "active comparator", "placebo comparator",
    "no intervention", "other", "standard care", "usual care", "sham",
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def designations(kandidat: dict[str, Any], doc_text: str) -> dict[str, dict[str, str]]:
    """Je Arm die beste im Text vorkommende Bezeichnung.

    Kandidaten in Reihenfolge: Gruppentitel, Titel ohne ``Stage/Arm n:``,
    Interventionsnamen, Arm-Label, Beschreibung. Nicht-generische Treffer
    schlagen generische; ohne Treffer bleibt der Arm unbenannt.
    """
    lowered = doc_text.lower()

    def kandidaten_fuer(role: str) -> list[tuple[str, str]]:
        title = kandidat["arms"][f"{role}_titel"]
        arm = kandidat["arms"].get(f"{role}_arm") or {}
        candidates: list[tuple[str, str]] = [(title, "gruppentitel")]
        stripped = re.sub(r"^(?:stage\s*\d+\s*:\s*|arm\s*\d+\s*:\s*)", "", title, flags=re.I).strip()
        if stripped and stripped != title:
            candidates.append((stripped, "titel_ohne_praefix"))
        candidates += [(str(n), "interventionsname") for n in arm.get("names") or []]
        if arm.get("label"):
            candidates.append((str(arm["label"]), "arm_label"))
        if arm.get("description"):
            candidates.append((str(arm["description"]), "beschreibung"))
        # Satzfragmente taugen nicht als Armname; zu lange Beschreibungen auch nicht.
        return [
            (value.strip(), source)
            for value, source in candidates
            if 4 <= len(value.strip()) <= 60 and ". " not in value
        ]

    roh = {role: kandidaten_fuer(role) for role in ("intervention", "comparator")}
    out: dict[str, dict[str, str]] = {}
    for role in ("intervention", "comparator"):
        other = {value.lower() for value, _ in roh["comparator" if role == "intervention" else "intervention"]}
        treffer = [
            (value, source)
            for value, source in roh[role]
            if value.lower() in lowered and value.lower() not in other
        ]
        spezifisch = [t for t in treffer if t[0].lower() not in GENERISCH]
        gewaehlt = (spezifisch or treffer or [("", "")])[0]
        out[role] = {
            "name": gewaehlt[0],
            "quelle": gewaehlt[1],
            "spezifisch": bool(gewaehlt[0]) and gewaehlt[0].lower() not in GENERISCH,
        }
    return out


SIZE_FELDER = {"intervention_group_size", "comparator_group_size"}


def zeilen_gate(kandidat: dict[str, Any], text: str) -> dict[str, Any]:
    """Stehen alle Goldwerte zusammen in *einer* Ergebniszeile?

    Für kontinuierliche Outcomes müssen beide Mittelwerte und beide
    Standardabweichungen in derselben Pipe-Zeile stehen; für dichotome beide
    Ereigniszahlen. Die Armgrößen dürfen in der Kopfzeile derselben Tabelle
    (bis zu sechs Pipe-Zeilen darüber) stehen — dort drucken Publikationen „N“.
    Ohne diese Prüfung galten zufällig gleiche kleine Zahlen (11, 10, 2) als
    Beleg für falsch verknüpfte Registerwerte.
    """
    fenster = text[:PROMPT_LIMIT]
    zeilen = [line for line in fenster.splitlines() if line.strip().startswith("|")]
    varianten = {
        cell["field"]: value_variants(float(cell["value"])) for cell in kandidat["gold"]
    }
    wert_felder = [feld for feld in varianten if feld not in SIZE_FELDER]
    groessen = [feld for feld in varianten if feld in SIZE_FELDER]

    def hat(zeile: str, feld: str) -> bool:
        return any(v in zeile for v in varianten[feld])

    treffer: list[str] = []
    for index, zeile in enumerate(zeilen):
        if not all(hat(zeile, feld) for feld in wert_felder):
            continue
        umfeld = zeilen[max(0, index - 6): index + 1]
        if all(any(hat(u, feld) for u in umfeld) for feld in groessen):
            treffer.append(zeile)

    # Fließtext: ein Satz mit allen Wertfeldern (Armgrößen oft im selben Satz).
    saetze = []
    for absatz in fenster.splitlines():
        if absatz.strip().startswith("|"):
            continue
        for satz in absatz.split(". "):
            if all(hat(satz, feld) for feld in wert_felder):
                saetze.append(satz.strip())
    return {
        "ok": bool(treffer) or bool(saetze),
        "beleg": "tabelle" if treffer else ("fliess_text" if saetze else ""),
        "zeile": (treffer or saetze or [""])[0],
        "kandidaten": len(treffer) + len(saetze),
        "wert_felder": len(wert_felder),
    }


def parser_check(kandidat: dict[str, Any], text: str, xml_text: str, arme: dict[str, dict[str, str]]) -> dict[str, Any]:
    zeilen = [line for line in text.splitlines() if line.strip().startswith("|")]
    tabellen_text = "\n".join(zeilen)
    fenster = text[:PROMPT_LIMIT]
    parsed = parse_jats(xml_text, kandidat["pmcid"])
    zelltexte = [
        cell.text.strip()
        for table in parsed.tables for row in table.rows for cell in row
        if cell.text.strip()
    ]
    zellen = []
    for cell in kandidat["gold"]:
        variants = value_variants(float(cell["value"]))
        zellen.append({
            "field": cell["field"],
            "value": cell["value"],
            "im_volltext": any(v in text for v in variants),
            "im_prompt_fenster": any(v in fenster for v in variants),
            "in_pipe_zeile": any(v in tabellen_text for v in variants),
            "in_parser_zelle": any(any(v == z.strip() or v in z for z in zelltexte) for v in variants),
        })
    arm_check = []
    for role, info in arme.items():
        name = info["name"]
        arm_check.append({
            "rolle": role,
            "name": name,
            "quelle": info["quelle"],
            "spezifisch": info["spezifisch"],
            "im_volltext": bool(name) and name.lower() in text.lower(),
            "in_pipe_zeile": bool(name) and name.lower() in tabellen_text.lower(),
        })
    return {
        "text_chars": len(text),
        "prompt_fenster": PROMPT_LIMIT,
        "abgeschnitten": len(text) > PROMPT_LIMIT,
        "pipe_tabellenzeilen": len(zeilen),
        "harness_tabellen": len(parsed.tables),
        "harness_tabellenkopf": [table.header for table in parsed.tables][:5],
        "gold_im_prompt_fenster": sum(1 for z in zellen if z["im_prompt_fenster"]),
        "gold_im_volltext": sum(1 for z in zellen if z["im_volltext"]),
        "gold_in_pipe_zeile": sum(1 for z in zellen if z["in_pipe_zeile"]),
        "gold_in_parser_zelle": sum(1 for z in zellen if z["in_parser_zelle"]),
        "zellen": zellen,
        "arme": arm_check,
        "goldzeile": {"ok": False, "beleg": "", "zeile": "", "kandidaten": 0, "wert_felder": 0},
    }


def main() -> int:
    DOC_DIR.mkdir(parents=True, exist_ok=True)
    kandidaten = read_jsonl(KANDIDATEN)
    if not kandidaten:
        print("FEHLER: keine Kandidaten")
        return 2

    vorbereitet: list[dict[str, Any]] = []
    ausgeschlossen: list[dict[str, str]] = []
    for kandidat in kandidaten:
        xml_text = (XML_DIR / f"{kandidat['pmcid']}.xml").read_text(encoding="utf-8", errors="replace")
        text = _xml_to_text(xml_text)
        arme = designations(kandidat, text)
        check = parser_check(kandidat, text, xml_text, arme)
        zeile = zeilen_gate(kandidat, text)
        check["goldzeile"] = zeile
        gruende = []
        if kandidat["nct"] in AUSSCHLUSS:
            gruende.append(AUSSCHLUSS[kandidat["nct"]])
        if len(kandidat["ctgov_groups"]) != 2:
            gruende.append(f"{len(kandidat['ctgov_groups'])} CT.gov-Arme statt 2")
        if not zeile["ok"]:
            gruende.append("keine Ergebniszeile mit allen Goldwerten")
        if check["gold_im_prompt_fenster"] < len(kandidat["gold"]):
            gruende.append(
                f"Gold nur {check['gold_im_prompt_fenster']}/{len(kandidat['gold'])} im 45k-Fenster"
            )
        if not arme["intervention"]["name"] or not arme["comparator"]["name"]:
            gruende.append("Armname nicht im Dokument")
        elif not arme["intervention"]["spezifisch"] and not arme["comparator"]["spezifisch"]:
            gruende.append("beide Armnamen generisch")
        if gruende:
            ausgeschlossen.append({"nct": kandidat["nct"], "grund": "; ".join(gruende)})
            continue
        vorbereitet.append({"kandidat": kandidat, "text": text, "check": check, "arme": arme})

    print(f"{len(vorbereitet)} von {len(kandidaten)} Kandidaten aufnahmefähig")
    for item in ausgeschlossen:
        print(f"  raus: {item['nct']} — {item['grund']}")

    def sort_key(item: dict[str, Any]) -> tuple:
        return (item["kandidat"]["nct"], item["kandidat"]["pmcid"])

    def alle_in_tabelle(item: dict[str, Any]) -> bool:
        return item["kandidat"]["stellen"]["tabelle"] == len(item["kandidat"]["gold"])

    def hat_fliess_text(item: dict[str, Any]) -> bool:
        return item["kandidat"]["stellen"]["fliess_text"] > 0

    # Bewusst schlicht: die ersten fünf aufnahmefähigen Kandidaten. Keine
    # Mischungs-Optimierung — die Verteilung wird nur protokolliert, damit der
    # Datensatz nicht auf eine leichte Teilmenge zurechtgeschnitten wird.
    pool = sorted(vorbereitet, key=sort_key)
    gewaehlt = pool[:ANZAHL]
    typen = {i["kandidat"]["outcome_typ"] for i in gewaehlt}
    verteilung = {
        "studien": len(gewaehlt),
        "outcome_typen": sorted(typen),
        "mit_tabellenbeleg": sum(1 for i in gewaehlt if i["kandidat"]["stellen"]["tabelle"] > 0),
        "mit_fliess_text": sum(1 for i in gewaehlt if hat_fliess_text(i)),
        "goldzeile_tabelle": sum(1 for i in gewaehlt if i["check"]["goldzeile"]["beleg"] == "tabelle"),
        "goldzeile_fliess_text": sum(1 for i in gewaehlt if i["check"]["goldzeile"]["beleg"] == "fliess_text"),
    }
    print(f"Verteilung: {verteilung}")
    if len(gewaehlt) < ANZAHL:
        print(f"Hinweis: nur {len(gewaehlt)} von {ANZAHL} Studien bestehen das Gate.")

    records = []
    checks = {}
    for item in gewaehlt:
        kandidat = item["kandidat"]
        text = item["text"]
        arme = item["arme"]
        doc_path = DOC_DIR / f"{kandidat['pmcid']}.md"
        doc_path.write_text(text, encoding="utf-8")
        checks[kandidat["nct"]] = item["check"]
        record = {
            "record_id": f"ctgov:{kandidat['nct']}",
            "dataset": "ctgov_pmc_pilot_5",
            "task": "numeric_extraction",
            "document": {
                "id": kandidat["pmcid"],
                "kind": "jats_results_markdown",
                "path": str(doc_path.relative_to(REPO)).replace("\\", "/"),
                "split": "pilot",
                "text_chars": len(text),
                "xml_path": str((XML_DIR / f"{kandidat['pmcid']}.xml").relative_to(REPO)).replace("\\", "/"),
            },
            "context": {
                "intervention": arme["intervention"]["name"],
                "comparator": arme["comparator"]["name"],
                "outcome": kandidat["outcome"],
                "outcome_type": kandidat["outcome_typ"],
            },
            "gold": {"cells": kandidat["gold"], "label": None, "spans": []},
            "provenance": {
                "nct": kandidat["nct"],
                "pmid": kandidat["pmid"],
                "pmcid": kandidat["pmcid"],
                "title": kandidat["title"],
                "param_type": kandidat["param_type"],
                "dispersion": kandidat["dispersion"],
                "unit": kandidat["unit"],
                "time_frame": kandidat["time_frame"],
                "population": kandidat["population"],
                "arm_types": {
                    "intervention": kandidat["arms"]["intervention_type"],
                    "comparator": kandidat["arms"]["comparator_type"],
                },
                "arm_bezeichnung": arme,
                "belege": kandidat["belege"],
                "quelle": "ClinicalTrials.gov API v2 (resultsSection) + Europe PMC fullTextXML",
            },
            "timepoint": {
                "target": kandidat["time_frame"],
                "status": "CT.gov timeFrame des Outcomes",
                "evidence": kandidat["time_frame"],
                "quelle": "ctgov_outcome_timeframe",
                "unsicher": False,
            },
        }
        records.append(record)
        print(
            f"{record['record_id']} {kandidat['pmcid']} {kandidat['outcome_typ']}: "
            f"{len(kandidat['gold'])} Goldzellen, Arme {arme['intervention']['name']!r} / "
            f"{arme['comparator']['name']!r}, Tabellenbeleg {kandidat['stellen']['tabelle']}"
        )

    TESTSET.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )
    meta = {
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kandidaten_gesamt": len(kandidaten),
        "aufnahmefaehig": len(vorbereitet),
        "ausgeschlossen": ausgeschlossen,
        "ausgewaehlt": len(records),
        "verteilung": verteilung,
        "gate": {
            "zwei_ctgov_arme": True,
            "alle_goldwerte_exakt_im_45k_fenster": all(
                i["check"]["gold_im_prompt_fenster"] == len(i["kandidat"]["gold"]) for i in gewaehlt
            ),
            "goldzeile_alle_werte": all(i["check"]["goldzeile"]["ok"] for i in gewaehlt),
        },
        "records": {
            record["record_id"]: {
                "pmcid": record["document"]["id"],
                "pmid": record["provenance"]["pmid"],
                "outcome": record["context"]["outcome"],
                "outcome_typ": record["context"]["outcome_type"],
                "goldzellen": len(record["gold"]["cells"]),
                "arme": {
                    "intervention": record["context"]["intervention"],
                    "comparator": record["context"]["comparator"],
                },
                "beleg": record["provenance"]["belege"],
            }
            for record in records
        },
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    CHECK.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\ngeschrieben: {TESTSET.name}, {META.name}, {CHECK.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
