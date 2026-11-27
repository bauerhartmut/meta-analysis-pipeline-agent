#!/usr/bin/env python3
"""Phase 3: Belegvorschau je Goldzelle für die manuelle Bewertung.

Zeigt je Studie die CT.gov-Zellen und die Stellen im gerenderten Volltext, an
denen die Werte exakt vorkommen — Tabelle mit Kopfzeile und Nachbarzeilen,
Fließtext als Satz. Dazu eine **Vorschlagsdiagnose**, die nur der Sortierung
dient und im Audit bestätigt oder verworfen werden muss:

* ``R1_tabelle``   — eine Pipe-Zeile enthält alle Wertfelder, Armgrößen im Kopf
* ``R1_text``      — ein Satz enthält alle Wertfelder
* ``R2_naehe``     — Wertfelder verteilen sich auf zwei bis drei aufeinander
                     folgende Zeilen/Sätze derselben Tabelle
* ``U1_mehrfach``  — mehrere verschiedene Zeilen passen (Arm/Zeitpunkt offen)
* ``U3_fehlt``     — mindestens ein Wertfeld kommt im Dokument nicht exakt vor

Aufruf::

    python audit_vorschau.py --ids NCT00139997,NCT00982228
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parent
PILOT = BENCH / "extended_benchmark" / "ctgov_pmc_pilot_5"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(PILOT))

from research_agent.coverage.manager import _xml_to_text  # noqa: E402
from suche_kandidaten import value_variants, xml_for  # noqa: E402

KANDIDATEN = HERE / "pool_kandidaten.jsonl"
SIZE_FELDER = {"intervention_group_size", "comparator_group_size"}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def saetze(text: str) -> list[str]:
    out: list[str] = []
    for absatz in text.splitlines():
        if absatz.strip().startswith("|"):
            continue
        for satz in absatz.split(". "):
            if satz.strip():
                out.append(satz.strip())
    return out


def diagnose(varianten: dict[str, list[str]], zeilen: list[str], text_saetze: list[str]) -> dict[str, Any]:
    wert = [f for f in varianten if f not in SIZE_FELDER]
    groessen = [f for f in varianten if f in SIZE_FELDER]

    def hat(haystack: str, feld: str) -> bool:
        return any(v in haystack for v in varianten[feld])

    zeilen_treffer = []
    for index, zeile in enumerate(zeilen):
        if all(hat(zeile, f) for f in wert):
            umfeld = zeilen[max(0, index - 6): index + 1]
            if all(any(hat(u, f) for u in umfeld) for f in groessen):
                zeilen_treffer.append((index, "tabelle"))
    satz_treffer = [(s, "text") for s in text_saetze if all(hat(s, f) for f in wert)]

    # Nähe: zwei aufeinanderfolgende Zeilen decken zusammen alle Wertfelder ab.
    naehe = []
    for i in range(len(zeilen) - 1):
        zusammen = zeilen[i] + " " + zeilen[i + 1]
        if all(hat(zusammen, f) for f in wert) and any(hat(zeilen[i], f) for f in wert):
            naehe.append(i)

    fehlend = [f for f in varianten if not any(hat(z, f) for z in zeilen) and not any(hat(s, f) for s in text_saetze)]
    if fehlend:
        status = "U3_fehlt"
    elif len(zeilen_treffer) > 1 or len(satz_treffer) > 1:
        status = "U1_mehrfach"
    elif zeilen_treffer:
        status = "R1_tabelle"
    elif satz_treffer:
        status = "R1_text"
    elif naehe:
        status = "R2_naehe"
    else:
        status = "U1_mehrfach"
    return {
        "status": status,
        "zeilen_treffer": [i for i, _ in zeilen_treffer],
        "satz_treffer": [s for s, _ in satz_treffer][:3],
        "naehe": naehe[:3],
        "fehlend": fehlend,
    }


def zeige(
    eintrag: dict[str, Any],
    zeilen: list[str],
    text_saetze: list[str],
    fenster_zeilen: list[str],
    fenster_saetze: list[str],
) -> None:
    outcome = eintrag["outcome"]
    varianten = {cell["field"]: value_variants(float(cell["value"])) for cell in outcome["gold"]}
    diag = diagnose(varianten, zeilen, text_saetze)
    pool_fenster = "\n".join(fenster_zeilen) + "\n" + "\n".join(fenster_saetze)
    ausserhalb = [
        feld for feld, werte in varianten.items()
        if any(v in "\n".join(zeilen) + "\n" + "\n".join(text_saetze) for v in werte)
        and not any(v in pool_fenster for v in werte)
    ]
    print("=" * 110)
    print(f"{eintrag['nct']} {eintrag['pmcid']}  Vorschlag: {diag['status']}  fehlend: {diag['fehlend']}")
    print(f"  außerhalb 45k-Fenster: {ausserhalb or 'nein'}")
    print(f"  Outcome: {outcome['outcome']}")
    print(f"  Zeitpunkt: {outcome['time_frame']} | Population: {outcome['population'][:120]}")
    print(f"  Arme: {outcome['arm_titel'][0]} vs {outcome['arm_titel'][1]} ({outcome['param_type']})")
    print("  Gold: " + ", ".join(f"{c['field'].replace('intervention_','I_').replace('comparator_','C_')}={c['value']}" for c in outcome["gold"]))
    gezeigt = 0
    for index in diag["zeilen_treffer"][:1] + diag["naehe"][:1]:
        gezeigt += 1
        for j in range(max(0, index - 8), min(len(zeilen), index + 3)):
            print(f"   {'>>' if j == index else '  '} {zeilen[j][:250]}")
        print("   ---")
    for satz in diag["satz_treffer"][:1]:
        gezeigt += 1
        print(f"   >> TEXT: {satz[:400]}")
    if not gezeigt:
        # Nichts gefunden: nächste Zeilen mit mindestens einem Goldwert zeigen
        for index, zeile in enumerate(zeilen):
            treffer = sum(1 for f, vs in varianten.items() if any(v in zeile for v in vs))
            if treffer >= max(1, len(varianten) - 2):
                print(f"   ~~ {zeile[:250]}")
                break


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", default="", help="Komma-getrennte NCT-IDs; leer = alle aus stichprobe.json")
    parser.add_argument("--download", action="store_true", help="fehlende XML vorher laden")
    args = parser.parse_args()

    kandidaten = {e["nct"]: e for e in read_jsonl(KANDIDATEN)}
    if args.ids:
        ids = [value.strip() for value in args.ids.split(",") if value.strip()]
    else:
        stichprobe = json.loads((HERE / "stichprobe.json").read_text(encoding="utf-8"))
        ids = [e["nct"] for e in stichprobe["studien"]]

    for nct in ids:
        eintrag = kandidaten.get(nct)
        if not eintrag:
            print(f"{nct}: nicht im Kandidatenpool")
            continue
        try:
            xml_text = xml_for(eintrag["pmcid"])
        except Exception as error:  # noqa: BLE001
            print(f"{nct}: XML-Fehler {type(error).__name__}: {error}")
            continue
        text = _xml_to_text(xml_text)
        zeilen = [line for line in text.splitlines() if line.strip().startswith("|")]
        fenster = text[:45000]
        fenster_zeilen = [line for line in fenster.splitlines() if line.strip().startswith("|")]
        zeige(eintrag, zeilen, saetze(text), fenster_zeilen, saetze(fenster))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
