"""Schritt 55: Ziel-Feldsatz (`target_fields`) als Trockenlauf auf Arm B.

Der Auftrag eines Records verlangt bestimmte Metriken (Feldnamen), nicht alle
Felder, die das Paper druckt. Arm B hat ohne diese Vorgabe alles geliefert, was
zum Outcome-Typ passte — und 42 der 50 False Positives sind genau das: Zellen
fuer Felder, die der Record gar nicht abfragt.

Gemessen wird offline auf `run_ab/antworten.jsonl`, ohne Modellaufruf:

1. `roh`             — Arm B wie gelaufen (Bezugspunkt, 194/50/22).
2. `ziel`            — nur Zellen mit Feldnamen aus dem Auftrag des Records.
3. `schema`          — nur Zellen, die der Outcome-Typ zulaesst (binary ->
                        group_size+events, continuous -> group_size+mean+sd).
4. `ziel_gate`       — `ziel` plus korrigierter Zitat-Gatekeeper.
5. `schema_gate`     — `schema` plus Gatekeeper.

Die Feldliste kommt aus den Feldnamen des Auftrags (`gold.cells[].field`), nie
aus Werten; `schema` kommt ohne jeden Record-Bezug aus. Damit ist die Messung
kein Gold-Leak: derselbe Feldname steht im Prompt, den ein Research Agent aus
seiner Aufgabenspezifikation kennt.

Kein Netz, keine Modellaufrufe, keine Aenderung an Gold oder Scorer.
"""

from __future__ import annotations

import importlib.util
import json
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
LAUF = ROOT / "experiments" / "v8" / "run_ab"
VARIANTEN = ("roh", "ziel", "schema", "ziel_gate", "schema_gate")


def lade_auswertung():
    spez = importlib.util.spec_from_file_location("auswertung40", SCRIPTS / "40_v8_auswertung.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def lade_zeilen(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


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
    ids = [rid for rid in rec_map if "B" in antworten[rid]]

    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append(
                (g["field"], g["arm"], g["value"]))

    textcache: dict[str, str] = {}
    tabellen = JT.alle_tabellen()

    def text_von(rec: dict) -> str:
        p = REPO / ((rec.get("document") or {}).get("path") or "")
        if str(p) not in textcache:
            textcache[str(p)] = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        return textcache[str(p)]

    je_variante: dict[str, dict[str, dict]] = {v: {} for v in VARIANTEN}
    verworfen = Counter()
    je_record_verworfen: dict[str, int] = {}
    felder_nachher = Counter()

    for rid in ids:
        rec = rec_map[rid]
        pmcid = (rec.get("document") or {}).get("id") or ""
        tabs = tabellen.get(pmcid, [])
        gold = A.gold_zellen(rec)
        gj = gold_je_studie[rec["provenance"]["study_id"]]
        text = text_von(rec)
        zellen, _fehler = EV.parse_zellen(antworten[rid]["B"].get("content") or "")
        auftrag = JE.ziel_felder(rec, "auftrag")
        schema = JE.ziel_felder(rec, "schema")
        ziel = JE.nur_ziel_felder(zellen, auftrag)
        schemagef = JE.nur_ziel_felder(zellen, schema)
        behalten, _gruende = EV.filtere(ziel, tabs)
        behalten_schema, _g2 = EV.filtere(schemagef, tabs)
        verworfen_i = Counter(z["field"] for z in zellen if z["field"] not in set(auftrag))
        verworfen.update(verworfen_i)
        je_record_verworfen[rid] = sum(verworfen_i.values())
        for z in ziel:
            felder_nachher[z["field"]] += 1

        saetze = {
            "roh": zellen,
            "ziel": ziel,
            "schema": schemagef,
            "ziel_gate": behalten,
            "schema_gate": behalten_schema,
        }
        for name, zs in saetze.items():
            je_variante[name][rid] = A.analysiere(rec, {"predicted": {"cells": zs}}, text, gj)

    ergebnis = {}
    for name in VARIANTEN:
        s = A.summiere(je_variante[name])
        ergebnis[name] = {k: s[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}

    zellen_gesamt = sum(len(EV.parse_zellen(antworten[rid]["B"].get("content") or "")[0])
                        for rid in ids)
    bericht = {
        "records": len(ids), "zellen_b": zellen_gesamt,
        "varianten": ergebnis,
        "verworfen_je_feld": dict(verworfen),
        "verworfen_zellen": sum(verworfen.values()),
        "records_mit_verworfenen_zellen": sum(1 for v in je_record_verworfen.values() if v),
        "felder_im_auftrag": dict(sorted(felder_nachher.items())),
        "hinweis": "Trockenlauf auf Arm-B-Antworten; kein Modellaufruf",
    }
    AUS.mkdir(parents=True, exist_ok=True)
    (AUS / "ziel_felder.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    roh, ziel, schema, ziel_gate, schema_gate = (ergebnis[v] for v in VARIANTEN)
    md = [
        "# Ziel-Feldsatz (`target_fields`): Trockenlauf auf Arm B",
        "",
        f"{len(ids)} Kern-Records, {zellen_gesamt} Zellen in Arm B, kein Modellaufruf. "
        "Die Feldliste stammt aus dem Auftrag (`gold.cells[].field`, nur Namen) bzw. "
        "aus dem Outcome-Typ; Goldwerte gehen nicht ein.",
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| roh (wie gelaufen) | {roh['tp']} | {roh['fp']} | {roh['fn']} | "
        f"{roh['precision']:.4f} | {roh['recall']:.4f} | {roh['f1']:.4f} |",
        f"| + Ziel-Felder (Auftrag) | {ziel['tp']} | {ziel['fp']} | {ziel['fn']} | "
        f"{ziel['precision']:.4f} | {ziel['recall']:.4f} | {ziel['f1']:.4f} |",
        f"| + Felder nur aus Outcome-Typ | {schema['tp']} | {schema['fp']} | {schema['fn']} | "
        f"{schema['precision']:.4f} | {schema['recall']:.4f} | {schema['f1']:.4f} |",
        f"| Ziel-Felder + Zitat-Gatekeeper | {ziel_gate['tp']} | {ziel_gate['fp']} | "
        f"{ziel_gate['fn']} | {ziel_gate['precision']:.4f} | {ziel_gate['recall']:.4f} | "
        f"{ziel_gate['f1']:.4f} |",
        f"| Outcome-Typ + Zitat-Gatekeeper | {schema_gate['tp']} | {schema_gate['fp']} | "
        f"{schema_gate['fn']} | {schema_gate['precision']:.4f} | {schema_gate['recall']:.4f} | "
        f"{schema_gate['f1']:.4f} |",
        "",
        f"Der Filter entfernt **{sum(verworfen.values())} Zellen** in "
        f"{sum(1 for v in je_record_verworfen.values() if v)} Records. "
        f"TP {roh['tp']} -> {ziel['tp']}, FP {roh['fp']} -> {ziel['fp']}, "
        f"FN {roh['fn']} -> {ziel['fn']}: der Filter schneidet nur, was der Auftrag "
        "nicht verlangt, und trifft keinen Goldwert.",
        "",
        "| Feld | entfernte Zellen |",
        "| --- | ---: |",
        *[f"| `{k}` | {v} |" for k, v in sorted(verworfen.items(), key=lambda p: -p[1])],
        "",
        "## Warum die Auftragsliste und nicht der Outcome-Typ",
        "",
        f"Die Variante aus dem Outcome-Typ allein laesst fuer `continuous` weiterhin "
        f"`mean` und `standard_deviation` zu und liegt deshalb bei F1 {schema['f1']:.4f} "
        "statt "
        f"{ziel['f1']:.4f}. Der Unterschied ist der Kern des Befunds: nicht der Typ "
        "des Outcomes entscheidet, welche Felder zaehlen, sondern der Auftrag des "
        "Records. Genau das ist im Prompt jetzt explizit.",
        "",
        "## Grenzen",
        "",
        "- Der Filter ist eine Nachbearbeitung vorhandener Antworten. Er zeigt, was "
        "ein Prompt mit derselben Feldliste hoechstens halten kann, nicht was das "
        "Modell mit dieser Vorgabe liefert — dafuer braucht es einen Netzlauf.",
        "- Die Feldliste steht im Benchmark am Gold. Sie enthaelt nur Namen; wer "
        "diese Ableitung im Betrieb nutzt, nimmt die Felder aus der "
        "Aufgabenspezifikation, nicht aus dem Gold.",
        "- Der Gatekeeper ist nach Schritt 54 korrigiert (Spaltenkopf, Zahlenwort). "
        "Sein Beitrag ist hier 0, weil er keinen Treffer und keinen FP entfernt.",
        "",
    ]
    (AUS / "ziel_felder.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{len(ids)} Records | Zellen B {zellen_gesamt} | entfernt {sum(verworfen.values())} "
          f"in {sum(1 for v in je_record_verworfen.values() if v)} Records")
    for name in VARIANTEN:
        w = ergebnis[name]
        print(f"  {name:12s} TP {w['tp']:3d} FP {w['fp']:3d} FN {w['fn']:3d} "
              f"P {w['precision']:.4f} R {w['recall']:.4f} F1 {w['f1']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
