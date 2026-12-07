"""Schritt 74: Trockenlauf der 662 Volltext-Prompts (0 Modellaufrufe, kein Netz).

Liest standardmaessig `yun662_volltext_set_v2.json` und baut die zellschonende
Variante; `--basis` nimmt das alte v1-Set und `baue_eingabe`. Geroutet wird
654 x JATS-XML mit Tabellen, 8 x Markdown aus PMC5079604. Geprueft werden: Ziel-Felder, Feldregel, Belegpflicht, Tabellen-IDs, Budget,
Promptlimit und Abstention. Schreibt `prompt_hashes.jsonl`, `run_config.json`
und `pruefung.json` in `run_yun662_volltext_variante/`; `--basis` schreibt
nach `run_yun662_volltext/`.

Es gibt in diesem Skript **keinen** HTTP-Aufruf. Der Netzlauf folgt spaeter in
einem eigenen Schritt und nur nach Freigabe.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

from extended_benchmark import run_extended_extraction as R  # noqa: E402

import jats_eingabe as E  # noqa: E402
import jats_eingabe_variante as V  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set_v2.json"
SET_BASIS = AUS / "yun662_volltext_set.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_volltext_variante"
LAUF_BASIS = ROOT / "experiments" / "v8" / "run_yun662_volltext"
MODELL = "glm"
EFFORT = "low"
BUDGET = 14000
BUDGET_INTERN = BUDGET - 256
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


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--set", type=Path, default=SET,
                        help="Manifest des 662er-Sets")
    parser.add_argument("--basis", action="store_true",
                        help="alte Eingabe (v1) statt der zellschonenden Variante")
    parser.add_argument("--pruefen", action="store_true",
                        help="nur bauen, kein Netz (dieses Skript ruft nie Netz auf)")
    args = parser.parse_args()
    if args.out_dir is None:
        args.out_dir = LAUF_BASIS if args.basis else LAUF
    if args.basis and args.set == SET:
        args.set = SET_BASIS
    args.variante = not args.basis

    if not args.set.exists():
        print(f"ABBRUCH: Set fehlt: {args.set}", flush=True)
        return 2
    manifest = json.loads(args.set.read_text(encoding="utf-8"))
    records = {r["record_id"]: r for r in lade(RECORDS)}
    voll = {r["record_id"]: r for r in lade(VOLL)}
    ids = [z["record_id"] for z in manifest["records"]]
    if len(ids) != 662 or len(set(ids)) != 662:
        print(f"ABBRUCH: {len(ids)} IDs im Set", flush=True)
        return 2
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}
    texte = {}

    zeilen = []
    for z in manifest["records"]:
        rid = z["record_id"]
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        pmcid = str((rec.get("document") or {}).get("id") or "")
        if z["route"] == "jats_xml":
            text = S68_text(voll[rid], texte)
            tabs = tabellen.get(pmcid, [])
        else:
            text = S68_text(rec, texte)
            tabs = []
        if args.variante:
            eingabe = V.baue_eingabe_variante(rec, tabs, text, budget=BUDGET_INTERN,
                                              felder_quelle="auftrag")
        else:
            eingabe = E.baue_eingabe(rec, tabs, text, budget=BUDGET_INTERN,
                                     felder_quelle="auftrag")
        basis = dict(limit=PROMPT_LIMIT, absolute_counts=False, last_timepoint=False,
                     target_timepoint=ziel(rec) or None, fallback=True,
                     cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                     n_explizit=False)
        prompt = R.build_prompt(rec, eingabe["text"], **basis) + BELEG
        tids = [str(tabs[i].get("id") or "") for i in eingabe["tabellen"]
                if i < len(tabs)]
        hat_tabellenquelle = any(f"(id {tid};" in prompt or f"(id {tid})" in prompt
                                 for tid in tids if tid)
        zeilen.append({
            "record_id": rid,
            "pmcid": pmcid,
            "route": z["route"],
            "eingabe_zeichen": eingabe["zeichen"],
            "prompt_zeichen": len(prompt),
            "absaetze": eingabe["absaetze"],
            "tabellen_ids": tids,
            "hat_zielfelder": "ZIEL-FELDER (" in prompt,
            "hat_feldregel": "ZIEL-FELDER: nur die oben genannten" in prompt,
            "hat_evidence": "Evidence (binding)" in prompt and "verbatim_quote" in prompt,
            "hat_text_quelle": '\\"text\\"' in prompt,
            "hat_tabellenquelle": hat_tabellenquelle,
            "hat_abstain": "abstain" in prompt.lower(),
            "budget_ok": eingabe["zeichen"] <= BUDGET,
            "prompt_limit_ok": len(prompt) <= PROMPT_LIMIT,
            "felder_wie_manifest": eingabe["ziel_felder"] == z["ziel_felder"],
            "eingabe_wie_manifest": eingabe["zeichen"] == z["eingabe_zeichen"],
            "tabellen_wie_manifest": tids == z["tabellen_ids"],
            "sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        })

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    konfig = {
        "modell": MODELL, "modell_id": R.MODELS[MODELL]["id"],
        "max_tokens": R.MODELS[MODELL]["max_tokens"],
        "temperature": 0.0, "reasoning_effort": EFFORT,
        "records": len(zeilen), "auftraege": len(zeilen), "eingabe_budget": BUDGET,
        "prompt_limit": PROMPT_LIMIT,
        "faktor": ("662 Volltext-Records: 654 JATS-XML (534 mit ausgewaehlten Tabellen), 8 Markdown"
                    + ("; Eingabe-Variante zellschonend" if args.variante else "")),
        "set": (str(args.set.relative_to(REPO)).replace("\\", "/")
                if args.set.is_relative_to(REPO) else str(args.set)),
        "set_sha256": sha256(args.set),
        "records_sha256": sha256(RECORDS),
        "system_sha256": hashlib.sha256(R.SYSTEM.encode("utf-8")).hexdigest(),
        "beleg_sha256": hashlib.sha256(BELEG.encode("utf-8")).hexdigest(),
        "reihenfolge": [z["record_id"] for z in zeilen],
    }
    (args.out_dir / "run_config.json").write_text(
        json.dumps(konfig, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    groessen = sorted(z["prompt_zeichen"] for z in zeilen)
    bericht = {
        "records": len(zeilen), "auftraege": len(zeilen),
        "je_route": {r: sum(1 for z in zeilen if z["route"] == r)
                     for r in ("jats_xml", "markdown")},
        "zielfelder_ok": sum(1 for z in zeilen if z["hat_zielfelder"] and z["hat_feldregel"]),
        "felder_wie_manifest": sum(1 for z in zeilen if z["felder_wie_manifest"]),
        "eingabe_wie_manifest": sum(1 for z in zeilen if z["eingabe_wie_manifest"]),
        "tabellen_wie_manifest": sum(1 for z in zeilen if z["tabellen_wie_manifest"]),
        "evidence_ok": sum(1 for z in zeilen if z["hat_evidence"]),
        "belegpflicht_text": sum(1 for z in zeilen if z["hat_text_quelle"]),
        "tabellenquelle_ok": sum(1 for z in zeilen
                                if z["tabellen_ids"] and z["hat_tabellenquelle"]),
        "tabellen_records": sum(1 for z in zeilen if z["tabellen_ids"]),
        "abstain_wort": sum(1 for z in zeilen if z["hat_abstain"]),
        "budget_ok": sum(1 for z in zeilen if z["budget_ok"]),
        "budget_ziel": BUDGET,
        "prompt_limit_ok": sum(1 for z in zeilen if z["prompt_limit_ok"]),
        "eingabe_min": min(z["eingabe_zeichen"] for z in zeilen),
        "eingabe_max": max(z["eingabe_zeichen"] for z in zeilen),
        "prompt_min": groessen[0], "prompt_median": groessen[len(groessen) // 2],
        "prompt_max": groessen[-1],
    }
    (args.out_dir / "pruefung.json").write_text(
        json.dumps({"bericht": bericht, "zeilen": zeilen}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    print(f"{bericht['records']} Records = {bericht['auftraege']} Auftraege "
          f"{bericht['je_route']} | Zielfelder {bericht['zielfelder_ok']}/{len(zeilen)} | "
          f"Felder wie Manifest {bericht['felder_wie_manifest']}/{len(zeilen)}")
    if (bericht["eingabe_wie_manifest"] != len(zeilen)
            or bericht["tabellen_wie_manifest"] != len(zeilen)):
        print("ABBRUCH: Prompt weicht vom Manifest ab", flush=True)
        return 2
    print(f"Belegblock {bericht['evidence_ok']}/{len(zeilen)} | Tabellenquelle "
          f"{bericht['tabellenquelle_ok']}/{bericht['tabellen_records']} "
          f"({bericht['tabellen_records']} Records mit Tabellen) | Eingabe/Tabellen "
          f"wie Manifest {bericht['eingabe_wie_manifest']}/{len(zeilen)} "
          f"{bericht['tabellen_wie_manifest']}/{len(zeilen)} | Abstain-Wort "
          f"{bericht['abstain_wort']} (nur Quelltext)")
    print(f"Budget {bericht['budget_ok']}/{len(zeilen)} (Ziel {BUDGET}) | Promptlimit "
          f"{bericht['prompt_limit_ok']}/{len(zeilen)} | Eingabe "
          f"{bericht['eingabe_min']}-{bericht['eingabe_max']} | Prompt "
          f"{bericht['prompt_min']}-{bericht['prompt_max']} "
          f"(median {bericht['prompt_median']})")
    return 0


def S68_text(rec: dict, cache: dict[str, str]) -> str:
    pfad = str((rec.get("document") or {}).get("path") or "")
    if pfad not in cache:
        datei = REPO / pfad
        cache[pfad] = datei.read_text(encoding="utf-8", errors="replace") if datei.is_file() else ""
    return cache[pfad]


if __name__ == "__main__":
    raise SystemExit(main())
