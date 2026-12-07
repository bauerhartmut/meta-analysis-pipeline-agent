"""Schritt 66: Gesamtlauf der eingefrorenen Pipeline auf der bereinigten Yun-Menge.

Der Lauf wendet genau den Stand `pipeline-v1-0.98f1` auf die 88 Records aus
`yun_benchmark_clean_set.json` an: ein Aufruf je Record, `--workers 1`,
`reasoning_effort=low`, Modell `glm`. Die Eingabe wird **automatisch geroutet**:

- Record mit JATS-XML -> `jats_tabellen.alle_tabellen` + `jats_eingabe.baue_eingabe`
- Record ohne XML     -> `pdf_eingabe.baue_eingabe` (geparste `[Table n]`-Bloecke)

Beide Pfade tragen denselben Kopf: Ziel-Felder aus dem Auftrag (`FELD_REGEL`),
Ziel-Zeitpunkt, Belegpflicht (`52_ab_lauf.BELEG`). Nach dem Lauf filtert
`67_yun_auswertung.py` deterministisch auf die Ziel-Felder und prueft die
Belege mit `evidenz.filtere` — dieselbe Nachbearbeitung wie im 57er- und
22er-Lauf.

Die Record-Auswahl kommt **nur** aus dem Manifest; der Runner bricht ab, wenn
die Liste nicht dem Manifestzaehler entspricht, eine ausgeschlossene ID
enthaelt oder sich nicht mit `records_95.jsonl` deckt. Damit kann kein
ausgeschlossener Record versehentlich mitlaufen.

`--pruefen` baut alle 88 Prompts ohne Netz, prueft Ziel-Felder, Feldregel,
Belegpflicht, Budget und Promptlimit und nennt die exakte Zahl der Auftraege.
Der Lauf startet nur nach bestandener Pruefung.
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
MANIFEST = AUS / "yun_benchmark_clean_set.json"
RECORDS = ROOT / "experiments" / "v8" / "records_95.jsonl"
LAUF = ROOT / "experiments" / "v8" / "run_yun_clean"
MODELL = "glm"
EFFORT = "low"
BUDGET = 14000
ARM = "Y"
PROMPT_LIMIT = 60000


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
        raise SystemExit(f"ABBRUCH: Manifest fehlt, erst 65_yun_clean_set.py laufen lassen: {MANIFEST}")
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def lade_records(manifest: dict) -> list[dict]:
    """Records in Manifestreihenfolge; jede ID muss im 95er-Set stehen."""
    alle = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    nach_id = {r["record_id"]: r for r in alle}
    ausge = {e["record_id"] for e in manifest["ausgeschlossen"]}
    ids = [r["record_id"] for r in manifest["records"]]

    fehlend = [rid for rid in ids if rid not in nach_id]
    if fehlend:
        raise SystemExit(f"ABBRUCH: Manifest-IDs nicht im Datensatz: {fehlend[:5]}")
    if len(ids) != manifest["verbleibend"]:
        raise SystemExit("ABBRUCH: Manifestzaehler weicht von der Liste ab")
    doppelt = {rid for rid in ids if ids.count(rid) > 1}
    if doppelt:
        raise SystemExit(f"ABBRUCH: doppelte IDs im Manifest: {sorted(doppelt)}")
    if set(ids) & ausge:
        raise SystemExit("ABBRUCH: ausgeschlossene ID steht in der Laufmenge")
    if len(ids) + len(ausge) != len(alle):
        raise SystemExit("ABBRUCH: 95er-Set ist nicht Ausschluss plus Laufmenge")
    return [nach_id[rid] for rid in ids]


def route(record: dict, xml: set[str]) -> str:
    return "jats_xml" if (record.get("document") or {}).get("id") in xml else "pdf"


def eingabe_von(record: dict, route_name: str, tabellen: dict[str, list[dict]],
                cache: dict[str, str]) -> dict:
    if route_name == "jats_xml":
        pmcid = (record.get("document") or {}).get("id") or ""
        return E.baue_eingabe(record, tabellen.get(pmcid, []), AB.text_von(record, cache),
                              budget=BUDGET, felder_quelle="auftrag")
    return P.baue_eingabe(record, AB.text_von(record, cache), budget=BUDGET,
                          felder_quelle="auftrag")


def prompt_fuer(record: dict, route_name: str, tabellen, cache) -> tuple[str, dict]:
    eingabe = eingabe_von(record, route_name, tabellen, cache)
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
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    tabellen = JT.alle_tabellen()
    cache: dict[str, str] = {}
    manifest_felder = {z["record_id"]: z["ziel_felder"] for z in manifest["records"]}
    # Das Budget ist ein Ziel fuer die Auswahl, nicht die Laenge des Blocks: die
    # beiden Blocktitel und Trenner stehen ausserhalb (das PDF-Modul zieht sie
    # mit `reserve` vorher ab). Der eingefrorene XML-Pfad lag im 57er-Lauf bei
    # 14 007-14 104 Zeichen; die Grenze ist deshalb Ziel + Aufschlag.
    aufschlag = P.reserve(16)
    zeilen = []
    for rec in records:
        name = route(rec, xml)
        prompt, eingabe = prompt_fuer(rec, name, tabellen, cache)
        felder = eingabe["ziel_felder"]
        zeilen.append({
            "record_id": rec["record_id"],
            "pmcid": (rec.get("document") or {}).get("id"),
            "route": name,
            "eingabe_zeichen": eingabe["zeichen"],
            "prompt_zeichen": len(prompt),
            "tabellen": len(eingabe["tabellen"]),
            "tabellen_geparst": eingabe.get("tabellen_geparst"),
            "tabellen_ids": (eingabe.get("tabellen_ids") or []) if name == "pdf" else [],
            "absaetze": eingabe["absaetze"],
            "ziel_felder": felder,
            "hat_zielfelder": "ZIEL-FELDER (" in prompt,
            "hat_feldregel": "ZIEL-FELDER: nur die oben genannten" in prompt,
            "hat_evidence": "Evidence (binding)" in prompt and "verbatim_quote" in prompt,
            "hat_print_id": ("(id Table " in prompt) if name == "pdf" else ("(id " in prompt),
            "hat_abstain": "abstain" in prompt.lower(),
            "budget_ok": eingabe["zeichen"] <= BUDGET + aufschlag,
            "ueber_budgetziel": eingabe["zeichen"] > BUDGET,
            "prompt_limit_ok": len(prompt) <= PROMPT_LIMIT,
            "felder_wie_manifest": felder == manifest_felder.get(rec["record_id"], []),
            "sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        })
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    konfig = {
        "modell": MODELL, "modell_id": R.MODELS[MODELL]["id"],
        "max_tokens": R.MODELS[MODELL]["max_tokens"],
        "temperature": 0.0, "reasoning_effort": EFFORT, "workers": 1,
        "records": len(records), "auftraege": len(records), "eingabe_budget": BUDGET,
        "prompt_limit": PROMPT_LIMIT,
        "faktor": "eingefrorene Pipeline: JATS/PDF-Eingabe + Ziel-Felder + Belegpflicht, 1 Aufruf je Record",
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
        "je_route": {name: sum(1 for z in zeilen if z["route"] == name)
                     for name in ("jats_xml", "pdf")},
        "zielfelder_ok": sum(1 for z in zeilen if z["hat_zielfelder"] and z["hat_feldregel"]),
        "felder_wie_manifest": sum(1 for z in zeilen if z["felder_wie_manifest"]),
        "evidence_ok": sum(1 for z in zeilen if z["hat_evidence"]),
        "print_id_ok": sum(1 for z in zeilen if z["hat_print_id"]),
        "abstain_ok": sum(1 for z in zeilen if not z["hat_abstain"]),
        "budget_ok": sum(1 for z in zeilen if z["budget_ok"]),
        "ueber_budgetziel": sum(1 for z in zeilen if z["ueber_budgetziel"]),
        "budget_ziel": BUDGET, "budget_aufschlag": aufschlag,
        "prompt_limit_ok": sum(1 for z in zeilen if z["prompt_limit_ok"]),
        "mit_tabellen": sum(1 for z in zeilen if z["tabellen"] > 0),
        "pdf_tabellen_geparst": sum(1 for z in zeilen
                                    if z["route"] == "pdf" and (z["tabellen_geparst"] or 0) > 0),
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

    manifest = lade_manifest()
    records = lade_records(manifest)
    spec = dict(R.MODELS[MODELL])
    befund = pruefe(records, manifest)
    print(f"{befund['records']} Records = {befund['auftraege']} Auftraege "
          f"({befund['je_route']['jats_xml']} JATS, {befund['je_route']['pdf']} PDF) | "
          f"Ziel-Felder {befund['zielfelder_ok']}/{befund['records']} | "
          f"Felder wie Manifest {befund['felder_wie_manifest']}/{befund['records']} | "
          f"Belegpflicht {befund['evidence_ok']}/{befund['records']} | "
          f"gedruckte Tabellen-ID {befund['print_id_ok']}/{befund['records']} | "
          f"ohne abstain {befund['abstain_ok']}/{befund['records']} | "
          f"Budget {befund['budget_ok']}/{befund['records']} "
          f"(Ziel {befund['budget_ziel']} + {befund['budget_aufschlag']} Aufschlag, "
          f"ueber Ziel {befund['ueber_budgetziel']}) | "
          f"Promptlimit {befund['prompt_limit_ok']}/{befund['records']} | "
          f"mit Tabellen in der Eingabe {befund['mit_tabellen']}/{befund['records']} | "
          f"Eingabe {befund['eingabe_min']}-{befund['eingabe_max']} | "
          f"Prompt {befund['prompt_min']}-{befund['prompt_max']} "
          f"(median {befund['prompt_median']})", flush=True)

    vollstaendig = all(befund[k] == befund["records"] for k in (
        "zielfelder_ok", "felder_wie_manifest", "evidence_ok", "abstain_ok",
        "budget_ok", "prompt_limit_ok"))
    if not vollstaendig:
        print("ABBRUCH: Prompt nicht sauber gebaut", flush=True)
        for z in befund["zeilen"]:
            if not (z["hat_zielfelder"] and z["hat_feldregel"] and z["hat_evidence"]
                    and not z["hat_abstain"] and z["budget_ok"] and z["prompt_limit_ok"]
                    and z["felder_wie_manifest"]):
                print(f"  {z['record_id']} {z['route']} felder={z['hat_zielfelder']} "
                      f"regel={z['hat_feldregel']} beleg={z['hat_evidence']} "
                      f"abstain={z['hat_abstain']} budget={z['budget_ok']} "
                      f"limit={z['prompt_limit_ok']} manifest={z['felder_wie_manifest']}",
                      flush=True)
        return 2
    if args.pruefen:
        (AUS / "yun_benchmark_pruefung.json").write_text(
            json.dumps({k: v for k, v in befund.items()}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        print(f"AUFRUFE: {befund['auftraege']} (minimal, ein Aufruf je Record; "
              f"bei {args.versuche} Versuchen hoechstens "
              f"{befund['auftraege'] * args.versuche})", flush=True)
        print("PRUEFUNG: keine Anfrage gesendet", flush=True)
        return 0

    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    ziel_datei = LAUF / "antworten.jsonl"
    kennungen = [f"{rec['record_id']}|{ARM}" for rec in records]
    zustand = Z.lade_zustand(kennungen, antworten=ziel_datei, pruefe_inhalt=inhalt_lesbar)
    ausstehend = [rec for rec, k in zip(records, kennungen)
                  if zustand[k]["zustand"] is Z.Zustand.OFFEN]
    print(f"{len(records) - len(ausstehend)} erledigt, {len(ausstehend)} offen, 1 Thread",
          flush=True)

    tabellen = JT.alle_tabellen()
    cache: dict[str, str] = {}
    nach_kennung = {f"{rec['record_id']}|{ARM}": rec for rec in records}
    auftraege = [Z.Auftrag(kennung=f"{rec['record_id']}|{ARM}", record_id=rec["record_id"], arm=ARM)
                 for rec in ausstehend]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        rec = nach_kennung[auftrag.kennung]
        prompt, _eingabe = prompt_fuer(rec, route(rec, xml), tabellen, cache)
        ergebnis = dict(R._call_once(spec, prompt, key, base,
                                     timeout=300.0, reasoning_effort=EFFORT))
        ergebnis["reasoning_effort"] = EFFORT
        return ergebnis

    def bei_erfolg(auftrag: Z.Auftrag, ergebnis: dict) -> None:
        rec = nach_kennung[auftrag.kennung]
        zeile = {
            "record_id": auftrag.record_id, "model": MODELL, "arm": auftrag.arm,
            "route": route(rec, xml),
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
                            "effort": EFFORT,
                            "manifest_sha256": sha256(MANIFEST)})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
