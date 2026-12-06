"""Schritt 42: JATS-XML-Verfuegbarkeit der Benchmark-Studien pruefen (Teil C).

Read-only, keine Modellaufrufe, kein GLM-Kontingent. Fragt fuer jede Studie
(PMCID aus der Snapshot-Buchhaltung) Europe PMC und das PMC-OA-Service ab und
ordnet sie einer von vier Verfuegbarkeitsklassen zu:

    xml_mit_tabellen   JATS-XML abrufbar und enthaelt mindestens ein <table-wrap>
    xml_ohne_tabellen  JATS-XML abrufbar, aber ohne Tabellen
    nur_abstract       in Europe PMC gefuehrt, kein Volltext-XML abrufbar
    nur_pdf            PDF laut Metadaten vorhanden, kein Volltext-XML
    kein_zugang        weder Volltext-XML noch PDF

Grenze: „abrufbar“ heisst HTTP 200 auf den Volltext-Endpunkt, nicht dass die
Tabellen vollstaendig oder korrekt ausgezeichnet sind. Die Zahl der
`<table-wrap>` ist ein Zaehlwert, keine Qualitaetsaussage.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
OA = "https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id="


def read_jsonl(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def hole(url: str, timeout: int = 45, versuche: int = 2) -> tuple[int, bytes]:
    """HTTP GET mit zwei Versuchen; Status 0 bedeutet Netz-/URL-Fehler."""
    letzter = (0, b"")
    for i in range(versuche):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as antwort:
                return antwort.status, antwort.read()
        except urllib.error.HTTPError as fehler:
            return fehler.code, b""
        except Exception:  # noqa: BLE001 - Netzfehler werden als Status 0 gefuehrt
            letzter = (0, b"")
            if i + 1 < versuche:
                time.sleep(1.5)
    return letzter


def metadaten(pmcid: str) -> dict:
    frage = urllib.parse.urlencode(
        {"query": f"PMCID:{pmcid}", "format": "json", "resultType": "core", "pageSize": 1}
    )
    status, roh = hole(f"{EPMC}/search?{frage}")
    out = {
        "epmc_status": status, "epmc_treffer": 0, "is_open_access": None,
        "in_epmc": None, "has_pdf": None, "journal": None, "jahr": None, "doi": None,
    }
    if status != 200 or not roh:
        return out
    try:
        daten = json.loads(roh.decode("utf-8", "ignore"))
    except json.JSONDecodeError:
        return out
    treffer = (daten.get("resultList") or {}).get("result") or []
    out["epmc_treffer"] = len(treffer)
    if treffer:
        t = treffer[0]
        out["is_open_access"] = t.get("isOpenAccess")
        out["in_epmc"] = t.get("inEPMC")
        out["has_pdf"] = t.get("hasPDF")
        out["journal"] = (t.get("journalInfo") or {}).get("journal", {}).get("title")
        out["jahr"] = t.get("pubYear")
        out["doi"] = t.get("doi")
    return out


def volltext(pmcid: str) -> dict:
    status, roh = hole(f"{EPMC}/{pmcid}/fullTextXML")
    text = roh.decode("utf-8", "ignore") if status == 200 else ""
    return {
        "xml_status": status,
        "xml_bytes": len(roh),
        "table_wrap": len(re.findall(r"<table-wrap\b", text)),
        "tabellen": len(re.findall(r"<table\b", text)),
    }


def oa_service(pmcid: str) -> dict:
    status, roh = hole(f"{OA}{pmcid}")
    text = roh.decode("utf-8", "ignore") if status == 200 else ""
    return {
        "oa_status": status,
        "oa_format": "pdf" if "format=\"pdf\"" in text else (
            "tgz" if "format=\"tgz\"" in text else ("error" if "error" in text.lower() else None)
        ),
    }


def klasse(m: dict, v: dict) -> str:
    if v.get("xml_status") == 200:
        return "xml_mit_tabellen" if v.get("table_wrap", 0) > 0 else "xml_ohne_tabellen"
    if m.get("has_pdf") == "Y":
        return "nur_pdf"
    if m.get("in_epmc") == "Y" or m.get("epmc_treffer"):
        return "nur_abstract"
    return "kein_zugang"


def pruefe_studien(studien: dict[str, dict], pause: float) -> list[dict]:
    ergebnisse = []
    for i, pmcid in enumerate(sorted(studien), 1):
        m = metadaten(pmcid)
        v = volltext(pmcid)
        o = oa_service(pmcid)
        eintrag = {**studien[pmcid], **m, **v, **o}
        eintrag["klasse"] = klasse(m, v)
        ergebnisse.append(eintrag)
        print(
            f"{i:2d}/{len(studien)} {pmcid} -> {eintrag['klasse']} "
            f"(xml {v['xml_status']}, table-wrap {v['table_wrap']}, OA {m['is_open_access']})",
            flush=True,
        )
        time.sleep(pause)
    return ergebnisse


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--pause", type=float, default=0.4)
    parser.add_argument("--out-dir", default=str(ROOT / "audits" / "goldluecken_20261205"))
    parser.add_argument("--aus-json", default="",
                        help="Bericht aus vorhandenem JSON neu schreiben, ohne Netzzugriff")
    args = parser.parse_args()

    records = read_jsonl(ROOT / "snapshots" / args.snapshot_id / "records.jsonl")
    v8_ids = {
        r["record_id"]
        for r in read_jsonl(ROOT / "experiments" / "v8" / "records_95.jsonl")
    }
    studien: dict[str, dict] = {}
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if not pmcid.startswith("PMC"):
            continue
        s = studien.setdefault(pmcid, {"pmcid": pmcid, "records": 0, "records_v8": 0})
        s["records"] += 1
        if rec["record_id"] in v8_ids:
            s["records_v8"] += 1

    if args.aus_json:
        ergebnisse = json.loads(Path(args.aus_json).read_text(encoding="utf-8"))["details"]
    else:
        ergebnisse = pruefe_studien(studien, args.pause)

    zaehler = Counter(e["klasse"] for e in ergebnisse)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    bericht = {
        "snapshot_id": args.snapshot_id,
        "studien": len(ergebnisse),
        "studien_mit_v8_records": sum(1 for e in ergebnisse if e["records_v8"]),
        "klassen": dict(zaehler),
        "v8_records": sum(e["records_v8"] for e in ergebnisse),
        "v8_records_mit_xml": sum(
            e["records_v8"] for e in ergebnisse if e["klasse"] in ("xml_mit_tabellen", "xml_ohne_tabellen")
        ),
        "epmc_erreichbar": sum(1 for e in ergebnisse if e["epmc_status"] == 200),
        "details": ergebnisse,
    }
    (out / "xml_verfuegbarkeit.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    md = [
        "# Teil C — JATS-XML-Verfuegbarkeit der Benchmark-Studien",
        "",
        f"Snapshot `{args.snapshot_id}`: {len(ergebnisse)} Studien mit PMCID, davon "
        f"{bericht['studien_mit_v8_records']} mit Records im v7/v8-Arm.",
        "Quellen: Europe PMC REST (`search`, `fullTextXML`) und PMC-OA-Service. "
        "Read-only, keine Modellaufrufe.",
        "",
        f"Fuer die beiden Prompt-Arme zaehlen die {bericht['studien_mit_v8_records']} Studien mit "
        f"v8-Records; {bericht['v8_records_mit_xml']} der {bericht['v8_records']} v8-Records "
        f"liegen in einer Studie mit abrufbarem XML.",
        "",
        "## Klassen",
        "",
        "| Klasse | Studien | Bedeutung |",
        "| --- | ---: | --- |",
        f"| `xml_mit_tabellen` | {zaehler.get('xml_mit_tabellen', 0)} | Volltext-XML abrufbar, enthaelt `<table-wrap>` |",
        f"| `xml_ohne_tabellen` | {zaehler.get('xml_ohne_tabellen', 0)} | Volltext-XML abrufbar, ohne Tabellen |",
        f"| `nur_abstract` | {zaehler.get('nur_abstract', 0)} | in Europe PMC gefuehrt, kein Volltext-XML |",
        f"| `nur_pdf` | {zaehler.get('nur_pdf', 0)} | PDF vorhanden, kein Volltext-XML |",
        f"| `kein_zugang` | {zaehler.get('kein_zugang', 0)} | weder XML noch PDF |",
        "",
        "## Je Studie",
        "",
        "| PMCID | Records (v8) | Klasse | XML-Status | table-wrap | OA | hasPDF | NCBI-OA |",
        "| --- | ---: | --- | ---: | ---: | --- | --- | --- |",
    ]
    for e in ergebnisse:
        md.append(
            f"| `{e['pmcid']}` | {e['records']} ({e['records_v8']}) | {e['klasse']} "
            f"| {e['xml_status']} | {e['table_wrap']} | {e['is_open_access'] or '-'} "
            f"| {e['has_pdf'] or '-'} | {e['oa_format'] or e['oa_status']} |"
        )
    md += [
        "",
        "## Grenzen",
        "",
        "- HTTP 200 auf `fullTextXML` belegt abrufbaren JATS-Volltext, nicht die",
        "  Vollstaendigkeit oder korrekte Auszeichnung der Tabellen.",
        "- `<table-wrap>` zaehlt Tabellenobjekte; Supplement-Tabellen fehlen haeufig.",
        "- `nur_abstract` heisst: Europe PMC hat den Datensatz, aber keinen Volltext.",
        "  Ein Abruf ueber Verlagslizenzen ist damit nicht ausgeschlossen.",
        "- Die Spalte `NCBI-OA` ist fuer alle Zeilen 404: der Endpunkt",
        "  `pmc/utils/oa/oa.fcgi` antwortet von diesem Rechner aus nicht. Das ist ein",
        "  Hinweis auf die Abfrage, **nicht** auf fehlende OA-Pakete.",
        "- `nur_pdf` beruht auf `hasPDF = Y` in den Metadaten; ob das PDF abrufbar ist,",
        "  wurde nicht geprueft.",
        "- Keine Aussage darueber, ob der Produkt-Agent die Volltexte bereits aufloest.",
        "",
    ]
    (out / "xml_verfuegbarkeit.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("Klassen:", dict(zaehler))
    print(f"geschrieben: {out / 'xml_verfuegbarkeit.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
