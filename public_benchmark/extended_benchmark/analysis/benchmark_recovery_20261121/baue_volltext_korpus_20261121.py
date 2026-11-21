#!/usr/bin/env python3
"""JATS-XML der Yun-Volltexte in Markdown umwandeln (21.11.2026).

Der Extraktions-Harness liest ``record["document"]["path"]`` und schneidet den
Text im Prompt auf 45.000 Zeichen. Die vorhandenen Korpusdateien sind
strukturierte Abstracts. Fuer einen Lauf mit Volltext braucht es daher

1. Markdown-Dateien aus den heruntergeladenen JATS-XML (Titel, Abstract, Body-
   Abschnitte, Tabellen als Pipe-Tabellen, Abbildungsunterschriften), und
2. eine Record-Datei, die je Record auf diese Datei zeigt.

Korrektur vom 21.11.2026 (v2)
-----------------------------
Die erste Fassung lief nur durch ``body``. In den Yun-XML haengen die
Tabellen aber in ``floats-group`` (Artikel-Ebene) oder in ``back/sec``; damit
fehlten 68 von 114 Dokumenten **alle** Tabellen — also genau die Zahlen fuer
Mittelwerte, Standardabweichungen und Ereigniszaehlungen. Die erste Fassung
schrieb nach ``markdown/`` und ``records/yun699_volltext.jsonl``; dieser Lauf
ist bereits gestartet und bleibt unangetastet. Die korrigierte Fassung schreibt
nach ``markdown_v2/`` und ``records/yun699_volltext_v2.jsonl``.

Beides entsteht hier. Die Markdown-Dateien liegen im gitignorierten
Volltext-Verzeichnis (43 Artikel sind CC BY-NC); die Record-Datei ist Metadaten
und wird versioniert.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/baue_volltext_korpus_20261121.py
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent.parent
REPO = HIER.parents[3]
XML_DIR = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
MD_DIR = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "markdown_v2"
RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
ZIEL_RECORDS = BENCH / "records" / "yun699_volltext_v2.jsonl"


def lok(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def text_von(el: ET.Element) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip()


def tabelle(el: ET.Element) -> list[str]:
    """table-wrap -> Markdown-Tabelle (Zellen ohne Zeilenumbrueche)."""
    zeilen: list[str] = []
    label = next((text_von(k) for k in el.iter() if lok(k.tag) == "label"), "")
    caption = next((text_von(k) for k in el.iter() if lok(k.tag) == "caption"), "")
    if label or caption:
        zeilen += [f"**{label or 'Table'}** {caption}".strip(), ""]
    zeilen_roh: list[list[str]] = []
    for tr in (e for e in el.iter() if lok(e.tag) == "tr"):
        zellen = [text_von(c).replace("|", "/") for c in tr if lok(c.tag) in ("td", "th")]
        if any(zellen):
            zeilen_roh.append(zellen)
    if not zeilen_roh:
        return zeilen
    breite = max(len(z) for z in zeilen_roh)
    zeilen_roh = [z + [""] * (breite - len(z)) for z in zeilen_roh]
    zeilen.append("| " + " | ".join(zeilen_roh[0]) + " |")
    zeilen.append("|" + "---|" * breite)
    for z in zeilen_roh[1:]:
        zeilen.append("| " + " | ".join(z) + " |")
    zeilen.append("")
    return zeilen


def abschnitte(el: ET.Element, tiefe: int, aus: list[str]) -> None:
    for kind in el:
        name = lok(kind.tag)
        if name == "title":
            aus += ["#" * min(tiefe, 6) + " " + text_von(kind), ""]
        elif name == "p":
            text = text_von(kind)
            if text:
                aus += [text, ""]
        elif name == "table-wrap":
            aus += tabelle(kind)
        elif name == "fig":
            label = next((text_von(k) for k in kind.iter() if lok(k.tag) == "label"), "Figure")
            caption = next((text_von(k) for k in kind.iter() if lok(k.tag) == "caption"), "")
            aus += [f"[{label}: {caption}]", ""]
        elif name in ("sec", "abstract", "body", "back", "floats-group", "app", "app-group"):
            eigener_titel = any(lok(k.tag) == "title" for k in kind)
            abschnitte(kind, tiefe + (1 if eigener_titel else 0), aus)


def konvertiere(pfad: Path) -> str:
    root = ET.parse(pfad).getroot()
    aus: list[str] = []
    titel = next((text_von(k) for k in root.iter() if lok(k.tag) == "article-title"), "")
    if titel:
        aus += ["# " + titel, ""]
    abstract = next((k for k in root.iter() if lok(k.tag) == "abstract"), None)
    if abstract is not None:
        aus += ["## Abstract", ""]
        abschnitte(abstract, 3, aus)
    body = next((k for k in root.iter() if lok(k.tag) == "body"), None)
    if body is not None:
        abschnitte(body, 2, aus)

    # Tabellen und Nachspann haengen nicht im body: floats-group steht auf
    # Artikel-Ebene, manche Tabellen liegen in back/sec. Ohne diesen Teil
    # fehlen die Zahlen, aus denen Mittelwerte und Streuungen stammen.
    artikel = next((k for k in root.iter() if lok(k.tag) == "article"), root)
    back = next((k for k in artikel if lok(k.tag) == "back"), None)
    if back is not None:
        abschnitte(back, 2, aus)
    floats = next((k for k in artikel if lok(k.tag) == "floats-group"), None)
    if floats is not None and any(lok(k.tag) == "table-wrap" for k in floats.iter()):
        aus += ["## Tabellen", ""]
        abschnitte(floats, 3, aus)
    text = "\n".join(aus)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text + "\n"


def main() -> int:
    if not XML_DIR.exists():
        print(f"FEHLER: {XML_DIR} fehlt")
        return 2
    MD_DIR.mkdir(parents=True, exist_ok=True)

    zeilen = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    ids = sorted({str(z["document"]["id"]) for z in zeilen})
    gebaut, fehler, laengen = 0, [], {}
    for pmc in ids:
        quelle = XML_DIR / f"{pmc}.xml"
        if not quelle.exists():
            fehler.append(pmc)
            continue
        try:
            text = konvertiere(quelle)
        except ET.ParseError as problem:
            fehler.append(f"{pmc} ({problem})")
            continue
        (MD_DIR / f"{pmc}.md").write_text(text, encoding="utf-8", newline="\n")
        laengen[pmc] = len(text)
        gebaut += 1

    aus_records = []
    for zeile in zeilen:
        neu = json.loads(json.dumps(zeile))
        pmc = str(neu["document"]["id"])
        if pmc not in laengen:
            continue
        neu["document"] = {
            **neu["document"],
            "kind": "volltext_markdown",
            "path": str((MD_DIR / f"{pmc}.md").relative_to(REPO)).replace("\\", "/"),
            "text_chars": laengen[pmc],
        }
        aus_records.append(neu)

    ZIEL_RECORDS.parent.mkdir(parents=True, exist_ok=True)
    ZIEL_RECORDS.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in aus_records) + "\n",
        encoding="utf-8", newline="\n",
    )

    werte = sorted(laengen.values())
    print(f"Markdown gebaut: {gebaut} von {len(ids)} | Fehler: {len(fehler)} {fehler[:3]}")
    print(f"Zeichen: min {werte[0]:,} | median {werte[len(werte)//2]:,} | max {werte[-1]:,} "
          f"| gesamt {sum(werte):,}")
    ueber = sum(1 for v in werte if v > 45000)
    print(f"ueber der 45.000-Zeichen-Grenze des Prompts: {ueber} von {gebaut}")
    print(f"Records geschrieben: {len(aus_records)} -> {ZIEL_RECORDS.relative_to(REPO)}")
    print(f"Markdown-Verzeichnis: {MD_DIR.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
