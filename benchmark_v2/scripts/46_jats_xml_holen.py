"""Schritt 46: JATS-Volltexte der Benchmark-Studien lokal cachen.

Die Tabellenanalyse braucht die XML-Bodies, nicht nur die Zahl der
`<table-wrap>`; Schritt 42 hat nur gezaehlt und nichts gespeichert. Dieses
Skript holt je Studie genau einen Body von Europe PMC (`fullTextXML`,
oeffentlich, ohne Schluessel, ohne Modellaufruf), legt ihn unter
`benchmark_v2/sources/jats_xml/<PMCID>.xml` ab und schreibt einen Manifest-
Eintrag mit Status, Bytes und SHA-256.

Vorhandene Dateien werden nicht erneut geladen (`--neu` erzwingt es). Der Cache
ist in `.gitignore` eingetragen: die Volltexte haben artikelabhaengige Lizenzen,
versioniert werden nur Manifest und Ableitungen.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "sources" / "jats_xml"
MANIFEST = ROOT / "sources" / "jats_xml_manifest.json"
AUDIT = ROOT / "audits" / "goldluecken_20261205"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"


def kandidaten() -> list[str]:
    """PMCIDs mit abrufbarem XML laut Schritt 42 (Klasse `xml_mit_tabellen`)."""
    pfad = AUDIT / "xml_verfuegbarkeit.json"
    if not pfad.exists():
        raise SystemExit(f"fehlt: {pfad} (zuerst Schritt 42 laufen lassen)")
    bericht = json.loads(pfad.read_text(encoding="utf-8"))
    return sorted(
        d["pmcid"] for d in bericht["details"]
        if d.get("klasse") == "xml_mit_tabellen" and d.get("xml_status") == 200
    )


def hole(pmcid: str, timeout: float = 60.0, versuche: int = 2) -> tuple[int, bytes]:
    letzter = (0, b"")
    for i in range(versuche):
        try:
            with urllib.request.urlopen(f"{EPMC}/{pmcid}/fullTextXML", timeout=timeout) as antwort:
                return antwort.status, antwort.read()
        except urllib.error.HTTPError as fehler:
            return fehler.code, b""
        except Exception:  # noqa: BLE001 - Netzfehler werden als Status 0 gefuehrt
            letzter = (0, b"")
            if i + 1 < versuche:
                time.sleep(2.0)
    return letzter


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--neu", action="store_true", help="vorhandene Dateien erneut laden")
    parser.add_argument("--pause", type=float, default=1.0)
    args = parser.parse_args()

    CACHE.mkdir(parents=True, exist_ok=True)
    ziele = kandidaten()
    eintraege: list[dict] = []
    neu_geladen = 0
    for i, pmcid in enumerate(ziele, 1):
        pfad = CACHE / f"{pmcid}.xml"
        if pfad.exists() and not args.neu:
            roh = pfad.read_bytes()
            eintraege.append({"pmcid": pmcid, "status": 200, "bytes": len(roh),
                              "sha256": hashlib.sha256(roh).hexdigest(), "quelle": "cache"})
            print(f"{i:2d}/{len(ziele)} {pmcid} aus Cache ({len(roh)} Bytes)", flush=True)
            continue
        status, roh = hole(pmcid)
        if status == 200 and roh:
            pfad.write_bytes(roh)
            neu_geladen += 1
        eintraege.append({"pmcid": pmcid, "status": status, "bytes": len(roh),
                          "sha256": hashlib.sha256(roh).hexdigest() if roh else "",
                          "quelle": "europepmc"})
        print(f"{i:2d}/{len(ziele)} {pmcid} -> HTTP {status}, {len(roh)} Bytes", flush=True)
        time.sleep(args.pause)

    manifest = {
        "endpunkt": f"{EPMC}/<PMCID>/fullTextXML",
        "studien": len(eintraege),
        "ok": sum(1 for e in eintraege if e["status"] == 200 and e["bytes"]),
        "neu_geladen": neu_geladen,
        "bytes": sum(e["bytes"] for e in eintraege),
        "details": eintraege,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{manifest['ok']}/{manifest['studien']} XML im Cache, {manifest['bytes']} Bytes, "
          f"{neu_geladen} neu geladen")
    return 0 if manifest["ok"] == manifest["studien"] else 5


if __name__ == "__main__":
    raise SystemExit(main())
