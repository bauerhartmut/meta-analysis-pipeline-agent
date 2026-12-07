"""Schritt 69: Lauf des 88er-Protokolls auf den 645 bewertbaren Yun-699-Records.

Gleiche Bedingung wie `66_yun_lauf.py`: ein Aufruf je Record, `reasoning_effort:
low`, Modell `glm`, Ziel-Felder aus dem Gold, Belegpflicht (`52_ab_lauf.BELEG`),
Nachbearbeitung mit Ziel-Filter und Evidenz-Gatekeeper.

Unterschied ist nur die Eingabe: die Yun-699-Dokumente sind Markdown-Abstracts
ohne `[Table n]`-Bloecke. Die Eingabe kommt deshalb aus
`jats_eingabe.baue_eingabe` mit leerer Tabellenliste (nur relevante Absaetze).
`source_table_id: "text"` ist in der Belegpflicht ausdruecklich erlaubt.

Die Record-Auswahl kommt ausschliesslich aus `yun699_clean_set.json`; der Runner
bricht ab, wenn die Liste nicht zum Manifest passt, eine ausgeschlossene ID
enthaelt oder sich nicht mit `yun699.jsonl` deckt. `--pruefen` baut alle Prompts
ohne Netz und prueft Ziel-Felder, Feldregel, Belegpflicht, Budget und
Promptlimit.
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

AUS = ROOT / "audits" / "goldluecken_20261205"
MANIFEST = AUS / "yun699_clean_set.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
LAUF = ROOT / "experiments" / "v8" / "run_yun699"
MODELL = "glm"
EFFORT = "low"
BUDGET = 14000
#: `jats_eingabe` setzt die Blocktitel ausserhalb des Budgets (rund 43 Zeichen).
BUDGET_INTERN = BUDGET - 64
ARM = "Y"
PROMPT_LIMIT = 60000
ROUTE = "markdown"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


AB = _modul("ab52", "52_ab_lauf.py")
BELEG = AB.BELEG


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def ziel(record: dict) -> str:
    target = str(((record.get("timepoint") or {}).get("target")) or "").strip()
    return "" if "not stated" in target.lower() else target


def lade_manifest() -> dict:
    if not MANIFEST.is_file():
        raise SystemExit(f"ABBRUCH: Manifest fehlt, erst 68_yun699_clean_set.py laufen lassen: {MANIFEST}")
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def lade_records(manifest: dict) -> list[dict]:
    """Records in Manifestreihenfolge; jede ID muss im 699er-Satz stehen."""
    alle = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    nach_id = {r["record_id"]: r for r in alle}
    ausge = {e["record_id"] for e in manifest["ausgeschlossen"]}
    ids = [r["record_id"] for r in manifest["records"]]

    fehlend = [rid for rid in ids if rid not in nach_id]
    if fehlend:
        raise SystemExit(f"ABBRUCH: Manifest-IDs nicht im Datensatz: {fehlend[:5]}")
    if len(ids) != manifest["zaehler"]["verbleibend"]:
        raise SystemExit("ABBRUCH: Manifestzaehler weicht von der Liste ab")
    doppelt = {rid for rid in ids if ids.count(rid) > 1}
    if doppelt:
        raise SystemExit(f"ABBRUCH: doppelte IDs im Manifest: {sorted(doppelt)}")
    if set(ids) & ausge:
        raise SystemExit("ABBRUCH: ausgeschlossene ID steht in der Laufmenge")
    if len(ids) + len(ausge) != len(alle):
        raise SystemExit("ABBRUCH: 699er-Set ist nicht Ausschluss plus Laufmenge")
    records = []
    for rid in ids:
        rec = dict(nach_id[rid])
        prov = dict(rec.get("provenance") or {})
        prov["study_id"] = rid  # eine Zeile je Outcome, keine Studienaggregation
        rec["provenance"] = prov
        records.append(rec)
    return records


def text_von(record: dict, cache: dict[str, str]) -> str:
    pfad = str((record.get("document") or {}).get("path") or "")
    if pfad not in cache:
        datei = REPO / pfad
        cache[pfad] = datei.read_text(encoding="utf-8", errors="replace") if datei.is_file() else ""
    return cache[pfad]


def eingabe_von(record: dict, cache: dict[str, str]) -> dict:
    return E.baue_eingabe(record, [], text_von(record, cache), budget=BUDGET_INTERN,
                          felder_quelle="auftrag")


def prompt_fuer(record: dict, cache: dict[str, str]) -> tuple[str, dict]:
    eingabe = eingabe_von(record, cache)
    basis = dict(limit=PROMPT_LIMIT, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel(record) or None, fallback=True,
                 cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                 n_explizit=False)
    prompt = R.build_prompt(record, eingabe["text"], **basis) + BELEG
    return prompt, eingabe


def inhalt_lesbar(ergebnis: dict) -> bool:
    _zellen, fehler = R.parse_cells(str(ergebnis.get("content") or ""))
    return not (R.json_kaputt(fehler) or fehler == "keine_zellen")


def pruefe(records: list[dict], manifest: dict) -> dict:
    LAUF.mkdir(parents=True, exist_ok=True)
    cache: dict[str, str] = {}
    manifest_felder = {z["record_id"]: z["ziel_felder"] for z in manifest["records"]}
    zeilen = []
    for rec in records:
        prompt, eingabe = prompt_fuer(rec, cache)
        felder = eingabe["ziel_felder"]
        zeilen.append({
            "record_id": rec["record_id"],
            "pmcid": (rec.get("document") or {}).get("id"),
            "route": ROUTE,
            "eingabe_zeichen": eingabe["zeichen"],
            "prompt_zeichen": len(prompt),
            "absaetze": eingabe["absaetze"],
            "ziel_felder": felder,
            "hat_zielfelder": "ZIEL-FELDER (" in prompt,
            "hat_feldregel": "ZIEL-FELDER: nur die oben genannten" in prompt,
            "hat_evidence": "Evidence (binding)" in prompt and "verbatim_quote" in prompt,
            "hat_text_quelle": '\\"text\\"' in prompt,
            "hat_abstain": "abstain" in prompt.lower(),
            "budget_ok": eingabe["zeichen"] <= BUDGET,
            "prompt_limit_ok": len(prompt) <= PROMPT_LIMIT,
            "felder_wie_manifest": felder == manifest_felder.get(rec["record_id"], []),
            "sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        })
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    konfig = {
        "modell": MODELL, "modell_id": R.MODELS[MODELL]["id"],
        "max_tokens": R.MODELS[MODELL]["max_tokens"],
        "temperature": 0.0, "reasoning_effort": EFFORT,
        "records": len(records), "auftraege": len(records), "eingabe_budget": BUDGET,
        "prompt_limit": PROMPT_LIMIT,
        "faktor": "88er-Protokoll auf Yun-699: Markdown-Absaetze + Ziel-Felder + "
                  "Belegpflicht, 1 Aufruf je Record",
        "manifest": str(MANIFEST.relative_to(REPO)).replace("\\", "/"),
        "manifest_sha256": sha256(MANIFEST),
        "records_sha256": sha256(RECORDS),
        "system_sha256": hashlib.sha256(R.SYSTEM.encode("utf-8")).hexdigest(),
        "reihenfolge": [z["record_id"] for z in zeilen],
    }
    (LAUF / "run_config.json").write_text(
        json.dumps(konfig, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    groessen = sorted(z["prompt_zeichen"] for z in zeilen)
    return {
        "records": len(records),
        "auftraege": len(records),
        "je_route": {ROUTE: len(records)},
        "zielfelder_ok": sum(1 for z in zeilen if z["hat_zielfelder"] and z["hat_feldregel"]),
        "felder_wie_manifest": sum(1 for z in zeilen if z["felder_wie_manifest"]),
        "evidence_ok": sum(1 for z in zeilen if z["hat_evidence"]),
        "text_quelle_ok": sum(1 for z in zeilen if z["hat_text_quelle"]),
        "abstain_ok": sum(1 for z in zeilen if not z["hat_abstain"]),
        "budget_ok": sum(1 for z in zeilen if z["budget_ok"]),
        "budget_ziel": BUDGET,
        "prompt_limit_ok": sum(1 for z in zeilen if z["prompt_limit_ok"]),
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
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    manifest = lade_manifest()
    records = lade_records(manifest)
    spec = dict(R.MODELS[MODELL])
    befund = pruefe(records, manifest)
    print(f"{befund['records']} Records = {befund['auftraege']} Auftraege (Markdown) | "
          f"Ziel-Felder {befund['zielfelder_ok']}/{befund['records']} | "
          f"Felder wie Manifest {befund['felder_wie_manifest']}/{befund['records']} | "
          f"Belegpflicht {befund['evidence_ok']}/{befund['records']} | "
          f"Text als Quelle {befund['text_quelle_ok']}/{befund['records']} | "
          f"ohne abstain {befund['abstain_ok']}/{befund['records']} | "
          f"Budget {befund['budget_ok']}/{befund['records']} (Ziel {BUDGET}) | "
          f"Promptlimit {befund['prompt_limit_ok']}/{befund['records']} | "
          f"Eingabe {befund['eingabe_min']}-{befund['eingabe_max']} | "
          f"Prompt {befund['prompt_min']}-{befund['prompt_max']} "
          f"(median {befund['prompt_median']})", flush=True)

    vollstaendig = all(befund[k] == befund["records"] for k in (
        "zielfelder_ok", "felder_wie_manifest", "evidence_ok", "text_quelle_ok",
        "abstain_ok", "budget_ok", "prompt_limit_ok"))
    if not vollstaendig:
        print("ABBRUCH: Prompt nicht sauber gebaut", flush=True)
        schlecht = [z for z in befund["zeilen"]
                    if not (z["hat_zielfelder"] and z["hat_feldregel"] and z["hat_evidence"]
                            and z["hat_text_quelle"] and not z["hat_abstain"] and z["budget_ok"]
                            and z["prompt_limit_ok"] and z["felder_wie_manifest"])]
        for z in schlecht[:10]:
            print(f"  {z['record_id']} felder={z['hat_zielfelder']} "
                  f"regel={z['hat_feldregel']} beleg={z['hat_evidence']} "
                  f"text={z['hat_text_quelle']} abstain={z['hat_abstain']} "
                  f"budget={z['budget_ok']} limit={z['prompt_limit_ok']} "
                  f"manifest={z['felder_wie_manifest']}", flush=True)
        return 2
    if args.pruefen:
        (AUS / "yun699_pruefung.json").write_text(
            json.dumps(befund, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"AUFRUFE: {befund['auftraege']} (minimal, ein Aufruf je Record; bei "
              f"{args.versuche} Versuchen hoechstens {befund['auftraege'] * args.versuche})",
              flush=True)
        print("PRUEFUNG: keine Anfrage gesendet", flush=True)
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
    print(f"{len(records) - len(ausstehend)} erledigt, {len(ausstehend)} offen, "
          f"{args.workers} Threads", flush=True)

    cache: dict[str, str] = {}
    nach_kennung = {f"{rec['record_id']}|{ARM}": rec for rec in records}
    auftraege = [Z.Auftrag(kennung=f"{rec['record_id']}|{ARM}", record_id=rec["record_id"], arm=ARM)
                 for rec in ausstehend]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        rec = nach_kennung[auftrag.kennung]
        prompt, _eingabe = prompt_fuer(rec, cache)
        ergebnis = dict(R._call_once(spec, prompt, key, base,
                                     timeout=300.0, reasoning_effort=EFFORT))
        ergebnis["reasoning_effort"] = EFFORT
        return ergebnis

    def bei_erfolg(auftrag: Z.Auftrag, ergebnis: dict) -> None:
        zeile = {
            "record_id": auftrag.record_id, "model": MODELL, "arm": auftrag.arm,
            "route": ROUTE,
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
    zusammenfassung.update({"auftraege_gesamt": len(records),
                            "erledigt_vorher": len(records) - len(ausstehend),
                            "effort": EFFORT, "workers": args.workers,
                            "manifest_sha256": sha256(MANIFEST)})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
