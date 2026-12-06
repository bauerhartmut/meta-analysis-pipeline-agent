"""Schritt 53: Auswertung des A/B-Laufs (Arm A Volltext, Arm B JATS + Belegpflicht).

Ohne Netz. Gemessen wird:

1. Kennzahlen je Arm (TP/FP/FN, Precision, Recall, F1) auf denselben 57 Records.
2. Paarweise je Goldzelle: Treffer in beiden, nur A, nur B, keiner — plus
   exakter McNemar-Test (b = nur A, c = nur B).
3. Bootstrap-CI der F1-Differenz (Records resampelt, fester Seed).
4. Fehleruebergaenge: FP-Klassen je Arm, insbesondere `fremde_zeile`
   (Zeilenfehler) und `vorzeichen_abweichend`.
5. Trockenlauf des Zitat-Gatekeepers auf Arm B: behaltene und verworfene
   Zellen mit Grund, danach F1 von B mit und ohne Gatekeeper. Der
   Baseline-Blocker bleibt aus (`baseline_pruefen=False`).

Alle Zahlen stammen aus `run_ab/antworten.jsonl`; fehlt eine Antwort, steht das
im Bericht, statt sie als leere Extraktion zu zaehlen.
"""

from __future__ import annotations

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
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_ab"
ARME = ("A", "B")
SEED = 20261206


def lade_auswertung():
    spez = importlib.util.spec_from_file_location("auswertung40", SCRIPTS / "40_v8_auswertung.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def lade_zeilen(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def mcnemar_exakt(b: int, c: int) -> float:
    """Zweiseitiger exakter McNemar-Test (Binomial auf b, b+c, p=0,5)."""
    n = b + c
    if n == 0:
        return 1.0
    from math import comb
    k = min(b, c)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, p)


def f1(tp: int, fp: int, fn: int) -> float:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def bootstrap_delta(je_record: dict[str, dict[str, dict]], runden: int = 2000,
                    seed: int = SEED) -> dict:
    """CI der F1-Differenz (A minus B) ueber Records; gepoolt je Stichprobe."""
    ids = list(je_record)
    if not ids:
        return {"delta": 0.0, "ci_unten": 0.0, "ci_oben": 0.0, "runden": 0}
    rnd = random.Random(seed)
    deltas = []
    for _ in range(runden):
        probe = [rnd.choice(ids) for _ in ids]
        werte = {}
        for arm in ARME:
            tp = sum(je_record[i][arm]["tp"] for i in probe)
            fp = sum(je_record[i][arm]["fp"] for i in probe)
            fn = sum(je_record[i][arm]["fn"] for i in probe)
            werte[arm] = f1(tp, fp, fn)
        deltas.append(werte["A"] - werte["B"])
    deltas.sort()
    unten = deltas[int(0.025 * len(deltas))]
    oben = deltas[int(0.975 * len(deltas)) - 1]
    return {"delta": round(werte["A"] - werte["B"], 4), "ci_unten": round(unten, 4),
            "ci_oben": round(oben, 4), "runden": runden,
            "anteil_positiv": round(sum(1 for d in deltas if d > 0) / len(deltas), 4)}


def main() -> int:
    A = lade_auswertung()
    records = lade_zeilen(ROOT / "experiments" / "v8" / "records_95.jsonl")
    kern = set(json.loads((AUS / "paarweise_kern.json").read_text(encoding="utf-8"))["ids"])
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    records = [r for r in records if r["record_id"] in kern
               and (r.get("document") or {}).get("id") in xml]
    rec_map = {r["record_id"]: r for r in records}

    antworten: dict[str, dict[str, dict]] = defaultdict(dict)
    for z in lade_zeilen(LAUF / "antworten.jsonl"):
        if str(z.get("content") or "").strip():
            antworten[str(z["record_id"])][str(z["arm"])] = z
    vollstaendig = [rid for rid in rec_map if all(a in antworten[rid] for a in ARME)]

    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))
    textcache: dict[str, str] = {}

    def text(rec: dict) -> str:
        pfad = REPO / ((rec.get("document") or {}).get("path") or "")
        if str(pfad) not in textcache:
            textcache[str(pfad)] = pfad.read_text(encoding="utf-8", errors="replace") if pfad.is_file() else ""
        return textcache[str(pfad)]

    je_record: dict[str, dict[str, dict]] = {}
    for rid in vollstaendig:
        rec = rec_map[rid]
        je_record[rid] = {arm: A.analysiere(rec, antworten[rid][arm], text(rec),
                                            gold_je_studie[rec["provenance"]["study_id"]])
                          for arm in ARME}

    summen = {arm: A.summiere({rid: je_record[rid][arm] for rid in vollstaendig}) for arm in ARME}
    summen = {arm: {k: summen[arm][k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}
              for arm in ARME}

    matrix = Counter()
    for rid in vollstaendig:
        ka = je_record[rid]["A"]["gold_klasse"]
        kb = je_record[rid]["B"]["gold_klasse"]
        for x, y in zip(ka, kb):
            ha, hb = x == "richtig", y == "richtig"
            matrix["beide" if ha and hb else "nur_a" if ha else "nur_b" if hb else "keiner"] += 1
    p_wert = mcnemar_exakt(matrix["nur_a"], matrix["nur_b"])

    fp_klassen = {arm: Counter(p["klasse"] for rid in vollstaendig
                               for p in je_record[rid][arm]["fp_liste"]) for arm in ARME}

    tabellen = JT.alle_tabellen()
    gate = {}
    ohne_herkunft = Counter()
    for rid in vollstaendig:
        rec = rec_map[rid]
        pmcid = (rec.get("document") or {}).get("id") or ""
        zellen, _fehler = EV.parse_zellen(antworten[rid]["B"].get("content") or "")
        ohne_herkunft["zellen"] += len(zellen)
        ohne_herkunft["ohne_herkunft"] += sum(1 for z in zellen if not EV.hat_herkunft(z))
        behalten, gruende = EV.filtere(zellen, tabellen.get(pmcid, []))
        gate[rid] = (behalten, gruende)
    gruende: Counter = Counter()
    for _rid, (_b, g) in gate.items():
        gruende.update(g)
    je_record_gate = {rid: A.analysiere(rec_map[rid], {"predicted": {"cells": gate[rid][0]}},
                                        text(rec_map[rid]),
                                        gold_je_studie[rec_map[rid]["provenance"]["study_id"]])
                      for rid in vollstaendig}
    summe_gate = A.summiere(je_record_gate)
    summe_gate = {k: summe_gate[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}

    bericht = {
        "records": len(records), "records_beantwortet": len(vollstaendig),
        "fehlend": sorted(set(rec_map) - set(vollstaendig)),
        "arme": summen,
        "matrix": dict(matrix), "mcnemar_p": round(p_wert, 6),
        "boostrap": bootstrap_delta(je_record),
        "fp_klassen": {arm: dict(c) for arm, c in fp_klassen.items()},
        "gatekeeper": {"gruende": dict(gruende), "ohne_herkunft": dict(ohne_herkunft),
                       "arme": {"B": summen["B"], "B_mit_gatekeeper": summe_gate}},
    }
    AUS.mkdir(parents=True, exist_ok=True)
    (AUS / "ab_57.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=1) + "\n",
                                    encoding="utf-8")

    def zeile(name: str, w: dict) -> str:
        return (f"| {name} | {w['tp']} | {w['fp']} | {w['fn']} | {w['precision']:.4f} | "
                f"{w['recall']:.4f} | {w['f1']:.4f} |")

    md = [
        "# A/B Stufe 1 — Volltext gegen JATS-Eingabe mit Belegpflicht",
        "",
        f"57 Kern-Records mit XML, beide Arme mit `reasoning_effort=low`, `--workers 1`.",
        f"Beantwortet: {len(vollstaendig)} von {len(records)} Records in beiden Armen.",
        "",
        "| Arm | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile("A Volltext", summen["A"]),
        zeile("B JATS + Belegpflicht", summen["B"]),
        "",
        f"F1-Differenz A minus B: **{summen['A']['f1'] - summen['B']['f1']:+.4f}**",
        "",
        "## Paarweise je Goldzelle",
        "",
        "| Treffer | Zellen |",
        "| --- | ---: |",
        f"| beide Arme | {matrix['beide']} |",
        f"| nur A | {matrix['nur_a']} |",
        f"| nur B | {matrix['nur_b']} |",
        f"| keiner | {matrix['keiner']} |",
        "",
        f"Exakter McNemar (b={matrix['nur_a']}, c={matrix['nur_b']}): "
        f"**p = {p_wert:.4f}**",
        "",
        f"Bootstrap der F1-Differenz (2000 Runden, Records resampelt, Seed {SEED}): "
        f"95 %-CI [{bericht['boostrap']['ci_unten']:+.4f}; {bericht['boostrap']['ci_oben']:+.4f}], "
        f"Anteil positiver Differenzen {bericht['boostrap']['anteil_positiv']:.3f}.",
        "",
        "## Fehlerklassen der False Positives",
        "",
        "| Klasse | A | B |",
        "| --- | ---: | ---: |",
    ]
    alle_klassen = sorted(set(fp_klassen["A"]) | set(fp_klassen["B"]))
    for k in alle_klassen:
        md.append(f"| `{k}` | {fp_klassen['A'].get(k, 0)} | {fp_klassen['B'].get(k, 0)} |")
    md += [
        "",
        "Die Klasse `vorzeichen_abweichend` fehlt in dieser Tabelle: `40_v8_auswertung.ZAHL` "
        "kennt seit dem Fix das typografische Minus (U+2212/U+2013). Die 13 Zellen in A und "
        "15 in B sind nach `wert_im_text` gewandert; TP, FP, FN und F1 aendern sich dadurch "
        "nicht. Befund und Belege: `ab_57_fehlersektion.md`.",
        "",
        "## Trockenlauf Zitat-Gatekeeper auf Arm B",
        "",
        "Baseline-Blocker aus (Begruendung: Schritt 50, 13 FP gegen 13 TP).",
        "",
        "| Ergebnis | Zellen |",
        "| --- | ---: |",
        f"| Zellen in B | {ohne_herkunft['zellen']} |",
        f"| davon ohne vollstaendige Herkunft | {ohne_herkunft['ohne_herkunft']} |",
    ]
    for k, v in sorted(gruende.items()):
        md.append(f"| {k} | {v} |")
    verworfen = sum(v for k, v in gruende.items() if k != "behalten")
    md += ["", "| Stand | TP | FP | FN | Precision | Recall | F1 |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
           zeile("B", summen["B"]), zeile("B mit Gatekeeper", summe_gate), ""]
    if verworfen == 0:
        md += ["Der Check verwirft keine Zelle: er prueft die Herkunft (Zitat, Kopf der "
               "zitierten Spalte, Zeilentext) und laesst TP wie FP stehen. Die F1-Zahl "
               "aendert sich dadurch nicht; die frueher strikte Fassung kostete 15 TP "
               "(Befund in `ab_57_fehlersektion.md`, Schritt 54).", ""]
    else:
        md += [f"Der Check verwirft {verworfen} Zellen; die F1-Zahl steht oben.", ""]
    if bericht["fehlend"]:
        md += ["## Fehlende Antworten", "",
               *[f"- `{rid}`" for rid in bericht["fehlend"]], ""]
    md += ["## Grenzen", "",
           "- Arm B unterscheidet sich in zwei Punkten von A (Eingabe und Belegpflicht).",
           "  Der F1-Unterschied ist beides zusammen; die Eingabe allein ist hier",
           "  nicht isoliert.",
           "- Der Gatekeeper verwirft nur, was das Zitat nicht deckt. Er kann keine",
           "  Zelle retten, die das Modell nicht geliefert hat.",
           ""]
    (AUS / "ab_57.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{len(vollstaendig)}/{len(records)} Records beantwortet")
    for arm in ARME:
        w = summen[arm]
        print(f"  {arm}: TP {w['tp']} FP {w['fp']} FN {w['fn']} | P {w['precision']:.4f} "
              f"R {w['recall']:.4f} F1 {w['f1']:.4f}")
    print(f"  Matrix {dict(matrix)} | McNemar p {p_wert:.4f} | CI "
          f"[{bericht['boostrap']['ci_unten']:+.4f}; {bericht['boostrap']['ci_oben']:+.4f}]")
    print(f"  Gatekeeper {dict(gruende)} -> F1 B {summen['B']['f1']:.4f} / mit "
          f"{summe_gate['f1']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
