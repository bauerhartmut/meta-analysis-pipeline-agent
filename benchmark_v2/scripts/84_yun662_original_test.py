"""Schritt 84: Trockenlauf des unveraenderten Original-Harness auf der Teilmenge.

Frage: Was bringt die eingefrorene Eingabe (`jats_eingabe.baue_eingabe`, keine
Kompression) auf genau den Volltext-Records, bei denen die zellschonende
Variante nicht 100 % erreicht hat?

Teilmenge (offline, aus `yun662_variante_auswertung.json`): alle 662 Records,
die mindestens einen FP oder FN haben, ohne die Records, deren **saemtliche**
Goldzellen nicht im Material stehen (`gold_material == 0`, nicht loesbar).

Gebaut wird exakt wie in `74`/`78`: `E.baue_eingabe(..., budget=13744)` plus
`R.build_prompt` plus `BELEG`, also ohne `jats_eingabe_variante`. Zusaetzlich
wird dasselbe mit 28.000 Zeichen Budget gebaut, damit die Budgetfrage mit
Zahlen statt mit Gefuehl entschieden wird.

Gemessen wird je verlorener Goldzelle: steht sie im Original-Input, steht sie
dort in einer Tabellenzeile mit nicht-leerem Zeilenlabel, und was aendert das
groessere Budget. **Kein HTTP, kein Modellaufruf.**

Aufruf: `.venv/bin/python benchmark_v2/scripts/84_yun662_original_test.py`
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("PYTHONIOENCODING", "utf-8")

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(SCRIPTS))

from extended_benchmark import run_extended_extraction as R  # noqa: E402

import jats_eingabe as E  # noqa: E402
import jats_eingabe_variante as V  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set_v2.json"
AUSWERTUNG = AUS / "yun662_variante_auswertung.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_original_teilmenge"
BUDGET_ALT = 14000 - 256
BUDGET_NEU = 28000 - 256
PROMPT_LIMIT = 60000


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


AB = _modul("ab52", "52_ab_lauf.py")
BELEG = AB.BELEG
S71 = _modul("yun71", "71_yun699_v2_auswertung.py")
S68 = S71.S68


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def zahl(wert) -> str:
    return f"{float(wert):g}"


def dabei(text: str, wert) -> bool:
    return bool(text) and bool(S71.treffer(text, zahl(wert)))


def zeile_mit_label(text: str, wert: float) -> bool:
    """Steht der Wert in einer Tabellenzeile mit nicht-leerem Zeilenlabel?"""
    s = zahl(wert)
    for zeile in text.splitlines():
        if s not in zeile or zeile.count("|") < 2:
            continue
        zellen = [c.strip() for c in zeile.strip().strip("|").split("|")]
        if zellen and zellen[0] and not set(zellen[0]) <= set("-: "):
            return True
    return False


def ziel(record: dict) -> str:
    target = str(((record.get("timepoint") or {}).get("target")) or "").strip()
    return "" if "not stated" in target.lower() else target


def prompt_fuer(rec: dict, tabs: list[dict], text: str, budget: int) -> tuple[str, dict]:
    eingabe = E.baue_eingabe(rec, tabs, text, budget=budget, felder_quelle="auftrag")
    basis = dict(limit=PROMPT_LIMIT, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel(rec) or None, fallback=True,
                 cell_timepoint=True, group_size_mode="aus", quellenzeile=True,
                 n_explizit=False)
    return R.build_prompt(rec, eingabe["text"], **basis) + BELEG, eingabe


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(SET.read_text(encoding="utf-8"))
    info = {z["record_id"]: z for z in manifest["records"]}
    aus = json.loads(AUSWERTUNG.read_text(encoding="utf-8"))
    fn_liste = aus["stufe1_gesamt"]["fehler"]["fn"]
    fp_liste = aus["stufe1_gesamt"]["fehler"]["fp"]
    if len(fn_liste) != 815 or len(fp_liste) != 355:
        print(f"ABBRUCH: {len(fn_liste)} FN / {len(fp_liste)} FP, erwartet 815/355",
              flush=True)
        return 2

    fn_je: dict[str, list[dict]] = {}
    for f in fn_liste:
        fn_je.setdefault(f["record_id"], []).append(f)
    fp_je: Counter = Counter(f["record_id"] for f in fp_liste)

    sorglos = [rid for rid in info if fn_je.get(rid) or fp_je.get(rid)]
    perfekt = [rid for rid in info if rid not in set(sorglos)]
    unbelegbar = [rid for rid in sorglos if not info[rid].get("gold_material")]
    teilmenge = [rid for rid in info if rid in set(sorglos) and rid not in set(unbelegbar)]

    records = {r["record_id"]: r for r in lade(RECORDS)}
    voll = {r["record_id"]: r for r in lade(VOLL)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}
    texte: dict[str, str] = {}

    zeilen = []
    for rid in teilmenge:
        z = info[rid]
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        pmcid = str((rec.get("document") or {}).get("id") or "")
        if z["route"] == "jats_xml":
            text, tabs = S68.text_von(voll[rid], texte), tabellen.get(pmcid, [])
        else:
            text, tabs = S68.text_von(rec, texte), []
        prompt_alt, e_alt = prompt_fuer(rec, tabs, text, BUDGET_ALT)
        prompt_neu, e_neu = prompt_fuer(rec, tabs, text, BUDGET_NEU)
        e_var = V.baue_eingabe_variante(rec, tabs, text, budget=BUDGET_ALT,
                                        felder_quelle="auftrag")
        verloren = fn_je.get(rid) or []
        lage = []
        for f in verloren:
            lage.append({
                "feld": f["feld"], "gold": f["gold"], "klasse": f["klasse"],
                "orig14": dabei(e_alt["text"], f["gold"]),
                # Label nur zaehlen, wenn der Wert ueberhaupt drin steht.
                "orig14_label": (dabei(e_alt["text"], f["gold"])
                                 and zeile_mit_label(e_alt["text"], f["gold"])),
                "orig28": dabei(e_neu["text"], f["gold"]),
                "variante": dabei(e_var["text"], f["gold"]),
                "variante_label": (dabei(e_var["text"], f["gold"])
                                   and zeile_mit_label(e_var["text"], f["gold"])),
            })
        zeilen.append({
            "record_id": rid, "route": z["route"],
            "gold_zellen": info[rid]["gold_zellen"],
            "gold_material": info[rid]["gold_material"],
            "fn": len(verloren), "fp": fp_je.get(rid, 0),
            "orig14_zeichen": e_alt["zeichen"], "orig28_zeichen": e_neu["zeichen"],
            "variante_zeichen": e_var["zeichen"],
            "orig14_prompt": len(prompt_alt), "orig28_prompt": len(prompt_neu),
            "orig14_tabellen": len(e_alt["tabellen"]), "variante_tabellen": len(e_var["tabellen"]),
            "orig14_absaetze": e_alt["absaetze"], "variante_absaetze": e_var["absaetze"],
            "lage": lage,
        })

    zellen = [l for z in zeilen for l in z["lage"]]
    bilanz = {
        "records_gesamt": len(info),
        "perfekt": len(perfekt),
        "mit_fp_oder_fn": len(sorglos),
        "davon_unbelegbar_ausgeschlossen": len(unbelegbar),
        "teilmenge": len(teilmenge),
        "auftraege": len(teilmenge),
        "goldzellen_teilmenge": sum(z["gold_zellen"] for z in zeilen),
        "verlorene_zellen": len(zellen),
        "orig14_im_input": sum(1 for l in zellen if l["orig14"]),
        "orig14_mit_label": sum(1 for l in zellen if l["orig14_label"]),
        "orig28_im_input": sum(1 for l in zellen if l["orig28"]),
        "variante_im_input": sum(1 for l in zellen if l["variante"]),
        "variante_mit_label": sum(1 for l in zellen if l["variante_label"]),
        "gewinn_label": sum(1 for l in zellen if l["orig14_label"] and not l["variante"]),
        "gewinn_budget": sum(1 for l in zellen if l["orig28"] and not l["orig14"]),
        "nur_orig14": sum(1 for l in zellen if l["orig14"] and not l["variante"]),
        "nur_variante14": sum(1 for l in zellen if l["variante"] and not l["orig14"]),
        "nur_orig28": sum(1 for l in zellen if l["orig28"] and not l["variante"]),
        "records_ohne_gewinn": sum(1 for z in zeilen if not any(
            l["klasse"] != "gold_nicht_belegt" for l in z["lage"]) and z["fp"] == 0),
        "prompt_ueber_limit": sum(1 for z in zeilen if z["orig28_prompt"] > PROMPT_LIMIT),
        "orig14_tabellen_records": sum(1 for z in zeilen if z["orig14_tabellen"]),
        "variante_tabellen_records": sum(1 for z in zeilen if z["variante_tabellen"]),
    }

    kz_ids = {rid for rid in teilmenge
              if any(f["klasse"] == "keine_zellen" for f in fn_je.get(rid, []))}
    kz_zellen = [l for z in zeilen if z["record_id"] in kz_ids for l in z["lage"]
                 if l["klasse"] == "keine_zellen"]
    kz = {
        "records": len(kz_ids), "zellen": len(kz_zellen),
        "orig14_im_input": sum(1 for l in kz_zellen if l["orig14"]),
        "orig14_mit_label": sum(1 for l in kz_zellen if l["orig14_label"]),
        "orig28_im_input": sum(1 for l in kz_zellen if l["orig28"]),
        "variante_im_input": sum(1 for l in kz_zellen if l["variante"]),
    }

    nach_klasse = {}
    for klasse in sorted({l["klasse"] for l in zellen}):
        teil = [l for l in zellen if l["klasse"] == klasse]
        nach_klasse[klasse] = {
            "zellen": len(teil),
            "orig14": sum(1 for l in teil if l["orig14"]),
            "orig14_label": sum(1 for l in teil if l["orig14_label"]),
            "orig28": sum(1 for l in teil if l["orig28"]),
            "variante": sum(1 for l in teil if l["variante"]),
        }

    bericht = {"stand": "2026-12-07", "modellaufrufe": 0, "netz": False,
               "bilanz": bilanz, "keine_zellen": kz, "nach_klasse": nach_klasse,
               "budget": {"alt": BUDGET_ALT, "neu": BUDGET_NEU,
                          "prompt_limit": PROMPT_LIMIT},
               "records": zeilen}
    (args.out_dir / "yun662_original_test.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Yun-662: Original-Harness auf der nicht-perfekten Teilmenge (Trockenlauf)",
        "",
        "Grundlage: `yun662_volltext_set_v2.json` (662 Records) und die Auswertung "
        "`yun662_variante_auswertung.json` (815 FN, 355 FP). Gebaut mit "
        "`jats_eingabe.baue_eingabe` (unveraendert, keine Kompression), Prompt wie in "
        "`74`/`78`, ohne Netz.",
        "",
        "## Teilmenge",
        "",
        "| Groesse | Wert |",
        "| --- | ---: |",
        f"| Records im Set | {bilanz['records_gesamt']} |",
        f"| davon ohne FP und ohne FN (100 %) | {bilanz['perfekt']} |",
        f"| mit mindestens einem FP oder FN | {bilanz['mit_fp_oder_fn']} |",
        f"| ausgeschlossen: alle Goldzellen nicht im Material | {bilanz['davon_unbelegbar_ausgeschlossen']} |",
        f"| **angefragte Records = API-Aufrufe** | **{bilanz['auftraege']}** |",
        f"| Goldzellen der Teilmenge | {bilanz['goldzellen_teilmenge']} |",
        f"| Records ohne jeden Gewinn (nur unbelegte FN, kein FP) | {bilanz['records_ohne_gewinn']} |",
        "",
        "## Was der Original-Input zurueckholt",
        "",
        f"Verlorene Goldzellen der Teilmenge: **{bilanz['verlorene_zellen']}**.",
        "",
        "| Lage im gebauten Input | Zellen |",
        "| --- | ---: |",
        f"| Original 14k: Wert steht im Input | {bilanz['orig14_im_input']} |",
        f"| Original 14k: Wert steht in Tabellenzeile mit Label | {bilanz['orig14_mit_label']} |",
        f"| Original 14k: nur dort, nicht in der Variante | {bilanz['nur_orig14']} |",
        f"| Original 28k: Wert steht im Input | {bilanz['orig28_im_input']} |",
        f"| Original 28k: nur dort, nicht in der Variante | {bilanz['nur_orig28']} |",
        f"| Variante 14k (Lauf 1): Wert steht im Input | {bilanz['variante_im_input']} |",
        f"| Variante 14k: Wert steht in Tabellenzeile mit Label | {bilanz['variante_mit_label']} |",
        f"| nur mit Label, in der Variante nicht | {bilanz['gewinn_label']} |",
        f"| nur in der Variante, nicht im Original 14k | {bilanz['nur_variante14']} |",
        f"| zusaetzlich durch 28k statt 14k erreichbar | {bilanz['gewinn_budget']} |",
        "",
        "## Die `keine_zellen`-Records",
        "",
        f"{kz['records']} Records mit {kz['zellen']} Goldzellen dieser Klasse:",
        "",
        "| Lage | Zellen |",
        "| --- | ---: |",
        f"| Original 14k: im Input | {kz['orig14_im_input']} |",
        f"| Original 14k: in Tabellenzeile mit Label | {kz['orig14_mit_label']} |",
        f"| Original 28k: im Input | {kz['orig28_im_input']} |",
        f"| Variante 14k: im Input | {kz['variante_im_input']} |",
        "",
        "## Je Fehlerklasse",
        "",
        "| Klasse | Zellen | Original 14k | mit Label | Original 28k | Variante 14k |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for klasse, v in sorted(nach_klasse.items(), key=lambda kv: -kv[1]["zellen"]):
        md.append(f"| `{klasse}` | {v['zellen']} | {v['orig14']} | {v['orig14_label']} | "
                  f"{v['orig28']} | {v['variante']} |")
    md += [
        "",
        "## Tabellen und Budget",
        "",
        "| Groesse | Original 14k | Variante 14k |",
        "| --- | ---: | ---: |",
        f"| Records mit ausgewaehlter Tabelle | {bilanz['orig14_tabellen_records']} | "
        f"{bilanz['variante_tabellen_records']} |",
        f"| Median Eingabe-Zeichen | "
        f"{sorted(z['orig14_zeichen'] for z in zeilen)[len(zeilen) // 2]} | "
        f"{sorted(z['variante_zeichen'] for z in zeilen)[len(zeilen) // 2]} |",
        "",
        f"Bei 28k bleibt jeder Prompt unter dem Limit ({bilanz['prompt_ueber_limit']} "
        f"ueber {PROMPT_LIMIT} Zeichen).",
        "",
        "## Grenzen",
        "",
        "- Die Messung prueft, ob der Zahlstring im Input steht (und ob er in einer "
        "Tabellenzeile mit nicht-leerem Label steht), nicht ob er dort am richtigen "
        "Endpunkt haengt.",
        "- Der Vergleich ist ein Trockenlauf: er sagt, was das Modell **sehen** wuerde, "
        "nicht was es trifft. Die F1-Zahl kommt erst nach dem Netzlauf.",
        "- Kein HTTP, kein Modellaufruf, keine Aenderung an Gold, Scorer oder Variante.",
        "",
    ]
    (args.out_dir / "yun662_original_test.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8", newline="\n")

    print(f"perfekt {bilanz['perfekt']} | nicht perfekt {bilanz['mit_fp_oder_fn']} | "
          f"unbelegbar raus {bilanz['davon_unbelegbar_ausgeschlossen']} | "
          f"AUFTRAEGE {bilanz['auftraege']}", flush=True)
    print(f"verlorene Zellen {bilanz['verlorene_zellen']} | orig14 {bilanz['orig14_im_input']} "
          f"(mit Label {bilanz['orig14_mit_label']}) | orig28 {bilanz['orig28_im_input']} | "
          f"variante {bilanz['variante_im_input']}", flush=True)
    print(f"Label: orig14 {bilanz['orig14_mit_label']} / variante {bilanz['variante_mit_label']} | "
          f"nur_orig14 {bilanz['nur_orig14']} | nur_variante {bilanz['nur_variante14']} | "
          f"ohne Gewinn {bilanz['records_ohne_gewinn']}", flush=True)
    print(f"keine_zellen: {kz}", flush=True)
    print(f"prompt ueber Limit bei 28k: {bilanz['prompt_ueber_limit']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
