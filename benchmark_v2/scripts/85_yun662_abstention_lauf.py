"""Schritt 85: Option B - 42 Abstention-Records mit dem Original-Harness bei 28k.

Frage: Die 42 Records, deren Antwort im Variantenlauf **gar keine Zellen** enthielt
(`keine_zellen`, 154 Goldzellen), bekommen im Original-Harness mehr Budget. Kommt
die leere Zellenliste aus fehlendem Kontext oder aus dem Prompt?

Der Aufruf ist der 1:1-Test aus `84`, nur mit 28.000 Zeichen statt 13.744:
`jats_eingabe.baue_eingabe` (bzw. `pdf_eingabe.baue_eingabe` fuer die PDF-Route),
`R.build_prompt`, `BELEG`. Kein `jats_eingabe_variante`, keine Kompression.

Die Record-Liste wird **aus dem Trockenlauf `84` gelesen** (Records mit
mindestens einem FN der Klasse `keine_zellen`), nicht neu abgeleitet: derselbe
Eingang, dieselbe Zahl. Bei Abweichung von 42 bricht der Lauf ab.

`--pruefen` baut alle 42 Prompts ohne Netz, prueft Budget und Promptlimit und
schreibt `prompt_hashes.jsonl`; erst danach startet der Netzlauf.

Aufruf: `.venv/bin/python benchmark_v2/scripts/85_yun662_abstention_lauf.py --pruefen`
        `.venv/bin/python benchmark_v2/scripts/85_yun662_abstention_lauf.py --workers 1`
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
import pdf_eingabe as P  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set_v2.json"
TROCKENLAUF = AUS / "yun662_original_test.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_abstention_28k"
MODELL = "glm"
EFFORT = "low"
BUDGET = 28000 - 256
PROMPT_LIMIT = 60000
ARM = "Y"
ERWARTET = 42


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


AB = _modul("ab52", "52_ab_lauf.py")
BELEG = AB.BELEG
S68 = _modul("yun68", "68_yun699_clean_set.py")


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def ziel(record: dict) -> str:
    target = str(((record.get("timepoint") or {}).get("target")) or "").strip()
    return "" if "not stated" in target.lower() else target


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def abstention_ids() -> list[str]:
    """Die 42 Records aus dem Trockenlauf 84, in Manifestreihenfolge."""
    bericht = json.loads(TROCKENLAUF.read_text(encoding="utf-8"))
    ids = {z["record_id"] for z in bericht["records"]
           if any(l["klasse"] == "keine_zellen" for l in z["lage"])}
    manifest = json.loads(SET.read_text(encoding="utf-8"))
    reihenfolge = [z["record_id"] for z in manifest["records"] if z["record_id"] in ids]
    if len(reihenfolge) != ERWARTET:
        raise SystemExit(f"ABBRUCH: {len(reihenfolge)} Abstention-Records, "
                         f"erwartet {ERWARTET} (erst 84 laufen lassen)")
    return reihenfolge


def eingabe_von(rec: dict, route: str, tabs: list[dict], text: str) -> dict:
    if route == "jats_xml":
        return E.baue_eingabe(rec, tabs, text, budget=BUDGET, felder_quelle="auftrag")
    return P.baue_eingabe(rec, text, budget=BUDGET, felder_quelle="auftrag")


def prompt_fuer(rec: dict, route: str, tabs: list[dict], text: str) -> tuple[str, dict]:
    eingabe = eingabe_von(rec, route, tabs, text)
    basis = dict(limit=PROMPT_LIMIT, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel(rec) or None, fallback=True,
                 cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                 n_explizit=False)
    return R.build_prompt(rec, eingabe["text"], **basis) + BELEG, eingabe


def inhalt_lesbar(ergebnis: dict) -> bool:
    _zellen, fehler = R.parse_cells(str(ergebnis.get("content") or ""))
    return not (R.json_kaputt(fehler) or fehler == "keine_zellen")


def baue(ids: list[str]) -> tuple[dict[str, str], dict[str, dict], list[dict]]:
    """Alle 42 Prompts bauen; gibt Prompts, Eingaben und Pruefzeilen zurueck."""
    manifest = json.loads(SET.read_text(encoding="utf-8"))
    info = {z["record_id"]: z for z in manifest["records"]}
    records = {r["record_id"]: r for r in lade(RECORDS)}
    voll = {r["record_id"]: r for r in lade(VOLL)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}
    texte: dict[str, str] = {}
    prompts: dict[str, str] = {}
    eingaben: dict[str, dict] = {}
    zeilen: list[dict] = []
    for rid in ids:
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        route = info[rid]["route"]
        if route == "jats_xml":
            text = S68.text_von(voll[rid], texte)
            pmcid = str((rec.get("document") or {}).get("id") or "")
            tabs = tabellen.get(pmcid, [])
        else:
            text = S68.text_von(rec, texte)
            tabs = []
        prompt, eingabe = prompt_fuer(rec, route, tabs, text)
        prompts[rid] = prompt
        eingaben[rid] = eingabe
        zeilen.append({
            "record_id": rid, "route": route,
            "eingabe_zeichen": eingabe["zeichen"], "prompt_zeichen": len(prompt),
            "tabellen": len(eingabe["tabellen"]), "absaetze": eingabe["absaetze"],
            "gold_zellen": info[rid]["gold_zellen"],
            "budget_ok": eingabe["zeichen"] <= BUDGET + P.reserve(16),
            "prompt_limit_ok": len(prompt) <= PROMPT_LIMIT,
            "sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        })
    LAUF.mkdir(parents=True, exist_ok=True)
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    konfig = {
        "modell": MODELL, "modell_id": R.MODELS[MODELL]["id"],
        "max_tokens": R.MODELS[MODELL]["max_tokens"],
        "temperature": 0.0, "reasoning_effort": EFFORT, "workers": 1,
        "records": len(ids), "auftraege": len(ids),
        "eingabe_budget": BUDGET, "prompt_limit": PROMPT_LIMIT,
        "faktor": ("Option B: Original-Harness (jats_eingabe/pdf_eingabe, keine "
                   "Kompression) auf den 42 keine_zellen-Records bei 28k"),
        "auswahl": str(TROCKENLAUF.relative_to(REPO)).replace("\\", "/"),
        "auswahl_sha256": sha256(TROCKENLAUF),
        "set": str(SET.relative_to(REPO)).replace("\\", "/"),
        "set_sha256": sha256(SET),
        "records_sha256": sha256(RECORDS),
        "system_sha256": hashlib.sha256(R.SYSTEM.encode("utf-8")).hexdigest(),
        "reihenfolge": ids,
    }
    (LAUF / "run_config.json").write_text(
        json.dumps(konfig, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return prompts, eingaben, zeilen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pruefen", action="store_true", help="nur bauen, kein Netz")
    parser.add_argument("--versuche", type=int, default=5)
    parser.add_argument("--leer-versuche", type=int, default=2)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    ids = abstention_ids()
    prompts, _eingaben, zeilen = baue(ids)
    groessen = sorted(z["prompt_zeichen"] for z in zeilen)
    sauber = all(z["budget_ok"] and z["prompt_limit_ok"] for z in zeilen)
    print(f"{len(ids)} Abstention-Records = {len(ids)} Auftraege | "
          f"Budget {BUDGET} | Prompt {groessen[0]}-{groessen[-1]} "
          f"(median {groessen[len(groessen) // 2]}) | "
          f"Budget ok {sum(1 for z in zeilen if z['budget_ok'])}/{len(zeilen)} | "
          f"Limit ok {sum(1 for z in zeilen if z['prompt_limit_ok'])}/{len(zeilen)} | "
          f"mit Tabellen {sum(1 for z in zeilen if z['tabellen'])}/{len(zeilen)}",
          flush=True)
    if not sauber:
        print("ABBRUCH: Prompt nicht sauber gebaut", flush=True)
        for z in zeilen:
            if not (z["budget_ok"] and z["prompt_limit_ok"]):
                print(f"  {z['record_id']} eingabe={z['eingabe_zeichen']} "
                      f"prompt={z['prompt_zeichen']}", flush=True)
        return 2
    if args.pruefen:
        print("PRUEFUNG: keine Anfrage gesendet", flush=True)
        return 0

    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    ziel_datei = LAUF / "antworten.jsonl"
    kennungen = [f"{rid}|{ARM}" for rid in ids]
    zustand = Z.lade_zustand(kennungen, antworten=ziel_datei, pruefe_inhalt=inhalt_lesbar)
    ausstehend = [rid for rid in ids if zustand[f"{rid}|{ARM}"]["zustand"] is Z.Zustand.OFFEN]
    print(f"{len(ids) - len(ausstehend)} erledigt, {len(ausstehend)} offen, "
          f"{args.workers} Thread(s), Budget {BUDGET}", flush=True)

    manifest = json.loads(SET.read_text(encoding="utf-8"))
    route_von = {z["record_id"]: z["route"] for z in manifest["records"]}
    auftraege = [Z.Auftrag(kennung=f"{rid}|{ARM}", record_id=rid, arm=ARM)
                 for rid in ausstehend]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        ergebnis = dict(R._call_once(dict(R.MODELS[MODELL]), prompts[auftrag.record_id],
                                     key, base, timeout=300.0,
                                     reasoning_effort=EFFORT))
        ergebnis["reasoning_effort"] = EFFORT
        return ergebnis

    def bei_erfolg(auftrag: Z.Auftrag, ergebnis: dict) -> None:
        zeile = {
            "record_id": auftrag.record_id, "model": MODELL, "arm": ARM,
            "route": route_von[auftrag.record_id],
            "harness": "original_28k",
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
                        max_parallel=args.workers, start_parallel=args.workers)
    bericht = Z.verarbeite(auftraege, ruf, politik=politik,
                           protokoll=Z.Protokoll(LAUF / "aufrufe.jsonl"),
                           bei_erfolg=bei_erfolg, parallel=args.workers,
                           pruefe_inhalt=inhalt_lesbar)
    zusammenfassung = bericht.als_dict()
    zusammenfassung.update({"auftraege_gesamt": len(ids),
                            "erledigt_vorher": len(ids) - len(ausstehend),
                            "effort": EFFORT, "workers": args.workers,
                            "budget": BUDGET,
                            "set_sha256": sha256(SET),
                            "prompt_hashes_sha256": sha256(LAUF / "prompt_hashes.jsonl")})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
