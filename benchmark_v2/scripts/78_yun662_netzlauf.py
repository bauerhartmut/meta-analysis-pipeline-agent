"""Schritt 78: 662er-Netzlauf auf dem v2-Manifest (ein Aufruf je Record).

Der Lauf ist die Ausfuehrung der in `74` gebauten Prompts: 654 JATS-Records mit
der zellschonenden Variante, 8 Markdown-Records aus PMC5079604. Modell `glm`,
`reasoning_effort=low`, `--workers 1`, Temperatur 0.

Vor dem ersten Aufruf werden alle 662 Prompts neu gebaut und mit
`prompt_hashes.jsonl` verglichen; bei Abweichung bricht der Lauf ab. Der
Zustand kommt aus `auftragsstatus`: `antworten.jsonl` ist das Journal, ein
Wiederholungsstart nimmt nur offene oder voruebergehend fehlgeschlagene
Auftraege. 429/503 werden mit Full Jitter und `Retry-After` wiederholt; nach
`--versuche` Versuchen endet der Lauf mit Exit 5 und kann fortgesetzt werden.

Kein Schluessel wird geloggt. Der Schlüssel kommt ausschliesslich aus
`research_agent.config`.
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
import jats_eingabe_variante as V  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set_v2.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_volltext_variante"
MODELL = "glm"
EFFORT = "low"
BUDGET_INTERN = 14000 - 256
PROMPT_LIMIT = 60000
ARM = "Y"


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


def prompt_fuer(rec: dict, tabs: list[dict], text: str) -> tuple[str, dict]:
    eingabe = V.baue_eingabe_variante(rec, tabs, text, budget=BUDGET_INTERN,
                                      felder_quelle="auftrag")
    basis = dict(limit=PROMPT_LIMIT, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel(rec) or None, fallback=True,
                 cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                 n_explizit=False)
    return R.build_prompt(rec, eingabe["text"], **basis) + BELEG, eingabe


def inhalt_lesbar(ergebnis: dict) -> bool:
    _zellen, fehler = R.parse_cells(str(ergebnis.get("content") or ""))
    return not (R.json_kaputt(fehler) or fehler == "keine_zellen")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pruefen", action="store_true", help="nur bauen, kein Netz")
    parser.add_argument("--versuche", type=int, default=5)
    parser.add_argument("--leer-versuche", type=int, default=2)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    manifest = json.loads(SET.read_text(encoding="utf-8"))
    ids = [z["record_id"] for z in manifest["records"]]
    if len(ids) != 662 or len(set(ids)) != 662:
        print(f"ABBRUCH: {len(ids)} IDs im Set", flush=True)
        return 2
    records = {r["record_id"]: r for r in lade(RECORDS)}
    voll = {r["record_id"]: r for r in lade(VOLL)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}
    hashes = {z["record_id"]: z["sha"] for z in lade(LAUF / "prompt_hashes.jsonl")}
    if len(hashes) != 662:
        print(f"ABBRUCH: {len(hashes)} Prompt-Hashes, erst 74 laufen lassen", flush=True)
        return 2

    texte: dict[str, str] = {}
    prompts: dict[str, str] = {}
    zeilen = []
    for z in manifest["records"]:
        rid = z["record_id"]
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        if z["route"] == "jats_xml":
            text = S68.text_von(voll[rid], texte)
            tabs = tabellen.get(z["pmcid"], [])
        else:
            text = S68.text_von(rec, texte)
            tabs = []
        prompt, eingabe = prompt_fuer(rec, tabs, text)
        sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        if sha != hashes.get(rid):
            print(f"ABBRUCH: Prompt-Drift bei {rid}", flush=True)
            return 2
        if eingabe["zeichen"] > 14000 or len(prompt) > PROMPT_LIMIT:
            print(f"ABBRUCH: Budget/Promptlimit bei {rid}", flush=True)
            return 2
        prompts[rid] = prompt
        zeilen.append({"record_id": rid, "route": z["route"],
                       "eingabe_zeichen": eingabe["zeichen"],
                       "prompt_zeichen": len(prompt), "sha": sha})
    print(f"{len(zeilen)} Prompts, Hashes unveraendert, Budget <= 14000", flush=True)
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
          f"{args.workers} Threads", flush=True)

    nach_id = {rid: records[rid] for rid in ids}
    auftraege = [Z.Auftrag(kennung=f"{rid}|{ARM}", record_id=rid, arm=ARM)
                 for rid in ausstehend]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        rid = auftrag.record_id
        rec = dict(nach_id[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        ergebnis = dict(R._call_once(dict(R.MODELS[MODELL]), prompts[rid], key, base,
                                     timeout=300.0, reasoning_effort=EFFORT))
        ergebnis["reasoning_effort"] = EFFORT
        return ergebnis

    def bei_erfolg(auftrag: Z.Auftrag, ergebnis: dict) -> None:
        zeile = {
            "record_id": auftrag.record_id, "model": MODELL, "arm": ARM,
            "route": next(z["route"] for z in manifest["records"]
                          if z["record_id"] == auftrag.record_id),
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
                            "set_sha256": sha256(SET),
                            "prompt_hashes_sha256": sha256(LAUF / "prompt_hashes.jsonl")})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
