"""Schritt 59: Lauf Arm B + Ziel-Felder auswerten (gegen den Trockenlauf).

Verglichen werden drei Staende auf denselben 57 Kern-Records:

1. `B_roh`       — Arm B aus dem A/B-Lauf, wie gelaufen (194/50/22 = 0,8435).
2. `B_ziel`      — dieselben Antworten, nachtraeglich auf die Feldnamen des
                   Auftrags gefiltert plus Gatekeeper (Trockenlauf 55:
                   194/8/22 = 0,9282).
3. `Z`           — der neue Lauf `run_ziel_felder`: Ziel-Felder stehen schon im
                   Prompt, nachtraeglich derselbe Filter und Gatekeeper.

Ausgegeben werden P/R/F1 je Stand, die Zellmatrix (beide / nur B_ziel / nur Z /
keiner), exakter McNemar, Record-Bootstrap der F1-Differenz, jede verbleibende
FP und FN einzeln (Record, Feld, Arm, Wert) und die Fehlerarithmetik: wie viele
zusaetzliche Treffer bei gleicher FP-Zahl fuer F1 > 0,95 noetig sind.

Kein Netz; liest nur vorhandene Antworten.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import evidenz as EV  # noqa: E402
import jats_eingabe as JE  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
AB = ROOT / "experiments" / "v8" / "run_ab"
ZIEL = ROOT / "experiments" / "v8" / "run_ziel_felder"
SEED = 20261206


def lade_modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


A = lade_modul("auswertung40", "40_v8_auswertung.py")
AB52 = lade_modul("ab52", "52_ab_lauf.py")


def lade_zeilen(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def mcnemar_exakt(b: int, c: int) -> float:
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / (2 ** n))


def ziel_fuer_f1(tp: int, fp: int, fn: int, schwelle: float = 0.95) -> dict:
    """Wie viele Zusatztreffer (ohne neue FP) sind fuer F1 > Schwelle noetig?"""
    for k in range(0, fn + 1):
        t, f = tp + k, fn - k
        f1 = 2 * t / (2 * t + fp + f) if (2 * t + fp + f) else 0.0
        if f1 > schwelle:
            return {"zusatz_tp": k, "tp": t, "fp": fp, "fn": f, "f1": round(f1, 4)}
    return {"zusatz_tp": None, "f1": None}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--auch-unvollstaendig", action="store_true")
    args = parser.parse_args()

    records = AB52.kern_records(AB52.lade_records())
    rec_map = {r["record_id"]: r for r in records}
    tabellen = JT.alle_tabellen()

    arm_b: dict[str, dict] = {}
    for z in lade_zeilen(AB / "antworten.jsonl"):
        if z.get("arm") == "B" and str(z.get("content") or "").strip():
            arm_b[str(z["record_id"])] = z
    neu: dict[str, dict] = {}
    for z in lade_zeilen(ZIEL / "antworten.jsonl"):
        if str(z.get("content") or "").strip():
            neu[str(z["record_id"])] = z

    ids = [rid for rid in rec_map if rid in arm_b]
    fehlend = [rid for rid in ids if rid not in neu]
    if fehlend and not args.auch_unvollstaendig:
        print(f"ABBRUCH: {len(fehlend)} von {len(ids)} Records ohne Antwort im neuen Lauf. "
              "Mit --auch-unvollstaendig auf der Teilmenge auswerten.")
        return 2
    bewertet = [rid for rid in ids if rid in neu]
    modus = "vollstaendig" if not fehlend else "teilmenge"

    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))

    textcache: dict[str, str] = {}

    def text_von(rec: dict) -> str:
        p = REPO / ((rec.get("document") or {}).get("path") or "")
        if str(p) not in textcache:
            textcache[str(p)] = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        return textcache[str(p)]

    je: dict[str, dict[str, dict]] = {}
    zellen = Counter()
    gatekeeper = Counter()
    for rid in bewertet:
        rec = rec_map[rid]
        pmcid = (rec.get("document") or {}).get("id") or ""
        tabs = tabellen.get(pmcid, [])
        gj = gold_je_studie[rec["provenance"]["study_id"]]
        text = text_von(rec)
        auftrag = JE.ziel_felder(rec, "auftrag")
        b_zellen, _f = EV.parse_zellen(arm_b[rid].get("content") or "")
        z_zellen, _g = EV.parse_zellen(neu[rid].get("content") or "")
        zellen["B"] += len(b_zellen)
        zellen["Z"] += len(z_zellen)
        b_ziel = JE.nur_ziel_felder(b_zellen, auftrag)
        z_ziel = JE.nur_ziel_felder(z_zellen, auftrag)
        b_beh, b_grund = EV.filtere(b_ziel, tabs)
        z_beh, z_grund = EV.filtere(z_ziel, tabs)
        gatekeeper.update(z_grund)
        je[rid] = {
            "B_roh": A.analysiere(rec, arm_b[rid], text, gj),
            "B_ziel": A.analysiere(rec, {"predicted": {"cells": b_beh}}, text, gj),
            "Z": A.analysiere(rec, {"predicted": {"cells": z_beh}}, text, gj),
        }

    ergebnis = {}
    for arm in ("B_roh", "B_ziel", "Z"):
        s = A.summiere({rid: je[rid][arm] for rid in bewertet})
        ergebnis[arm] = {k: s[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}

    matrix = Counter()
    for rid in bewertet:
        for kb, kz in zip(je[rid]["B_ziel"]["gold_klasse"], je[rid]["Z"]["gold_klasse"]):
            hb, hz = kb == "richtig", kz == "richtig"
            matrix["beide" if hb and hz else "nur_b" if hb else "nur_neu" if hz else "keiner"] += 1
    p_wert = mcnemar_exakt(matrix["nur_b"], matrix["nur_neu"])

    rnd = random.Random(SEED)
    deltas = []
    for _ in range(2000):
        probe = [rnd.choice(bewertet) for _ in bewertet]
        w = {}
        for arm in ("B_ziel", "Z"):
            tp = sum(je[i][arm]["tp"] for i in probe)
            fp = sum(je[i][arm]["fp"] for i in probe)
            fn = sum(je[i][arm]["fn"] for i in probe)
            p = tp / (tp + fp) if tp + fp else 0.0
            r = tp / (tp + fn) if tp + fn else 0.0
            w[arm] = 2 * p * r / (p + r) if p + r else 0.0
        deltas.append(w["Z"] - w["B_ziel"])
    deltas.sort()
    boot = {"delta": round(sum(deltas) / len(deltas), 4),
            "ci_unten": round(deltas[int(0.025 * len(deltas))], 4),
            "ci_oben": round(deltas[int(0.975 * len(deltas)) - 1], 4),
            "anteil_positiv": round(sum(1 for d in deltas if d > 0) / len(deltas), 4)}

    fp_liste = []
    for rid in bewertet:
        for p in je[rid]["Z"]["fp_liste"]:
            fp_liste.append({"record_id": rid, "feld": p["field"], "arm": p["arm"],
                             "wert": p["value"], "klasse": p["klasse"]})
    fn_liste = []
    for rid in bewertet:
        for g, klasse in zip(je[rid]["Z"]["gold"], je[rid]["Z"]["gold_klasse"]):
            if klasse != "richtig":
                fn_liste.append({"record_id": rid, "feld": g["field"], "arm": g["arm"],
                                 "gold": g["value"], "klasse": klasse})
    arithmetik = ziel_fuer_f1(ergebnis["Z"]["tp"], ergebnis["Z"]["fp"], ergebnis["Z"]["fn"])

    bericht = {
        "modus": modus, "records": len(bewertet), "records_gesamt": len(ids),
        "fehlend": fehlend, "arme": ergebnis, "matrix": dict(matrix),
        "mcnemar_p": round(p_wert, 6), "bootstrap": boot,
        "zellen": dict(zellen), "gatekeeper": dict(gatekeeper),
        "fp_liste": fp_liste, "fn_liste": fn_liste, "arithmetik_095": arithmetik,
    }
    AUS.mkdir(parents=True, exist_ok=True)
    (AUS / "ziel_felder_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def zeile(name: str, w: dict) -> str:
        return (f"| {name} | {w['tp']} | {w['fp']} | {w['fn']} | {w['precision']:.4f} "
                f"| {w['recall']:.4f} | {w['f1']:.4f} |")

    md = [
        "# Arm B + Ziel-Felder — Lauf und Vergleich",
        "",
        f"{len(bewertet)} von {len(ids)} Records bewertet (Modus `{modus}`), "
        f"Zellen roh {zellen['B']} (Arm B) / {zellen['Z']} (neuer Lauf).",
        "",
        "| Stand | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile("Arm B roh", ergebnis["B_roh"]),
        zeile("Arm B + Ziel-Filter (Trockenlauf)", ergebnis["B_ziel"]),
        zeile("Lauf: Ziel-Felder im Prompt", ergebnis["Z"]),
        "",
        f"Differenz zum Trockenlauf: **{ergebnis['Z']['f1'] - ergebnis['B_ziel']['f1']:+.4f}** F1, "
        f"McNemar p = {p_wert:.4f} (b={matrix['nur_b']}, c={matrix['nur_neu']}), "
        f"Bootstrap {boot['delta']:+.4f} "
        f"[{boot['ci_unten']:+.4f}; {boot['ci_oben']:+.4f}], "
        f"Anteil positiver Ziehungen {boot['anteil_positiv']:.3f}.",
        "",
        "## Was fehlt zu F1 > 0,95",
        "",
        (f"Bei {arithmetik['fp']} FP und {arithmetik['fn']} FN fehlen "
         f"**{arithmetik['zusatz_tp']} zusaetzliche Treffer** (dann TP {arithmetik['tp']}, "
         f"F1 {arithmetik['f1']:.4f})." if arithmetik["zusatz_tp"] is not None else
         "Mit dieser FP-Zahl ist F1 > 0,95 nicht erreichbar."),
        "",
        "## Verbleibende False Positives",
        "",
        "| Record | Feld | Arm | Wert | Klasse |",
        "| --- | --- | --- | ---: | --- |",
        *[f"| `{p['record_id'][-8:]}` | {p['feld']} | {p['arm']} | {p['wert']:g} | `{p['klasse']}` |"
          for p in fp_liste],
        "",
        "## Verbleibende False Negatives",
        "",
        "| Record | Feld | Arm | Gold | Klasse |",
        "| --- | --- | --- | ---: | --- |",
        *[f"| `{f['record_id'][-8:]}` | {f['feld']} | {f['arm']} | {f['gold']:g} | `{f['klasse']}` |"
          for f in fn_liste],
        "",
        "## Grenzen",
        "",
        "- Der Ziel-Feldsatz stammt aus den Feldnamen des Auftrags (`gold.cells[].field`), "
        "nie aus Werten; ohne ihn haette der Lauf 50 FP wie Arm B.",
        "- Der Gatekeeper prueft nur die Herkunft, nicht die fachliche Richtigkeit.",
        "- Ein Record ohne Antwort wird nicht mitgezaehlt; fehlende Records sind "
        "als Teilmenge ausgewiesen.",
        "",
    ]
    (AUS / "ziel_felder_auswertung.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    for arm in ("B_roh", "B_ziel", "Z"):
        w = ergebnis[arm]
        print(f"  {arm:7s} TP {w['tp']:3d} FP {w['fp']:3d} FN {w['fn']:3d} "
              f"P {w['precision']:.4f} R {w['recall']:.4f} F1 {w['f1']:.4f}")
    print(f"  Matrix {dict(matrix)} | McNemar p {p_wert:.4f} | "
          f"Bootstrap {boot['delta']:+.4f} [{boot['ci_unten']:+.4f}; {boot['ci_oben']:+.4f}]")
    print(f"  Zu F1>0,95 fehlen {arithmetik['zusatz_tp']} Treffer bei {arithmetik['fp']} FP "
          f"und {arithmetik['fn']} FN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
