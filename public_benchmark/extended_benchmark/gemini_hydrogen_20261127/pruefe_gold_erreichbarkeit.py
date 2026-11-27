#!/usr/bin/env python3
"""Prüft, ob die Goldwerte des Testsets im gelieferten Text stehen.

Rein lesend, kein Modellaufruf. Ein Goldwert gilt als erreichbar, wenn er in
einer der üblichen Schreibweisen im Markdown des Records vorkommt (Ganzzahl,
mit Punkt, mit Komma, auf 1 oder 2 Stellen gerundet; Unicode-Minus wird
normalisiert). Das ist eine Obergrenze der Erreichbarkeit: ein Wert kann
gedruckt sein und trotzdem an der falschen Zeile stehen — umgekehrt ist ein
hier fehlender Wert im gelieferten Ausschnitt nicht lesbar.

Ausgabe: ``gold_erreichbarkeit.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
TESTSET = HERE / "testset_glm_null.jsonl"
OUT = HERE / "gold_erreichbarkeit.json"


def normalisiere(text: str) -> str:
    return (
        text.replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u2009", " ")
        .replace("\u00a0", " ")
    )


def varianten(wert: float) -> set[str]:
    text = f"{wert:g}"
    out = {text, text.replace(".", ","), f"{wert:.2f}", f"{wert:.1f}", f"{wert:.0f}"}
    if wert.is_integer():
        out.add(str(int(wert)))
    return out


def main() -> int:
    records = [
        json.loads(line)
        for line in TESTSET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    ergebnis = {"records": {}, "gesamt": {"goldzellen": 0, "erreichbar": 0, "fehlend": 0}}
    for record in records:
        text = normalisiere(
            (REPO / record["document"]["path"]).read_text(
                encoding="utf-8", errors="replace"
            )
        )
        zellen = []
        for cell in record["gold"]["cells"]:
            wert = float(cell["value"])
            treffer = sorted(v for v in varianten(wert) if v in text)
            zellen.append({
                "field": cell["field"],
                "arm": cell["arm"],
                "value": wert,
                "im_text": bool(treffer),
                "schreibweise": treffer[:2],
            })
        fehlend = [cell for cell in zellen if not cell["im_text"]]
        ergebnis["records"][record["record_id"]] = {
            "dokument": record["document"]["id"],
            "goldzellen": len(zellen),
            "fehlend": len(fehlend),
            "zellen": zellen,
        }
        ergebnis["gesamt"]["goldzellen"] += len(zellen)
        ergebnis["gesamt"]["fehlend"] += len(fehlend)
    ergebnis["gesamt"]["erreichbar"] = (
        ergebnis["gesamt"]["goldzellen"] - ergebnis["gesamt"]["fehlend"]
    )
    ergebnis["hinweis"] = (
        "Obergrenze der Erreichbarkeit; ein Treffer belegt nur, dass die Ziffern "
        "im Text stehen, nicht die richtige Zeile."
    )
    OUT.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for record_id, row in ergebnis["records"].items():
        print(f"{record_id:<16} {row['goldzellen']:>3} Goldzellen, {row['fehlend']} nicht im Text")
    print(
        f"gesamt: {ergebnis['gesamt']['erreichbar']}/"
        f"{ergebnis['gesamt']['goldzellen']} erreichbar -> {OUT.name}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
