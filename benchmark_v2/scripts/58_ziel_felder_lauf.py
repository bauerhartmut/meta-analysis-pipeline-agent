"""Schritt 58: Validierungslauf Arm B + Ziel-Felder im Prompt (57 Aufrufe).

Arm B des A/B-Laufs (Schritt 52) liefert alles, was zum Outcome-Typ passt. Der
Trockenlauf in Schritt 55 zeigt: filtert man nachtraeglich auf die Feldnamen des
Auftrags, fallen 42 der 50 False Positives weg (F1 0,8435 -> 0,9282), und der
Ziel-Feldsatz im **Prompt** ist die Variante, die diesen Effekt wirklich erzeugt,
weil das Modell das Reasoning-Budget nicht an ungefragte Felder verliert.

Dieser Lauf misst genau das: dieselbe Eingabe wie Arm B (alle JATS-Tabellen plus
Ergebnis-Absaetze, Budget 14000), aber mit `ZIEL-FELDER`-Block und
`FELD_REGEL` in der Kopfzeile (`jats_eingabe.kopfzeile`, Quelle `auftrag`).
Keine `abstain`-Pflicht: Stufe 2 hat gezeigt, dass eine Verneinungspflicht den
Recall zerstoert.

Kein Retry-Sturm: `--workers 1` (der 2-Thread-Lauf brachte 48x429 und 28x503),
reasoning_effort `low`, gleiches Modell und Tokenlimit wie im A/B-Lauf.

`--pruefen` baut die Prompts ohne Netz und schreibt Hashes; der Lauf startet nur
nach bestandener Pruefung.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

from extended_benchmark import run_extended_extraction as R  # noqa: E402
from research_agent.config import get_config  # noqa: E402

import auftragsstatus as Z  # noqa: E402
import jats_eingabe as E  # noqa: E402
import jats_tabellen as JT  # noqa: E402

LAUF = ROOT / "experiments" / "v8" / "run_ziel_felder"
AUS = ROOT / "audits" / "goldluecken_20261205"
MODELL = "glm"
EFFORT = "low"
BUDGET = 14000

_spez = importlib.util.spec_from_file_location("ab52", SCRIPTS / "52_ab_lauf.py")
AB = importlib.util.module_from_spec(_spez)
_spez.loader.exec_module(AB)
BELEG = AB.BELEG


def ziel(record: dict) -> str:
    target = str(((record.get("timepoint") or {}).get("target")) or "").strip()
    return "" if "not stated" in target.lower() else target


def eingabe_von(record: dict, tabellen: dict[str, list[dict]], cache: dict[str, str]) -> dict:
    pmcid = (record.get("document") or {}).get("id") or ""
    return E.baue_eingabe(record, tabellen.get(pmcid, []), AB.text_von(record, cache),
                          budget=BUDGET, felder_quelle="auftrag")


def prompt_fuer(record: dict, tabellen, cache) -> str:
    basis = dict(limit=60000, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel(record) or None, fallback=True,
                 cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                 n_explizit=False)
    return R.build_prompt(record, eingabe_von(record, tabellen, cache)["text"], **basis) + BELEG


def inhalt_lesbar(ergebnis: dict) -> bool:
    _zellen, fehler = R.parse_cells(str(ergebnis.get("content") or ""))
    return not (R.json_kaputt(fehler) or fehler == "keine_zellen")


def pruefe(records: list[dict]) -> dict:
    LAUF.mkdir(parents=True, exist_ok=True)
    tabellen = JT.alle_tabellen()
    cache: dict[str, str] = {}
    zeilen = []
    for rec in records:
        eingabe = eingabe_von(rec, tabellen, cache)
        prompt = prompt_fuer(rec, tabellen, cache)
        zeilen.append({
            "record_id": rec["record_id"],
            "pmcid": (rec.get("document") or {}).get("id"),
            "eingabe_zeichen": eingabe["zeichen"],
            "prompt_zeichen": len(prompt),
            "tabellen": len(eingabe["tabellen"]),
            "absaetze": eingabe["absaetze"],
            "ziel_felder": eingabe["ziel_felder"],
            "hat_zielfelder": "ZIEL-FELDER (" in prompt,
            "hat_feldregel": "ZIEL-FELDER: nur die oben genannten" in prompt,
            "hat_evidence": "Evidence (binding)" in prompt and "verbatim_quote" in prompt,
            "hat_abstain": "abstain" in prompt.lower(),
            "sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        })
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    konfig = {
        "modell": MODELL, "modell_id": R.MODELS[MODELL]["id"], "max_tokens": R.MODELS[MODELL]["max_tokens"],
        "temperature": 0.0, "reasoning_effort": EFFORT, "workers": 1,
        "records": len(records), "auftraege": len(records), "eingabe_budget": BUDGET,
        "faktor": "Ziel-Feldsatz im Prompt (Arm B + FELD_REGEL, ohne abstain-Pflicht)",
        "system_sha256": hashlib.sha256(R.SYSTEM.encode("utf-8")).hexdigest(),
        "reihenfolge": [z["record_id"] for z in zeilen],
    }
    (LAUF / "run_config.json").write_text(
        json.dumps(konfig, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    groessen = sorted(z["prompt_zeichen"] for z in zeilen)
    return {
        "records": len(records),
        "zielfelder_ok": sum(1 for z in zeilen if z["hat_zielfelder"] and z["hat_feldregel"]),
        "evidence_ok": sum(1 for z in zeilen if z["hat_evidence"]),
        "abstain_ok": sum(1 for z in zeilen if not z["hat_abstain"]),
        "eingabe_min": min(z["eingabe_zeichen"] for z in zeilen),
        "eingabe_max": max(z["eingabe_zeichen"] for z in zeilen),
        "prompt_min": groessen[0], "prompt_median": groessen[len(groessen) // 2],
        "prompt_max": groessen[-1],
        "felder_je_record": sorted({len(z["ziel_felder"]) for z in zeilen}),
        "zeilen": zeilen,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pruefen", action="store_true", help="nur Prompts bauen, kein Netz")
    parser.add_argument("--versuche", type=int, default=5)
    parser.add_argument("--leer-versuche", type=int, default=2)
    args = parser.parse_args()

    records = AB.kern_records(AB.lade_records())
    spec = dict(R.MODELS[MODELL])
    befund = pruefe(records)
    print(f"{befund['records']} Records, {befund['records']} Auftraege | "
          f"Ziel-Felder im Prompt {befund['zielfelder_ok']}/{befund['records']} | "
          f"Belegpflicht {befund['evidence_ok']}/{befund['records']} | "
          f"ohne abstain {befund['abstain_ok']}/{befund['records']} | "
          f"Eingabe {befund['eingabe_min']}-{befund['eingabe_max']} Zeichen | "
          f"Prompt {befund['prompt_min']}-{befund['prompt_max']} (median {befund['prompt_median']}) | "
          f"Felder je Record {befund['felder_je_record']}", flush=True)
    if (befund["zielfelder_ok"] != befund["records"] or befund["evidence_ok"] != befund["records"]
            or befund["abstain_ok"] != befund["records"]):
        print("ABBRUCH: Prompt nicht sauber gebaut", flush=True)
        return 2
    if args.pruefen:
        (AUS / "ziel_felder_lauf_pruefung.json").write_text(
            json.dumps({k: v for k, v in befund.items() if k != "zeilen"},
                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("PRUEFUNG: keine Anfrage gesendet")
        return 0

    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    plan = [(rec, "Z") for rec in records]
    ziel_datei = LAUF / "antworten.jsonl"
    kennungen = [f"{rec['record_id']}|Z" for rec, _arm in plan]
    zustand = Z.lade_zustand(kennungen, antworten=ziel_datei, pruefe_inhalt=inhalt_lesbar)
    ausstehend = [(rec, arm) for (rec, arm), k in zip(plan, kennungen)
                  if zustand[k]["zustand"] is Z.Zustand.OFFEN]
    print(f"{len(plan) - len(ausstehend)} erledigt, {len(ausstehend)} offen, 1 Thread", flush=True)

    tabellen = JT.alle_tabellen()
    cache: dict[str, str] = {}
    nach_kennung = {f"{rec['record_id']}|Z": rec for rec, _arm in plan}
    auftraege = [Z.Auftrag(kennung=f"{rec['record_id']}|Z", record_id=rec["record_id"], arm="Z")
                 for rec, _arm in ausstehend]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        rec = nach_kennung[auftrag.kennung]
        ergebnis = dict(R._call_once(spec, prompt_fuer(rec, tabellen, cache), key, base,
                                     timeout=300.0, reasoning_effort=EFFORT))
        ergebnis["reasoning_effort"] = EFFORT
        return ergebnis

    def bei_erfolg(auftrag: Z.Auftrag, ergebnis: dict) -> None:
        zeile = {
            "record_id": auftrag.record_id, "model": MODELL, "arm": auftrag.arm,
            "http_status": ergebnis.get("http_status"),
            "content": ergebnis.get("content") or "",
            "finish_reason": ergebnis.get("finish_reason"),
            "completion_tokens": ergebnis.get("completion_tokens"),
            "reasoning_tokens": ergebnis.get("reasoning_tokens"),
            "reasoning_effort": ergebnis.get("reasoning_effort"),
            "request_id": ergebnis.get("request_id"),
            "versuche": auftrag.versuche, "elapsed_s": ergebnis.get("elapsed_s"),
        }
        with schreibsperre:
            with ziel_datei.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
                fh.flush()

    politik = Z.Politik(max_versuche=args.versuche, leer_max_versuche=args.leer_versuche,
                        max_parallel=1, start_parallel=1)
    bericht = Z.verarbeite(auftraege, ruf, politik=politik,
                           protokoll=Z.Protokoll(LAUF / "aufrufe.jsonl"),
                           bei_erfolg=bei_erfolg, parallel=1, pruefe_inhalt=inhalt_lesbar)
    zusammenfassung = bericht.als_dict()
    zusammenfassung.update({"auftraege_gesamt": len(plan),
                            "erledigt_vorher": len(plan) - len(ausstehend), "effort": EFFORT})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
