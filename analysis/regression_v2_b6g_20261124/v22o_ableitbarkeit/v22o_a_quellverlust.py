"""V2.2-O, Teil a: Quellverlust XML gegen Markdown.

Fuer jede Zelle der eingefrorenen Liste wird der Goldwert im lokalen JATS-XML
und im Markdown-Volltext gesucht (tolerantes Zahlmuster). Kein Download, kein
PDF (im Repo nicht vorhanden -> nicht pruefbar).
"""
from __future__ import annotations
import html
import json
import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
MD = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"


def zahl_muster(wert: str) -> re.Pattern | None:
    """Tolerantes Muster: Dezimaltrenner Punkt oder Komma, ganze Zahlen ohne .0."""
    t = str(wert).strip().replace(" ", "")
    if not t or not re.fullmatch(r"[-+]?\d+([.,]\d+)?", t):
        return None
    if t.endswith(".0") and re.fullmatch(r"[-+]?\d+\.0", t):
        t = t[:-2]
    t = t.lstrip("+")
    kern = re.escape(t).replace(re.escape("."), "[.,]").replace(re.escape(","), "[.,]")
    return re.compile(rf"(?<![\d.,]){kern}(?!\d)")


def text_von(p: Path) -> str:
    if not p.exists():
        return ""
    roh = p.read_text(encoding="utf-8", errors="replace")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", roh))).strip()


def tabelle_bei(roh: str, pos: int) -> str:
    treffer = re.findall(r"<table-wrap[^>]*id=\"([^\"]+)\"", roh[:pos])
    return treffer[-1] if treffer else ""


def main() -> int:
    liste = json.loads((OUT / "zellen_liste.json").read_text(encoding="utf-8"))
    xml_roh: dict[str, str] = {}
    xml_txt: dict[str, str] = {}
    md_txt: dict[str, str] = {}

    zeilen = []
    for z in liste:
        doc = z["dokument_id"]
        if doc not in xml_txt:
            xml_roh[doc] = (XML / f"{doc}.xml").read_text(encoding="utf-8", errors="replace") \
                if (XML / f"{doc}.xml").exists() else ""
            xml_txt[doc] = text_von(XML / f"{doc}.xml")
            md_txt[doc] = text_von(MD / f"{doc}.md")
        muster = zahl_muster(z["gold_value"])
        eintrag = dict(z, xml_vorhanden=bool(xml_txt[doc]), im_xml=False, im_markdown=False,
                       kontext_xml="", jats_tabelle="", muster=str(muster.pattern) if muster else "")
        if muster:
            m = None
            if xml_txt[doc]:
                # Position im getaggten Rohtext ist nicht deckungsgleich; Kontext aus Klartext.
                m = muster.search(xml_txt[doc])
                if m:
                    eintrag["im_xml"] = True
                    eintrag["kontext_xml"] = xml_txt[doc][max(0, m.start() - 80):m.end() + 80]
            eintrag["im_markdown"] = bool(muster.search(md_txt[doc])) if md_txt[doc] else False
        treffer_roh = re.search(muster, xml_roh[doc]) if (muster and xml_roh.get(doc)) else None
        if treffer_roh:
            # Tabellen-ID grob: erste table-wrap-id im Rohtext vor dem Treffer
            # ist ohne Positionsabbildung ungenau; daher nur Existenz, kein Pfad.
            eintrag["jats_tabelle"] = tabelle_bei(xml_roh[doc], len(xml_roh[doc]))
        zeilen.append(eintrag)

    def agg(subset):
        return {
            "zellen": len(subset),
            "im_xml": sum(1 for z in subset if z["im_xml"]),
            "im_markdown": sum(1 for z in subset if z["im_markdown"]),
            "nur_im_xml": sum(1 for z in subset if z["im_xml"] and not z["im_markdown"]),
            "weder_noch": sum(1 for z in subset if z["xml_vorhanden"] and not z["im_xml"] and not z["im_markdown"]),
            "kein_xml": sum(1 for z in subset if not z["xml_vorhanden"]),
            "kein_muster": sum(1 for z in subset if not z["muster"]),
        }

    ergebnis = {
        "gesamt": agg(zeilen),
        "je_split": {s: agg([z for z in zeilen if z["split"] == s]) for s in ("dev379", "disjunkt320")},
        "je_feld": {f: agg([z for z in zeilen if z["field"] == f])
                    for f in sorted({z["field"] for z in zeilen})},
        "dokumente": len({z["dokument_id"] for z in zeilen}),
        "zeilen": zeilen,
    }
    (OUT / "v22o_a_quellverlust.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in ("gesamt", "je_split", "dokumente")}, ensure_ascii=False, indent=1))
    for f, a in ergebnis["je_feld"].items():
        print(f"  {f:32} {a}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
