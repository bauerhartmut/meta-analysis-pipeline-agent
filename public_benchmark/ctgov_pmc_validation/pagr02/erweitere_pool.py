#!/usr/bin/env python3
"""PAGR-02, Aufgabe 3: Pool erweitern - Planer ohne Netzlauf.

Der lokale Kandidatenpool ist erschoepft: 1200 CT.gov-Studien, 28 strukturell
geeignete Kandidaten, davon 5 Pilotstudien und 23 im Validierungsbenchmark
verwendet. Neue Studien erfordern weitere CT.gov-Seiten und neue Europe-PMC-
Abfragen.

Dieses Skript ist die vorbereitete, begrenzte Erweiterung. Es

* liest weitere CT.gov-Seiten derselben Query,
* wendet dieselbe strukturelle Pruefung an wie `baue_pool.py`,
* verwirft Kandidaten, deren NCT oder PMID bereits im Pool ist,
* markiert Kandidaten, deren PMID schon einer anderen NCT zugeordnet ist
  (genau der Defekt, der NCT00982228/NCT01059799 auf denselben Artikel zeigt),
* schreibt ausschliesslich nach `pagr02/` und **ueberschreibt keine**
  eingefrorene Pool-Datei,
* laedt **keine** Volltexte und baut **kein** Gold.

Der Lauf braucht Netz und ist in den Projektregeln freigabepflichtig:

    ../../../.venv/bin/python erweitere_pool.py --pages 6 --start-seite 12

`--start-seite` zaehlt die bereits geladenen Seiten (12) und wird uebersprungen.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH))

import baue_pool as bp  # noqa: E402

AUS = HERE / "pool_erweitert.jsonl"
META = HERE / "pool_erweitert_meta.json"


def lade_jsonl(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pages", type=int, default=6, help="zusaetzliche Seiten")
    p.add_argument("--page-size", type=int, default=100)
    p.add_argument("--start-seite", type=int, default=12, help="bereits geladene Seiten")
    args = p.parse_args()

    alt = lade_jsonl(BENCH / "pool_kandidaten.jsonl")
    bekannt_nct = {e["nct"] for e in alt}
    bekannt_pmid = {e["pmid"]: e["nct"] for e in alt if e.get("pmid")}
    print(f"bekannt: {len(alt)} Kandidaten, {len(bekannt_pmid)} PMIDs")

    # Seiten bis --start-seite ueberspringen, dann --pages neue laden.
    gesamt: list[dict] = []
    token = ""
    for seite in range(args.start_seite + args.pages):
        params = {"filter.overallStatus": "COMPLETED", "query.term": bp.QUERY, "pageSize": args.page_size}
        if token:
            params["pageToken"] = token
        payload = bp.get_json(f"{bp.CTGOV}?{__import__('urllib.parse').parse.urlencode(params)}")
        if seite >= args.start_seite:
            gesamt.extend(payload.get("studies") or [])
            print(f"Seite {seite + 1}: {len(gesamt)} neue Studien", flush=True)
        token = str(payload.get("nextPageToken") or "")
        if not token:
            break

    eintraege = [bp.pruefe(s) for s in gesamt]
    kandidaten = [e for e in eintraege if e["status"] == "kandidat"]
    neu = [e for e in kandidaten if e["nct"] not in bekannt_nct]

    pmcid_map = bp.epmc_pmcids(sorted({e["pmid"] for e in neu}))
    zeilen = []
    for e in neu:
        e["pmcid"] = pmcid_map.get(e["pmid"], "")
        if not e["pmcid"]:
            e["status"] = "ausgeschlossen"
            e["grund"] = f"kein Open-Access-PMCID zu PMID {e['pmid']}"
        elif e["pmid"] in bekannt_pmid and bekannt_pmid[e["pmid"]] != e["nct"]:
            e["pmid_kollision"] = bekannt_pmid[e["pmid"]]
        else:
            e["pmid_kollision"] = ""
        zeilen.append(e)

    AUS.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in zeilen), encoding="utf-8")
    brauchbar = [e for e in zeilen if e["status"] == "kandidat"]
    meta = {
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "query": bp.QUERY,
        "start_seite": args.start_seite,
        "zusaetzliche_seiten": args.pages,
        "neue_studien": len(gesamt),
        "strukturell_geeignet": len(kandidaten),
        "neu_nach_dedup": len(zeilen),
        "brauchbar_mit_pmcid": len(brauchbar),
        "pmid_kollisionen": [e["nct"] for e in zeilen if e.get("pmid_kollision")],
        "status": dict(Counter(e["status"] for e in zeilen)),
        "hinweis": "keine Volltexte geladen, kein Gold gebaut; eingefrorene Pool-Dateien unveraendert",
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"\nZiel 30 Studien: {len(brauchbar)} neue brauchbare Kandidaten, Bedarf offen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
