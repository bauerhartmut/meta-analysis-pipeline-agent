"""Schritt 48: Schema-Filter je Outcome-Typ, trocken auf den 79 paarweisen Antworten.

Befund 3 der Uebersicht: `mean`/`standard_deviation` haben Precision 0.48/0.61
bei Recall 1.00 — der Agent liefert die richtige Zahl und zu viele Zusatzwerte.
Der Filter ist deterministisch und braucht kein Modell: er laesst je Outcome-Typ
nur die Kennzahlen durch, die dort definiert sind.

    binary      -> nur `group_size` und `events`
    continuous  -> nur `group_size`, `mean` und `standard_deviation`
    unbekannt   -> kein Filter (unveraendert)

Bewertet wird mit demselben Kern wie Schritt 40 (`analysiere`/`summiere`), auf
den Records, in denen beide Arme geantwortet haben. Ausgewiesen wird, was der
Filter kostet (TP-Verluste) und was er bringt (FP-Abbau, Precision, F1).

Keine Modellaufrufe, keine Aenderung an Gold oder Scorer; der Filter laeuft nur
in diesem Skript.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))
sys.path.insert(0, str(REPO))

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_190"
ARME = ("v7", "v8")
FELDER = {
    "binary": ("group_size", "events"),
    "continuous": ("group_size", "mean", "standard_deviation"),
}


def lade_auswertung():
    spez = importlib.util.spec_from_file_location("auswertung40", SCRIPTS / "40_v8_auswertung.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def felder_fuer(outcome_type: str | None) -> tuple[str, ...] | None:
    """Erlaubte Feldendungen je Outcome-Typ; None heisst: nicht filtern."""
    return FELDER.get(str(outcome_type or "").strip().lower())


def filtere(zellen: list[dict], outcome_type: str | None) -> tuple[list[dict], list[dict]]:
    """(behalten, verworfen) nach Outcome-Typ."""
    erlaubt = felder_fuer(outcome_type)
    if erlaubt is None:
        return list(zellen), []
    behalten, verworfen = [], []
    for z in zellen:
        feld = str(z.get("field") or "")
        (behalten if any(feld.endswith("_" + e) or feld == e for e in erlaubt) else verworfen).append(z)
    return behalten, verworfen


def lade_records() -> list[dict]:
    pfad = ROOT / "experiments" / "v8" / "records_95.jsonl"
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def lade_antworten(pfad: Path) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    if not pfad.exists():
        return out
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        d = json.loads(zeile)
        if str(d.get("content") or "").strip():
            out[str(d.get("record_id"))][str(d.get("arm"))] = d
    return out


def text_von(rec: dict, cache: dict[str, str]) -> str:
    pfad = REPO / ((rec.get("document") or {}).get("path") or "")
    if str(pfad) not in cache:
        cache[str(pfad)] = pfad.read_text(encoding="utf-8", errors="replace") if pfad.is_file() else ""
    return cache[str(pfad)]


def kennzahlen(s: dict) -> dict:
    tp, fp, fn = s["tp"], s["fp"], s["fn"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    A = lade_auswertung()
    records = lade_records()
    antworten = lade_antworten(LAUF / "antworten.jsonl")
    ids_paar = [r["record_id"] for r in records
                if "v7" in antworten.get(r["record_id"], {}) and "v8" in antworten.get(r["record_id"], {})]
    rec_map = {r["record_id"]: r for r in records}
    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))
    textcache: dict[str, str] = {}

    ergebnis: dict[str, dict] = {}
    verworfen_je_feld: Counter = Counter()
    typen: Counter = Counter()
    tp_verluste: list[dict] = []
    for arm in ARME:
        vorher: dict[str, dict] = {}
        nachher: dict[str, dict] = {}
        for rid in ids_paar:
            rec = rec_map[rid]
            zeile = antworten[rid][arm]
            text = text_von(rec, textcache)
            gj = gold_je_studie[rec["provenance"]["study_id"]]
            outcome = (rec.get("context") or {}).get("outcome_type")
            typen[str(outcome)] += 1
            vorher[rid] = A.analysiere(rec, zeile, text, gj)
            zellen = A.pred_zellen(zeile)
            behalten, verworfen = filtere(zellen, outcome)
            verworfen_je_feld.update(z["field"] for z in verworfen)
            gefiltert = {"predicted": {"cells": behalten}}
            nachher[rid] = A.analysiere(rec, gefiltert, text, gj)
            for i, (alt, neu) in enumerate(zip(vorher[rid]["gold_klasse"], nachher[rid]["gold_klasse"])):
                if alt == "richtig" and neu != "richtig":
                    tp_verluste.append({"record_id": rid, "arm": arm,
                                        "field": vorher[rid]["gold"][i]["field"],
                                        "value": vorher[rid]["gold"][i]["value"]})
        ergebnis[arm] = {
            "vorher": kennzahlen(A.summiere(vorher)),
            "nachher": kennzahlen(A.summiere(nachher)),
            "vorher_je_feld": A.summiere(vorher, per_record_felder=True)["per_field"],
            "nachher_je_feld": A.summiere(nachher, per_record_felder=True)["per_field"],
        }

    bericht = {
        "records_paarweise": len(ids_paar),
        "outcome_typen": dict(typen),
        "felder_je_typ": {k: list(v) for k, v in FELDER.items()},
        "verworfen_je_feld": dict(verworfen_je_feld),
        "tp_verluste": tp_verluste,
        "arme": {arm: {k: ergebnis[arm][k] for k in ("vorher", "nachher")} for arm in ARME},
        "je_feld": {arm: {"vorher": ergebnis[arm]["vorher_je_feld"],
                          "nachher": ergebnis[arm]["nachher_je_feld"]} for arm in ARME},
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "schema_filter.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Schema-Filter je Outcome-Typ — Trockenlauf",
        "",
        f"Schritt 48, ohne Modellaufrufe. Basis: {len(ids_paar)} Records, in denen beide",
        "Arme geantwortet haben. Der Filter ist deterministisch und laeuft nur hier;",
        "Gold und Scorer bleiben unveraendert.",
        "",
        "| Outcome-Typ | erlaubte Felder |",
        "| --- | --- |",
        "| `binary` | `group_size`, `events` |",
        "| `continuous` | `group_size`, `mean`, `standard_deviation` |",
        "| unbekannt | kein Filter |",
        "",
        f"Outcome-Typen in den Records: {dict(typen)}.",
        "",
        "## Kennzahlen vorher / nachher",
        "",
        "| Arm | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for arm in ARME:
        for stand in ("vorher", "nachher"):
            k = ergebnis[arm][stand]
            md.append(f"| {arm} {stand} | {k['tp']} | {k['fp']} | {k['fn']} | "
                      f"{k['precision']:.4f} | {k['recall']:.4f} | {k['f1']:.4f} |")
    md += ["", "## Je Feld (Arm v7)", "",
           "| Feld | Precision vorher | Precision nachher | Recall vorher | Recall nachher |",
           "| --- | ---: | ---: | ---: | ---: |"]
    for feld, w in sorted(ergebnis["v7"]["vorher_je_feld"].items()):
        n = ergebnis["v7"]["nachher_je_feld"].get(feld, {})
        def p(x):
            return (x.get("tp", 0) / x["pred"]) if x.get("pred") else 0.0
        def r(x):
            return (x.get("tp", 0) / x["gold"]) if x.get("gold") else 0.0
        md.append(f"| `{feld}` | {p(w):.2f} | {p(n):.2f} | {r(w):.2f} | {r(n):.2f} |")
    md += ["", "## Was der Filter verwirft", "",
           "| Feld | verworfene Zellen |", "| --- | ---: |"]
    md += [f"| `{f}` | {c} |" for f, c in sorted(verworfen_je_feld.items())]
    md += ["", f"TP-Verluste durch den Filter: **{len(tp_verluste)}**.", ""]
    for v in tp_verluste:
        md.append(f"- `{v['record_id']}` {v['arm']} `{v['field']}` {v['value']:g}")
    md += ["", "## Grenzen", "",
           "- Der Filter wirkt nur auf die Zellauswahl; er aendert keinen Prompt und",
           "  keine Modellantwort. Die Zahlen sind eine Obergrenze fuer den Gewinn,",
           "  weil das Modell mit Schema-Vorgabe anders antworten koennte.",
           "- `outcome_type` stammt aus dem Record-Kontext, nicht aus dem Dokument.",
           "  Falsch etikettierte Records wuerden falsch gefiltert.",
           ""]
    (out / "schema_filter.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    for arm in ARME:
        v, n = ergebnis[arm]["vorher"], ergebnis[arm]["nachher"]
        print(f"{arm}: P {v['precision']:.4f} -> {n['precision']:.4f} | "
              f"R {v['recall']:.4f} -> {n['recall']:.4f} | F1 {v['f1']:.4f} -> {n['f1']:.4f} | "
              f"FP {v['fp']} -> {n['fp']} | FN {v['fn']} -> {n['fn']}")
    print("verworfen je Feld:", dict(verworfen_je_feld), "| TP-Verluste:", len(tp_verluste))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
