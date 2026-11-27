#!/usr/bin/env python3
"""Sammelt je Record die Belegstelle aus dem rohen JATS-XML.

Gesucht wird das kleinste ``<tr>``/``<p>``-Element, dessen Text alle
Wertfelder (Mittelwerte und SDs bzw. beide Ereigniszahlen) enthält. Ausgabe:
``belege.md`` mit Record-Kopf, Goldzellen, Rohtext-Ausschnitt und — wenn
vorhanden — der Tabellenbeschriftung (``<label>``/``<caption>``).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
sys.path.insert(0, str(HERE))

from suche_kandidaten import value_variants  # noqa: E402

TESTSET = HERE / "testset_ctgov_5.jsonl"
OUT = HERE / "belege.md"
SIZE_FELDER = {"intervention_group_size", "comparator_group_size"}


def text_of(fragment: str) -> str:
    ohne = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", ohne).strip()


def main() -> int:
    records = [
        json.loads(line)
        for line in TESTSET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    teile = ["# Belegstellen der fünf Pilot-Studien", ""]
    for record in records:
        xml_text = (REPO / record["document"]["xml_path"]).read_text(encoding="utf-8", errors="replace")
        varianten = {
            cell["field"]: value_variants(float(cell["value"])) for cell in record["gold"]["cells"]
        }
        wert_felder = [feld for feld in varianten if feld not in SIZE_FELDER]
        treffer: list[tuple[int, str, str]] = []
        for tag in ("tr", "p"):
            for match in re.finditer(rf"<{tag}\b[^>]*>[\s\S]*?</{tag}>", xml_text):
                inhalt = text_of(match.group(0))
                if all(any(v in inhalt for v in varianten[feld]) for feld in wert_felder):
                    treffer.append((len(inhalt), tag, inhalt))
        treffer.sort()
        caption = ""
        for match in re.finditer(r"<caption\b[^>]*>[\s\S]*?</caption>", xml_text):
            kandidat = text_of(match.group(0))
            if any(any(v in kandidat for v in varianten[feld]) for feld in wert_felder):
                caption = kandidat
                break
        teile += [
            f"## {record['record_id']} ({record['document']['id']})",
            "",
            f"- Outcome: {record['context']['outcome']}",
            f"- Arme: {record['context']['intervention']} / {record['context']['comparator']}",
            f"- Zeitpunkt: {record['timepoint']['target']}",
            "- Goldzellen: "
            + ", ".join(f"{cell['field']}={cell['value']}" for cell in record["gold"]["cells"]),
            "",
        ]
        if treffer:
            _, tag, inhalt = treffer[0]
            label = "Tabellenzeile (`<tr>`)" if tag == "tr" else "Absatz (`<p>`)"
            teile += [f"Beleg im JATS-XML ({label}):", "", f"> {inhalt[:600]}", ""]
        else:
            teile += ["Beleg: kein einzelnes XML-Element mit allen Werten gefunden.", ""]
        if caption:
            teile += [f"Tabellenbeschriftung: {caption[:300]}", ""]
    OUT.write_text("\n".join(teile) + "\n", encoding="utf-8")
    print(f"geschrieben: {OUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
