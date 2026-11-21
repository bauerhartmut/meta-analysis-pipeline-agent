"""Wo die verlorenen Goldwerte stehen: v1-Korpus, v2-Korpus, XML, Baseline.

Das Skript nimmt die Goldzellen, die die Baseline richtig hatte und der
Volltextlauf nicht (Records, die beide beantworten), und sucht den Goldwert in
vier Quellen:

* ``v1``  - der Markdown-Korpus des laufenden Volltextlaufs (nur ``body``)
* ``v2``  - der korrigierte Korpus mit ``floats-group`` und ``back``
* ``xml`` - das rohe JATS-XML
* ``baseline_dokument`` - die Markdown-Datei, die die Baseline gelesen hat

Damit ist messbar, ob der Verlust am Korpus liegt (Wert steht im XML und im
Baseline-Dokument, aber nicht in v1) oder am Modell (Wert steht in v1 und wurde
trotzdem nicht gefunden).

Aufruf:
    ../../.venv/bin/python tabellen_verlust_20261121.py
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from metriken_20261121 import TOLERANZ, gold_zellen, schluessel, vorhersage_zellen, zahl
from volltext_verlust_20261121 import fundstelle, treffer, zahl_muster

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[3]
LAUF = HIER.parents[1] / "runs" / "glm_volltext699_20261121"
BASELINE = HIER.parents[1] / "runs" / "glm_auswertung_20261117"
RECORDS = HIER.parents[1] / "records" / "yun699_volltext.jsonl"
MD_V1 = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "markdown"
MD_V2 = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "markdown_v2"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
BASELINE_DOK = (
    REPO
    / "public_benchmark"
    / "raw_data"
    / "yun_llm_meta_analysis"
    / "evaluation"
    / "data"
    / "no_attributes_markdown_files"
)
AUSGABE = HIER / "tabellen_verlust_20261121.json"


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def index(zeilen: list[dict]) -> dict[str, dict]:
    return {str(z["record_id"]): z for z in zeilen}


def vorbereiten(zeile: dict | None) -> list[tuple[tuple[str, ...], float]]:
    aus = []
    for zelle in vorhersage_zellen(zeile):
        wert = zahl(zelle.get("value"))
        if wert is None:
            continue
        aus.append((schluessel(zelle, "feld_arm"), wert))
    return aus


def enthaelt(text: str, wert: float) -> bool:
    return bool(zahl_muster(wert).search(text))


def main() -> None:
    records = lade(RECORDS)
    neu = index(lade(LAUF / "predictions.jsonl"))
    alt = index(lade(BASELINE / "predictions.jsonl"))

    beide = [
        r
        for r in records
        if str(r["record_id"]) in neu
        and vorhersage_zellen(neu[str(r["record_id"])])
        and vorhersage_zellen(alt.get(str(r["record_id"])))
    ]

    texte: dict[str, dict[str, str]] = {}
    for record in beide:
        pmc = str(record["document"]["id"])
        if pmc in texte:
            continue
        texte[pmc] = {
            "v1": (MD_V1 / f"{pmc}.md").read_text(encoding="utf-8") if (MD_V1 / f"{pmc}.md").exists() else "",
            "v2": (MD_V2 / f"{pmc}.md").read_text(encoding="utf-8") if (MD_V2 / f"{pmc}.md").exists() else "",
            "xml": (XML / f"{pmc}.xml").read_text(encoding="utf-8", errors="replace") if (XML / f"{pmc}.xml").exists() else "",
            "baseline_dokument": (BASELINE_DOK / f"{pmc}.md").read_text(encoding="utf-8")
            if (BASELINE_DOK / f"{pmc}.md").exists()
            else "",
        }

    verloren: list[dict] = []
    for record in beide:
        rid = str(record["record_id"])
        pmc = str(record["document"]["id"])
        quelle = texte[pmc]
        gold = [z for z in gold_zellen(record) if zahl(z.get("value")) is not None]
        vor_neu = vorbereiten(neu[rid])
        vor_alt = vorbereiten(alt.get(rid))
        frei_alt = [False] * len(vor_alt)
        for zelle in gold:
            soll = zahl(zelle["value"])
            key = schluessel(zelle, "feld_arm")
            i_alt = None
            for i, (k, wert) in enumerate(vor_alt):
                if not frei_alt[i] and k == key and abs(wert - soll) <= TOLERANZ:
                    i_alt = i
                    break
            if i_alt is None:
                continue
            frei_alt[i_alt] = True
            if treffer(vor_neu, key, soll) is not None:
                continue
            verloren.append(
                {
                    "record_id": rid,
                    "pmc": pmc,
                    "feld": key[0],
                    "arm": key[1],
                    "gold": soll,
                    "in_v1": enthaelt(quelle["v1"], soll),
                    "in_v2": enthaelt(quelle["v2"], soll),
                    "in_xml": enthaelt(quelle["xml"], soll),
                    "im_baseline_dokument": enthaelt(quelle["baseline_dokument"], soll),
                    "stelle_v1": fundstelle(quelle["v1"], soll),
                    "stelle_v2": fundstelle(quelle["v2"], soll),
                    "neue_werte": [w for k, w in vor_neu if k[0] == key[0]],
                }
            )

    kombination = Counter(
        (b["in_v1"], b["in_v2"], b["in_xml"], b["im_baseline_dokument"]) for b in verloren
    )
    abschnitte_v1 = Counter(
        (b["stelle_v1"] or {}).get("abschnitt", "(fehlt)") for b in verloren
    )
    felder = Counter(b["feld"] for b in verloren)

    bericht = {
        "records_beide_antworten": len(beide),
        "dokumente": len(texte),
        "verlorene_zellen": len(verloren),
        "kombinationen_v1_v2_xml_baseline": {
            " | ".join(f"{name}={wert}" for name, wert in zip(("v1", "v2", "xml", "baseline"), k)): v
            for k, v in kombination.most_common()
        },
        "gefunden": {
            "v1": sum(1 for b in verloren if b["in_v1"]),
            "v2": sum(1 for b in verloren if b["in_v2"]),
            "xml": sum(1 for b in verloren if b["in_xml"]),
            "baseline_dokument": sum(1 for b in verloren if b["im_baseline_dokument"]),
        },
        "v2_hinter_45000_zeichen": sum(
            1
            for b in verloren
            if b["stelle_v2"] and not b["stelle_v2"]["im_gekuerzten_text"]
        ),
        "abschnitt_in_v1": dict(abschnitte_v1.most_common(10)),
        "felder": dict(felder.most_common()),
        "beispiele": {
            "im_xml_aber_nicht_v1": [b for b in verloren if b["in_xml"] and not b["in_v1"]][:5],
            "in_v1_und_trotzdem_verloren": [b for b in verloren if b["in_v1"]][:5],
        },
    }
    AUSGABE.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Dokumente: {len(texte)} | Records mit Antwort in beiden Laeufen: {len(beide)}")
    print(f"verlorene Goldzellen: {len(verloren)}")
    print(f"Goldwert gefunden in: {bericht['gefunden']}")
    print(f"davon in v2 hinter der 45.000-Zeichen-Kappung: {bericht['v2_hinter_45000_zeichen']}")
    print("\nKombinationen (v1, v2, xml, baseline):")
    for k, v in kombination.most_common(8):
        print(f"  {k}: {v}")
    print(f"\nFelder: {dict(felder.most_common(8))}")
    print(f"Sektion in v1, falls gefunden: {dict(abschnitte_v1.most_common(6))}")
    print(f"\ngespeichert: {AUSGABE}")


if __name__ == "__main__":
    main()
