"""Identitaetspruefung der manuell beschafften Volltexte fuer META-REBUILD-01.

Warum: Die vier in Phase B offenen Studien (JPW 2014, JR 2014, BN 2015,
EA 2016) wurden manuell geladen, tragen aber die Dateinamen der Verlags-
oder Browser-Downloads. Der Dateiname belegt nichts. Geprueft wird deshalb
am Inhalt: PDF-Signatur, Seitenzahl, Textschicht, DOI, Titelbegriffe,
Erstautor und Jahr.

Rein offline: liest nur die PDFs in ``volltexte/``, kein Netz, keine
Extraktion von Ergebnissen, keine Bewertung von Zahlen.

Aufruf:
    python scripts/pruefe_beschaffte_volltexte.py [--ordner <pfad>]

Schreibt ``beschaffung_pruefung.json`` neben die Liste im Fallordner.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALL = ROOT / "data" / "meta_nachbau" / "rebuild01_wu2019"
VOLLTEXTE = FALL / "volltexte"
AUSGABE = FALL / "beschaffung_pruefung.json"

# Erwartete Studien: Zuordnung ausschliesslich ueber den Inhalt.
ERWARTET = [
    {
        "studie": "JPW 2014",
        "datei": "jpw_2014.pdf",
        "doi": "10.1111/dom.12187",
        "erstautor": "Wilding",
        "jahr": "2014",
        "journal": "Diabetes Obes Metab",
        "seiten": ("124", "136"),
        "titeltoken": ["dapagliflozin", "high doses of insulin", "over 2 years"],
    },
    {
        "studie": "JR 2014",
        "datei": "jr_2014.pdf",
        "doi": "10.2337/dc13-3055",
        "erstautor": "Rosenstock",
        "jahr": "2014",
        "journal": "Diabetes Care",
        "seiten": ("1815", "1823"),
        "titeltoken": ["empagliflozin", "multiple daily injections", "titrated"],
    },
    {
        "studie": "BN 2015",
        "datei": "bn_2015.pdf",
        "doi": "10.2337/dc14-1237",
        "erstautor": "Neal",
        "jahr": "2015",
        "journal": "Diabetes Care",
        "seiten": ("403", "411"),
        "titeltoken": ["canagliflozin", "conjunction with insulin"],
    },
    {
        "studie": "EA 2016",
        "datei": "ea_2016.pdf",
        "doi": "10.1111/dom.12853",
        "erstautor": "Araki",
        "jahr": "2017",          # Publikationsjahr; Kuerzeljahr der Metaanalyse: 2016
        "journal": "Diabetes Obes Metab",
        "seiten": ("562", "570"),
        "titeltoken": ["dapagliflozin", "daisy", "add-on to insulin"],
    },
]


# Bereits in Phase B archiviert; im Ordner erwartet und keine Fehlmeldung.
BEKANNT = {"ks_2016.pdf"}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def pdf_text(path: Path, max_seiten: int = 3) -> tuple[str, int, str]:
    """Text der ersten Seiten, Seitenzahl, Fehler. Kein Netz, kein OCR."""
    try:
        from pypdf import PdfReader
    except Exception as e:  # noqa: BLE001
        return "", 0, "pypdf nicht verfuegbar: " + str(e)
    try:
        reader = PdfReader(str(path))
        seiten = len(reader.pages)
    except Exception as e:  # noqa: BLE001
        return "", 0, "PDF nicht lesbar: " + str(e)
    teile = []
    for i in range(min(max_seiten, seiten)):
        try:
            teile.append(reader.pages[i].extract_text() or "")
        except Exception as e:  # noqa: BLE001
            teile.append("")
    return "\n".join(teile), seiten, ""


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").lower()


def pruefe(datei: Path) -> dict:
    roh_kopf = datei.read_bytes()[:5]
    text, seiten, fehler = pdf_text(datei)
    flach = norm(text)
    zeichen = len((text or "").strip())

    treffer = []
    for erwartung in ERWARTET:
        punkte = 0
        belege = []
        if erwartung["doi"].lower() in flach.replace("-", "-"):
            punkte += 4
            belege.append("DOI im Text")
        for token in erwartung["titeltoken"]:
            if token in flach:
                punkte += 2
                belege.append("Titelbegriff: " + token)
        if erwartung["erstautor"].lower() in flach:
            punkte += 2
            belege.append("Erstautor: " + erwartung["erstautor"])
        if erwartung["journal"].lower() in flach:
            punkte += 1
            belege.append("Journal: " + erwartung["journal"])
        if erwartung["jahr"] in flach:
            punkte += 1
            belege.append("Jahr: " + erwartung["jahr"])
        if all(s in flach for s in erwartung["seiten"]):
            punkte += 1
            belege.append("Seiten: " + "-".join(erwartung["seiten"]))
        treffer.append({"studie": erwartung["studie"], "punkte": punkte,
                        "belege": belege})

    treffer.sort(key=lambda t: t["punkte"], reverse=True)
    best = treffer[0] if treffer else {"studie": "", "punkte": 0}
    return {
        "datei": str(datei.relative_to(ROOT)).replace("\\", "/"),
        "name": datei.name,
        "bytes": datei.stat().st_size,
        "sha256": sha256_of(datei),
        "pdf_signatur": roh_kopf.startswith(b"%PDF"),
        "seiten": seiten,
        "textzeichen_seite1_3": zeichen,
        "textschicht": zeichen > 500,
        "lesefehler": fehler,
        "bester_treffer": best["studie"] if best["punkte"] >= 6 else "",
        "punkte": best["punkte"],
        "kandidaten": treffer,
        "textauszug": re.sub(r"\s+", " ", (text or ""))[:400],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ordner", default=str(VOLLTEXTE))
    ap.add_argument("--ausgabe", default=str(AUSGABE),
                    help="Protokolldatei; Standard ist beschaffung_pruefung.json")
    args = ap.parse_args(argv)
    ordner = Path(args.ordner)
    if not ordner.is_absolute():
        ordner = ROOT / ordner
    ausgabe = Path(args.ausgabe)
    if not ausgabe.is_absolute():
        ausgabe = ROOT / ausgabe

    dateien = [p for p in sorted(ordner.glob("*.pdf")) if p.is_file()]
    befunde = [pruefe(p) for p in dateien]

    print("Ordner: " + str(ordner))
    for b in befunde:
        print("- " + b["name"])
        print("    Bytes " + str(b["bytes"]) + " | Seiten " + str(b["seiten"])
              + " | Textzeichen " + str(b["textzeichen_seite1_3"])
              + " | Treffer: " + (b["bester_treffer"] or "keiner")
              + " (" + str(b["punkte"]) + " Punkte)")
        if not b["pdf_signatur"]:
            print("    WARNUNG: keine PDF-Signatur")
        if not b["textschicht"]:
            print("    WARNUNG: keine belastbare Textschicht")
        if b["lesefehler"]:
            print("    Hinweis: " + b["lesefehler"])

    zuordnung = {}
    for b in befunde:
        if b["bester_treffer"] and b["bester_treffer"] not in zuordnung:
            zuordnung[b["bester_treffer"]] = b["name"]
    offen = [e["studie"] for e in ERWARTET if e["studie"] not in zuordnung]
    fremd = [b["name"] for b in befunde
             if not b["bester_treffer"] and b["name"] not in BEKANNT]

    print("\nZuordnung:")
    for studie, name in zuordnung.items():
        ziel = next(e["datei"] for e in ERWARTET if e["studie"] == studie)
        print("  " + studie + ": " + name + "  ->  " + ziel)
    if offen:
        print("  noch offen: " + ", ".join(offen))
    if fremd:
        print("  nicht zuordenbar: " + ", ".join(fremd))

    ausgabe.write_text(json.dumps({
        "stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ordner": str(ordner.relative_to(ROOT)).replace("\\", "/"),
        "erwartet": [{"studie": e["studie"], "datei": e["datei"]} for e in ERWARTET],
        "befunde": befunde,
        "zuordnung": zuordnung,
        "offen": offen,
        "nicht_zuordenbar": fremd,
        "hinweis": "Zuordnung nur ueber PDF-Inhalt (DOI, Titelbegriffe, "
                   "Erstautor, Jahr, Seiten); der Dateiname zaehlt nicht.",
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nProtokoll: " + str(ausgabe.relative_to(ROOT)).replace("\\", "/"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
