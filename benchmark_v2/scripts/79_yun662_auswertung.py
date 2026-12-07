"""Schritt 79: zweistufige Auswertung des 662er-Variantenlaufs.

Stufe 1 bewertet alle 662 Records gegen alle 2.759 Goldzellen (ehrliche
End-to-End-Zahl inklusive der 204 Zellen, die nur in Bildtabellen oder
Supplements stehen). Stufe 2 bewertet dieselben Antworten nur gegen die 2.555
Goldzellen, deren Wert im gerouteten JATS-/Markdown-Material als Text
nachweisbar ist.

Der Scorer ist derselbe wie in `71`/`75` (`bewerte`, `40_v8_auswertung`), die
Textbasis dieselbe wie in `75`: Markdown v2 plus JATS-Tabellen, fuer
PMC5079604 die 20k-Quelle. Die Antworten kommen aus
`run_yun662_volltext_variante/antworten.jsonl`; je Record gewinnt die letzte
Zeile. Es wird kein Modell aufgerufen.

Aufruf: `.venv/bin/python benchmark_v2/scripts/79_yun662_auswertung.py`
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(SCRIPTS))

import jats_tabellen as JT  # noqa: E402
from extended_benchmark import run_extended_extraction as R  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set_v2.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_volltext_variante"
BASIS = AUS / "yun662_v2_baseline.json"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S71 = _modul("yun71", "71_yun699_v2_auswertung.py")
S67 = S71.S67
A = S71.A
JE = S71.JE


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def zellen_und_ausfall(zeile: dict | None) -> tuple[list[dict], bool]:
    if zeile is None:
        return [], True
    zellen, fehler = R.parse_cells(str(zeile.get("content") or ""))
    kaputt = R.json_kaputt(fehler) or fehler == "keine_zellen"
    return zellen, kaputt


def bewerte_material(rec: dict, zellen: list[dict], kaputt: bool, material: str,
                     gold: list[tuple[str, str, float]]) -> dict:
    """Wie `bewerte`, aber nur mit den im Material belegten Goldzellen."""
    rec2 = dict(rec)
    rec2["provenance"] = dict(rec.get("provenance") or {}, study_id=rec["record_id"])
    rec2["gold"] = {"cells": [{"field": f, "arm": a, "value": v}
                               for f, a, v in gold]}
    ziel = JE.ziel_felder(rec2, "auftrag")
    gefiltert = JE.nur_ziel_felder(
        [{"field": c.get("field"), "arm": c.get("arm"), "value": c.get("value")}
         for c in zellen if c.get("value") is not None], ziel)
    scorebar = None if kaputt else {"predicted": {"cells": gefiltert}}
    res = A.analysiere(rec2, scorebar, material, gold)
    res.setdefault("pred", gefiltert)
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    parser.add_argument("--lauf", type=Path, default=LAUF,
                        help="Verzeichnis mit antworten.jsonl (Standard: Variantenlauf)")
    parser.add_argument("--ausgabe", default="yun662_variante_auswertung",
                        help="Stammname fuer JSON und Markdown im out-dir")
    args = parser.parse_args()
    lauf = args.lauf
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if S67.selbsttest() != 0:
        print("ABBRUCH: Selbsttest des Scorers nicht bestanden", flush=True)
        return 2
    if not lauf.joinpath("antworten.jsonl").exists():
        print("ABBRUCH: antworten.jsonl fehlt", flush=True)
        return 2

    manifest = json.loads(SET.read_text(encoding="utf-8"))
    records = {r["record_id"]: r for r in lade(RECORDS)}
    voll = {r["record_id"]: r for r in lade(VOLL)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}

    letzte: dict[str, dict] = {}
    for z in lade(lauf / "antworten.jsonl"):
        letzte[z["record_id"]] = z
    if not letzte:
        print("ABBRUCH: keine Antworten", flush=True)
        return 2
    fehlend = [z["record_id"] for z in manifest["records"]
               if z["record_id"] not in letzte]
    if fehlend:
        # Fehlende Records zaehlen als `kein_aufruf`, nicht als Modellfehler.
        print(f"HINWEIS: {len(fehlend)} Records ohne Antwort: "
              f"{', '.join(fehlend[:5])}{' …' if len(fehlend) > 5 else ''}", flush=True)

    je: dict[str, dict] = {}
    je_m: dict[str, dict] = {}
    material: dict[str, str] = {}
    ausfall: list[str] = []
    for z in manifest["records"]:
        rid = z["record_id"]
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        pmcid = str((rec.get("document") or {}).get("id") or "")
        if z["route"] == "jats_xml":
            text = S71.S68.text_von(voll[rid], {})
            material[rid] = text + "\n\n" + "\n\n".join(
                JT.als_text(t) for t in tabellen.get(pmcid, []))
        else:
            material[rid] = S71.S68.text_von(rec, {})
        zellen, kaputt = zellen_und_ausfall(letzte.get(rid))
        if kaputt:
            ausfall.append(rid)
        je[rid] = S71.bewerte(rec, {
            "predicted": {"cells": zellen}, "failed": kaputt,
            "finish_reason": (letzte.get(rid) or {}).get("finish_reason")}, material[rid])
        gold = [(c["field"], c.get("arm") or "intervention", float(c["value"]))
                for c in ((rec.get("gold") or {}).get("cells") or [])]
        gold_m = [g for g in gold if S71.treffer(material[rid], f"{g[2]:g}")]
        je_m[rid] = bewerte_material(rec, zellen, kaputt, material[rid], gold_m)

    gold_gesamt = sum(len(r["gold"]) for r in je.values())
    gold_material = sum(len(r["gold"]) for r in je_m.values())
    if gold_gesamt != 2759 or gold_material != 2555:
        print(f"ABBRUCH: Goldzellen {gold_gesamt}/{gold_material}, erwartet 2759/2555",
              flush=True)
        return 2

    def auswerten(menge: dict[str, dict], stufe: str, mit_unbelegt: bool) -> dict:
        fp_liste, fn_liste = S67.fehlerlisten(menge)
        if mit_unbelegt:
            for f in fn_liste:
                if f["klasse"] == "kein_aufruf":
                    continue
                if not S71.treffer(material.get(f["record_id"], ""), f"{float(f['gold']):g}"):
                    f["klasse"] = "gold_nicht_belegt"
        fn_klassen = Counter(f["klasse"] for f in fn_liste)
        gesamt = A.summiere(menge)
        nach_typ = {}
        for typ in ("binary", "continuous"):
            teil = {rid: menge[rid] for rid in menge
                    if str((records[rid].get("context") or {}).get("outcome_type")) == typ}
            if teil:
                nach_typ[typ] = {"summe": A.summiere(teil), "records": len(teil)}
        kein_aufruf = fn_klassen.get("kein_aufruf", 0)
        unbelegt = fn_klassen.get("gold_nicht_belegt", 0)
        modell_fn = len(fn_liste) - kein_aufruf - unbelegt
        modell_gold = gesamt["tp"] + modell_fn
        return {
            "stufe": stufe, "records": len(menge),
            "goldzellen": sum(len(r["gold"]) for r in menge.values()),
            "gesamt": gesamt, "nach_typ": nach_typ,
            "arme": S67.arme(menge), "vertauschungen": S67.vertauschungen(menge),
            "fn_klassen": dict(fn_klassen),
            "modell_recall": round(gesamt["tp"] / modell_gold, 4) if modell_gold else 0.0,
            "modell_gold": modell_gold, "modell_fn": modell_fn,
            "ohne_antwort": len(ausfall),
            "fehler": {"fp": fp_liste, "fn": fn_liste},
        }

    stufe1 = auswerten(je, "gesamt", mit_unbelegt=True)
    stufe2 = auswerten(je_m, "material", mit_unbelegt=False)
    basis = json.loads(BASIS.read_text(encoding="utf-8")) if BASIS.exists() else None
    bericht = {
        "stand": "2026-12-07", "lauf": lauf.name, "set": SET.name,
        "antworten_zeilen": len(letzte), "ohne_antwort_ids": sorted(ausfall),
        "records_ohne_antwort": len(fehlend),
        "stufe1_gesamt": stufe1, "stufe2_material": stufe2,
        "baseline_v2_662": ({k: basis[k] for k in ("records", "goldzellen", "gesamt")}
                            if basis else None),
    }
    (args.out_dir / f"{args.ausgabe}.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def zeile(name: str, s: dict, n: int) -> str:
        return (f"| {name} | {n} | {s['tp']} | {s['fp']} | {s['fn']} | "
                f"{s['precision']:.4f} | {s['recall']:.4f} | {s['f1']:.4f} |")

    md = [
        "# 662er-Variantenlauf: zweistufige Auswertung",
        "",
        f"Grundlage: `{lauf.name}` mit {len(letzte)} Antworten; Scorer aus `71`, "
        "Textbasis wie in `75` (Markdown v2 + JATS-Tabellen). Kein neuer Modellaufruf.",
        "",
        "## Stufe 1: alle Goldzellen (662 Records, 2.759 Zellen)",
        "",
        "| Menge | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile("**Gesamt**", stufe1["gesamt"], stufe1["records"]),
    ]
    if basis:
        b = basis["gesamt"]
        md.append(zeile("V2-Baseline (eingefroren)", b, basis["records"]))
    md += [
        "",
        f"Modell-Recall ohne nicht belegte Zellen ({stufe1['fn_klassen'].get('gold_nicht_belegt', 0)}) "
        f"und Ausfälle ({stufe1['fn_klassen'].get('kein_aufruf', 0)}): "
        f"**{stufe1['modell_recall']:.4f}** ({stufe1['gesamt']['tp']} von {stufe1['modell_gold']}).",
        "",
        "## Stufe 2: nur im Material belegte Goldzellen (2.555 Zellen)",
        "",
        "| Menge | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile("**Belegt**", stufe2["gesamt"], stufe2["records"]),
        "",
        f"Modell-Recall ohne Ausfälle ({stufe2['fn_klassen'].get('kein_aufruf', 0)}): "
        f"**{stufe2['modell_recall']:.4f}** ({stufe2['gesamt']['tp']} von {stufe2['modell_gold']}).",
        "",
        "## Nach Typ",
        "",
        "| Stufe | Typ | Records | TP | FP | FN | F1 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, s in (("gesamt", stufe1), ("material", stufe2)):
        for typ, t in s["nach_typ"].items():
            md.append(f"| {name} | {typ} | {t['records']} | {t['summe']['tp']} | "
                      f"{t['summe']['fp']} | {t['summe']['fn']} | {t['summe']['f1']:.4f} |")
    md += ["", "## Arme", "", "| Stufe | Arm | Gold | TP | FP | FN | F1 |",
           "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for name, s in (("gesamt", stufe1), ("material", stufe2)):
        for arm, v in s["arme"].items():
            md.append(f"| {name} | {arm} | {v['gold']} | {v['tp']} | {v['fp']} | "
                      f"{v['fn']} | {v['f1']:.4f} |")
    md += ["", "## Vertauschungen", ""]
    for name, s in (("gesamt", stufe1), ("material", stufe2)):
        v = s["vertauschungen"]
        md.append(f"- **{name}:** {v['zellvertauschungen_anzahl']} Zellen "
                  f"({v['paarvertauschungen_anzahl']} Paare, "
                  f"{v['halbe_vertauschungen_anzahl']} einseitig).")
    md += ["", "## Fehlerklassen", ""]
    for name, s in (("gesamt", stufe1), ("material", stufe2)):
        md.append(f"- **{name} FN:** {s['fn_klassen']}")
        md.append(f"- **{name} FP:** {dict(Counter(f['klasse'] for f in s['fehler']['fp']))}")
    md += ["", "## Grenzen", "",
           "- Stufe 1 enthaelt Goldzellen aus Bildtabellen/Supplements, die im "
           "JATS-XML nicht als Text stehen; sie sind fuer den Harness nicht erreichbar.",
           "- Stufe 2 zaehlt eine Zelle als belegt, wenn ihr Wert irgendwo im "
           "gerouteten Material als Text vorkommt; das ist eine Obergrenze der "
           "Belegbarkeit, keine Zell-zu-Zell-Zuordnung.",
           "- Vollstaendige FP/FN-Listen stehen in der JSON.", ""]
    (args.out_dir / f"{args.ausgabe}.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8", newline="\n")

    for name, s in (("Gesamt", stufe1), ("Material", stufe2)):
        g = s["gesamt"]
        print(f"{name}: {s['records']} Records, {s['goldzellen']} Goldzellen | "
              f"TP {g['tp']} FP {g['fp']} FN {g['fn']} P {g['precision']:.4f} "
              f"R {g['recall']:.4f} F1 {g['f1']:.4f}", flush=True)
        print(f"  Modell-Recall {s['modell_recall']:.4f} ({g['tp']}/{s['modell_gold']}) | "
              f"FN {s['fn_klassen']}", flush=True)
        print("  Arme: " + ", ".join(f"{k} {v['tp']}/{v['fp']}/{v['fn']}"
                                     for k, v in s["arme"].items()), flush=True)
        v = s["vertauschungen"]
        print(f"  Vertauschungen: {v['zellvertauschungen_anzahl']} Zellen, "
              f"{v['paarvertauschungen_anzahl']} Paare", flush=True)
    if ausfall:
        print(f"  Ohne verwertbare Antwort: {len(ausfall)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
