"""Schritt 57: Stufe 2 auswerten — Dekomposition gegen Arm B.

Liest `run_dekomposition/antworten.jsonl` (ein Aufruf je Record x Block) und
vergleicht das Ergebnis paarweise mit Arm B aus `run_ab/antworten.jsonl`.

Je Record:
1. Zellen aller Bloecke einsammeln und **deduplizieren** (Feld, Arm, Wert),
   weil Tabelle und Fliesstext denselben Wert tragen koennen; ohne Dedupe
   wuerde die zweite Kopie als False Positive zaehlen.
2. Ziel-Feldsatz anwenden (`jats_eingabe.nur_ziel_felder`).
3. Zitat-Gatekeeper anwenden (`evidenz.filtere`, erweiterte Fassung).
4. Gegen Gold zaehlen wie in Schritt 40/53.

Ausgegeben werden Kennzahlen je Stand (Arm B roh, Arm B mit Ziel-Feldern,
Stufe 2), die Zellmatrix (beide / nur B / nur Stufe 2 / keiner), exakter
McNemar, Record-Bootstrap der F1-Differenz, die FP-Klassen und die Herkunft
der verbleibenden FN.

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
DEKO = ROOT / "experiments" / "v8" / "run_dekomposition"
SEED = 20261206


def lade_modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


A = lade_modul("auswertung40", "40_v8_auswertung.py")
D = lade_modul("deko56", "56_dekomposition.py")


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


def bootstrap(je_record: dict[str, dict[str, dict]], arme: tuple[str, str],
              runden: int = 2000, seed: int = SEED) -> dict:
    ids = list(je_record)
    if not ids:
        return {"delta": 0.0, "ci_unten": 0.0, "ci_oben": 0.0, "runden": 0}
    rnd = random.Random(seed)
    deltas = []
    for _ in range(runden):
        probe = [rnd.choice(ids) for _ in ids]
        werte = {}
        for arm in arme:
            tp = sum(je_record[i][arm]["tp"] for i in probe)
            fp = sum(je_record[i][arm]["fp"] for i in probe)
            fn = sum(je_record[i][arm]["fn"] for i in probe)
            p = tp / (tp + fp) if tp + fp else 0.0
            r = tp / (tp + fn) if tp + fn else 0.0
            werte[arm] = 2 * p * r / (p + r) if p + r else 0.0
        deltas.append(werte[arme[1]] - werte[arme[0]])
    deltas.sort()
    return {"delta": round(sum(deltas) / len(deltas), 4),
            "ci_unten": round(deltas[int(0.025 * len(deltas))], 4),
            "ci_oben": round(deltas[int(0.975 * len(deltas)) - 1], 4),
            "anteil_positiv": round(sum(1 for d in deltas if d > 0) / len(deltas), 4),
            "runden": runden}


def summen(je: dict[str, dict]) -> dict:
    s = A.summiere(je)
    return {k: s[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--auch-unvollstaendig", action="store_true",
                        help="auch auswerten, wenn Bloecke fehlen")
    args = parser.parse_args()

    records = lade_zeilen(ROOT / "experiments" / "v8" / "records_95.jsonl")
    kern = set(json.loads((AUS / "paarweise_kern.json").read_text(encoding="utf-8"))["ids"])
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    records = [r for r in records if r["record_id"] in kern
               and (r.get("document") or {}).get("id") in xml]
    rec_map = {r["record_id"]: r for r in records}

    plan = D.plan(records)
    je_record_bloecke: dict[str, list[str]] = defaultdict(list)
    for a in plan:
        # Blockschluessel ist `t0`/`t1`/`text` — genau das Feld `block`, das der
        # Lauf in `antworten.jsonl` schreibt (nicht die zusammengesetzte Kennung).
        je_record_bloecke[a["record_id"]].append(a["block"])
    deko: dict[str, dict[str, dict]] = defaultdict(dict)
    for z in lade_zeilen(DEKO / "antworten.jsonl"):
        if str(z.get("content") or "").strip():
            deko[str(z["record_id"])][str(z["block"])] = z
    arm_b: dict[str, dict] = {}
    for z in lade_zeilen(AB / "antworten.jsonl"):
        if z.get("arm") == "B" and str(z.get("content") or "").strip():
            arm_b[str(z["record_id"])] = z

    vollstaendig = []
    fehlend = {}
    for rid, bloecke in je_record_bloecke.items():
        offen = [b for b in bloecke if b not in deko.get(rid, {})]
        if offen:
            fehlend[rid] = offen
        if not offen and rid in arm_b:
            vollstaendig.append(rid)
    # Ein halber Record ist keine Messung: fehlen Bloecke, wird auf der
    # vollstaendigen Teilmenge bewertet und das im Bericht ausgewiesen. Nur
    # `--auch-unvollstaendig` nimmt die lueckenhaften Records mit (deren
    # fehlende Bloecke zaehlen dann als FN und druecken das Ergebnis).
    if fehlend and args.auch_unvollstaendig:
        bewertet = [rid for rid in je_record_bloecke if rid in arm_b]
        modus = "unvollstaendig"
    elif fehlend:
        bewertet = list(vollstaendig)
        modus = "teilmenge"
    else:
        bewertet = list(vollstaendig)
        modus = "vollstaendig"
    if not bewertet:
        print("ABBRUCH: keine bewertbaren Records.")
        return 2

    tabellen = JT.alle_tabellen()
    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append(
                (g["field"], g["arm"], g["value"]))
    textcache: dict[str, str] = {}

    def text_von(rec: dict) -> str:
        p = REPO / ((rec.get("document") or {}).get("path") or "")
        if str(p) not in textcache:
            textcache[str(p)] = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        return textcache[str(p)]

    je: dict[str, dict[str, dict]] = {rid: {} for rid in bewertet}
    zellen_roh = Counter()
    zellen_nachher = Counter()
    gatekeeper = Counter()
    doppelt = 0
    ausserhalb = 0

    for rid in bewertet:
        rec = rec_map[rid]
        tabs = tabellen.get((rec.get("document") or {}).get("id") or "", [])
        gj = gold_je_studie[rec["provenance"]["study_id"]]
        text = text_von(rec)

        roh = []
        for block in je_record_bloecke[rid]:
            if block not in deko.get(rid, {}):
                continue
            zellen, _fehler = EV.parse_zellen(deko[rid][block].get("content") or "")
            roh.extend(zellen)
        zellen_roh[rid] = len(roh)
        gesehen, eindeutig = set(), []
        for z in roh:
            schluessel = (z["field"], z["arm"], round(z["value"], 6))
            if schluessel in gesehen:
                doppelt += 1
                continue
            gesehen.add(schluessel)
            eindeutig.append(z)
        auftrag = JE.ziel_felder(rec, "auftrag")
        im_auftrag = JE.nur_ziel_felder(eindeutig, auftrag)
        ausserhalb += len(eindeutig) - len(im_auftrag)
        behalten, gruende = EV.filtere(im_auftrag, tabs)
        gatekeeper.update(gruende)
        zellen_nachher[rid] = len(behalten)

        je[rid]["B_roh"] = A.analysiere(rec, arm_b[rid], text, gj)
        b_ziel = JE.nur_ziel_felder(EV.parse_zellen(arm_b[rid].get("content") or "")[0], auftrag)
        je[rid]["B_ziel"] = A.analysiere(rec, {"predicted": {"cells": b_ziel}}, text, gj)
        je[rid]["dek"] = A.analysiere(rec, {"predicted": {"cells": behalten}}, text, gj)

    ergebnis = {arm: summen({rid: je[rid][arm] for rid in bewertet})
                for arm in ("B_roh", "B_ziel", "dek")}

    matrix = Counter()
    for rid in bewertet:
        kb = je[rid]["B_ziel"]["gold_klasse"]
        kd = je[rid]["dek"]["gold_klasse"]
        for x, y in zip(kb, kd):
            hb, hd = x == "richtig", y == "richtig"
            matrix["beide" if hb and hd else "nur_b" if hb else "nur_deko" if hd else "keiner"] += 1
    p_wert = mcnemar_exakt(matrix["nur_b"], matrix["nur_deko"])
    boot = bootstrap(je, ("B_ziel", "dek"))

    fp_klassen = Counter(p["klasse"] for rid in bewertet
                         for p in je[rid]["dek"]["fp_liste"])
    fn_herkunft = Counter()
    for rid in bewertet:
        rec = rec_map[rid]
        tabs = tabellen.get((rec.get("document") or {}).get("id") or "", [])
        # Herkunft der verbleibenden FN: steht der Goldwert in den Tabellen?
        tab_zahlen = EV.zahlen(" ".join(JT.als_text(t) for t in tabs)) if tabs else []
        for g, klasse in zip(je[rid]["dek"]["gold"], je[rid]["dek"]["gold_klasse"]):
            if klasse == "richtig":
                continue
            in_tabelle = any(abs(z - g["value"]) <= 1e-9 for z in tab_zahlen)
            fn_herkunft["tabelle" if in_tabelle else "nur_fliessabsatz"] += 1

    bericht = {
        "modus": modus,
        "records": len(bewertet), "records_gesamt": len(rec_map),
        "records_unvollstaendig": len(fehlend),
        "fehlende_bloecke": {k: v for k, v in list(fehlend.items())[:20]},
        "arme": ergebnis, "matrix": dict(matrix), "mcnemar_p": round(p_wert, 6),
        "bootstrap": boot, "fp_klassen": dict(fp_klassen),
        "fn_herkunft": dict(fn_herkunft),
        "zellen": {"roh": sum(zellen_roh.values()), "nachher": sum(zellen_nachher.values()),
                   "dedupliziert": doppelt, "ausserhalb_auftrag": ausserhalb},
        "gatekeeper": dict(gatekeeper),
    }
    AUS.mkdir(parents=True, exist_ok=True)
    (AUS / "dekomposition_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def zeile(name: str, w: dict) -> str:
        return (f"| {name} | {w['tp']} | {w['fp']} | {w['fn']} | {w['precision']:.4f} "
                f"| {w['recall']:.4f} | {w['f1']:.4f} |")

    md = [
        "# Stufe 2 — Dekomposition gegen Arm B",
        "",
        f"Bewertet: {len(bewertet)} von {len(rec_map)} Kern-Records (Modus `{modus}`), "
        f"{sum(zellen_roh.values())} Zellen roh, {sum(zellen_nachher.values())} nach "
        f"Dedupe, Ziel-Feldern und Gatekeeper ({doppelt} Dubletten, {ausserhalb} "
        "ausserhalb des Auftrags).",
        "",
        *([f"**Achtung:** {len(fehlend)} Records sind unvollstaendig "
           f"({sum(len(v) for v in fehlend.values())} Bloecke ohne Antwort) und "
           "deshalb nicht in dieser Messung. Die Zahlen gelten fuer die "
           "vollstaendige Teilmenge.", ""] if fehlend else []),
        "",
        "| Stand | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile("Arm B roh", ergebnis["B_roh"]),
        zeile("Arm B + Ziel-Felder", ergebnis["B_ziel"]),
        zeile("Stufe 2 (Dekomposition)", ergebnis["dek"]),
        "",
        f"F1-Differenz Stufe 2 minus Arm B mit Ziel-Feldern: "
        f"**{ergebnis['dek']['f1'] - ergebnis['B_ziel']['f1']:+.4f}**",
        "",
        "## Paarweise je Goldzelle (Arm B + Ziel-Felder gegen Stufe 2)",
        "",
        "| Treffer | Zellen |",
        "| --- | ---: |",
        f"| beide | {matrix['beide']} |",
        f"| nur Arm B | {matrix['nur_b']} |",
        f"| nur Stufe 2 | {matrix['nur_deko']} |",
        f"| keiner | {matrix['keiner']} |",
        "",
        f"Exakter McNemar (b={matrix['nur_b']}, c={matrix['nur_deko']}): "
        f"**p = {p_wert:.4f}**",
        "",
        f"Bootstrap der F1-Differenz (2000 Runden, Records resampelt, Seed {SEED}): "
        f"{boot['delta']:+.4f}, 95 %-CI [{boot['ci_unten']:+.4f}; {boot['ci_oben']:+.4f}], "
        f"Anteil positiver Ziehungen {boot['anteil_positiv']:.3f}.",
        "",
        "## Verbleibende Fehler",
        "",
        "| FP-Klasse | Zellen |",
        "| --- | ---: |",
        *[f"| `{k}` | {v} |" for k, v in sorted(fp_klassen.items(), key=lambda p: -p[1])],
        "",
        "| FN-Herkunft | Zellen |",
        "| --- | ---: |",
        *[f"| `{k}` | {v} |" for k, v in sorted(fn_herkunft.items(), key=lambda p: -p[1])],
        "",
        "## Grenzen",
        "",
        "- Die Dekomposition liefert je Block Zellen zurueck; gleichlautende Zellen aus "
        "Tabelle und Fliesstext werden dedupliziert, sonst zaehlte die Kopie als FP.",
        "- Der Gatekeeper prueft nur die Herkunft, nicht die fachliche Richtigkeit.",
        "- Fehlt ein Block, bricht die Auswertung ab (ausser mit "
        "`--auch-unvollstaendig`): ein halber Lauf ist keine Messung.",
        "",
    ]
    (AUS / "dekomposition_auswertung.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    for arm in ("B_roh", "B_ziel", "dek"):
        w = ergebnis[arm]
        print(f"  {arm:8s} TP {w['tp']:3d} FP {w['fp']:3d} FN {w['fn']:3d} "
              f"P {w['precision']:.4f} R {w['recall']:.4f} F1 {w['f1']:.4f}")
    print(f"  Matrix {dict(matrix)} | McNemar p {p_wert:.4f} | "
          f"Bootstrap {boot['delta']:+.4f} [{boot['ci_unten']:+.4f}; {boot['ci_oben']:+.4f}]")
    print(f"  FP {dict(fp_klassen)} | FN-Herkunft {dict(fn_herkunft)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
