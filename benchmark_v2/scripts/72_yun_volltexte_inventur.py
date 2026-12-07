"""Schritt 72: Inventur der 120 Yun-Volltexte und ihre Wirkung auf Ausschluesse.

Read-only. Zaehlt XML, Markdown v1/v2, Abdeckung der 699 Records, fehlende
PMCIDs, XML ohne <body>, Tabellen, Groessen und den Qualitaetsausreisser
PMC5079604. Prueft dann die vorregistrierte Evidenzregel auf den Volltexten:
Wie viele der 23 auf den Abstracts ausgeschlossenen Records werden mit dem
Volltext belegbar, welche bleiben ohne Beleg? Und warum weicht der V2-Lauf
mit 11 Ausschluessen davon ab?

Aufruf: `.venv/bin/python benchmark_v2/scripts/72_yun_volltexte_inventur.py`
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
AUS = ROOT / "audits" / "goldluecken_20261205"
RAW = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121"
BASE = REPO / "public_benchmark" / "extended_benchmark"
QUELLE = BASE / "yun_llm_meta_analysis" / "evaluation" / "data" / "no_attributes_markdown_files"
sys.path.insert(0, str(REPO / "analysis" / "yun_phase2_evidenz_20261204"))

from extrahiere_evidenz import treffer  # noqa: E402


def de(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def dateien(muster: str, endung: str) -> list[Path]:
    return sorted((RAW / muster).glob(f"*{endung}"))


def main() -> int:
    xml = dateien("xml", ".xml")
    md1 = dateien("markdown", ".md")
    md2 = dateien("markdown_v2", ".md")
    if not (len(xml) == len(md1) == len(md2) == 120):
        print(f"ABBRUCH: {len(xml)} XML, {len(md1)} MD1, {len(md2)} MD2", flush=True)
        return 2

    xml_text = {p.stem: p.read_text(encoding="utf-8", errors="replace") for p in xml}
    md_text = {p.stem: p.read_text(encoding="utf-8", errors="replace") for p in md2}
    koerper = sorted(k for k, t in xml_text.items() if "<body" in t)
    ohne_koerper = sorted(k for k, t in xml_text.items() if "<body" not in t)
    # Elemente zaehlen, nicht Substrings: `<table-wrap-foot>` enthaelt denselben
    # Anfang und hat die 682 frueher verdoppelt.
    wraps = mit_table = ohne_table = mit_grafik = 0
    for p in xml:
        root = etree.fromstring(p.read_bytes(), etree.XMLParser(
            recover=True, resolve_entities=False, no_network=True, huge_tree=True))
        for el in root.iter():
            if not isinstance(el.tag, str) or etree.QName(el).localname != "table-wrap":
                continue
            wraps += 1
            hat_tabelle = any(etree.QName(x).localname == "table"
                              for x in el.iter() if isinstance(x.tag, str))
            hat_bild = any(etree.QName(x).localname in ("graphic", "inline-graphic")
                           for x in el.iter() if isinstance(x.tag, str))
            mit_table += hat_tabelle
            ohne_table += not hat_tabelle
            mit_grafik += hat_bild

    records = lade(BASE / "yun_full" / "records" / "yun699.jsonl")
    pmcids = sorted({r["document"]["id"] for r in records})
    fehlend = sorted(set(pmcids) - set(xml_text))
    voll = {r["record_id"]: r for r in lade(BASE / "records" / "yun699_volltext_v2.jsonl")}

    zeichen = [len(t) for t in md_text.values()]
    groessen = {
        "min": min(zeichen), "median": int(statistics.median(zeichen)),
        "max": max(zeichen), "summe": sum(zeichen),
        "unter_20k": sum(1 for n in zeichen if n < 20000),
    }
    abschnitte = {w: sum(1 for t in md_text.values() if w.lower() in t.lower())
                  for w in ("Abstract", "Methods", "Results")}

    # Ausreisser: Markdown deutlich kuerzer als die Benchmark-Quelle.
    ausreisser = []
    gesehen: set[str] = set()
    for r in records:
        pmid = r["document"]["id"]
        if pmid in gesehen:
            continue
        gesehen.add(pmid)
        quelle = REPO / str(r["document"]["path"])
        if not quelle.is_file():
            continue
        q = quelle.read_text(encoding="utf-8", errors="replace")
        if len(md_text[pmid]) < 0.5 * len(q):
            ausreisser.append({
                "pmcid": pmid, "md_zeichen": len(md_text[pmid]),
                "quelle_zeichen": len(q), "quelle_bytes": quelle.stat().st_size,
                "quelle_pfad": str(quelle.relative_to(REPO)).replace("\\", "/"),
                "xml_ohne_body": pmid in ohne_koerper,
            })

    clean = json.loads((AUS / "yun699_clean_set.json").read_text(encoding="utf-8"))
    ohne_beleg = sorted(a["record_id"] for a in clean["ausgeschlossen"]
                        if a["grund"] == "ohne_beleg")
    belegt, weiter = [], []
    for rid in ohne_beleg:
        text = md_text[voll[rid]["document"]["id"]]
        treffer_je = [len(treffer(text, f"{float(c['value']):g}"))
                      for c in next(r for r in records if r["record_id"] == rid)["gold"]["cells"]]
        (belegt if any(treffer_je) else weiter).append(
            {"record_id": rid, "gold_zellen": len(treffer_je), "belegt": sum(1 for n in treffer_je if n)})

    v2 = json.loads((AUS / "yun699_v2_auswertung.json").read_text(encoding="utf-8"))
    v2_ohne = sorted(a["record_id"] for a in v2["ausgeschlossen"] if a["grund"] == "ohne_beleg")
    differenz = []
    for rid in sorted(set(v2_ohne) - set(ohne_beleg)):
        pmid = voll[rid]["document"]["id"]
        quelle = REPO / str(next(r["document"]["path"] for r in records
                                if r["record_id"] == rid))
        q = quelle.read_text(encoding="utf-8", errors="replace")
        werte = [float(c["value"]) for c in next(r for r in records if r["record_id"] == rid)["gold"]["cells"]]
        differenz.append({
            "record_id": rid, "pmcid": pmid, "werte": werte,
            "quelle_belegt": sum(len(treffer(q, f"{w:g}")) for w in werte),
            "md_belegt": sum(len(treffer(md_text[pmid], f"{w:g}")) for w in werte),
            "ursache": "xml_ohne_body" if pmid in ohne_koerper else "markdown_tabellenverlust",
        })

    bericht = {
        "stand": "2026-12-07",
        "pfad": str(RAW.relative_to(REPO)).replace("\\", "/"),
        "dateien": {
            "xml": len(xml), "xml_bytes": sum(p.stat().st_size for p in xml),
            "xml_mit_body": len(koerper), "xml_ohne_body": ohne_koerper,
            "table_wrap": wraps, "table_wrap_mit_table": mit_table,
            "table_wrap_ohne_table": ohne_table, "table_wrap_mit_grafik": mit_grafik,
            "md1": len(md1), "md1_bytes": sum(p.stat().st_size for p in md1),
            "md2": len(md2), "md2_bytes": sum(p.stat().st_size for p in md2),
        },
        "abdeckung": {"records": len(records), "pmcids": len(pmcids),
                       "fehlende_pmcids": fehlend},
        "markdown": {**groessen, "abschnitte": abschnitte, "ausreisser": ausreisser},
        "ausschluesse": {
            "abstract_ohne_beleg": len(ohne_beleg),
            "im_volltext_belegt": len(belegt),
            "weiter_ohne_beleg": [x["record_id"] for x in weiter],
            "belegt": belegt,
        },
        "v2": {"ohne_beleg": len(v2_ohne), "schnitt": len(set(v2_ohne) & set(ohne_beleg)),
               "differenz": differenz},
    }
    (AUS / "yun_volltexte_inventur.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    d = bericht["dateien"]
    md = [
        "# Yun-Volltexte — Inventur und Wirkung auf die Ausschlüsse",
        "",
        f"Pfad: `{bericht['pfad']}`. Read-only, erzeugt von "
        "`benchmark_v2/scripts/72_yun_volltexte_inventur.py`.",
        "",
        "## 1. Was liegt da",
        "",
        "| Bestand | Dateien | Bytes |",
        "| --- | ---: | ---: |",
        f"| XML | {d['xml']} | {de(d['xml_bytes'])} |",
        f"| Markdown v1 | {d['md1']} | {de(d['md1_bytes'])} |",
        f"| Markdown v2 | {d['md2']} | {de(d['md2_bytes'])} |",
        "",
        f"- XML mit `<body>`: **{d['xml_mit_body']}** von {d['xml']}; ohne Body: "
        f"{', '.join(d['xml_ohne_body']) or '—'}",
        f"- `<table-wrap>`: **{d['table_wrap']}**, davon **{d['table_wrap_mit_table']}** mit "
        f"parsebarer `<table>` und **{d['table_wrap_ohne_table']}** nur Bild/leer "
        f"({d['table_wrap_mit_grafik']} mit `graphic`)",
        f"- Records: {bericht['abdeckung']['records']}, distinkte PMCIDs: "
        f"{bericht['abdeckung']['pmcids']}, fehlende XML: "
        f"{len(fehlend)}" + (f" ({', '.join(fehlend)})" if fehlend else ""),
        "",
        "## 2. Markdown v2",
        "",
        f"- Zeichen: min {de(groessen['min'])}, median {de(groessen['median'])}, "
        f"max {de(groessen['max'])}, Summe {de(groessen['summe'])}",
        f"- Abschnitte: Abstract {abschnitte['Abstract']}, Methods {abschnitte['Methods']}, "
        f"Results {abschnitte['Results']} (von 120)",
        "",
        "### Ausreißer",
        "",
    ]
    for a in ausreisser:
        md.append(f"- `{a['pmcid']}`: Markdown {de(a['md_zeichen'])} Zeichen, Quelle "
                  f"{de(a['quelle_zeichen'])} Zeichen ({de(a['quelle_bytes'])} Bytes), "
                  f"XML ohne Body: {'ja' if a['xml_ohne_body'] else 'nein'} — "
                  f"`{a['quelle_pfad']}`")
    if not ausreisser:
        md.append("- keiner")
    md += [
        "",
        "## 3. Wirkung auf die 23 Abstract-Ausschlüsse",
        "",
        f"- **{len(belegt)} der 23** haben mindestens eine Goldzahl in exakter Form im "
        "Markdown v2 und wären mit dem Volltext bewertbar.",
        f"- **{len(weiter)}** bleiben ohne Beleg: "
        + ", ".join(f"`{x['record_id']}`" for x in weiter),
        "",
        "## 4. Warum der V2-Lauf 11 statt 6 ausschließt",
        "",
        f"Der V2-Lauf hat {len(v2_ohne)} `ohne_beleg`; Schnitt mit den 23: "
        f"{len(set(v2_ohne) & set(ohne_beleg))}. Die {len(differenz)} Differenz-Records "
        "haben die Zahl in der Benchmark-Quelle, aber nicht im Markdown v2:",
        "",
        "| Record | PMCID | Werte | Quelle belegt | MD belegt | Ursache |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for x in differenz:
        md.append(f"| `{x['record_id']}` | {x['pmcid']} | "
                  f"{', '.join(f'{w:g}' for w in x['werte'])} | {x['quelle_belegt']} | "
                  f"{x['md_belegt']} | `{x['ursache']}` |")
    md += [
        "",
        "## 5. Grenzen",
        "",
        "- Die Quelle der 23 ist `abstract_results_markdown` (Abstract + Results), nicht "
        "der XML-Body; ein Vergleich der Belegquote ist deshalb nur je Quelle gültig.",
        "- `markdown_tabellenverlust` heißt: die Zahl steht in der Quelle als eigene Form, "
        "im Markdown v2 nicht; der Grund ist nicht je Tabelle geprüft.",
        "- Die 6 weiter unbelegten Records sind Kandidaten für einen Gold-Audit gegen "
        "PDF/Supplement, nicht für einen Modelllauf.",
        "",
    ]
    (AUS / "yun_volltexte_inventur.md").write_text("\n".join(md) + "\n",
                                                   encoding="utf-8", newline="\n")

    print(f"XML {d['xml']} ({d['xml_bytes']} B, {d['xml_mit_body']} mit body, "
          f"{d['table_wrap']} table-wrap/{d['table_wrap_mit_table']} Tabellen) | "
          f"MD1 {d['md1']} | MD2 {d['md2']} "
          f"({groessen['median']} Zeichen median) | fehlende PMCIDs {len(fehlend)}")
    print(f"23 ohne_beleg: {len(belegt)} im Volltext belegt, {len(weiter)} weiter ohne "
          f"({', '.join(x['record_id'] for x in weiter)})")
    print(f"V2: {len(v2_ohne)} ohne_beleg, {len(differenz)} Differenz-Records "
          f"({', '.join(x['record_id'] for x in differenz)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
