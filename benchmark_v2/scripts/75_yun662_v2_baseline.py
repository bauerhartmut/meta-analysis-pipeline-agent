"""Schritt 75: V2-Ersatzbaseline auf exakt den 662 Volltext-Records.

Bewertet die eingefrorenen V2-Antworten (`glm_volltext699_v2_20261121`) auf
derselben Menge wie der geplante 662er-Lauf: 654 JATS-Records und 8
Markdown-Records, Ausschlussregel aus `yun662_volltext_set.json`.

Der Scorer ist derselbe wie in `71` (`bewerte`, `40_v8_auswertung`), die
Textbasis ist das geroutete Material (Markdown v2 plus JATS-Tabellen; fuer
PMC5079604 die 20k-Quelle). So ist die Baseline mit dem spaeteren Lauf
vergleichbar, ohne einen Modellaufruf.

Aufruf: `.venv/bin/python benchmark_v2/scripts/75_yun662_v2_baseline.py`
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
sys.path.insert(0, str(SCRIPTS))

import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
LAUF = REPO / "public_benchmark" / "extended_benchmark" / "runs" / "glm_volltext699_v2_20261121"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S71 = _modul("yun71", "71_yun699_v2_auswertung.py")
S67 = S71.S67
A = S71.A


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    parser.add_argument("--set", type=Path, default=SET,
                        help="Manifest des 662er-Sets")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if S67.selbsttest() != 0:
        print("ABBRUCH: Selbsttest des Scorers nicht bestanden", flush=True)
        return 2
    if not args.set.exists():
        print(f"ABBRUCH: Set fehlt: {args.set}", flush=True)
        return 2
    manifest = json.loads(args.set.read_text(encoding="utf-8"))
    records = {r["record_id"]: r for r in lade(RECORDS)}
    voll = {r["record_id"]: r for r in lade(VOLL)}
    letzte: dict[str, dict] = {}
    for z in lade(LAUF / "predictions.jsonl"):
        if z.get("model") == "glm":
            letzte[z["record_id"]] = z
    ausfall = {rid for rid, z in letzte.items() if S71.ist_ausfall(z)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}

    je: dict[str, dict] = {}
    material: dict[str, str] = {}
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
        je[rid] = S71.bewerte(rec, letzte.get(rid), material[rid])

    fp_liste, fn_liste = S67.fehlerlisten(je)
    for f in fn_liste:
        if f["klasse"] == "kein_aufruf":
            continue
        text = material.get(f["record_id"], "")
        if not text or not S71.treffer(text, f"{float(f['gold']):g}"):
            f["klasse"] = "gold_nicht_belegt"
    fn_klassen = Counter(f["klasse"] for f in fn_liste)
    if sum(fn_klassen.values()) != len(fn_liste):
        print("ABBRUCH: FN-Klassen inkonsistent", flush=True)
        return 2
    gesamt = A.summiere(je)
    nach_typ = {}
    for typ in ("binary", "continuous"):
        teil = {rid: je[rid] for rid in je
                if str((records[rid].get("context") or {}).get("outcome_type")) == typ}
        if teil:
            nach_typ[typ] = {"summe": A.summiere(teil), "records": len(teil)}
    arme = S67.arme(je)
    vertausch = S67.vertauschungen(je)
    kein_aufruf = fn_klassen.get("kein_aufruf", 0)
    unbelegt = fn_klassen.get("gold_nicht_belegt", 0)
    modell_fn = len(fn_liste) - kein_aufruf - unbelegt
    modell_gold = gesamt["tp"] + modell_fn
    modell_recall = gesamt["tp"] / modell_gold if modell_gold else 0.0
    ohne_antwort = sorted(rid for rid in je if rid in ausfall)
    tabellrecords = sum(1 for z in manifest["records"] if z["tabellen_ids"])

    bericht = {
        "stand": "2026-12-07", "set": (str(args.set.relative_to(REPO)).replace("\\", "/")
                if args.set.is_relative_to(REPO) else str(args.set)),
        "lauf": LAUF.name, "records": len(je), "goldzellen": sum(len(r["gold"]) for r in je.values()),
        "gesamt": gesamt, "nach_typ": nach_typ, "arme": arme,
        "vertauschungen": vertausch, "fn_klassen": dict(fn_klassen),
        "modell_recall": round(modell_recall, 4), "modell_gold": modell_gold,
        "modell_fn": modell_fn, "ohne_antwort": len(ohne_antwort),
        "ohne_antwort_ids": ohne_antwort,
        "fehler": {"fp": fp_liste, "fn": fn_liste},
        "vergleich_657": {"tp": 2017, "fp": 360, "fn": 732,
                          "precision": 0.8485, "recall": 0.7337, "f1": 0.787},
    }
    (args.out_dir / "yun662_v2_baseline.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# V2-Ersatzbaseline auf den 662 Volltext-Records",
        "",
        f"Grundlage: `{LAUF.name}` (V2-Prompt, 32k), bewertet auf dem Set aus "
        f"`yun662_volltext_set.json`: {len(je)} Records, "
        f"{sum(len(r['gold']) for r in je.values())} Goldzellen, "
        f"{tabellrecords} mit ausgewaehlten JATS-Tabellen, 8 mit der Markdown-Quelle.",
        "",
        "**Keine neue Messung:** dieselben V2-Antworten wie in `71`, nur auf der "
        "neuen Menge und mit dem Volltext-Material als Textbasis. Der Vergleich "
        "zum 657er-Set (2.017/360/732) zeigt den Effekt der 5 wieder "
        "aufgenommenen Records.",
        "",
        "## Gesamt",
        "",
        "| Menge | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| **662er-Set** | {len(je)} | {gesamt['tp']} | {gesamt['fp']} | {gesamt['fn']} | "
        f"{gesamt['precision']:.4f} | {gesamt['recall']:.4f} | {gesamt['f1']:.4f} |",
        f"| 657er-Set (alt) | 657 | 2017 | 360 | 732 | 0.8485 | 0.7337 | 0.7870 |",
        "",
        f"Modell-Recall ohne nicht belegte Zellen ({unbelegt}) und Ausfälle "
        f"({kein_aufruf}): **{modell_recall:.4f}** ({gesamt['tp']} von {modell_gold}). "
        f"Ohne Antwort: {len(ohne_antwort)} Records.",
        "",
        "## Nach Typ",
        "",
        "| Typ | Records | TP | FP | FN | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        *[f"| {typ} | {t['records']} | {t['summe']['tp']} | {t['summe']['fp']} | "
          f"{t['summe']['fn']} | {t['summe']['f1']:.4f} |" for typ, t in nach_typ.items()],
        "",
        "## Arme",
        "",
        "| Arm | Gold | TP | FP | FN | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        *[f"| {arm} | {v['gold']} | {v['tp']} | {v['fp']} | {v['fn']} | "
          f"{v['f1']:.4f} |" for arm, v in arme.items()],
        "",
        f"Zellvertauschungen: {vertausch['zellvertauschungen_anzahl']} "
        f"({vertausch['paarvertauschungen_anzahl']} Paare, "
        f"{vertausch['halbe_vertauschungen_anzahl']} einseitig).",
        "",
        "## Fehlerklassen",
        "",
        f"FN: {dict(fn_klassen)}",
        "",
        f"FP: {dict(Counter(f['klasse'] for f in fp_liste))}",
        "",
        "## Grenzen",
        "",
        "- V2-Antworten sind vom 21.11.2026; sie messen den alten Prompt, nicht "
        "den 662er-JATS-Prompt.",
        "- Die 8 Markdown-Records haben keine Tabellen; von den 654 JATS-Records "
        "haben 534 ausgewaehlte Tabellen, und nur 329 der 388 `<table-wrap>` "
        "enthalten eine parsebare `<table>`.",
        "- Vollständige FP/FN-Listen stehen in der JSON.",
        "",
    ]
    (args.out_dir / "yun662_v2_baseline.md").write_text("\n".join(md) + "\n",
                                               encoding="utf-8", newline="\n")
    print(f"{len(je)} Records | TP {gesamt['tp']} FP {gesamt['fp']} FN {gesamt['fn']} "
          f"P {gesamt['precision']:.4f} R {gesamt['recall']:.4f} F1 {gesamt['f1']:.4f}")
    print(f"  Modell-Recall {modell_recall:.4f} ({gesamt['tp']}/{modell_gold}) | "
          f"ohne Antwort {len(ohne_antwort)} | FN-Klassen {dict(fn_klassen)}")
    print(f"  Arme: " + ", ".join(f"{k} {v['tp']}/{v['fp']}/{v['fn']}" for k, v in arme.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
