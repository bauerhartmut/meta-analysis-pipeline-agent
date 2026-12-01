#!/usr/bin/env python3
"""Phase 21: Gold-Referenz v4 mit belegten Fundstellen.

Kein Modellaufruf. v3 bleibt unveraendert; v4 ist eine neue Datei mit
Status je Effektzeile und den drei getrennten Qualitaetsdimensionen:

  A  Extraction Accuracy          - steht der gelesene Wert woertlich in der Quelle?
  B  Source Attribution Accuracy  - Tabelle, Kontrast, Zeile, Spalte richtig?
  C  Statistical Interpretation   - Statistikktyp, Einheit, Ableitung richtig?
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "data" / "meta_nachbau"
P20 = BASIS / "phase20_definition"
P19 = BASIS / "phase19_vision_struktur"
QUELLEN = BASIS / "arxiv_2512.01431" / "primaerstudien"
ZIEL = BASIS / "phase21_gold_v4"

KOMPONENTEN = ["studie", "tabelle", "endpunkt", "zeitpunkt", "kontrast", "zeile", "spalte"]
B, U = "belegt", "unbestimmt"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\u2212", "-")).strip()


def pdf_seite(pdf: Path, nadeln: list[str]) -> int | None:
    """Erste Seite, auf der alle Nadeln stehen. None, wenn PDF fehlt."""
    if not pdf.exists():
        return None
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return None
    doc = pdfium.PdfDocument(str(pdf))
    for i in range(len(doc)):
        t = norm(doc[i].get_textpage().get_text_range())
        if all(n in t for n in nadeln):
            return i + 1
    return None


def quelle(studie: str) -> tuple[Path, Path]:
    return QUELLEN / f"{studie}.txt", QUELLEN / f"{studie}.pdf"


# --- Befunde dieser Phase, jeder mit Zitat aus dem Textlayer -----------------
# S003: relative Odds-Zunahme im Fliesstext; die Tabelle mit den Koeffizienten
# ist Supplementary Table 4 und liegt nicht im Bestand.
S003_BELEG = {
    "S003/R001": dict(
        kontrast="Human-AI (personalized) vs. Human-Human",
        zitat="odds of greater agreement ... is +81.2% (95% confidence interval (CI) "
              "[+26.0%, +160.7%], P < 0.01) higher in the Human-AI (personalized) condition",
        tabelle="Supplementary Table 4 (zitiert als 'Full numerical results', nicht im Bestand)",
        wert_abgeleitet="odds_ratio = 1 + 0.812 = 1.812; im Text steht die relative "
                        "Odds-Zunahme, kein Odds Ratio",
    ),
    "S003/R002": dict(
        kontrast="Human-AI vs. Human-Human",
        zitat="For the Human-AI (+21.9%, 95% CI [-16.2%, +77.3%], P = 0.30) ... "
              "there is insufficient evidence to conclude a difference",
        tabelle="Supplementary Table 4 (zitiert, nicht im Bestand)",
        wert_abgeleitet="odds_ratio = 1 + 0.219 = 1.219; relatives Mass, kein Odds Ratio",
    ),
}

S007_BELEG = {
    "S007/R001": dict(
        zeile="Studie 1 (Smoking Ban), Kontrast LLM vs. Human",
        zitat="Study 1: t(892) = 0.27, p = 0.787, b = 0.26, 95% CI = [-1.60, 2.12], "
              "Bayes Factor (BF01) = 24.57",
        tabelle="Supplementary Table 1a (zitiert, nicht im Bestand)",
        spalte="b (unstandardisierter Regressionskoeffizient)",
        wert_abgeleitet="SE_diff = (2.12 - (-1.60)) / 3.92 = 0.949 -> 0.95; "
                        "die Quelle druckt kein SE, nur das 95%-CI",
    ),
    "S007/R002": dict(
        zeile="Studie 2 (Assault Weapons Ban), Kontrast LLM vs. Human",
        zitat="Study 2: t(1501) = -0.84, p = 0.403, b = -0.52, 95% CI = [-1.74, 0.70], "
              "BF01 = 22.74",
        tabelle="Supplementary Table 2a (zitiert, nicht im Bestand)",
        spalte="b (unstandardisierter Regressionskoeffizient)",
        wert_abgeleitet="SE_diff = (0.70 - (-1.74)) / 3.92 = 0.622 -> 0.62; aus dem CI",
    ),
}


def komponente(wert, fundstelle=None, grund=None, seite=None, element=None) -> dict:
    if wert is None:
        return {"wert": None, "status": U, "grund": grund}
    return {"wert": wert, "status": B, "fundstelle": fundstelle,
            "pdf_seite": seite, "element_id": element}


def baue_effekte(defs: dict, schema: dict) -> dict:
    out = {}
    for ident, d in defs.items():
        studie = ident.split("/")[0]
        txt, pdf = quelle(studie)
        hat_pdf = pdf.exists()
        e = {k: dict(d[k]) for k in KOMPONENTEN}

        if ident in S003_BELEG:
            b = S003_BELEG[ident]
            e["tabelle"] = komponente(b["tabelle"], "S003.txt: Sec4 (Results), "
                                      "Absatz 'Aggregate results'",
                                      seite=None, element="Sec4")
            e["kontrast"] = komponente(b["kontrast"], "S003.txt: Sec4", element="Sec4")
            e["zeile"] = komponente(b["zeile"] if "zeile" in b else None,
                                    grund="Koeffiziententabelle (Supplementary Table 4) "
                                          "nicht im Bestand; Zeilenlabel nicht belegbar")
            e["spalte"] = komponente(None,
                                     grund="Spaltenkopf der Supplementary Table 4 nicht belegbar")
            e["zeitpunkt"] = komponente("post", "S003.txt: Sec4 (post-debate agreement)",
                                        element="Sec4")
            e["_zitat"] = b["zitat"]
            e["_wert_abgeleitet"] = b["wert_abgeleitet"]

        if ident in S007_BELEG:
            b = S007_BELEG[ident]
            e["tabelle"] = komponente(b["tabelle"], "S007.txt: Sec3 (Results), "
                                      "Absatz 'Policy support'",
                                      seite=pdf_seite(pdf, ["Policy support"]) if hat_pdf else None,
                                      element="Sec3")
            e["zeile"] = komponente(b["zeile"], "S007.txt: Sec3", element="Sec3")
            e["spalte"] = komponente(b["spalte"], "S007.txt: Sec3", element="Sec3")
            e["kontrast"] = komponente("LLM vs. Human", "S007.txt: Sec3 "
                                      "(Supplemental Tables 1a/2a)", element="Sec3")
            e["zeitpunkt"] = komponente("post", "S007.txt: Sec3 (post-treatment policy support)",
                                        element="Sec3")
            e["_zitat"] = b["zitat"]
            e["_wert_abgeleitet"] = b["wert_abgeleitet"]

        if ident == "S004/R002":
            e["_begruendung"] = (
                "Goldpaar mischt zwei Endpunkte: 3.85 (0.87) ist die AI-Spalte von "
                "Perceived Susceptibility (S004.txt:386), 3.88 (0.81) die Human-Spalte "
                "von Behavioral Intention (S004.txt:393). Treatment und Kontrolle "
                "gehoeren zu verschiedenen Zielgroessen.")
            e["_status"] = "unresolvable_reference"

        if ident.startswith("S006"):
            e["_begruendung"] = ("Kein Quelldokument im Bestand (weder PDF noch Textlayer); "
                                 "die Fundstelle ist nicht pruefbar, nicht falsch.")
            e["_status"] = "quelle_fehlt"
            e["_zitat"] = None

        # Seiten nur, wo Caption UND Datenwert stehen - sonst trifft man die
        # Zitierstelle im Fliesstext (S002: S. 10 zitiert, S. 28 enthaelt).
        nadeln = {"S001/R001": ["Table 1. Compliance by Persuasion Direction", "67.52"],
                  "S002/R001": ["A.10", "0.014"],
                  "S002/R002": ["A.11", "0.059"],
                  "S004/R001": ["Table 2", "4.21"],
                  "S004/R002": ["Table 2", "3.85"]}.get(ident)
        if nadeln and hat_pdf:
            e["tabelle"]["pdf_seite"] = pdf_seite(pdf, nadeln)
        if ident.startswith("S002") and hat_pdf:
            e["tabelle"]["zitierende_seite"] = pdf_seite(pdf, ["A.10"])

        belegt = sum(1 for k in KOMPONENTEN if e[k]["status"] == B)
        status = e.get("_status") or ("vollstaendig" if belegt == 7
                                      else "teilweise" if belegt >= 2 else "offen")
        out[ident] = {
            "komponenten": e,
            "belegt": belegt,
            "von": len(KOMPONENTEN),
            "status": status,
            "calculation_method": schema.get(ident),
            "begruendung": e.get("_begruendung"),
            "zitat": e.get("_zitat"),
            "wert_abgeleitet": e.get("_wert_abgeleitet"),
        }
    return out


# --- Dimension A: steht der gelesene Wert woertlich in der Quelle? -----------
def dimension_a(lauf: list, defs: dict) -> dict:
    treffer = geprueft = fehlt = 0
    detail = {}
    texte = {}
    for e in lauf:
        ident = e["id"]
        studie = ident.split("/")[0]
        if studie not in texte:
            p = QUELLEN / f"{studie}.txt"
            texte[studie] = norm(p.read_text(encoding="utf-8", errors="replace")) if p.exists() else ""
        t = texte[studie]
        ok = n = 0
        for z in (e.get("stufe_b") or {}).get("zeilen") or []:
            if (z.get("herkunft") or "").lower() != "berichtet":
                continue
            n += 1
            w = norm(str(z.get("wert") or ""))
            if not w:
                continue
            # Zahlenformat vereinheitlichen: 67.52 und 67,52 gelten beide
            varianten = {w, w.replace(".", ","), w.rstrip("0").rstrip(".")}
            if any(v and v in t for v in varianten):
                ok += 1
        if n:
            geprueft += n
            treffer += ok
            fehlt += n - ok
            detail[ident] = {"berichtet": n, "woertlich_gefunden": ok}
    return {"definition": "Anteil der als 'berichtet' deklarierten Werte, die woertlich "
                          "im Textlayer der Quelle stehen",
            "geprueft": geprueft, "gefunden": treffer, "nicht_gefunden": fehlt,
            "quote": round(treffer / geprueft, 3) if geprueft else None,
            "je_effekt": detail}


# --- Dimension C: Statistikktyp, Einheit, Ableitung --------------------------
def dimension_c(lauf: list, defs: dict, schema: dict) -> dict:
    pflicht = {"mean_sd": ["M_treatment", "SD_treatment", "n_treatment",
                           "M_control", "SD_control", "n_control"],
               "md_se": ["M_diff", "SE_diff"],
               "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
               "f": ["F_value", "df"]}
    detail = {}
    for e in lauf:
        ident = e["id"]
        methode = schema.get(ident)
        soll = pflicht.get(methode, [])
        zeilen = (e.get("stufe_b") or {}).get("zeilen") or []
        vorhanden = {z.get("feld") for z in zeilen}
        abgeleitet = {z.get("feld") for z in zeilen
                      if (z.get("herkunft") or "").lower() == "abgeleitet"}
        fehlend = [f for f in soll if f not in vorhanden]
        fehlend_abgeleitet = [f for f in soll if f in abgeleitet]
        if fehlend:
            urteil = "falsch"          # geforderter Statistikktyp nicht geliefert
        elif fehlend_abgeleitet:
            urteil = "teilweise"       # Wert nur durch Ableitung
        else:
            urteil = "richtig"
        detail[ident] = {"methode": methode, "fehlende_felder": fehlend,
                         "nur_abgeleitet": fehlend_abgeleitet, "urteil": urteil}
    z = [d["urteil"] for d in detail.values()]
    return {"definition": "wurde der geforderte Statistikktyp geliefert und sind alle "
                          "Pflichtfelder berichtet (nicht abgeleitet)?",
            "richtig": z.count("richtig"), "teilweise": z.count("teilweise"),
            "falsch": z.count("falsch"), "je_effekt": detail}


# --- Dimension B: aus Phase 20 (bereits berechnet) ---------------------------
def dimension_b() -> dict:
    p = P20 / "bewertung_v2.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    return {"quelle": "phase20_definition/bewertung_v2.json",
            "definition": "Tabelle, Kontrast, Zeile, Spalte gegen die Golddefinition",
            "komponenten": d["komponenten_bilanz"],
            "identitaet_vollstaendig": d["identitaet_vollstaendig_korrekt"],
            "n": len(d["identitaet_details"])}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v3 = BASIS / "phase14_referenzvalidierung" / "referenz_schema_v1.json"
    v3_vorher = sha(v3)
    schema = {e["id"]: e["calculation_method"]
              for e in json.loads(v3.read_text(encoding="utf-8"))["effekte"]}
    defs = json.loads((P20 / "definitionen.json").read_text(encoding="utf-8"))["definitionen"]
    lauf = json.loads((P19 / "lauf.json").read_text(encoding="utf-8"))

    effekte = baue_effekte(defs, schema)

    with (BASIS / "arxiv_2512.01431" / "daten" / "effects_raw.csv").open(
            encoding="utf-8", newline="") as f:
        gold = {f"{z['Study_ID']}/{z['Report_ID']}": z
                for z in csv.DictReader(f, delimiter=";") if z.get("Study_ID")}

    bilanz = {}
    for st in ("vollstaendig", "teilweise", "unresolvable_reference", "quelle_fehlt", "offen"):
        bilanz[st] = [i for i, e in effekte.items() if e["status"] == st]

    v3_nachher = sha(v3)
    ergebnis = {
        "version": "v4",
        "datum": "2026-12-01",
        "grundlage": "Phase 20 (definitionen.json) + erneute Quellenpruefung S003/S007",
        "kein_modellaufruf": True,
        "v3": {"datei": str(v3.relative_to(ROOT)), "sha256_vorher": v3_vorher,
               "sha256_nachher": v3_nachher, "unveraendert": v3_vorher == v3_nachher},
        "koordinaten_schema": ["dokument", "pdf_seite", "element_id", "tabelle",
                               "zeile", "spalte", "zitat"],
        "hinweis_koordinaten": "PDF-Seiten nur, wo ein PDF im Bestand liegt und die "
                               "Tabelle im Textlayer auffindbar ist; sonst Sektion und "
                               "Element-ID der XML. Keine erfundenen Seitenzahlen.",
        "effekte": effekte,
        "goldwerte": {i: {k: v for k, v in gold[i].items()
                          if k in ("M_diff", "SE_diff", "M_treatment", "SD_treatment",
                                   "M_control", "SD_control", "odds_ratio", "F_value", "df")}
                      for i in effekte},
        "bilanz": bilanz,
        "zaehlung": {k: len(v) for k, v in bilanz.items()},
        "dimensionen": {
            "A_extraction": dimension_a(lauf, defs),
            "B_source_attribution": dimension_b(),
            "C_statistical_interpretation": dimension_c(lauf, defs, schema),
        },
    }
    (ZIEL / "referenz_v4.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"v3 unveraendert: {ergebnis['v3']['unveraendert']} ({v3_vorher[:12]}…)")
    for i, e in effekte.items():
        print(f"  {i:<12} {e['belegt']}/7  {e['status']}")
    print("Bilanz:", ergebnis["zaehlung"])
    a, c = ergebnis["dimensionen"]["A_extraction"], ergebnis["dimensionen"]["C_statistical_interpretation"]
    print(f"A Extraction: {a['gefunden']}/{a['geprueft']} woertlich (Quote {a['quote']})")
    print(f"C Interpretation: richtig {c['richtig']}, teilweise {c['teilweise']}, falsch {c['falsch']}")
    b = ergebnis["dimensionen"]["B_source_attribution"]
    print(f"B Attribution: {b['komponenten']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
