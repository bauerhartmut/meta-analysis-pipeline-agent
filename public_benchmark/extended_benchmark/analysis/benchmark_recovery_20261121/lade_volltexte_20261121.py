#!/usr/bin/env python3
"""Volltexte der 120 Yun-Artikel lokal ablegen (21.11.2026).

Quelle: NCBI E-utilities ``efetch.fcgi?db=pmc``. Der Prueflauf vom 21.11. hat
119 Artikel mit ``<body>`` und einen nur als Abstract ergeben.

Ablage und Recht
----------------
Die XML-Dateien gehen nach ``public_benchmark/raw_data/yun_volltexte_20261121/xml/``.
Dieses Verzeichnis traegt eine eigene ``.gitignore`` (``*`` mit Ausnahme ihrer
selbst), damit die Texte **nicht** im Repository landen: 43 der 120 Artikel
stehen unter CC BY-NC, eine Weitergabe waere dort unzulaessig.

Im Repo landet nur der Metadaten-Report ``volltexte_manifest_20261121.json``:
PMCID, Dateiname, Groesse, SHA-256, Befund, Tabellenzahl, Lizenz und Abrufdatum.
Kein Artikeltext, kein Textauszug.

Standard ist ``--dry-run``; mit ``--ja`` wird geladen. Vorhandene Dateien
werden nicht erneut geladen, sofern die Groesse passt.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/lade_volltexte_20261121.py
    .venv/bin/python .../lade_volltexte_20261121.py --ja
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent.parent
REPO = HIER.parents[3]
RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
ZIEL = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121"
MANIFEST = HIER / "volltexte_manifest_20261121.json"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={id}&rettype=xml"
AGENT = "meta-analysis-agent/1.0 (Volltextablage)"
PAUSE = 0.35
MAX_BYTES = 4_000_000
CC = re.compile(rb"creativecommons\.org/(?:licenses/([a-z-]+)/([0-9.]+)|publicdomain/zero/([0-9.]+))", re.I)
TYP = re.compile(rb'license-type="([^"]+)"', re.I)
HREF = re.compile(rb'href="([^"]+)"', re.I)


def lizenz_aus(inhalt: bytes) -> dict:
    """Lizenz aus dem JATS-<license>-Element, nur als Label."""
    start = inhalt.lower().find(b"<license")
    if start < 0:
        return {"lizenz": "nicht_angegeben", "lizenz_typ": "", "lizenz_url": ""}
    fenster = inhalt[start:start + 800]
    typ = TYP.search(fenster)
    href = HREF.search(fenster)
    cc = CC.search(inhalt)
    if cc:
        lizenz = (f"CC {cc.group(1).decode().upper()} {cc.group(2).decode()}"
                  if cc.group(1) else f"CC0 {cc.group(3).decode()}")
    else:
        lizenz = "sonstige"
    return {
        "lizenz": lizenz,
        "lizenz_typ": typ.group(1).decode(errors="replace") if typ else "",
        "lizenz_url": href.group(1).decode(errors="replace")[:120] if href else "",
    }


def dokumente() -> list[str]:
    zeilen = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    return sorted({str(z["document"]["id"]) for z in zeilen})


def hole(pmc: str, timeout: float) -> tuple[int, bytes, str]:
    nummer = pmc.removeprefix("PMC")
    anfrage = urllib.request.Request(EFETCH.format(id=nummer), headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            return antwort.status, antwort.read(MAX_BYTES), ""
    except urllib.error.HTTPError as fehler:
        return fehler.code, b"", f"HTTP {fehler.code}"
    except Exception as fehler:  # noqa: BLE001 - Netzfehler sammeln
        return 0, b"", f"{type(fehler).__name__}: {fehler}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ja", action="store_true", help="wirklich laden")
    parser.add_argument("--timeout", type=float, default=60.0)
    args = parser.parse_args(argv)

    ids = dokumente()
    xml_dir = ZIEL / "xml"
    print(f"Artikel: {len(ids)} | Ziel: {xml_dir} | Pause {PAUSE}s")
    if not args.ja:
        print("\nTrockenlauf. Mit --ja laden. Beispiel-URL:")
        print("  " + EFETCH.format(id=ids[0].removeprefix("PMC")))
        return 0

    xml_dir.mkdir(parents=True, exist_ok=True)
    (ZIEL / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8", newline="\n")

    heute = date.today().isoformat()
    eintraege = []
    neu = vorhanden = fehlgeschlagen = 0
    for i, pmc in enumerate(ids, 1):
        ziel = xml_dir / f"{pmc}.xml"
        if ziel.exists() and ziel.stat().st_size > 2000:
            inhalt = ziel.read_bytes()
            vorhanden += 1
            befund = "volltext" if b"<body" in inhalt.lower() else "nur_abstract"
            eintraege.append({
                "pmcid": pmc, "datei": str(ziel.relative_to(REPO)), "bytes": len(inhalt),
                "sha256": hashlib.sha256(inhalt).hexdigest(), "befund": befund,
                "tabellen": inhalt.lower().count(b"<table-wrap"),
                **lizenz_aus(inhalt), "status": "vorhanden", "abgerufen_am": heute,
                "url": EFETCH.format(id=pmc.removeprefix("PMC")),
            })
            continue

        status, inhalt, fehler = hole(pmc, args.timeout)
        if status == 200 and b"<article" in inhalt.lower():
            ziel.write_bytes(inhalt)
            befund = "volltext" if b"<body" in inhalt.lower() else "nur_abstract"
            eintraege.append({
                "pmcid": pmc, "datei": str(ziel.relative_to(REPO)), "bytes": len(inhalt),
                "sha256": hashlib.sha256(inhalt).hexdigest(), "befund": befund,
                "tabellen": inhalt.lower().count(b"<table-wrap"),
                **lizenz_aus(inhalt), "status": "geladen", "abgerufen_am": heute,
                "url": EFETCH.format(id=pmc.removeprefix("PMC")),
            })
            neu += 1
        else:
            fehlgeschlagen += 1
            eintraege.append({
                "pmcid": pmc, "status": "fehlgeschlagen", "fehler": fehler or f"HTTP {status}",
                "abgerufen_am": heute, "url": EFETCH.format(id=pmc.removeprefix("PMC")),
            })
        if i % 20 == 0 or i == len(ids):
            print(f"  {i}/{len(ids)} (neu {neu}, vorhanden {vorhanden}, Fehler {fehlgeschlagen})")
        time.sleep(PAUSE)

    def gruppe(schluessel: str) -> dict[str, int]:
        aus: dict[str, int] = {}
        for e in eintraege:
            if e.get("status") == "fehlgeschlagen":
                continue
            wert = e.get(schluessel) or "unbekannt"
            aus[wert] = aus.get(wert, 0) + 1
        return dict(sorted(aus.items(), key=lambda x: -x[1]))

    bericht = {
        "stand": heute,
        "quelle": "NCBI E-utilities efetch.fcgi?db=pmc",
        "artikel": len(ids),
        "neu_geladen": neu,
        "bereits_vorhanden": vorhanden,
        "fehlgeschlagen": fehlgeschlagen,
        "bytes_summe": sum(e.get("bytes", 0) for e in eintraege),
        "befunde": gruppe("befund"),
        "lizenzen": gruppe("lizenz"),
        "mit_tabellen": sum(1 for e in eintraege if e.get("tabellen")),
        "ablage": str(xml_dir.relative_to(REPO)),
        "hinweis": "Texte liegen in einem gitignorierten Verzeichnis; 43 Artikel sind CC BY-NC, "
                   "eine Weitergabe im Repository waere unzulaessig.",
        "eintraege": eintraege,
    }
    MANIFEST.write_text(json.dumps(bericht, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")

    print(f"\nneu {neu} | vorhanden {vorhanden} | Fehler {fehlgeschlagen}")
    print(f"Befunde: {bericht['befunde']}")
    print(f"Lizenzen: {bericht['lizenzen']}")
    print(f"Bytes gesamt: {bericht['bytes_summe']:,} | mit Tabellen: {bericht['mit_tabellen']}")
    print(f"Manifest: {MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
