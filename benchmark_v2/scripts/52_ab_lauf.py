"""Schritt 52: Ein-Faktor-A/B auf den 57 Kern-Records mit XML.

Arm A = bisheriger Volltext-Prompt (v8, Quellenangabe), Arm B = strukturierte
JATS-Eingabe (`jats_eingabe.py`) **plus Belegpflicht je Zelle**
(`source_table_id`, `row_label`, `col_label`, `verbatim_quote`).

Beide Arme laufen mit `reasoning_effort=low`, `--workers 1`, gleichem Modell,
gleicher Temperatur und gleichem Tokenlimit; der Unterschied ist Eingabe und
Schema. Damit ist der F1-Unterschied **Eingabe plus Belegpflicht**, nicht die
Eingabe allein, und der Gatekeeper laesst sich ohne neuen Netzlauf auf Arm B
auswerten (Schritt 53).

Vor dem ersten Aufruf (`--pruefen`, ohne Netz): Prompts je Record bauen,
Laengen, Tabellenzahl, Praesenz der Belegpflicht und Hashes schreiben. Ein
Lauf ohne bestandene Pruefung startet nicht.

Wiederholung, Drosselung und Ende liegen in `auftragsstatus.py`; geschrieben
wird nur in `benchmark_v2/experiments/v8/run_ab/`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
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

ARME = ("A", "B")
LAUF = ROOT / "experiments" / "v8" / "run_ab"
MODELL = "glm"
EFFORT = "low"
BUDGET = 12000

BELEG = (
    "\nEvidence (binding): every cell names its source. Each cell object carries "
    '"source_table_id": "<the id printed in brackets above the table you read, or \\"text\\" '
    'for a sentence of the running text>", '
    '"row_label": "<the row label copied character for character from that table>", '
    '"col_label": "<the column header path copied character for character>", '
    '"verbatim_quote": "<the exact string from that row that contains the number and its sign>". '
    "Copy the number and its sign from that quote; never retype it from memory. "
    "A cell without a verbatim quote from the named table is discarded."
)


def ziel(record: dict) -> str:
    target = str(((record.get("timepoint") or {}).get("target")) or "").strip()
    return "" if "not stated" in target.lower() else target


def lade_records() -> list[dict]:
    pfad = ROOT / "experiments" / "v8" / "records_95.jsonl"
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def kern_records(records: list[dict]) -> list[dict]:
    kern = set(json.loads((ROOT / "audits" / "goldluecken_20261205" / "paarweise_kern.json")
                          .read_text(encoding="utf-8"))["ids"])
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    return [r for r in records
            if r["record_id"] in kern and (r.get("document") or {}).get("id") in xml]


def text_von(record: dict, cache: dict[str, str]) -> str:
    pfad = (record.get("document") or {}).get("path") or ""
    datei = REPO / pfad
    if str(datei) not in cache:
        cache[str(datei)] = datei.read_text(encoding="utf-8", errors="replace") if datei.is_file() else ""
    return cache[str(datei)]


def eingabe_von(record: dict, tabellen: dict[str, list[dict]], cache: dict[str, str]) -> dict:
    pmcid = (record.get("document") or {}).get("id") or ""
    return E.baue_eingabe(record, tabellen.get(pmcid, []), text_von(record, cache), budget=BUDGET)


def prompt_fuer(record: dict, arm: str, tabellen, cache) -> str:
    """A: Volltext; B: strukturierte Eingabe plus Belegpflicht."""
    basis = dict(limit=60000, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel(record) or None, fallback=True,
                 cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                 n_explizit=False)
    if arm == "A":
        return R.build_prompt(record, text_von(record, cache), **basis)
    return R.build_prompt(record, eingabe_von(record, tabellen, cache)["text"], **basis) + BELEG


def inhalt_lesbar(ergebnis: dict) -> bool:
    _zellen, fehler = R.parse_cells(str(ergebnis.get("content") or ""))
    return not (R.json_kaputt(fehler) or fehler == "keine_zellen")


def reihenfolge(records: list[dict], seed: int) -> list[tuple[dict, str]]:
    gemischt = list(records)
    random.Random(seed).shuffle(gemischt)
    plan: list[tuple[dict, str]] = []
    for i, rec in enumerate(gemischt):
        arme = ARME if i % 2 == 0 else tuple(reversed(ARME))
        plan.extend((rec, arm) for arm in arme)
    return plan


def pruefe(records: list[dict], spec: dict, seed: int) -> dict:
    LAUF.mkdir(parents=True, exist_ok=True)
    tabellen = JT.alle_tabellen()
    cache: dict[str, str] = {}
    zeilen = []
    for rec in records:
        eingabe = eingabe_von(rec, tabellen, cache)
        p_a = prompt_fuer(rec, "A", tabellen, cache)
        p_b = prompt_fuer(rec, "B", tabellen, cache)
        zeilen.append({
            "record_id": rec["record_id"],
            "pmcid": (rec.get("document") or {}).get("id"),
            "text_zeichen": len(text_von(rec, cache)),
            "eingabe_zeichen": eingabe["zeichen"],
            "tabellen": len(eingabe["tabellen"]),
            "prompt_a_zeichen": len(p_a),
            "prompt_b_zeichen": len(p_b),
            "sha_a": hashlib.sha256(p_a.encode("utf-8")).hexdigest(),
            "sha_b": hashlib.sha256(p_b.encode("utf-8")).hexdigest(),
            "b_hat_evidence": "Evidence (binding)" in p_b and "verbatim_quote" in p_b,
            "b_nutzt_eingabe": "TABELLEN (strukturiert" in p_b,
            "a_nutzt_volltext": "Publication excerpt:" in p_a and "TABELLEN (strukturiert" not in p_a,
        })
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    plan = reihenfolge(records, seed)
    konfig = {
        "modell": MODELL, "modell_id": spec["id"], "max_tokens": spec["max_tokens"],
        "temperature": 0.0, "reasoning_effort": EFFORT, "workers": 1,
        "seed": seed, "records": len(records), "auftraege": len(plan), "arme": list(ARME),
        "eingabe_budget": BUDGET,
        "faktor": "Eingabe (Volltext vs JATS-Tabellen) plus Belegpflicht in Arm B",
        "system_sha256": hashlib.sha256(R.SYSTEM.encode("utf-8")).hexdigest(),
        "reihenfolge": [f"{rec['record_id']}|{arm}" for rec, arm in plan],
    }
    (LAUF / "run_config.json").write_text(
        json.dumps(konfig, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {
        "records": len(records), "auftraege": len(plan),
        "b_evidence_ok": sum(1 for z in zeilen if z["b_hat_evidence"]),
        "b_eingabe_ok": sum(1 for z in zeilen if z["b_nutzt_eingabe"]),
        "a_volltext_ok": sum(1 for z in zeilen if z["a_nutzt_volltext"]),
        "hashes_verschieden": sum(1 for z in zeilen if z["sha_a"] != z["sha_b"]),
        "eingabe_min": min(z["eingabe_zeichen"] for z in zeilen),
        "eingabe_max": max(z["eingabe_zeichen"] for z in zeilen),
        "prompt_a_min": min(z["prompt_a_zeichen"] for z in zeilen),
        "prompt_a_max": max(z["prompt_a_zeichen"] for z in zeilen),
        "prompt_b_min": min(z["prompt_b_zeichen"] for z in zeilen),
        "prompt_b_max": max(z["prompt_b_zeichen"] for z in zeilen),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pruefen", action="store_true", help="nur Prompts bauen, kein Netz")
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--versuche", type=int, default=4)
    parser.add_argument("--leer-versuche", type=int, default=2)
    args = parser.parse_args()

    records = kern_records(lade_records())
    spec = dict(R.MODELS[MODELL])
    befund = pruefe(records, spec, args.seed)
    print(f"{befund['records']} Records, {befund['auftraege']} Auftraege | "
          f"B mit Belegpflicht {befund['b_evidence_ok']}/{befund['records']} | "
          f"B mit Tabelleneingabe {befund['b_eingabe_ok']}/{befund['records']} | "
          f"A mit Volltext {befund['a_volltext_ok']}/{befund['records']} | "
          f"Eingabe {befund['eingabe_min']}-{befund['eingabe_max']} Zeichen | "
          f"Prompt A {befund['prompt_a_min']}-{befund['prompt_a_max']}, "
          f"B {befund['prompt_b_min']}-{befund['prompt_b_max']}", flush=True)
    if (befund["b_evidence_ok"] != befund["records"] or befund["b_eingabe_ok"] != befund["records"]
            or befund["a_volltext_ok"] != befund["records"]):
        print("ABBRUCH: Arme nicht sauber getrennt", flush=True)
        return 2
    if args.pruefen:
        print("PRUEFUNG: keine Anfrage gesendet")
        return 0

    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    plan = reihenfolge(records, args.seed)
    ziel_datei = LAUF / "antworten.jsonl"
    kennungen = [f"{rec['record_id']}|{arm}" for rec, arm in plan]
    zustand = Z.lade_zustand(kennungen, antworten=ziel_datei, pruefe_inhalt=inhalt_lesbar)
    ausstehend = [(rec, arm) for (rec, arm), k in zip(plan, kennungen)
                  if zustand[k]["zustand"] is Z.Zustand.OFFEN]
    print(f"{len(plan) - len(ausstehend)} erledigt, {len(ausstehend)} offen, 1 Thread", flush=True)

    tabellen = JT.alle_tabellen()
    cache: dict[str, str] = {}
    nach_kennung = {f"{rec['record_id']}|{arm}": (rec, arm) for rec, arm in plan}
    auftraege = [Z.Auftrag(kennung=f"{rec['record_id']}|{arm}", record_id=rec["record_id"], arm=arm)
                 for rec, arm in ausstehend]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        rec, arm = nach_kennung[auftrag.kennung]
        ergebnis = dict(R._call_once(spec, prompt_fuer(rec, arm, tabellen, cache), key, base,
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
    zusammenfassung.update({"auftraege_gesamt": len(plan), "erledigt_vorher": len(plan) - len(ausstehend),
                            "effort": EFFORT})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
