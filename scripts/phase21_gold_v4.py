#!/usr/bin/env python3
"""Phase 21: Gold-Referenz v4 mit belegten Fundstellen.

Kein Modellaufruf. v3 bleibt unveraendert; v4 ist eine neue Datei mit
Status je Effektzeile und den drei getrennten Qualitaetsdimensionen:

  A  Extraction Accuracy          - steht der gelesene Wert woertlich in der Quelle?
  B  Source Attribution Accuracy  - Tabelle, Kontrast, Zeile, Spalte richtig?
  C  Statistical Interpretation   - Wert, Statistikktyp und Einheit richtig?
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

PFLICHT = {"mean_sd": ["M_treatment", "SD_treatment", "n_treatment",
                       "M_control", "SD_control", "n_control"],
           "md_se": ["M_diff", "SE_diff"],
           "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
           "f": ["F_value", "df"]}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\u2212", "-")).strip()


def zahl(s) -> float | None:
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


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


# --- Befunde dieser Phase, jeder mit Zitat aus dem Textlayer -----------------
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

ZELLBEREICH_GRUND = {
    "S002/R001": "Zeilenlabel im Textlayer versetzt; Zeile nicht belegbar",
    "S003/R001": "Koeffiziententabelle (Supplementary Table 4) nicht im Bestand",
    "S003/R002": "Koeffiziententabelle (Supplementary Table 4) nicht im Bestand",
    "S004/R002": "Goldpaar mischt zwei Zeilen; keine kohaerente Zelle",
    "S005/R001": "keine Zahlen im Textlayer, kein PDF im Bestand",
    "S006/R001": "kein Quelldokument im Bestand",
    "S006/R002": "kein Quelldokument im Bestand",
    "S007/R001": "Tabelle nur zitiert (Supplementary Table 1a), nicht im Bestand",
    "S007/R002": "Tabelle nur zitiert (Supplementary Table 2a), nicht im Bestand",
}

ZELLBEREICH = {
    "S001/R001": "Table 1, Zeile 'Overall', Spalten 'Claude M (SD)' (2) und 'Human M (SD)' (3)",
    "S002/R002": "Table A.11, Zeile 'Scale DVs', Spalte 'Chatbot vs. Human Coefficient | SE'",
    "S004/R001": "Table 2, Zeile 'Policy Support', Spalten 'Human M (SD)' (2) und 'AI M (SD)' (3)",
}


def komponente(wert, fundstelle=None, grund=None, seite=None, element=None,
               im_bestand=True) -> dict:
    if wert is None:
        return {"wert": None, "status": U, "grund": grund}
    return {"wert": wert, "status": B, "beleg_art": "primaer" if im_bestand else "zitiert",
            "fundstelle": fundstelle, "pdf_seite": seite, "element_id": element,
            "im_bestand": im_bestand}


def baue_effekte(defs: dict, schema: dict) -> dict:
    out = {}
    for ident, d in defs.items():
        studie = ident.split("/")[0]
        pdf = QUELLEN / f"{studie}.pdf"
        hat_pdf = pdf.exists()
        e = {k: dict(d[k]) for k in KOMPONENTEN}
        e["_im_bestand"] = {k: True for k in KOMPONENTEN}

        if ident in S003_BELEG:
            b = S003_BELEG[ident]
            e["tabelle"] = komponente(b["tabelle"], "S003.txt: Sec4 (Results), "
                                      "Absatz 'Aggregate results'", element="Sec4",
                                      im_bestand=False)
            e["kontrast"] = komponente(b["kontrast"], "S003.txt: Sec4", element="Sec4")
            e["zeile"] = komponente(
                None, grund="Koeffiziententabelle (Supplementary Table 4) nicht im "
                            "Bestand; Zeilenlabel nicht belegbar")
            e["spalte"] = komponente(
                None, grund="Spaltenkopf der Supplementary Table 4 nicht belegbar")
            e["zeitpunkt"] = komponente("post", "S003.txt: Sec4 (post-debate agreement)",
                                        element="Sec4")
            e["_zitat"] = b["zitat"]
            e["_wert_abgeleitet"] = b["wert_abgeleitet"]
            e["_im_bestand"]["tabelle"] = False

        if ident in S007_BELEG:
            b = S007_BELEG[ident]
            e["tabelle"] = komponente(b["tabelle"], "S007.txt: Sec3 (Results), "
                                      "Absatz 'Policy support'", element="Sec3",
                                      im_bestand=False)
            e["zeile"] = komponente(b["zeile"], "S007.txt: Sec3", element="Sec3")
            e["spalte"] = komponente(b["spalte"], "S007.txt: Sec3", element="Sec3")
            e["kontrast"] = komponente("LLM vs. Human", "S007.txt: Sec3 "
                                      "(Supplemental Tables 1a/2a)", element="Sec3")
            e["zeitpunkt"] = komponente("post", "S007.txt: Sec3 (post-treatment policy support)",
                                        element="Sec3")
            e["_zitat"] = b["zitat"]
            e["_wert_abgeleitet"] = b["wert_abgeleitet"]
            e["_im_bestand"]["tabelle"] = False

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
        alles_im_bestand = all(e["_im_bestand"][k] for k in KOMPONENTEN)
        if e.get("_status"):
            status = e["_status"]
        elif belegt == len(KOMPONENTEN):
            status = "vollstaendig" if alles_im_bestand else "vollstaendig_zitiert"
        elif belegt >= 2:
            status = "teilweise"
        else:
            status = "offen"
        # Quelldatei mit Hash, damit eine Fundstelle an eine Dokumentversion
        # gebunden ist und nicht an "irgendein PDF dieses Namens".
        quelle_datei = pdf if hat_pdf else QUELLEN / f"{studie}.txt"
        dokument = ({"datei": quelle_datei.name, "sha256": sha(quelle_datei),
                     "typ": quelle_datei.suffix.lstrip(".")}
                    if quelle_datei.exists() else None)

        out[ident] = {
            "dokument": dokument,
            "komponenten": e,
            "belegt": belegt,
            "von": len(KOMPONENTEN),
            "status": status,
            "zellbereich": ZELLBEREICH.get(ident),
            "zellbereich_grund": None if ident in ZELLBEREICH
            else ZELLBEREICH_GRUND.get(ident, "nicht ableitbar"),
            "calculation_method": schema.get(ident),
            "begruendung": e.get("_begruendung"),
            "zitat": e.get("_zitat"),
            "wert_abgeleitet": e.get("_wert_abgeleitet"),
        }
    return out


# --- Dimension A: steht der gelesene Wert woertlich in der Quelle? -----------
def dimension_a(lauf: list) -> dict:
    treffer = geprueft = 0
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
            varianten = {w, w.replace(".", ","), w.rstrip("0").rstrip(".")}
            if any(v and v in t for v in varianten):
                ok += 1
        if n:
            geprueft += n
            treffer += ok
            detail[ident] = {"berichtet": n, "woertlich_gefunden": ok}
    return {"definition": "Anteil der als 'berichtet' deklarierten Werte, die woertlich "
                          "im Textlayer der Quelle stehen. Prueft Vorkommen, nicht "
                          "Zuordnung - eine Zahl aus der falschen Zeile besteht hier.",
            "geprueft": geprueft, "gefunden": treffer, "nicht_gefunden": geprueft - treffer,
            "quote": round(treffer / geprueft, 3) if geprueft else None,
            "je_effekt": detail}


# --- Dimension B: Attribution, S004/R002 nicht bewertbar --------------------
def dimension_b(effekte: dict) -> dict:
    d = json.loads((P20 / "bewertung_v2.json").read_text(encoding="utf-8"))
    zeilen = []
    for e in d["identitaet_details"]:
        ident = e["id"]
        wertung = dict(e["identitaet"])
        if effekte.get(ident, {}).get("status") == "unresolvable_reference":
            # Die Referenzzeile selbst ist unberechenbar; der Kontrast ist nicht
            # pruefbar, also nicht falsch. not_applicable zaehlt nie als Fehler.
            wertung["kontrast"] = "nicht_bewertbar"
            wertung["spalte"] = "nicht_bewertbar"
        werte = [v for v in wertung.values() if v != "nicht_bewertbar"]
        # ohne_falschangabe auf der Phase-20-Wertung, damit die Zahl mit 1/5
        # anschlussfaehig bleibt; die entkoppelte Wertung steht daneben.
        original = list(e["identitaet"].values())
        zeilen.append({"id": ident, "identitaet": wertung,
                       "vollstaendig_korrekt": all(v == "richtig" for v in werte),
                       "ohne_falschangabe": all(v != "falsch" for v in original)})
    bilanz = {k: {"richtig": 0, "falsch": 0, "unbestimmt": 0, "nicht_bewertbar": 0}
              for k in KOMPONENTEN}
    for z in zeilen:
        for k, v in z["identitaet"].items():
            bilanz[k][v] = bilanz[k].get(v, 0) + 1
    return {"quelle": "phase20_definition/bewertung_v2.json, S004/R002 entkoppelt",
            "definition": "Tabelle, Kontrast, Zeile, Spalte gegen die Golddefinition; "
                          "unberechenbare Referenzzeilen zaehlen als nicht bewertbar",
            "komponenten": bilanz, "je_effekt": zeilen,
            "identitaet_vollstaendig": sum(1 for z in zeilen if z["vollstaendig_korrekt"]),
            "ohne_falschangabe": sum(1 for z in zeilen if z["ohne_falschangabe"]),
            "n": len(zeilen)}


# --- Dimension C: Wert, Statistikktyp, Einheit ------------------------------
def einheitenbewusst(geliefert: float, gold: float) -> float:
    """Bringt gelieferten Wert in die Einheit des Goldwerts (Anteil <-> Prozent)."""
    if abs(gold) <= 1.5 and abs(geliefert) > 1.5:
        return geliefert / 100
    if abs(gold) > 1.5 and abs(geliefert) <= 1.5 and abs(geliefert) > 0:
        return geliefert * 100
    return geliefert


def dimension_c(lauf: list, schema: dict, gold: dict) -> dict:
    detail = {}
    schaetzungen: dict[tuple, list[str]] = {}
    for e in lauf:
        ident = e["id"]
        methode = schema.get(ident)
        soll = PFLICHT.get(methode, [])
        zeilen = (e.get("stufe_b") or {}).get("zeilen") or []
        geliefert = {}
        for z in zeilen:
            geliefert.setdefault(z.get("feld"), z)

        if not soll:
            detail[ident] = {"methode": methode, "urteil": "unbestimmt",
                             "grund": "keine Pflichtfelder fuer diese Methode bekannt"}
            continue

        felder, richtig, falsch, fehlt = {}, 0, [], []
        for f in soll:
            g = zahl(gold.get(ident, {}).get(f))
            if f not in geliefert:
                fehlt.append(f)
                continue
            v = zahl(geliefert[f].get("wert"))
            if g is None or v is None:
                fehlt.append(f)
                continue
            v2 = einheitenbewusst(v, g)
            ok = abs(v2 - g) <= max(5e-4, abs(g) * 1e-6)
            felder[f] = {"geliefert": v, "gold": g, "richtig": ok,
                         "herkunft": geliefert[f].get("herkunft")}
            if ok:
                richtig += 1
            else:
                falsch.append(f)
            if f in ("M_diff", "odds_ratio", "M_treatment"):
                schaetzungen.setdefault((round(v2, 6),), []).append(ident)

        if fehlt:
            urteil = "falsch"          # geforderter Statistikktyp nicht geliefert
        elif not falsch:
            urteil = "richtig"
        elif richtig:
            urteil = "teilweise"
        else:
            urteil = "falsch"
        detail[ident] = {"methode": methode, "urteil": urteil, "felder": felder,
                         "fehlende_felder": fehlt, "falsche_werte": falsch}

    wiederholt = {f"{k[0]}": v for k, v in schaetzungen.items() if len(v) > 1}
    z = [d["urteil"] for d in detail.values()]
    return {"definition": "Stimmen die gelieferten Pflichtwerte mit dem Goldwert "
                          "ueberein (einheitenbewusst), und wurde der geforderte "
                          "Statistikktyp geliefert?",
            "richtig": z.count("richtig"), "teilweise": z.count("teilweise"),
            "falsch": z.count("falsch"), "unbestimmt": z.count("unbestimmt"),
            "gleiche_schaetzung_fuer_mehrere_effekte": wiederholt,
            "je_effekt": detail}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v3 = BASIS / "phase14_referenzvalidierung" / "referenz_schema_v1.json"
    v3_vorher = sha(v3)
    schema = {e["id"]: e["calculation_method"]
              for e in json.loads(v3.read_text(encoding="utf-8"))["effekte"]}
    defs = json.loads((P20 / "definitionen.json").read_text(encoding="utf-8"))["definitionen"]
    lauf = json.loads((P19 / "lauf.json").read_text(encoding="utf-8"))

    with (BASIS / "arxiv_2512.01431" / "daten" / "effects_raw.csv").open(
            encoding="utf-8", newline="") as f:
        gold = {f"{z['Study_ID']}/{z['Report_ID']}": z
                for z in csv.DictReader(f, delimiter=";") if z.get("Study_ID")}

    effekte = baue_effekte(defs, schema)
    bilanz = {}
    for st in ("vollstaendig", "vollstaendig_zitiert", "teilweise",
               "unresolvable_reference", "quelle_fehlt", "offen"):
        bilanz[st] = [i for i, e in effekte.items() if e["status"] == st]

    # Gold-Defekt S001: Mittelwert als Anteil, SD der Kontrolle in Prozent.
    s001 = gold["S001/R001"]
    gold_defekt = ("S001/R001 mischt Einheiten: M_treatment "
                   f"{s001['M_treatment']} und SD_treatment {s001['SD_treatment']} in "
                   f"Anteilen, SD_control {s001['SD_control']} in Prozent.")

    v3_nachher = sha(v3)
    ergebnis = {
        "version": "v4",
        "datum": "2026-12-01",
        "grundlage": "Phase 20 (definitionen.json) + erneute Quellenpruefung S003/S007",
        "kein_modellaufruf": True,
        "v3": {"datei": str(v3.relative_to(ROOT)), "sha256_vorher": v3_vorher,
               "sha256_nachher": v3_nachher, "unveraendert": v3_vorher == v3_nachher},
        "koordinaten_schema": ["dokument", "pdf_seite", "element_id", "tabelle",
                               "zeile", "spalte", "zellbereich", "zitat"],
        "hinweis_koordinaten": "PDF-Seiten nur, wo ein PDF im Bestand liegt und Caption "
                               "und Datenwert gemeinsam auf der Seite stehen; sonst "
                               "Sektion und Element-ID der XML. Keine erfundenen Seiten.",
        "gold_defekte": [gold_defekt],
        "effekte": effekte,
        "goldwerte": {i: {k: v for k, v in gold[i].items()
                          if k in ("M_diff", "SE_diff", "M_treatment", "SD_treatment",
                                   "M_control", "SD_control", "odds_ratio", "F_value", "df")}
                      for i in effekte},
        "bilanz": bilanz,
        "zaehlung": {k: len(v) for k, v in bilanz.items()},
        "dimensionen": {
            "A_extraction": dimension_a(lauf),
            "B_source_attribution": dimension_b(effekte),
            "C_statistical_interpretation": dimension_c(lauf, schema, gold),
        },
    }
    (ZIEL / "referenz_v4.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"v3 unveraendert: {ergebnis['v3']['unveraendert']} ({v3_vorher[:12]}…)")
    for i, e in effekte.items():
        print(f"  {i:<12} {e['belegt']}/7  {e['status']}")
    print("Bilanz:", ergebnis["zaehlung"])
    a = ergebnis["dimensionen"]["A_extraction"]
    c = ergebnis["dimensionen"]["C_statistical_interpretation"]
    b = ergebnis["dimensionen"]["B_source_attribution"]
    print(f"A: {a['gefunden']}/{a['geprueft']} woertlich")
    print(f"B: vollstaendig {b['identitaet_vollstaendig']}/{b['n']}, ohne Falschangabe "
          f"{b['ohne_falschangabe']}/{b['n']} | "
          f"kontrast {b['komponenten']['kontrast']} | spalte {b['komponenten']['spalte']}")
    print(f"C: richtig {c['richtig']}, teilweise {c['teilweise']}, falsch {c['falsch']}")
    print(f"C wiederholte Schaetzung: {c['gleiche_schaetzung_fuer_mehrere_effekte']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
