#!/usr/bin/env python3
"""Volltextverfuegbarkeit der 120 Yun-Artikel pruefen (21.11.2026).

Frage: Koennen die Volltexte der 120 Artikel beschafft werden, auf die sich die
699 Records beziehen?

Weg: NCBI E-utilities ``efetch.fcgi?db=pmc``. Das ist einer der Dienste, die PMC
fuer automatisierte Abrufe ausdruecklich nennt; der alte Weg ueber
``oa.fcgi`` ist seit August 2026 abgeschaltet (die Projekt-Skripte
``beschaffe_serrano_volltexte.py`` laufen dort in HTTP 404). Europe PMC
(``/fullTextXML``) und efetch sind im Projekt bereits erfolgreich benutzt
worden (10 x HTTP 200 mit 8.625-100.555 Bytes am 08.11.2026).

Was das Skript unterscheidet
----------------------------
* ``volltext``: Antwort enthaelt ``<body>`` - der Artikel ist maschinell lesbar.
* ``nur_abstract``: Antwort enthaelt ``<abstract>``, aber kein ``<body>`` -
  Artikel ist in PMC frei lesbar, aber nicht zur Wiederverwendung freigegeben.
* ``nicht_abrufbar``: HTTP-Fehler oder kein Artikel-XML.

Datenschutz und Urheberrecht: Das Skript **speichert keine Artikeltexte**. Es
liest die Antwort, merkt sich Status, Groesse und ob ``<body>``/``<table-wrap>``
vorkommt, und verwirft den Inhalt. Im JSON landen nur diese Metadaten.

Standard ist ``--dry-run``: ohne ``--ja`` wird nichts abgerufen, nur der Plan
ausgegeben. Ein echter Lauf sind 120 GET-Anfragen mit 0,35 s Pause (unter dem
Limit von 3 Anfragen/s ohne API-Key), also rund 45 Sekunden und wenige MB.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/pruefe_volltext_verfuegbarkeit_20261121.py
    .venv/bin/python .../pruefe_volltext_verfuegbarkeit_20261121.py --ja
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent.parent
RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
ZIEL = HIER / "volltext_verfuegbarkeit_20261121.json"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={id}&rettype=xml"
AGENT = "meta-analysis-agent/1.0 (Volltext-Verfuegbarkeitspruefung)"
PAUSE = 0.35
MAX_BYTES = 2_000_000


def dokumente() -> list[str]:
    zeilen = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    return sorted({str(z["document"]["id"]) for z in zeilen})


def hole(pmc: str, timeout: float) -> dict:
    """Status und Merkmale einer Antwort, ohne den Text zu behalten."""
    nummer = pmc.removeprefix("PMC")
    anfrage = urllib.request.Request(EFETCH.format(id=nummer), headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            inhalt = antwort.read(MAX_BYTES)
            status = antwort.status
    except urllib.error.HTTPError as fehler:
        return {"pmcid": pmc, "status": fehler.code, "befund": "nicht_abrufbar",
                "fehler": f"HTTP {fehler.code}"}
    except Exception as fehler:  # noqa: BLE001 - Netzfehler sammeln
        return {"pmcid": pmc, "status": 0, "befund": "nicht_abrufbar",
                "fehler": f"{type(fehler).__name__}: {fehler}"}

    text = inhalt.lower()
    artikel = b"<article" in text
    body = b"<body" in text
    if artikel and body:
        befund = "volltext"
    elif artikel:
        befund = "nur_abstract"
    else:
        befund = "nicht_abrufbar"
    return {
        "pmcid": pmc,
        "status": status,
        "befund": befund,
        "bytes": len(inhalt),
        "body": body,
        "tabellen": text.count(b"<table-wrap"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ja", action="store_true", help="Abruf wirklich ausfuehren")
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args(argv)

    ids = dokumente()
    print(f"Artikel: {len(ids)} | Anfragen: {len(ids)} | Pause {PAUSE}s "
          f"(rund {len(ids) * PAUSE / 60:.1f} Minuten, ohne API-Key)")
    print(f"Endpunkt: {EFETCH.format(id='<PMC-Nummer>')}")
    if not args.ja:
        print("\nTrockenlauf. Erster und letzter geplanter Abruf:")
        for pmc in (ids[0], ids[-1]):
            print(f"  {EFETCH.format(id=pmc.removeprefix('PMC'))}")
        print("\nMit --ja ausfuehren. Es werden keine Artikeltexte gespeichert.")
        return 0

    ergebnisse = []
    for i, pmc in enumerate(ids, 1):
        ergebnisse.append(hole(pmc, args.timeout))
        if i % 20 == 0 or i == len(ids):
            print(f"  {i}/{len(ids)}")
        time.sleep(PAUSE)

    zaehler: dict[str, int] = {}
    for e in ergebnisse:
        zaehler[e["befund"]] = zaehler.get(e["befund"], 0) + 1
    mit_tabellen = sum(1 for e in ergebnisse if e.get("tabellen"))
    bericht = {
        "stand": "2026-11-21",
        "frage": "Sind die Volltexte der 120 Yun-Artikel beschaffbar?",
        "endpunkt": EFETCH.format(id="<PMC-Nummer>"),
        "artikel": len(ids),
        "befunde": zaehler,
        "mit_tabellen": mit_tabellen,
        "bytes_summe": sum(e.get("bytes", 0) for e in ergebnisse),
        "hinweis": "Es wurden keine Artikeltexte gespeichert, nur Status und Merkmale.",
        "ergebnisse": ergebnisse,
    }
    ZIEL.write_text(json.dumps(bericht, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")

    print(f"\nVolltext: {zaehler.get('volltext', 0)} | nur Abstract: "
          f"{zaehler.get('nur_abstract', 0)} | nicht abrufbar: {zaehler.get('nicht_abrufbar', 0)}")
    print(f"davon mit Tabellen: {mit_tabellen}")
    print(f"geschrieben: {ZIEL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
