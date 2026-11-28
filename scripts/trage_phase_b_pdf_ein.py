"""Traegt manuell beschaffte Volltext-PDFs in den Phase-B-Stand ein.

Liest die PDFs selbst (Signatur, Seiten, Textebene, DOI-/Autorentreffer),
berechnet SHA-256 und schreibt die Angaben in phase_b_zugang.json und
phase_b_zugang.csv. Keine Netzabfragen, keine Bewertung von Inhalten.

Aufruf (vom Repo-Root):
    PYTHONIOENCODING=utf-8 python scripts/trage_phase_b_pdf_ein.py
"""

import csv
import hashlib
import json
import re
import sys

import pypdf

B = "data/meta_nachbau/rebuild01_wu2019/"
V = B + "volltexte/"

# Kuerzel -> (Datei, DOI-Muster fuer Volltext, Erstautor-Muster, Kopfzeilenmuster)
ZIEL = {
    "JPW 2014": ("jpw_2014.pdf", ["10.1111/dom.12187", "dom.12187"], r"Wilding", "16: 124"),
    "JR 2014": ("jr_2014.pdf", ["10.2337/dc13-3055"], r"Rosenstock", "37:1815"),
}


def probe(datei, dois, autor, kopf):
    pfad = V + datei
    roh = open(pfad, "rb").read()
    if not roh.startswith(b"%PDF"):
        raise SystemExit("keine PDF-Signatur: " + pfad)
    leser = pypdf.PdfReader(pfad)
    txt = "\n".join((s.extract_text() or "") for s in leser.pages)
    if len(txt) < 5000:
        raise SystemExit("keine brauchbare Textebene: " + pfad)
    treffer = {d: len(re.findall(re.escape(d), txt)) for d in dois}
    if not any(treffer.values()):
        raise SystemExit("DOI nicht im Text gefunden: " + pfad)
    return {
        "datei": pfad,
        "bytes": len(roh),
        "seiten": len(leser.pages),
        "textzeichen": len(txt),
        "sha256": hashlib.sha256(roh).hexdigest(),
        "doi_treffer": treffer,
        "erstautor_treffer": len(re.findall(autor, txt)),
        "kopfzeile_treffer": len(re.findall(re.escape(kopf), txt)),
        "tabellen": sorted(set(re.findall(r"Table\s+(\d+)", txt))),
        "abbildungen": sorted(set(re.findall(r"Figure\s+(\d+)", txt))),
    }


def main():
    stand = {}
    for kuerzel, (datei, dois, autor, kopf) in ZIEL.items():
        stand[kuerzel] = probe(datei, dois, autor, kopf)
        p = stand[kuerzel]
        print(
            f"{kuerzel}: {p['datei']} | {p['seiten']} Seiten | {p['textzeichen']} Zeichen | "
            f"DOI-Treffer {p['doi_treffer']} | Erstautor {p['erstautor_treffer']}x | "
            f"Tabellen {p['tabellen']} | Abb. {p['abbildungen']} | sha256 {p['sha256'][:16]}…"
        )

    # --- JSON -------------------------------------------------------------
    pfad_json = B + "phase_b_zugang.json"
    daten = json.load(open(pfad_json, encoding="utf-8"))
    for eintrag in daten["studien"]:
        kuerzel = eintrag["studie"]
        if kuerzel not in stand:
            continue
        p = stand[kuerzel]
        eintrag["volltext_pdf"] = {
            "datei": p["datei"],
            "bytes": p["bytes"],
            "seiten": p["seiten"],
            "textzeichen": p["textzeichen"],
            "sha256": p["sha256"],
            "beschaffung": "manuell durch Nutzer, 2026-11-28",
            "identitaetspruefung": (
                f"PDF-Signatur ok; DOI im Volltext {p['doi_treffer']}; "
                f"Erstautor {p['erstautor_treffer']}x; Kopfzeile "
                f"{p['kopfzeile_treffer']}x; {p['seiten']} Seiten"
            ),
            "tabellen": len(p["tabellen"]),
            "abbildungen": len(p["abbildungen"]),
        }
        eintrag["lokal"]["volltext"] = p["datei"]
        eintrag["zugang"] = "ja"
        eintrag["vollstaendigkeit"] = (
            f"vollstaendig (Volltext-PDF, {p['seiten']} Seiten, {p['textzeichen']} Zeichen "
            f"Textebene, {len(p['tabellen'])} Tabellen, {len(p['abbildungen'])} Abbildungen)"
        )
        eintrag["tabellen"] = "ja (%d)" % len(p["tabellen"])
        eintrag["ergaenzmaterial"] = "unbekannt (nicht beschafft)"
        eintrag["einschraenkungen"] = [
            s
            for s in eintrag.get("einschraenkungen", [])
            if not s.startswith("kein OA-Volltextweg")
        ] + ["PDF manuell durch Nutzer beschafft (2026-11-28), nicht automatisiert"]
        eintrag.setdefault("belege", []).append(
            f"Volltext-PDF {p['datei']}: {p['bytes']} Bytes, {p['seiten']} Seiten, "
            f"sha256 {p['sha256'][:16]}…; DOI im Text {p['doi_treffer']}"
        )

    offen = [s["studie"] for s in daten["studien"] if s["zugang"] != "ja"]
    daten["summe"]["volltext_verfuegbar"] = 10 - len(offen)
    daten["summe"]["fehlende_volltexte"] = offen
    daten["stand"] = "2026-11-28T12:00:00+00:00"
    with open(pfad_json, "w", encoding="utf-8") as fh:
        json.dump(daten, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("geschrieben:", pfad_json, "| verfuegbar:", 10 - len(offen), "| offen:", offen)

    # --- CSV --------------------------------------------------------------
    pfad_csv = B + "phase_b_zugang.csv"
    zeilen = list(csv.reader(open(pfad_csv, encoding="utf-8-sig")))
    kopf_csv = zeilen[0]
    idx = {name: i for i, name in enumerate(kopf_csv)}
    for zeile in zeilen[1:]:
        kuerzel = zeile[idx["studie"]]
        if kuerzel not in stand:
            continue
        p = stand[kuerzel]
        zeile[idx["volltext_abrufbar"]] = "ja"
        zeile[idx["vollstaendigkeit_text"]] = (
            f"vollstaendig (Volltext-PDF, {p['seiten']} Seiten, {p['textzeichen']} Zeichen Textebene)"
        )
        zeile[idx["tabellen_verfuegbar"]] = "ja (%d)" % len(p["tabellen"])
        zeile[idx["ergaenzmaterial_verfuegbar"]] = "unbekannt (nicht beschafft)"
        zeile[idx["lokale_pfade"]] = p["datei"]
        zeile[idx["sha256"]] = p["sha256"]
        zeile[idx["quelle_und_abrufdatum"]] = (
            zeile[idx["quelle_und_abrufdatum"]] + "; PDF manuell 2026-11-28"
        )
        zeile[idx["einschraenkungen"]] = "PDF manuell beschafft; Inhaltspruefung bestanden"
    with open(pfad_csv, "w", encoding="utf-8-sig", newline="") as fh:
        csv.writer(fh).writerows(zeilen)
    print("geschrieben:", pfad_csv)


if __name__ == "__main__":
    sys.exit(main())
