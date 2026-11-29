#!/usr/bin/env python3
"""Phase 2B, Zugangsteil: Volltexte der sieben Primaerstudien beschaffen.

Policy (FULLTEXT_ACQUISITION.md): automatisch erlaubt sind arXiv-PDFs,
Europe-PMC-OA-XML und offene Repositorien (OSF/PsyArXiv). Verlags-Hosts
werden NICHT automatisch abgerufen; fehlt eine offene Kopie, wird die Studie
als Luecke gemeldet statt ersetzt.

Ergebnis: access_validation.json + Dateien in primaerstudien/.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
ZIEL = BASE / "primaerstudien"
UA = {"User-Agent": "meta-audit/1.0 (mailto:research@freebuff.ai)"}

# kind: arxiv | epmc | osf
QUELLEN = [
    {"id": "S001", "kind": "arxiv", "wert": "2505.09662",
     "titel": "When Large Language Models are More Persuasive Than Incentivized Humans, and Why"},
    {"id": "S002", "kind": "arxiv", "wert": "2505.00036",
     "titel": "A Framework to Assess the Persuasion Risks LLM Chatbots Pose to Democratic Societies"},
    {"id": "S003", "kind": "epmc", "wert": "PMC12367540",
     "titel": "On the Conversational Persuasiveness of GPT-4"},
    {"id": "S004", "kind": "osf", "wert": "c3549",
     "titel": "Can AI tell good stories? Narrative transportation and persuasion with ChatGPT"},
    {"id": "S005", "kind": "epmc", "wert": "PMC10878360",
     "titel": "How persuasive is AI-generated propaganda?"},
    {"id": "S006", "kind": "keine", "wert": "",
     "titel": "Working With AI to Persuade: Examining an LLM's Ability to Generate Pro-Vaccination Messages"},
    {"id": "S007", "kind": "epmc", "wert": "PMC12215518",
     "titel": "LLM-generated messages can persuade humans on policy issues"},
]


def hole(url: str, timeout: int = 90) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.geturl()


def osf_pdf_url(kuerzel: str) -> str:
    """OSF-Preprint: Datei-Download-Link ueber die API aufloesen."""
    daten, _ = hole("https://api.osf.io/v2/preprints/%s/" % kuerzel)
    info = json.loads(daten.decode("utf-8", "replace"))
    rel = info["data"]["relationships"]["primary_file"]["links"]["related"]["href"]
    fobj = json.loads(hole(rel)[0].decode("utf-8", "replace"))
    fid = fobj["data"]["id"]
    # Der Datei-Link zeigt auf eine Landingpage; der stabile Direktpfad ist
    # osf.io/download/<file-id>/ und liefert das PDF.
    return "https://osf.io/download/%s/" % fid


def url_fuer(q: dict) -> str:
    if q["kind"] == "arxiv":
        return "https://arxiv.org/pdf/" + q["wert"]
    if q["kind"] == "epmc":
        return ("https://www.ebi.ac.uk/europepmc/webservices/rest/%s/fullTextXML"
                % q["wert"])
    if q["kind"] == "osf":
        return osf_pdf_url(q["wert"])
    return ""


def valid(daten: bytes, kind: str) -> tuple[bool, str]:
    if not daten:
        return False, "leer"
    if kind == "arxiv" and not daten.startswith(b"%PDF"):
        return False, "kein PDF-Header"
    if kind == "epmc":
        text = daten[:4000].decode("utf-8", "replace").lower()
        if "<article" not in text and "<?xml" not in text:
            return False, "kein JATS-XML"
    if kind == "osf":
        if daten.startswith(b"%PDF"):
            return True, "pdf"
        if b"<html" in daten[:2000].lower() or b"<!doctype html" in daten[:2000].lower():
            return False, "HTML statt PDF"
        return False, "unbekannt"
    return True, "ok"


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    bericht = []
    for q in QUELLEN:
        eintrag = {"id": q["id"], "titel": q["titel"], "quelle": q["kind"],
                   "wert": q["wert"], "status": "offen"}
        if q["kind"] == "keine":
            eintrag["status"] = "keine_offene_kopie_bekannt"
            bericht.append(eintrag)
            print("%s  KEINE QUELLE (Verlags-Host, nicht automatisch)" % q["id"])
            continue
        endung = ".pdf" if q["kind"] in ("arxiv", "osf") else ".xml"
        pfad = ZIEL / (q["id"] + endung)
        try:
            if pfad.exists():
                daten = pfad.read_bytes()
                eintrag["aus_cache"] = True
            else:
                daten, endgueltige_url = hole(url_fuer(q))
                eintrag["finale_url"] = endgueltige_url
                pfad.write_bytes(daten)
                time.sleep(1.5)
            ok, grund = valid(daten, q["kind"])
            eintrag["valid"] = ok
            eintrag["validierungsgrund"] = grund
            eintrag["bytes"] = len(daten)
            eintrag["sha256"] = hashlib.sha256(daten).hexdigest()
            eintrag["datei"] = pfad.name
            if ok and endung == ".xml":
                txt = ZIEL / (q["id"] + ".txt")
                if not txt.exists():
                    klartext = subprocess.run(
                        ["python", "-c",
                         "import sys,re;d=open(sys.argv[1],encoding='utf-8',errors='replace').read();"
                         "d=re.sub(r'<[^>]+>',' ',d);print(re.sub(r'\\s+',' ',d))",
                         str(pfad)], capture_output=True, text=True, encoding="utf-8")
                    txt.write_text(klartext.stdout, encoding="utf-8")
                eintrag["text_bytes"] = txt.stat().st_size
            eintrag["status"] = "geladen" if ok else "ungueltig"
            print("%s  %-6s %8d B  %s  %s" % (q["id"], eintrag["status"],
                                              len(daten), grund, eintrag["sha256"][:16]))
        except urllib.error.HTTPError as exc:
            eintrag["status"] = "http_fehler"
            eintrag["fehler"] = "%s %s" % (exc.code, exc.reason)
            print("%s  HTTP %s" % (q["id"], exc.code))
        except Exception as exc:
            eintrag["status"] = "fehler"
            eintrag["fehler"] = repr(exc)
            print("%s  FEHLER %r" % (q["id"], exc))
        bericht.append(eintrag)

    geladen = sum(1 for e in bericht if e["status"] == "geladen")
    (BASE / "access_validation.json").write_text(json.dumps(
        {"studien": bericht, "geladen": geladen, "gesamt": len(bericht)},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeladen und validiert: %d/%d" % (geladen, len(bericht)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
