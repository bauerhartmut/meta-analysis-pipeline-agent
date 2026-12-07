"""Schritt 77: 662er-Set mit der zellschonenden Eingabe-Variante.

Baut fuer jeden Record aus `yun662_volltext_set.json` die Variante
(`jats_eingabe_variante.baue_eingabe_variante`), misst die Goldabdeckung und
schreibt `yun662_volltext_set_v2.json`. Die Variante ist zellschonend: keine
Goldzelle der alten Eingabe geht verloren; Ziel ist der Materialdeckel
(2.555 Zellen).

Kein Modell, kein Netz. Der Netzlauf folgt erst nach Freigabe.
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
sys.path.insert(0, str(REPO / "analysis" / "yun_phase2_evidenz_20261204"))

from extrahiere_evidenz import treffer as ex_treffer  # noqa: E402

import jats_eingabe as E  # noqa: E402
import jats_eingabe_variante as V  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
BUDGET = 14000
BUDGET_INTERN = BUDGET - 256


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S68 = _modul("yun68", "68_yun699_clean_set.py")


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def treffer(text: str, wert: float) -> bool:
    return bool(ex_treffer(text, f"{float(wert):g}"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    alt = json.loads(SET.read_text(encoding="utf-8"))
    records = {r["record_id"]: r for r in lade(RECORDS)}
    voll = {r["record_id"]: r for r in lade(VOLL)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}
    cache: dict[str, str] = {}

    neu: list[dict] = []
    verloren: list[dict] = []
    gewonnen: list[dict] = []
    max_zeichen = 0
    for z in alt["records"]:
        rid = z["record_id"]
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        if z["route"] == "jats_xml":
            text = S68.text_von(voll[rid], cache)
            tabs = tabellen.get(z["pmcid"], [])
        else:
            text = S68.text_von(rec, cache)
            tabs = []
        a = E.baue_eingabe(rec, tabs, text, budget=BUDGET_INTERN, felder_quelle="auftrag")
        b = V.baue_eingabe_variante(rec, tabs, text, budget=BUDGET_INTERN, felder_quelle="auftrag")
        max_zeichen = max(max_zeichen, b["zeichen"])
        ca = Counter((c["field"], f"{float(c['value']):g}") for c in rec["gold"]["cells"]
                     if treffer(a["text"], c["value"]))
        cb = Counter((c["field"], f"{float(c['value']):g}") for c in rec["gold"]["cells"]
                     if treffer(b["text"], c["value"]))
        for (feld, wert), n in (ca - cb).items():
            verloren.append({"record_id": rid, "field": feld, "wert": wert, "anzahl": n})
        for (feld, wert), n in (cb - ca).items():
            gewonnen.append({"record_id": rid, "field": feld, "wert": wert, "anzahl": n})
        gewaehlt = [tabs[i] for i in b["tabellen"] if i < len(tabs)]
        tabellentext = "\n\n".join(JT.als_text(t) for t in gewaehlt)
        in_tabellen = sum(1 for c in rec["gold"]["cells"] if treffer(tabellentext, c["value"]))
        neu.append({
            **z,
            "gold_input": sum(1 for c in rec["gold"]["cells"] if treffer(b["text"], c["value"])),
            "gold_tabellen": in_tabellen,
            "tabellen_ids": [str(t.get("id") or "") for t in gewaehlt],
            "eingabe_zeichen": b["zeichen"],
            "absaetze": b["absaetze"],
            "absaetze_zusatz": b["absaetze_zusatz"],
        })

    if len(neu) != 662:
        print(f"ABBRUCH: {len(neu)} Records", flush=True)
        return 2
    if max_zeichen > BUDGET:
        print(f"ABBRUCH: Eingabe {max_zeichen} > {BUDGET}", flush=True)
        return 2
    if verloren:
        print(f"ABBRUCH: {len(verloren)} Zellen verloren", flush=True)
        return 2

    zaehler = {
        "records": len(neu),
        "goldzellen": sum(z["gold_zellen"] for z in neu),
        "gold_material": sum(z["gold_material"] for z in neu),
        "gold_input": sum(z["gold_input"] for z in neu),
        "gold_tabellen": sum(z["gold_tabellen"] for z in neu),
        "aufrufe": len(neu),
        "max_eingabe": max_zeichen,
        "verloren": len(verloren),
        "gewonnen": sum(g["anzahl"] for g in gewonnen),
    }
    bericht = {
        "stand": "2026-12-07",
        "zweck": "662er-Set mit der zellschonenden Variante: kompakte Tabellen, "
                 "Fliesstext als Zahlensaetze, keine Zelle der alten Eingabe verloren.",
        "variante": {"modul": "jats_eingabe_variante.py",
                     "kompakt": True, "saetze": True, "zellschonend": True,
                     "hartes_limit": BUDGET},
        "basis": {"set": "yun662_volltext_set.json",
                  "gold_input": sum(z["gold_input"] for z in alt["records"]),
                  "gold_material": sum(z["gold_material"] for z in alt["records"])},
        "zaehler": zaehler,
        "vergleich": {
            "v1_input": sum(z["gold_input"] for z in alt["records"]),
            "v2_input": zaehler["gold_input"],
            "material": zaehler["gold_material"],
            "plus": zaehler["gold_input"] - sum(z["gold_input"] for z in alt["records"]),
            "quote_v1": round(sum(z["gold_input"] for z in alt["records"]) / 2759, 4),
            "quote_v2": round(zaehler["gold_input"] / 2759, 4),
            "quote_material": round(zaehler["gold_material"] / 2759, 4),
        },
        "gewonnen": gewonnen,
        "verloren": verloren,
        "records": neu,
    }
    (args.out_dir / "yun662_volltext_set_v2.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Yun-662: Eingabe-Variante (zellschonend)",
        "",
        f"Die Variante ersetzt Prosa durch Zahlensaetze und rendert Tabellen kompakt.",
        f"Keine Goldzelle der alten Eingabe geht verloren.",
        "",
        "| Kennzahl | v1 | v2 |",
        "| --- | ---: | ---: |",
        f"| Gold im Input | {bericht['vergleich']['v1_input']} | {bericht['vergleich']['v2_input']} |",
        f"| Quote (2.759) | {bericht['vergleich']['quote_v1']:.1%} | {bericht['vergleich']['quote_v2']:.1%} |",
        f"| Gold im Material | {bericht['vergleich']['material']} | {bericht['vergleich']['material']} |",
        f"| Quote Material | {bericht['vergleich']['quote_material']:.1%} | {bericht['vergleich']['quote_material']:.1%} |",
        f"| verlorene Zellen | - | {zaehler['verloren']} |",
        f"| gewonnene Zellen | - | {zaehler['gewonnen']} |",
        f"| max. Eingabe | - | {zaehler['max_eingabe']} |",
        "",
        "## Gewinne je Record",
        "",
        "| Record | Feld | Wert | Zellen |",
        "| --- | --- | ---: | ---: |",
    ]
    for g in sorted(gewonnen, key=lambda x: (x["record_id"], x["field"])):
        md.append(f"| `{g['record_id']}` | {g['field']} | {g['wert']} | {g['anzahl']} |")
    md += ["", "## Grenzen", "",
           "- Die Variante ist zellschonend, nicht textgetreu: Prosa ohne Ziffer",
           "  faellt weg. Das kann die Extraktion von Kontext abhaengen lassen.",
           "- `yun2024:134` bleibt bei 0 von 3 Materialzellen: Tabellen plus",
           "  Zahlensaetze fuellen die 14k-Grenze; ohne eine Tabellenkuerzung ist",
           "  dort kein Platz, und eine Kuerzung wuerde Zellen kosten.",
           "- Kein Modellaufruf; die Zahlen sind Abdeckung, nicht F1.", ""]
    (args.out_dir / "yun662_variante.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{zaehler['records']} Records | Input {zaehler['gold_input']}/2759 "
          f"({bericht['vergleich']['quote_v2']:.1%}) | Material {zaehler['gold_material']} "
          f"({bericht['vergleich']['quote_material']:.1%}) | +{zaehler['gewonnen']} "
          f"| verloren {zaehler['verloren']} | max {zaehler['max_eingabe']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
