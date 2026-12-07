"""Schritt 73: Yun-699 auf die 120 lokalen Volltexte umstellen (662 Records).

0 Modellaufrufe. Baut das vorregistrierte Clean-Set auf den Volltexten:

- 31 Records ohne Goldzelle bleiben draussen.
- Ein Record bleibt draussen, wenn **keine** Goldzelle in seinem gerouteten
  Material steht (Volltext-Markdown plus die aus dem JATS-XML geparsten
  Tabellen; fuer PMC5079604 die 20k-Markdown-Quelle).
- Routing: 654 Records ueber JATS-XML (`jats_eingabe.py` mit den Tabellen aus
  `jats_tabellen.py`), 8 Records aus `PMC5079604` ueber die Markdown-Route,
  weil das XML keinen `<body>` hat. Die 8 sind `yun2024:167` bis `174`.

Gemessen wird zusaetzlich, wie viele Goldzellen im **fertigen** 14k-Input
stehen und wie viele davon in den ausgewaehlten Tabellen. Dieselbe Rechnung
mit der alten Abstract-Eingabe auf denselben 662 Records ist die
Vergleichsbasis (2.338/2.759, 84,7 %); die 645er-Zahlen (2.719/2.484) sind nur
historischer Bezug.

Aufruf: `.venv/bin/python benchmark_v2/scripts/73_yun662_volltext_set.py`
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REPO / "analysis" / "yun_phase2_evidenz_20261204"))

from extrahiere_evidenz import treffer  # noqa: E402

import jats_eingabe as E  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
BUDGET = 14000
#: `jats_eingabe` setzt Blocktitel ausserhalb des Budgets (rund 43 Zeichen).
BUDGET_INTERN = BUDGET - 256


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S68 = _modul("yun68", "68_yun699_clean_set.py")


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    records = lade(RECORDS)
    voll = {r["record_id"]: r for r in lade(VOLL)}
    if len(records) != 699 or len(voll) != 699:
        print(f"ABBRUCH: {len(records)} Records, {len(voll)} Volltextzeilen", flush=True)
        return 2

    xml_cache: dict[str, bytes] = {}
    tabellen: dict[str, list[dict]] = {}
    wraps = mit_table = ohne_table = 0
    for p in sorted(XML.glob("*.xml")):
        xml_cache[p.stem] = p.read_bytes()
        tabellen[p.stem] = JT.tabellen_aus_xml(xml_cache[p.stem])
        root = JT.etree.fromstring(xml_cache[p.stem], JT._parser())
        for el in root.iter():
            if isinstance(el.tag, str) and JT.localname(el.tag) == "table-wrap":
                wraps += 1
                hat = any(JT.localname(x.tag) == "table"
                          for x in el.iter() if isinstance(x.tag, str))
                mit_table += hat
                ohne_table += not hat
    koerper = {k for k, b in xml_cache.items() if b"<body" in b}
    if len(xml_cache) != 120 or len(koerper) != 119:
        print(f"ABBRUCH: {len(xml_cache)} XML, {len(koerper)} mit body", flush=True)
        return 2

    nach_id = {r["record_id"]: r for r in records}
    behalten: list[dict] = []
    ausgeschlossen: list[dict] = []
    fehlend: list[str] = []
    for rec in records:
        rid = rec["record_id"]
        cells = (rec.get("gold") or {}).get("cells") or []
        pmcid = str((rec.get("document") or {}).get("id") or "")
        route = "jats_xml" if pmcid in koerper else "markdown"
        if route == "jats_xml":
            text = S68.text_von(voll[rid], {})
            tabs = tabellen.get(pmcid, [])
            material = text + "\n\n" + "\n\n".join(JT.als_text(t) for t in tabs)
        else:
            text = S68.text_von(rec, {})
            tabs = []
            material = text
        if not cells:
            grund = "ohne_gold"
        elif not text.strip():
            grund = "ohne_text"
        elif not any(treffer(material, f"{float(c['value']):g}") for c in cells):
            grund = "ohne_beleg"
        else:
            grund = ""
        belegt = sum(1 for c in cells if treffer(material, f"{float(c['value']):g}"))
        if grund:
            ausgeschlossen.append({"record_id": rid, "pmcid": pmcid, "grund": grund,
                                   "gold_zellen": len(cells), "gold_belegt": belegt})
            continue
        rec2 = dict(rec)
        rec2["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        eingabe = E.baue_eingabe(rec2, tabs, text, budget=BUDGET_INTERN,
                                 felder_quelle="auftrag")
        gewaehlt = [tabs[i] for i in eingabe["tabellen"] if i < len(tabs)]
        tabellentext = "\n\n".join(JT.als_text(t) for t in gewaehlt)
        in_input = sum(1 for c in cells if treffer(eingabe["text"], f"{float(c['value']):g}"))
        in_tabellen = sum(1 for c in cells if treffer(tabellentext, f"{float(c['value']):g}"))
        if not eingabe["text"].strip():
            fehlend.append(rid)
        behalten.append({
            "record_id": rid,
            "pmcid": pmcid,
            "route": route,
            "ziel_felder": eingabe["ziel_felder"],
            "gold_zellen": len(cells),
            "gold_material": belegt,
            "gold_input": in_input,
            "gold_tabellen": in_tabellen,
            "tabellen_ids": [str(t.get("id") or "") for t in gewaehlt],
            "tabellen_gesamt": len(tabs),
            "text_zeichen": len(text),
            "eingabe_zeichen": eingabe["zeichen"],
        })

    # Dieselbe Rechnung mit der alten Abstract-Eingabe auf denselben 662
    # Records; nur so ist der Volltext-Gewinn vergleichbar.
    abs_cache: dict[str, str] = {}
    abstract_input = 0
    for z in behalten:
        rec = dict(nach_id[z["record_id"]])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=z["record_id"])
        e_abs = E.baue_eingabe(rec, [], S68.text_von(rec, abs_cache),
                              budget=BUDGET_INTERN, felder_quelle="auftrag")
        abstract_input += sum(1 for c in rec["gold"]["cells"]
                              if treffer(e_abs["text"], f"{float(c['value']):g}"))

    # Doppelzaehlung ausschliessen: eine Goldzelle kann in Text und Tabelle stehen.
    zaehler = {
        "quelle_records": len(records),
        "verbleibend": len(behalten),
        "ausgeschlossen": len(ausgeschlossen),
        "je_grund": {g: sum(1 for a in ausgeschlossen if a["grund"] == g)
                     for g in ("ohne_gold", "ohne_text", "ohne_beleg")},
        "je_route": {r: sum(1 for z in behalten if z["route"] == r)
                     for r in ("jats_xml", "markdown")},
        "goldzellen_quelle": sum(len((r.get("gold") or {}).get("cells") or []) for r in records),
        "goldzellen_verbleibend": sum(z["gold_zellen"] for z in behalten),
        "goldzellen_material": sum(z["gold_material"] for z in behalten),
        "goldzellen_input": sum(z["gold_input"] for z in behalten),
        "goldzellen_tabellen": sum(z["gold_tabellen"] for z in behalten),
        "aufrufe": len(behalten),
    }
    if fehlend:
        print(f"ABBRUCH: leere Eingaben: {fehlend[:5]}", flush=True)
        return 2
    if sum(zaehler["je_route"].values()) != zaehler["verbleibend"]:
        print(f"ABBRUCH: Routing {zaehler['je_route']}", flush=True)
        return 2
    markdown_ids = [z["record_id"] for z in behalten if z["route"] == "markdown"]
    print(f"Markdown-Route: {len(markdown_ids)} Records {markdown_ids}", flush=True)

    bericht = {
        "stand": "2026-12-07",
        "zweck": "Yun-699 auf den 120 lokalen Volltexten: 31 ohne Gold und die "
                 "Records ohne belegte Goldzelle im Volltext sind ausgeschlossen; "
                 f"{zaehler['je_route']['jats_xml']} JATS-Route, "
                 f"{zaehler['je_route']['markdown']} Markdown-Route.",
        "regel": {
            "ohne_gold": "keine Goldzelle",
            "ohne_text": "Dokument fehlt oder ist leer",
            "ohne_beleg": "keine Goldzelle in exakter Form im Volltext-Markdown "
                          "plus den geparsten JATS-Tabellen; mit dieser Quelle nicht loesbar",
            "material": "Markdown v2 + jats_tabellen.als_text aller Tabellen",
        },
        "quelle": {
            "records": str(RECORDS.relative_to(REPO)).replace("\\", "/"),
            "volltext": str(VOLL.relative_to(REPO)).replace("\\", "/"),
            "xml": str(XML.relative_to(REPO)).replace("\\", "/"),
            "xml_dateien": len(xml_cache),
            "xml_mit_body": len(koerper),
            "table_wrap": wraps, "table_wrap_mit_table": mit_table,
            "table_wrap_ohne_table": ohne_table,
            "tabellen": sum(len(t) for t in tabellen.values()),
        },
        "zaehler": zaehler,
        "vergleich_abstract": {
            "auf_662": {
                "goldzellen": sum(z["gold_zellen"] for z in behalten),
                "im_input": abstract_input,
                "quote": round(abstract_input / max(1, sum(z["gold_zellen"] for z in behalten)), 4),
                "gewinn_input": sum(z["gold_input"] for z in behalten) - abstract_input,
                "gewinn_material": sum(z["gold_material"] for z in behalten) - abstract_input,
            },
            "basis_645": {"records": 645, "goldzellen": 2719, "belegt": 2484,
                          "fehlend": 235, "quelle": "yun699_clean_set.json"},
        },
        "records": behalten,
        "ausgeschlossen": ausgeschlossen,
    }
    (args.out_dir / "yun662_volltext_set.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"{zaehler['verbleibend']} Records ({zaehler['je_route']}) | Goldzellen "
          f"{zaehler['goldzellen_verbleibend']} | im Material {zaehler['goldzellen_material']} "
          f"| im Input {zaehler['goldzellen_input']} "
          f"({100 * zaehler['goldzellen_input'] / max(1, zaehler['goldzellen_verbleibend']):.1f} %) "
          f"| in Tabellen {zaehler['goldzellen_tabellen']}")
    va = bericht["vergleich_abstract"]["auf_662"]
    print(f"ausgeschlossen {zaehler['ausgeschlossen']} {zaehler['je_grund']} | "
          f"Tabellen gesamt {bericht['quelle']['tabellen']} | "
          f"Abstract-Input auf 662: {va['im_input']}/{va['goldzellen']} "
          f"({100 * va['quote']:.1f} %) | Gewinn Input {va['gewinn_input']}, "
          f"Material {va['gewinn_material']} | Deckel Material "
          f"{100 * zaehler['goldzellen_material'] / max(1, zaehler['goldzellen_verbleibend']):.1f} %")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
