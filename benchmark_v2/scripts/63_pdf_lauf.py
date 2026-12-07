"""Schritt 63: Validierungslauf der 22 PDF-Records (`nur_pdf`) des 79er-Kerns.

Der Lauf schickt genau die 22 Records, die im Kern keine JATS-XML haben, mit der
strukturierten PDF-Eingabe (`pdf_eingabe.baue_eingabe`) plus Belegpflicht in den
Prompt. Alles andere ist identisch mit dem 57er-Lauf (Schritt 58): gleiches
Modell, `reasoning_effort=low`, `--workers 1`, Tokenlimit, Belegpflicht-Text
(`52_ab_lauf.BELEG`), dieselbe Wiederholungs- und Drossellogik
(`auftragsstatus.py`).

Neu gegenueber Schritt 58 ist nur die Herkunft der Eingabe: statt `<table-wrap>`
aus dem XML liest `pdf_eingabe.py` die `[Table n]`-Pipe-Bloecke des Volltexts.
Die Tabellen tragen die gedruckte ID (`Table 2`), damit `evidenz.pruefe` sie
wiederfindet; `source_table_id: "text"` bleibt der Rueckfall fuer Fliesstext.

`--pruefen` baut alle 22 Prompts ohne Netz und bricht ab, wenn Ziel-Felder,
Feldregel, Belegpflicht oder Tabellen-IDs fehlen.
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
import pdf_eingabe as P  # noqa: E402

LAUF = ROOT / "experiments" / "v8" / "run_pdf_eingabe"
MODELL = "glm"
EFFORT = "low"
BUDGET = 14000
ARM = "P"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


AB52 = _modul("ab52", "52_ab_lauf.py")
BELEG = AB52.BELEG


def ziel(record: dict) -> str:
    target = str(((record.get("timepoint") or {}).get("target")) or "").strip()
    return "" if "not stated" in target.lower() else target


def pdf_records() -> list[dict]:
    """Kern-Records ohne JATS-XML — dieselbe Auswahl wie `pdf_eingabe.py`."""
    kern = set(json.loads((ROOT / "audits" / "goldluecken_20261205" / "paarweise_kern.json")
                          .read_text(encoding="utf-8"))["ids"])
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    return [r for r in AB52.lade_records()
            if r["record_id"] in kern and (r.get("document") or {}).get("id") not in xml]


def eingabe_von(record: dict, cache: dict[str, str]) -> dict:
    return P.baue_eingabe(record, AB52.text_von(record, cache), budget=BUDGET,
                          felder_quelle="auftrag")


def prompt_fuer(record: dict, cache: dict[str, str]) -> str:
    basis = dict(limit=60000, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel(record) or None, fallback=True,
                 cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                 n_explizit=False)
    return R.build_prompt(record, eingabe_von(record, cache)["text"], **basis) + BELEG


def inhalt_lesbar(ergebnis: dict) -> bool:
    _zellen, fehler = R.parse_cells(str(ergebnis.get("content") or ""))
    return not (R.json_kaputt(fehler) or fehler == "keine_zellen")


def pruefe(records: list[dict]) -> dict:
    LAUF.mkdir(parents=True, exist_ok=True)
    cache: dict[str, str] = {}
    zeilen = []
    for rec in records:
        eingabe = eingabe_von(rec, cache)
        prompt = prompt_fuer(rec, cache)
        zeilen.append({
            "record_id": rec["record_id"],
            "pmcid": (rec.get("document") or {}).get("id"),
            "eingabe_zeichen": eingabe["zeichen"],
            "prompt_zeichen": len(prompt),
            "tabellen": len(eingabe["tabellen"]),
            "tabellen_ids": eingabe["tabellen_ids"],
            "absaetze": eingabe["absaetze"],
            "ziel_felder": eingabe["ziel_felder"],
            "hat_zielfelder": "ZIEL-FELDER (" in prompt,
            "hat_feldregel": "ZIEL-FELDER: nur die oben genannten" in prompt,
            "hat_evidence": "Evidence (binding)" in prompt and "verbatim_quote" in prompt,
            "hat_tabellen_ids": "(id Table " in prompt,
            "hat_abstain": "abstain" in prompt.lower(),
            "sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        })
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    konfig = {
        "modell": MODELL, "modell_id": R.MODELS[MODELL]["id"],
        "max_tokens": R.MODELS[MODELL]["max_tokens"],
        "temperature": 0.0, "reasoning_effort": EFFORT, "workers": 1,
        "records": len(records), "auftraege": len(records), "eingabe_budget": BUDGET,
        "faktor": "PDF-Eingabe (Pipe-Tabellen strukturiert) + Ziel-Felder + Belegpflicht",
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
        "tabellen_ok": sum(1 for z in zeilen if z["hat_tabellen_ids"]),
        "abstain_ok": sum(1 for z in zeilen if not z["hat_abstain"]),
        "eingabe_min": min(z["eingabe_zeichen"] for z in zeilen),
        "eingabe_max": max(z["eingabe_zeichen"] for z in zeilen),
        "prompt_min": groessen[0], "prompt_median": groessen[len(groessen) // 2],
        "prompt_max": groessen[-1],
        "zeilen": zeilen,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pruefen", action="store_true", help="nur Prompts bauen, kein Netz")
    parser.add_argument("--versuche", type=int, default=5)
    parser.add_argument("--leer-versuche", type=int, default=2)
    args = parser.parse_args()

    records = pdf_records()
    spec = dict(R.MODELS[MODELL])
    befund = pruefe(records)
    print(f"{befund['records']} PDF-Records | Ziel-Felder {befund['zielfelder_ok']}/{befund['records']} | "
          f"Belegpflicht {befund['evidence_ok']}/{befund['records']} | "
          f"Tabellen-IDs {befund['tabellen_ok']}/{befund['records']} | "
          f"ohne abstain {befund['abstain_ok']}/{befund['records']} | "
          f"Eingabe {befund['eingabe_min']}-{befund['eingabe_max']} | "
          f"Prompt {befund['prompt_min']}-{befund['prompt_max']} "
          f"(median {befund['prompt_median']})", flush=True)
    if (befund["zielfelder_ok"] != befund["records"] or befund["evidence_ok"] != befund["records"]
            or befund["tabellen_ok"] != befund["records"]
            or befund["abstain_ok"] != befund["records"]):
        print("ABBRUCH: Prompt nicht sauber gebaut", flush=True)
        return 2
    if args.pruefen:
        print("PRUEFUNG: keine Anfrage gesendet")
        return 0

    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    ziel_datei = LAUF / "antworten.jsonl"
    kennungen = [f"{rec['record_id']}|{ARM}" for rec in records]
    zustand = Z.lade_zustand(kennungen, antworten=ziel_datei, pruefe_inhalt=inhalt_lesbar)
    ausstehend = [rec for rec, k in zip(records, kennungen)
                  if zustand[k]["zustand"] is Z.Zustand.OFFEN]
    print(f"{len(records) - len(ausstehend)} erledigt, {len(ausstehend)} offen, 1 Thread", flush=True)

    cache: dict[str, str] = {}
    nach_kennung = {f"{rec['record_id']}|{ARM}": rec for rec in records}
    auftraege = [Z.Auftrag(kennung=f"{rec['record_id']}|{ARM}", record_id=rec["record_id"], arm=ARM)
                 for rec in ausstehend]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        rec = nach_kennung[auftrag.kennung]
        ergebnis = dict(R._call_once(spec, prompt_fuer(rec, cache), key, base,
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
    zusammenfassung.update({"auftraege_gesamt": len(records),
                            "erledigt_vorher": len(records) - len(ausstehend),
                            "effort": EFFORT})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
