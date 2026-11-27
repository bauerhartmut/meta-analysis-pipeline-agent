#!/usr/bin/env python3
"""PAGR-02, Aufgabe 2: Rohbefunde zur CT.gov/PMC-Verknuepfung.

Die Kette im Pool ist: NCT -> PMID der CT.gov-RESULT-Referenz -> PMCID
(Europe PMC, OPEN_ACCESS:Y) -> lokaler Volltext. Jede Stufe kann falsch sein.
Dieses Skript sammelt nur pruefbare Fakten, keine Bewertung:

* CT.gov-Titel, Arme, Outcome und Zielzeitpunkt,
* PMID und PMCID laut Pool,
* alle im Volltext genannten NCT-Nummern,
* Publikationstyp-Marker (Protocol, Meta-Analyse, Systematic Review ...),
* Kopf des Volltexts (Titel/Journal) fuer den Sichtvergleich.

Die Bewertung steht in `verknuepfung_bewertung.py` und ist bewusst von Hand
gesetzt, nicht aus Heuristiken abgeleitet.

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python pruefe_verknuepfung.py
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
DOCS = BENCH / "documents"
KANDIDATEN = BENCH / "pool_kandidaten.jsonl"
RECORDS = BENCH / "records_validation.jsonl"
AUSGABE = HERE / "verknuepfung_roh.csv"

NCT_RE = re.compile(r"NCT\d{8}")
MARKER = (
    "study protocol", "trial protocol", "protocol of", "protocol for",
    "rationale and design", "study design and rationale", "meta-analysis",
    "systematic review", "pooled analysis", "pre-planned meta-analysis",
    "narrative review", "review article",
)
FELDER = [
    "nct", "pmid", "pmcid", "ctgov_titel", "ctgov_typ", "ctgov_arme",
    "ctgov_outcome", "ctgov_zeitpunkt", "nct_im_text", "nct_treffer",
    "fremde_ncts", "publikationstyp_marker", "paper_kopf",
    "klassifikation", "begruendung",
]


def lade_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def main() -> int:
    kandidaten = {e["nct"]: e for e in lade_jsonl(KANDIDATEN)}
    records = lade_jsonl(RECORDS)

    zeilen = []
    for rec in records:
        prov = rec["provenance"]
        nct, pmid, pmcid = prov["nct"], prov["pmid"], prov["pmcid"]
        kand = kandidaten.get(nct, {})
        doc = DOCS / f"{pmcid}.md"
        text = doc.read_text(encoding="utf-8") if doc.exists() else ""
        flach = " ".join(text.split())
        treffer = NCT_RE.findall(text)
        fremd = sorted({n for n in treffer if n != nct})
        kopf = " ".join(text[:1400].split())
        marker = [m for m in MARKER if m in text[:8000].lower()]
        outcome = (kand.get("outcome") or {})
        zeilen.append({
            "nct": nct,
            "pmid": pmid,
            "pmcid": pmcid,
            "ctgov_titel": kand.get("titel", ""),
            "ctgov_typ": (kand.get("design") or {}).get("study_type", ""),
            "ctgov_arme": " | ".join(f"{a['label']} [{a['type']}]" for a in kand.get("arme", [])),
            "ctgov_outcome": outcome.get("outcome", rec["context"]["outcome"]),
            "ctgov_zeitpunkt": outcome.get("time_frame", rec["timepoint"]["target"]),
            "nct_im_text": "ja" if nct in treffer else "nein",
            "nct_treffer": str(treffer.count(nct)),
            "fremde_ncts": " ".join(fremd),
            "publikationstyp_marker": ", ".join(marker),
            "paper_kopf": kopf,
            "klassifikation": "",
            "begruendung": "",
        })

    with AUSGABE.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FELDER)
        w.writeheader()
        w.writerows(zeilen)

    print(f"{len(zeilen)} Verknuepfungen -> {AUSGABE.name}")
    print(f"eigene NCT im Text: {sum(1 for z in zeilen if z['nct_im_text'] == 'ja')}")
    print(f"fremde NCT im Text: {sum(1 for z in zeilen if z['fremde_ncts'])}")
    print("mit Publikationstyp-Marker:")
    for z in zeilen:
        if z["publikationstyp_marker"]:
            print(f"  {z['nct']} {z['pmcid']}: {z['publikationstyp_marker']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
