#!/usr/bin/env python3
"""Harness v3 (Modelllauf, TUDaGPT2) ueber die Studien der UI-Demo.

Frage: Findet ein Modell in den Volltexten der UI-Demo
(Dexmedetomidin vs Placebo, POD) die Ereigniszahlen, die der Regelleser
nicht gelesen hat - und schweigt es bei Reviews und Protokollen?

Drei Schritte, getrennt aufrufbar:

    python scripts/harness_ui_demo_tudagpt2.py bauen       # Records, offline
    python scripts/harness_ui_demo_tudagpt2.py lauf        # Netz, Kosten
    python scripts/harness_ui_demo_tudagpt2.py auswerten   # offline

`lauf` ist der einzige Schritt mit Netz und ruft je Record genau einmal
`harness_v3.model_run` (GLM 5.3, reasoning_effort low, Temperatur 0). Er ist
resumierbar. `auswerten` faehrt die gespeicherten Antworten durch die volle
v3-Pipeline (Verifikation gegen den Text, Endpunkt-, Arm-, Prozent- und
Baselinepruefung) und vergleicht mit dem gedruckten Wert, den die
Abstinenz-Diagnose vom 2026-12-11 von Hand belegt hat. Gold im Sinne des
Benchmarks gibt es nicht; die Vergleichswerte stehen unten als Konstante
und sind nicht im Prompt.

Die Dokumente sind nicht Teil des Benchmarks (keine Holdout-Frage); der
Lauf geht darum ueber `run_answers`, nicht ueber den Split der CLI.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

from research_agent.meta import review, review_ursache  # noqa: E402
from research_agent.meta import review_ui  # noqa: E402

DEMO = WURZEL / "data" / "meta_nachbau" / "ui_demo_20261210"
ZIEL = DEMO / "harness_tudagpt2_20261211"
MODELL = "gwdg/glm-5.3"

# Von Hand belegte, gedruckte Werte (Abstinenz-Diagnose 2026-12-11 und
# Plausibilitaetsbericht). Intervention = Dexmedetomidin. Nur zum Vergleich
# nach dem Lauf, nie im Prompt.
GEDRUCKT = {
    "PMC12691621": (32, 174, 57, 174),
    "PMC12922267": (9, 92, 19, 91),
    "PMC13723177": (5, 35, 13, 35),
    "PMC10902989": (20, None, 20, None),
    "PMC11080087": (3, 36, 2, 36),
    "PMC13641108": (7, 47, 17, 49),
    "PMC13496124": (12, 116, 24, 116),
    "PMC13450604": (17, 422, 32, 412),
    "PMC12574253": (10, 72, 20, 73),
}


def _studien():
    zustand = review.lade_review(str(DEMO))
    gesehen, aus = set(), []
    for eintrag in list(zustand.get("zeilen") or []) + list(zustand.get("abstinenz") or []):
        sid = eintrag.get("source_id")
        if sid and sid not in gesehen:
            gesehen.add(sid)
            aus.append(sid)
    return zustand, aus


def bauen() -> int:
    zustand, studien = _studien()
    pico = zustand["pico"]
    db = str(DEMO / "lauf.db")
    nach_abstinenz = {a["source_id"]: a for a in zustand.get("abstinenz") or []}
    mit_zeile = {z["source_id"] for z in zustand.get("zeilen") or []}
    ZIEL.mkdir(parents=True, exist_ok=True)
    records, fehlend = [], []
    for sid in studien:
        pfad = DEMO / "volltexte" / ("%s.txt" % sid)
        if not pfad.exists():
            fehlend.append(sid)
            continue
        text = pfad.read_text(encoding="utf-8", errors="replace")
        ursache = ""
        if sid not in mit_zeile and sid in nach_abstinenz:
            ursache = review_ursache.ordne_ein(
                text, pico, review_ui._kandidaten(text, pico, None))["art"]
        records.append({
            "record_id": "uidemo:%s" % sid,
            "dataset": "ui_demo_20261210",
            "task": "numeric_extraction",
            "document": {"id": sid, "kind": "volltext_markdown",
                         "path": str(pfad.relative_to(WURZEL)).replace("\\", "/"),
                         "text_chars": len(text)},
            "context": {"intervention": pico["intervention"],
                        "comparator": pico["comparison"],
                        "outcome": "Postoperative delirium",
                        "outcome_type": "binary"},
            "timepoint": {"target": "primary time point of the trial "
                          "(if not stated: the last reported time point)"},
            "gold": {"cells": [], "label": None, "spans": []},
            "ui_demo": {"mit_zeile": sid in mit_zeile, "ursache": ursache},
        })
    with (ZIEL / "records.jsonl").open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print("%d Records geschrieben, ohne Volltextdatei: %s" % (len(records), fehlend or "-"))
    print(Counter(r["ui_demo"]["ursache"] or "mit_zeile" for r in records))
    return 0


def _records():
    with (ZIEL / "records.jsonl").open(encoding="utf-8") as handle:
        return [json.loads(z) for z in handle if z.strip()]


def lauf(limit: int) -> int:
    from research_agent.harness_v3.model_run import run_answers

    records = _records()[:limit]
    start = time.time()

    def fortschritt(position, gesamt, zeile, zellen):
        print("%3d/%d %-22s %-14s %5.1fs  %d Zellen  %d/%d Token" % (
            position, gesamt, zeile["record_id"], zeile["status"],
            zeile.get("elapsed_s") or 0, zellen, zeile.get("prompt_tokens") or 0,
            zeile.get("completion_tokens") or 0), flush=True)

    zeilen = run_answers(records, ZIEL / "answers.jsonl", repo_root=WURZEL,
                         model=MODELL, temperature=0.0, reasoning_effort="low",
                         progress=fortschritt)
    meta = {"modell": MODELL, "reasoning_effort": "low", "temperatur": 0.0,
            "records": len(records), "neu_geschrieben": len(zeilen),
            "sekunden": round(time.time() - start, 1),
            "prompt_tokens": sum(z.get("prompt_tokens") or 0 for z in zeilen),
            "completion_tokens": sum(z.get("completion_tokens") or 0 for z in zeilen),
            "status": dict(Counter(z["status"] for z in zeilen))}
    (ZIEL / "run_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))
    return 0


def _zahl(roh):
    from research_agent.harness_v3.schema import number_value
    wert = number_value(str(roh or ""))
    return None if wert is None else (int(wert) if float(wert).is_integer() else wert)


def _vier(zellen, nur_verifiziert=True):
    """(e_i, n_i, e_k, n_k); ohne Verifikation (`VERIFIED`) zaehlt eine Zelle
    nicht - `INSUFFICIENT_EVIDENCE` ist kein Beleg."""
    wert = {}
    for zelle in zellen:
        if nur_verifiziert and zelle.get("verification") != "VERIFIED":
            continue
        wert.setdefault(zelle["field"], zelle)
    def v(name):
        z = wert.get(name)
        return None if z is None else _zahl(z.get("raw", z.get("raw_value")))
    return (v("intervention_events"), v("intervention_group_size"),
            v("comparator_events"), v("comparator_group_size"))


def auswerten() -> int:
    from research_agent.harness_v3.model_run import (
        ReplayCandidateExtractor, load_answers, predictions_from_results)
    from research_agent.harness_v3.pipeline import run_pipeline

    records = _records()
    antworten = load_answers(ZIEL / "answers.jsonl")
    nutzbar = [r for r in records if (antworten.get(r["record_id"]) or {}).get("answer") is not None]
    extraktor = ReplayCandidateExtractor(
        {rid: z.get("answer") for rid, z in antworten.items() if z.get("answer") is not None})
    ergebnisse = run_pipeline(nutzbar, repo_root=WURZEL, extractor=extraktor)
    vorhersage = predictions_from_results(ergebnisse)

    zeilen = []
    for record in records:
        rid, sid = record["record_id"], record["document"]["id"]
        antwort = antworten.get(rid) or {}
        roh = antwort.get("answer")
        roh_zellen = len(roh.get("cells") or []) if isinstance(roh, dict) else 0
        zellen = (vorhersage.get(rid) or {}).get("predicted", {}).get("cells", [])
        vier = _vier(zellen)
        modell = _vier([{"field": c.get("field"), "raw": c.get("raw_value")}
                        for c in ((roh or {}).get("cells") or []) if isinstance(c, dict)]
                       if isinstance(roh, dict) else [], nur_verifiziert=False)
        soll = GEDRUCKT.get(sid)

        def urteil_fuer(werte):
            if soll is None:
                return "still_ok" if all(x is None for x in werte) else "zahl_ohne_sollwert"
            paare = [(a, b) for a, b in zip(werte, soll) if b is not None]
            if all(a is None for a in werte):
                return "verpasst"
            if any(a is not None and a != b for a, b in paare):
                return "falsch"
            if all(a == b for a, b in paare):
                return "richtig"
            return "teilweise"
        urteil = urteil_fuer(vier)
        zeilen.append({"source_id": sid, "ursache": record["ui_demo"]["ursache"] or "mit_zeile",
                       "status": antwort.get("status", "fehlt"), "roh_zellen": roh_zellen,
                       "modell_roh": modell, "urteil_roh": urteil_fuer(modell),
                       "verifiziert": vier, "gedruckt": soll, "urteil": urteil,
                       "zellen": zellen})
    zaehler = Counter(z["urteil"] for z in zeilen)
    roh_zaehler = Counter(z["urteil_roh"] for z in zeilen)
    (ZIEL / "auswertung.json").write_text(json.dumps(
        {"urteile_verifiziert": dict(zaehler), "urteile_modell_roh": dict(roh_zaehler),
         "studien": zeilen}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    for z in sorted(zeilen, key=lambda z: (z["gedruckt"] is None, z["ursache"], z["source_id"])):
        print("%-12s %-20s modell=%-24s %-18s verifiziert=%-24s %-18s gedruckt=%s" % (
            z["source_id"], z["ursache"], z["modell_roh"], z["urteil_roh"],
            z["verifiziert"], z["urteil"], z["gedruckt"] or "-"))
    print("modell roh:", dict(roh_zaehler))
    print("verifiziert:", dict(zaehler))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("schritt", choices=("bauen", "lauf", "auswerten"))
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    if args.schritt == "bauen":
        return bauen()
    if args.schritt == "lauf":
        return lauf(args.limit)
    return auswerten()


if __name__ == "__main__":
    raise SystemExit(main())
