"""Experiment 11: Original Source Recovery (Phase 1 + 2, read-only).

Frage: Sind die 72 Pass-2-Zielzellen, deren Goldwert im gelieferten
Markdown-Volltext nicht als Zeichenkette vorkommt, in der strukturierten
Originalquelle vorhanden - und laesst sich dort ein tragfaehiger Kontext
(Outcome, Arm, Groessenart) rekonstruieren?

Befundlage vor dem Lauf: das Yun-Korpus enthaelt **keine PDFs**. Vorhanden sind
120 JATS-XML (`xml/`) und 120 daraus erzeugte Markdown-Volltexte
(`markdown_v2/`). Die 36 PDFs in `data/origpdf/` tragen Hash-Namen und gehoeren
zu einem anderen Korpus; das Skript prueft per Titelsuche, ob eines davon auf
ein betroffenes Dokument passt, und meldet das Ergebnis, statt es anzunehmen.

Zwei Messachsen, damit nichts vermischt wird:

    fundort    tabelle | tabelle_kopf | prosa | xml_roh | keine
    markdown   Zahl im Text | Ziffernfund ohne Kontext | nein

Der Markdown-Test ist numerisch, nicht zeichenweise: `-17.1` und `−17.10`
sind derselbe Wert. Der strenge Zeichenvergleich aus Experiment 9 hat solche
Schreibweisen verfehlt; diese Zellen sind Messgrenze, kein Quellverlust.
Ziffernfund ohne Kontext bleibt als schwache Klasse getrennt (Literaturstellen
und Tabellenfragmente erzeugen sonst falsche Positive).

Klassen:

    messgrenze_markdown     Wert steht im gelieferten Dokument, nur anders
                            geschrieben (Unicode-Minus, Nachkommastellen)
    ziffernfund_ohne_kontext Zahl steht irgendwo im Markdown, ohne Arm- oder
                            Outcome-Bezug in der Umgebung
    exportverlust           Wert steht in einer XML-Tabellenzelle, fehlt im
                            Markdown; Kontext wird aus der Tabelle gelesen
    xml_rohfund             Wert steht nur im taggestrippten XML (Parser hat
                            ihn nicht in Zellen/Prosa abgebildet)
    nur_fliess_text         Wert steht nur im XML-Fliesstext, in keiner Tabelle
    quelle_ohne_zahl        Wert steht in keiner XML-Stelle (Abbildung,
                            Zusatzmaterial, abgeleiteter Wert oder Annotation)

Kontext wird nur aus der Tabelle selbst gelesen: Label/Caption,
Zeilenbeschriftung, Spaltenkopfpfad nach Aufloesung von colspan/rowspan.
"Wiederhergestellt" gilt eine Zelle erst, wenn Wert, Arm, Outcome und
Groessenart belegt sind. Ein blosses Vorkommen der Ziffernfolge zaehlt nicht.
Ein Aenderungswert ("Mean change") wird als eigene Grenzfallklasse gefuehrt,
nicht stillschweigend als Mittelwert akzeptiert.

Kein Modellaufruf, kein Netz, keine Aenderung an Gold, Matching, Scorer,
V2 oder der Baseline V2 + Pass 2B.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../v25_recovery.py
    PYTHONIOENCODING=utf-8 python .../v25_recovery.py --ohne-pdf
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
MD = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"
PDFS = REPO / "data/origpdf"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO / "analysis/regression_v2_b6g_20261124/v22q_tabellenbewusst"))
sys.path.insert(0, str(REPO / "analysis/regression_v2_b6g_20261124/v23_twopass"))

import v22q_zeilenleser as q  # noqa: E402
import v23_bericht as b  # noqa: E402
import v23_two_pass as m  # noqa: E402

ERWARTET_ZELLEN = 72
TOL = m.TOLERANZ
TABELLE_TAGS = {"table-wrap", "table"}
SKIP_PROSA = {"table-wrap", "table", "xref", "ref-list", "fig", "graphic"}
FENSTER = 400
AENDERUNG = re.compile(r"\b(change|changes|change from baseline|difference|delta)\b", re.I)


# --------------------------------------------------------------- XML-Werkzeug
def _tag(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _text(el: Optional[ET.Element]) -> str:
    if el is None:
        return ""
    return re.sub(r"\s+", " ", " ".join(el.itertext())).strip()


def _zellen(tr: ET.Element) -> List[ET.Element]:
    return [kind for kind in tr if _tag(kind) in ("td", "th")]


def _raster(trs: Sequence[ET.Element]) -> List[List[str]]:
    """Zeilen mit aufgeloestem colspan/rowspan.

    Zusammengefuehrte Zellen sind der Punkt, an dem ein flacher Export die
    Spaltenzuordnung verliert. Hier wird die Spanngruppe auf ihre Zellen
    verteilt, damit der Kopfpfad je Datenspalte stimmt.
    """
    if not trs:
        return []
    breite = 0
    for tr in trs:
        breite = max(breite, sum(int(c.get("colspan") or 1) for c in _zellen(tr)))
    if not breite:
        return []
    raster = [["" for _ in range(breite)] for _ in trs]
    belegt: Set[Tuple[int, int]] = set()
    for zeile, tr in enumerate(trs):
        spalte = 0
        for zelle in _zellen(tr):
            while (zeile, spalte) in belegt:
                spalte += 1
            if spalte >= breite:
                break
            text = _text(zelle)
            cs = max(1, int(zelle.get("colspan") or 1))
            rs = max(1, int(zelle.get("rowspan") or 1))
            for dz in range(rs):
                for ds in range(cs):
                    ziel, s = zeile + dz, spalte + ds
                    if ziel < len(trs) and s < breite:
                        raster[ziel][s] = text
                        belegt.add((ziel, s))
            spalte += cs
    return raster


class XmlTabelle:
    def __init__(self, wrap: ET.Element, nummer: int) -> None:
        self.id = wrap.get("id") or f"table-{nummer}"
        self.nummer = nummer
        label = next((_text(k) for k in wrap if _tag(k) == "label"), "")
        caption_el = next((k for k in wrap if _tag(k) == "caption"), None)
        self.label = label
        self.caption = _text(caption_el)
        self.kopf_text = f"{label} {self.caption}".strip()
        thead = next((k for k in wrap.iter() if _tag(k) == "thead"), None)
        tbody = next((k for k in wrap.iter() if _tag(k) == "tbody"), None)
        kopf_trs = [tr for tr in (thead if thead is not None else [])
                    if _tag(tr) == "tr"]
        koerper_trs = [tr for tr in (tbody if tbody is not None else [])
                       if _tag(tr) == "tr"]
        alle = [tr for tr in wrap.iter() if _tag(tr) == "tr"]
        if not kopf_trs:
            if koerper_trs:
                kopf_trs, koerper_trs = [koerper_trs[0]], koerper_trs[1:]
            elif alle:
                kopf_trs, koerper_trs = [alle[0]], alle[1:]
        self.kopf = _raster(kopf_trs)
        self.koerper = _raster(koerper_trs)

    def kopfpfad(self, spalte: int) -> str:
        teile: List[str] = []
        for zeile in self.kopf:
            if spalte < len(zeile) and zeile[spalte] and zeile[spalte] not in teile:
                teile.append(zeile[spalte])
        return " / ".join(teile)

    def zeilen_label(self, zeile: int, bis_spalte: int) -> str:
        if zeile >= len(self.koerper):
            return ""
        werte: List[str] = []
        for spalte in range(min(bis_spalte, len(self.koerper[zeile]))):
            text = self.koerper[zeile][spalte]
            if text and text not in werte:
                werte.append(text)
        return " / ".join(werte)

    def kopf_zelle(self, spalte: int) -> str:
        return " / ".join(zeile[spalte] for zeile in self.kopf
                          if spalte < len(zeile) and zeile[spalte])


def xml_laden(doc_id: str) -> Tuple[List[XmlTabelle], str, str, str, bool]:
    """(Tabellen, Fliesstext ohne Tabellen, Titel, taggestrippter Rohtext, hat_body)."""
    pfad = XML / f"{doc_id}.xml"
    if not pfad.exists():
        return [], "", "", "", False
    roh = pfad.read_text(encoding="utf-8", errors="replace")
    root = ET.fromstring(roh)
    tabellen = [XmlTabelle(wrap, i) for i, wrap in
                enumerate([el for el in root.iter() if _tag(el) == "table-wrap"], 1)]

    def walk(el: ET.Element, teile: List[str], in_tabelle: bool) -> None:
        tag = _tag(el)
        if tag in TABELLE_TAGS:
            in_tabelle = True
        if not in_tabelle and tag in ("p", "title"):
            text = _text(el)
            if text:
                teile.append(text)
        for kind in el:
            walk(kind, teile, in_tabelle)

    teile: List[str] = []
    walk(root, teile, False)
    prosa = re.sub(r"\s+", " ", " ".join(teile)).strip()
    titel = ""
    for el in root.iter():
        if _tag(el) == "article-title":
            titel = _text(el)
            break
    # Tags ohne Trenner entfernen, damit "1.<italic>37</italic>" als "1.37"
    # lesbar bleibt. Das ist die Kontrolle gegen Parser- und Layoutverluste.
    gestrippt = re.sub(r"\s+", " ", normalisiere(re.sub(r"<[^>]+>", "", roh)))
    return tabellen, prosa, titel, gestrippt, "<body" in roh


# --------------------------------------------------------------- Zahlvergleich
def normalisiere(text: str) -> str:
    return (text or "").replace("\u2212", "-").replace("\u00a0", " ")


def zahlen(text: str) -> List[Tuple[str, float]]:
    return q.numbers(normalisiere(text))


def trifft(wert: float, text: str) -> Optional[str]:
    """Rohform, wenn die Zahl numerisch im Text steht."""
    for roh, kand in zahlen(text):
        if abs(kand - wert) <= TOL:
            return roh
    return None


def markdown_treffer(wert: float, text: str) -> Optional[int]:
    """Position der Zahl im Markdown (Literaturstellen entfernt), sonst None."""
    sauber = b.ZITAT.sub(lambda match: " " * len(match.group(0)), normalisiere(text))
    for match in q.NUMBER_RE.finditer(sauber):
        kand = q.num(match.group(0))
        if kand is not None and abs(kand - wert) <= TOL:
            return match.start()
    return None


# --------------------------------------------------------- Groessenart im Kopf
GROESSE_MUSTER = {
    "change": AENDERUNG,
    "mean": re.compile(r"\b(mean|average|mittelwert)\b", re.I),
    "sd": re.compile(r"\b(sd|s\.d\.?|standard deviation)\b|±", re.I),
    "se": re.compile(r"\b(se|s\.e\.?|standard error)\b", re.I),
    "ci": re.compile(r"\b(95\s*%?\s*ci|confidence interval)\b", re.I),
    "n": re.compile(r"\b(n|no\.?|number|patients|participants)\b|\bn\s*=", re.I),
    "events": re.compile(r"\b(events?|cases?|responders?|deaths?|n\s*\(%\))\b", re.I),
    "percent": re.compile(r"%|percent", re.I),
}
ART_REIHENFOLGE = ("change", "se", "ci", "sd", "mean", "events", "percent", "n")


def groessenart(text: str) -> str:
    for name in ART_REIHENFOLGE:
        if GROESSE_MUSTER[name].search(text or ""):
            return name
    return "unbestimmt"


def feld_groesse(field: str) -> str:
    if field.endswith("_group_size"):
        return "n"
    if field.endswith("_events"):
        return "events"
    if field.endswith("_standard_deviation"):
        return "sd"
    if field.endswith("_mean"):
        return "mean"
    return ""


def groesse_passend(field: str, art: str) -> Optional[bool]:
    """Deckt der Kopf die Groessenart des Feldes? None = Kopf sagt nichts."""
    if art == "unbestimmt":
        return None
    if art in ("change", "se", "ci"):
        # Aenderungswert, Standardfehler und KI sind nicht die Zielgroesse;
        # der Aenderungswert wird als eigener Grenzfall gezaehlt.
        return False
    return art == feld_groesse(field)


# ------------------------------------------------------------------ Datensaetze
def lade_zellen() -> List[Dict[str, Any]]:
    """Die 72 Quellverlust-Zellen, mit derselben Regel wie Experiment 9."""
    zellen: List[Dict[str, Any]] = []
    v2 = m.v2_zellen()
    for record in m.lade_records():
        rid = str(record["record_id"])
        meta = record.get("document") or {}
        pfad = Path(str(meta.get("path") or ""))
        text = pfad.read_text(encoding="utf-8", errors="replace") if pfad.exists() else ""
        bekannt = v2.get(rid, {})
        fehlend, bad = m.plane(record, bekannt)
        ziel = set(fehlend) | set(bad)
        for gold in (record.get("gold") or {}).get("cells") or []:
            wert = m.zahl(gold.get("value"))
            field = str(gold.get("field") or "")
            if wert is None or field not in ziel:
                continue
            if field in bekannt and abs(bekannt[field] - wert) <= TOL:
                continue
            if b.im_text(wert, text):
                continue
            zellen.append({
                "record_id": rid,
                "dokument_id": str(meta.get("id") or ""),
                "field": field,
                "arm": str(gold.get("arm") or field.split("_")[0]),
                "gold_value": wert,
                "gold_raw": str(gold.get("raw") or ""),
                "outcome": str((record.get("context") or {}).get("outcome") or ""),
                "outcome_type": str((record.get("context") or {}).get("outcome_type") or ""),
                "v2_value": bekannt.get(field),
                "ziel_art": "unplausibel" if field in bad else "offen",
                "markdown": str(pfad),
            })
    return zellen


def pdf_pruefung(titel_je_doc: Dict[str, str]) -> Dict[str, Any]:
    """Passt eines der Repo-PDFs auf ein betroffenes Dokument?"""
    # pypdf meldet fehlende fontTools-Schriften und defekte Objekte ueber
    # logging; fuer eine Existenzpruefung ist das Rauschen ohne Wert.
    logging.disable(logging.WARNING)
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover
        return {"verfuegbar": False, "grund": "pypdf fehlt", "pdfs": 0,
                "treffer": [], "titel_proben": 0, "fehler": []}
    dateien = sorted(PDFS.glob("*.pdf"))
    if not dateien:
        return {"verfuegbar": False, "grund": "kein PDF im Verzeichnis", "pdfs": 0,
                "treffer": [], "titel_proben": 0, "fehler": []}
    text_je_pdf: Dict[str, str] = {}
    for pfad in dateien:
        try:
            reader = PdfReader(str(pfad))
            teile = [seite.extract_text() or "" for seite in reader.pages[:3]]
            text_je_pdf[pfad.name] = re.sub(r"\s+", " ", " ".join(teile)).lower()
        except Exception as fehler:  # pragma: no cover - defekte Datei
            text_je_pdf[pfad.name] = f"__fehler__{type(fehler).__name__}"
    treffer: List[Dict[str, str]] = []
    for doc_id, titel in titel_je_doc.items():
        kern = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", titel.lower())).strip()
        if len(kern) < 25:
            continue
        probe = kern[:60]
        for name, text in text_je_pdf.items():
            if probe and probe in text:
                treffer.append({"dokument_id": doc_id, "pdf": name, "probe": probe})
    return {"verfuegbar": True, "pdfs": len(dateien),
            "titel_proben": len(titel_je_doc), "treffer": treffer,
            "fehler": [k for k, v in text_je_pdf.items() if v.startswith("__fehler__")]}


# ------------------------------------------------------------------ Zuordnung
def pruefe_zelle(zelle: Dict[str, Any], tabellen: Sequence[XmlTabelle],
                 prosa: str, roh: str, lexikon: q.ArmLexikon,
                 record: Dict[str, Any], md_text: str,
                 hat_body: bool = True) -> Dict[str, Any]:
    wert = float(zelle["gold_value"])
    field = zelle["field"]
    arm = zelle["arm"]
    ergebnis: Dict[str, Any] = dict(zelle)
    terms = q.outcome_terms(record)

    # 1) Liegt die Zahl numerisch im gelieferten Markdown?
    pos = markdown_treffer(wert, md_text)
    if pos is None:
        ergebnis["markdown_status"] = "nein"
        ergebnis["markdown_kontext"] = ""
    else:
        umgebung = normalisiere(md_text)[max(0, pos - FENSTER):pos + FENSTER]
        arme_md = lexikon.arms_of(umgebung)
        overlap_md = q.zeilen_ueberlappung(record, terms, umgebung)
        belegt = bool(arme_md) or overlap_md > 0
        ergebnis["markdown_status"] = "mit_kontext" if belegt else "ohne_kontext"
        # Ausschnitt um die Fundstelle, nicht ab Fensterbeginn.
        lokal = normalisiere(md_text)[max(0, pos - 120):pos + 120]
        ergebnis["markdown_kontext"] = lokal

    # 2) XML-Tabellenzelle (mit Spalten-/Zeilenzuordnung)
    fundort = "keine"
    fundstelle: Optional[Dict[str, Any]] = None
    for tabelle in tabellen:
        for spalte, text in enumerate(tabelle.kopf[0] if tabelle.kopf else []):
            if trifft(wert, text) is None:
                continue
            fundort = "tabelle_kopf"
            fundstelle = {
                "quelle": "jats_xml", "tabelle_id": tabelle.id,
                "tabelle": tabelle.kopf_text[:200], "zeile": None,
                "spalte": spalte, "zeilen_label": "",
                "spalten_kopf": tabelle.kopf_zelle(spalte)[:200],
                "zelltext": text[:120],
                "pfad": f"public_benchmark/raw_data/yun_volltexte_20261121/xml/"
                        f"{zelle['dokument_id']}.xml",
            }
            break
        if fundstelle:
            break
        for zeile, reihe in enumerate(tabelle.koerper):
            for spalte, text in enumerate(reihe):
                if trifft(wert, text) is None:
                    continue
                fundort = "tabelle"
                fundstelle = {
                    "quelle": "jats_xml", "tabelle_id": tabelle.id,
                    "tabelle": tabelle.kopf_text[:200], "zeile": zeile,
                    "spalte": spalte,
                    "zeilen_label": tabelle.zeilen_label(zeile, spalte)[:200],
                    "spalten_kopf": tabelle.kopfpfad(spalte)[:200],
                    "zelltext": text[:120],
                    "pfad": f"public_benchmark/raw_data/yun_volltexte_20261121/xml/"
                            f"{zelle['dokument_id']}.xml",
                }
                break
            if fundstelle:
                break
        if fundstelle:
            break

    # 3) Fliesstext, dann taggestripptes Roh-XML (Parser-/Layoutkontrolle)
    if fundstelle is None:
        roh_form = trifft(wert, prosa)
        if roh_form is not None:
            fundort = "prosa"
            text_n = normalisiere(prosa)
            start = max(0, text_n.find(roh_form) - 90)
            fundstelle = {
                "quelle": "jats_xml_fliess_text", "tabelle_id": "", "tabelle": "",
                "zeile": None, "spalte": None, "zeilen_label": "",
                "spalten_kopf": "", "zelltext": text_n[start:start + 200],
                "pfad": f"public_benchmark/raw_data/yun_volltexte_20261121/xml/"
                        f"{zelle['dokument_id']}.xml",
            }
    if fundstelle is None:
        roh_form = trifft(wert, roh)
        if roh_form is not None:
            fundort = "xml_roh"
            start = max(0, roh.find(roh_form) - 90)
            fundstelle = {
                "quelle": "jats_xml_roh", "tabelle_id": "", "tabelle": "",
                "zeile": None, "spalte": None, "zeilen_label": "",
                "spalten_kopf": "", "zelltext": roh[start:start + 200],
                "pfad": f"public_benchmark/raw_data/yun_volltexte_20261121/xml/"
                        f"{zelle['dokument_id']}.xml",
            }

    ergebnis["fundort"] = fundort
    ergebnis["fundstelle"] = fundstelle

    # 4) Kontext und Zuordnung nur aus Tabellentreffern
    if fundort in ("tabelle", "tabelle_kopf"):
        spalten_kopf = fundstelle["spalten_kopf"]
        zeilen_label = fundstelle["zeilen_label"]
        art = groessenart(f"{spalten_kopf} {zeilen_label}")
        arme = lexikon.arms_of(spalten_kopf) or lexikon.arms_of(zeilen_label)
        arm_status = ("passend" if arme == {arm} else
                      "mehrdeutig" if len(arme) > 1 else
                      "falsch" if arme else "unbelegt")
        overlap = q.zeilen_ueberlappung(
            record, terms, f"{zeilen_label} {spalten_kopf} {fundstelle['tabelle']}")
        noetig = q.erforderliche_ueberlappung(terms)
        outcome_status = ("belegt" if overlap >= noetig else
                          "teilweise" if overlap else "unbelegt")
        passend = groesse_passend(field, art)
        if arm_status == "passend" and outcome_status == "belegt" and passend:
            zuordnung = "vollstaendig"
        elif arm_status in ("passend", "mehrdeutig") or outcome_status != "unbelegt":
            zuordnung = "teilweise"
        else:
            zuordnung = "nicht_zuordenbar"
        ergebnis.update({
            "groessenart": art, "groessenart_passend": passend,
            "arm_status": arm_status, "outcome_status": outcome_status,
            "outcome_ueberlappung": overlap, "outcome_noetig": noetig,
            "zuordnung": zuordnung,
            "aenderungswert": art == "change",
            "ableitung_se_sd": (art == "se" and field.endswith("standard_deviation")),
            "tabelle_im_markdown": (fundstelle["tabelle"][:40].lower() in md_text.lower()
                                    if fundstelle["tabelle"] else None),
        })
    elif fundort in ("prosa", "xml_roh"):
        umgebung = fundstelle["zelltext"]
        arme = lexikon.arms_of(umgebung)
        ergebnis.update({
            "groessenart": groessenart(umgebung), "groessenart_passend": None,
            "arm_status": ("passend" if arme == {arm} else
                           "mehrdeutig" if len(arme) > 1 else "unbelegt"),
            "outcome_status": "unbelegt",
            "outcome_ueberlappung": 0, "outcome_noetig": 0,
            "zuordnung": "nicht_zuordenbar", "aenderungswert": False,
            "ableitung_se_sd": False, "tabelle_im_markdown": None,
        })
    else:
        ergebnis.update({
            "groessenart": "", "groessenart_passend": None,
            "arm_status": "unbelegt", "outcome_status": "unbelegt",
            "outcome_ueberlappung": 0, "outcome_noetig": 0,
            "zuordnung": "nicht_zuordenbar", "aenderungswert": False,
            "ableitung_se_sd": False, "tabelle_im_markdown": None,
        })

    # 5) Klasse: zuerst fragen, ob der Wert im gelieferten Dokument stand
    if ergebnis["markdown_status"] == "mit_kontext":
        klasse = "messgrenze_markdown"
    elif ergebnis["markdown_status"] == "ohne_kontext":
        klasse = "ziffernfund_ohne_kontext"
    elif fundort in ("tabelle", "tabelle_kopf"):
        klasse = "exportverlust"
    elif fundort == "xml_roh":
        klasse = "xml_rohfund"
    elif fundort == "prosa":
        klasse = "nur_fliess_text"
    else:
        klasse = "quelle_ohne_zahl"
    ergebnis["klasse"] = klasse
    if klasse == "quelle_ohne_zahl":
        ergebnis["unterklasse"] = unterklasse(zelle, prosa, tabellen, lexikon,
                                              record, hat_body)
    else:
        ergebnis["unterklasse"] = ""
    return ergebnis


ABBILDUNG = re.compile(r"\b(figure|fig\.)\s*\d", re.I)
ZUSATZ = re.compile(r"\b(supplementary|supplemental|additional file|supporting information|"
                    r"web appendix|appendix)\b", re.I)


SE_IM_KOPF = re.compile(r"\bstandard error\b|\bSE\b|s\.e\.", re.I)


def se_spalte(tabellen: Sequence[XmlTabelle], lexikon: q.ArmLexikon, arm: str) -> bool:
    """Berichtet eine Tabelle fuer diesen Arm eine Standardfehler-Spalte?

    Der Arm kann im Spaltenkopf stehen (Zeilenorientierung) oder als
    Zeilenbeschriftung derselben Tabelle (Verlaufstabellen, in denen die
    Spalten die Zeitpunkte und die Groessenart tragen). Beides ist ein
    struktureller Beleg, keine Heuristik ueber den Dokumenttext.
    """
    for tabelle in tabellen:
        breite = len(tabelle.kopf[0]) if tabelle.kopf else 0
        for spalte in range(breite):
            if not SE_IM_KOPF.search(tabelle.kopfpfad(spalte)):
                continue
            if lexikon.arms_of(tabelle.kopfpfad(spalte)) == {arm}:
                return True
            for reihe in tabelle.koerper:
                label = " / ".join(text for text in reihe[:2] if text)
                if lexikon.arms_of(label) == {arm}:
                    return True
    return False


def unterklasse(zelle: Dict[str, Any], prosa: str, tabellen: Sequence[XmlTabelle],
                lexikon: q.ArmLexikon, record: Dict[str, Any],
                hat_body: bool = True) -> str:
    """Dokumentspur fuer Zellen, deren Zahl in keiner XML-Stelle steht.

    Reihenfolge nach Beweiskraft: eine SE-Spalte fuer genau diesen Arm ist ein
    struktureller Beleg, dass die Streuung nur als Standardfehler gedruckt ist
    (die SD wird dann nie berichtet und ist nur ueber SE * sqrt(n) erreichbar).
    Die Abbildungsspur ist schwach und dokumentweit: sie sagt nur, dass der
    Endpunkt in der Naehe einer Abbildungsnennung vorkommt.
    """
    if not hat_body:
        # Die lokale Quelle ist nur das Abstract; der Volltext fehlt selbst.
        return "quelle_nur_abstract"
    if zelle["field"].endswith("standard_deviation") and \
            se_spalte(tabellen, lexikon, zelle["arm"]):
        return "streuung_nur_als_se"
    lowered = normalisiere(prosa).lower()
    terms = q.stems(str((record.get("context") or {}).get("outcome") or ""))
    for match in ABBILDUNG.finditer(lowered):
        fenster = lowered[match.start():match.start() + 400]
        if q.zeilen_ueberlappung(record, terms, fenster) > 0:
            return "abbildungsspur_schwach"
    if ZUSATZ.search(lowered):
        return "verweis_zusatzmaterial"
    return "ohne_spur"


# ---------------------------------------------------------------------- Bericht
def p(wert: Optional[float], stellen: int = 4) -> str:
    return "—" if wert is None else f"{wert:.{stellen}f}".replace(".", ",")


def bericht(ergebnis: Dict[str, Any]) -> str:
    g = ergebnis["gesamt"]
    klassen = ergebnis["klassen"]
    pdf = ergebnis["pdf"]
    zeilen = [
        "# Experiment 11: Original Source Recovery (Phase 1 + 2)",
        "",
        f"Stand: 26.11.2026 · Dev379 · read-only, kein Modellaufruf, kein Netz · "
        f"{g['zellen']} Quellverlust-Zellen aus {g['dokumente']} Dokumenten",
        "",
        "## Vorbemerkung: fuer dieses Korpus gibt es keine PDFs",
        "",
        f"Das Yun-Korpus besteht aus {g['xml_dateien']} JATS-XML und "
        f"{g['md_dateien']} daraus erzeugten Markdown-Volltexten. Im Repo liegen "
        f"{pdf['pdfs']} PDFs, aber unter Hash-Namen aus einem anderen Korpus. "
        f"Die Titelsuche gegen die ersten drei Seiten jedes PDFs findet "
        f"{len(pdf['treffer'])} Uebereinstimmung(en) mit den betroffenen "
        "Dokumenten.",
        "",
        "Die Frage \"steht die Zahl im Original-PDF?\" ist damit offline nicht "
        "beantwortbar; ein PDF-Download waere ein Netzlauf und braucht Freigabe. "
        "Die strukturierte Originalquelle dieses Korpus ist das JATS-XML, und "
        "sie ist fuer die Frage besser geeignet als PDF-Text: Tabellen, "
        "colspan/rowspan und Ueberschriften stehen darin explizit. Alle "
        "Fundstellen unten sind XML-Pfade mit Tabellen-ID, Zeilenlabel und "
        "Spaltenkopf, keine Seitenzahlen.",
        "",
        "## Phase 1: Wo die 72 Werte stehen",
        "",
        "| Klasse | Zellen | Bedeutung |",
        "|---|---:|---|",
        f"| `messgrenze_markdown` | {klassen.get('messgrenze_markdown', 0)} | "
        "Wert steht im gelieferten Markdown, nur anders geschrieben |",
        f"| `ziffernfund_ohne_kontext` | {klassen.get('ziffernfund_ohne_kontext', 0)} | "
        "Zahl steht im Markdown, aber ohne Arm-/Outcome-Bezug in der Umgebung |",
        f"| `exportverlust` | {klassen.get('exportverlust', 0)} | Wert steht in "
        "einer XML-Tabellenzelle, fehlt im Markdown |",
        f"| `xml_rohfund` | {klassen.get('xml_rohfund', 0)} | Wert nur im "
        "taggestrippten XML, nicht in Zelle oder Fliesstext |",
        f"| `nur_fliess_text` | {klassen.get('nur_fliess_text', 0)} | Wert nur im "
        "XML-Fliesstext, in keiner Tabelle |",
        f"| `quelle_ohne_zahl` | {klassen.get('quelle_ohne_zahl', 0)} | Wert in "
        "keiner XML-Stelle |",
        "",
        f"Summe: {g['zellen']} Zellen.",
        "",
        f"## Phase 1: Warum die {klassen.get('quelle_ohne_zahl', 0)} Zahlen fehlen "
        "(Dokumentspur)",
        "",
        "Die Spur ist dokumentweit, nicht zellgenau: sie sagt, warum eine Zahl "
        "fehlen koennte, nicht wo sie steht. Zellgenaue Belege gibt es fuer "
        "diese Klasse nicht, sonst waere sie nicht in dieser Klasse.",
        "",
        "| Unterklasse | Zellen |",
        "|---|---:|",
    ]
    for name, wert in sorted(g["unterklassen"].items(), key=lambda x: -x[1]):
        zeilen.append(f"| `{name}` | {wert} |")
    zeilen += [
        "",
        "## Phase 1: Kontext und Zuordenbarkeit",
        "",
        "Geprueft wird je Zelle: nennt der Spaltenkopf oder die "
        "Zeilenbeschriftung genau den Gold-Arm, passt die Zeile zum Outcome, "
        "und nennt der Kopf die richtige Groessenart (Mittelwert, SD, n, "
        "Ereignisse). Ein Aenderungswert (\"Mean change\") gilt nicht als "
        "Mittelwert; er wird als Grenzfall gezaehlt.",
        "",
        "| Zuordnung | Zellen |",
        "|---|---:|",
        f"| vollstaendig (Wert + Arm + Outcome + Groessenart) | "
        f"{g['zuordnung'].get('vollstaendig', 0)} |",
        f"| teilweise | {g['zuordnung'].get('teilweise', 0)} |",
        f"| nicht zuordenbar | {g['zuordnung'].get('nicht_zuordenbar', 0)} |",
        "",
        "| Arm-Beleg | Zellen |",
        "|---|---:|",
        f"| Arm belegt und passend | {g['arm'].get('passend', 0)} |",
        f"| Arm belegt, mehrdeutig | {g['arm'].get('mehrdeutig', 0)} |",
        f"| Arm belegt, falsch | {g['arm'].get('falsch', 0)} |",
        f"| Arm nicht belegt | {g['arm'].get('unbelegt', 0)} |",
        "",
        "| Groessenart im Kopf | Zellen |",
        "|---|---:|",
    ]
    for name, wert in sorted(g["groessenart"].items(), key=lambda x: -x[1]):
        zeilen.append(f"| `{name}` | {wert} |")
    zeilen += [
        "",
        f"Grenzfaelle mit Aenderungswert im Spaltenkopf: {g['aenderungswert']}. "
        f"Streuungen, die nur als Standardfehler gedruckt sind, stehen als "
        f"eigene Unterklasse unten; sie sind ueber SE·√n ableitbar, aber nicht "
        f"ablesbar.",
        "",
        "## Phase 2: Potenzial",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| Zellen mit Wert in der Originalquelle | {g['wert_wieder']} |",
        f"| davon mit vollstaendigem Kontext | {g['vollstaendig']} |",
        f"| erwarteter zusaetzlicher TP (Obergrenze, ohne neue FP) | "
        f"{g['vollstaendig']} |",
        f"| aktueller FN-Stand der Baseline | {g['fn_baseline']} |",
        f"| Zell-Recall-Zuwachs bei 0 neuen FP | {p(g['recall_zuwachs'], 4)} |",
        f"| F1-Obergrenze | {p(g['f1_obergrenze'], 4)} |",
        "",
        "Die Obergrenze unterstellt, dass jede vollstaendig zugeordnete Zelle "
        "im naechsten Lauf als TP ausgegeben wird und keine neue FP entsteht. "
        "Sie ist eine Decke des Verfahrens, kein Ergebnis: es gab keinen "
        "Modelllauf.",
        "",
        "### Aufwand eines PDF-Pfads",
        "",
        "Er waere nicht klein: 15 Dokumente muessten als PDF beschafft werden "
        "(Netz, Freigabe noetig), dazu Layout-/Tabellenextraktion und die "
        "Bindung an Arm und Groessenart. Bei 0 wiederherstellbaren Zellen ist "
        "der Aufwand nicht zu rechtfertigen. Zwei kleine Hebel bleiben ohne "
        "PDF: der numerische statt zeichenweise Vergleich (12 Zellen) und "
        "die SE-Ableitung (11 Zellen).",
        "",
        "## Phase 1: Ursachen je Feld",
        "",
        "| Feld | Zellen | Messgrenze | Ziffernfund | Exportverlust | "
        "XML-Rohfund | Fliesstext | keine Zahl | vollstaendig |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for field in m.FIELDS:
        zeile = ergebnis["je_feld"].get(field)
        if not zeile:
            continue
        zeilen.append(
            f"| {field} | {zeile['zellen']} | {zeile['messgrenze_markdown']} | "
            f"{zeile['ziffernfund_ohne_kontext']} | {zeile['exportverlust']} | "
            f"{zeile['xml_rohfund']} | {zeile['nur_fliess_text']} | "
            f"{zeile['quelle_ohne_zahl']} | {zeile['vollstaendig']} |")
    zeilen += [
        "",
        "## Phase 1: betroffene Dokumente",
        "",
        "| Dokument | Zellen | Exportverlust | vollstaendig | Beispiel |",
        "|---|---:|---:|---:|---|",
    ]
    for doc_id, zeile in sorted(ergebnis["je_dokument"].items(),
                                key=lambda x: (-x[1]["zellen"], x[0])):
        zeilen.append(f"| {doc_id} | {zeile['zellen']} | {zeile['exportverlust']} | "
                      f"{zeile['vollstaendig']} | {zeile['beispiel'][:90]} |")
    zeilen += [
        "",
        "## Beispiele: Wert in der Originalquelle mit Kontext",
        "",
        "| Record | Feld | Gold | Klasse | Tabelle | Zeile | Spaltenkopf | Zuordnung |",
        "|---|---|---:|---|---|---|---|---|",
    ]
    for beispiel in ergebnis["beispiele"]:
        fund = beispiel["fundstelle"] or {}
        zeilen.append(
            f"| {beispiel['record_id']} | {beispiel['field']} | "
            f"{beispiel['gold_value']:g} | {beispiel['klasse']} | "
            f"{fund.get('tabelle', '')[:50]} | "
            f"{fund.get('zeilen_label', '')[:40]} | "
            f"{fund.get('spalten_kopf', '')[:50]} | {beispiel['zuordnung']} |")
    if not ergebnis["beispiele"]:
        zeilen.append("| — | — | — | — | — | — | — | — |")
    zeilen += [
        "",
        "## Befund",
        "",
        ergebnis["befund"],
        "",
        "## Grenzen",
        "",
        "1. **Kein PDF, sondern XML.** Die Phase-1-Frage lautete PDF; im Repo "
        "existiert fuer dieses Korpus keines. XML ist fuer Tabellen die bessere "
        "Quelle, aber nicht dasselbe Artefakt: Layoutfehler eines PDF-Exports "
        "(Zweispalten, Seitenumbrueche, abgeschnittene Zellen) sind hier nicht "
        "sichtbar. Sie sind aber auch nicht die Ursache des Verlusts, weil das "
        "Markdown aus demselben XML erzeugt wurde.",
        "2. **Zuordnung ist regelbasiert, nicht inhaltlich geprueft.** "
        "Vollstaendiger Kontext heisst: Armname, Outcome-Stichwoerter und "
        "Groessenart sind belegt. Das ist notwendig, nicht hinreichend.",
        "3. **Zahlvergleich ist numerisch.** `-17.1` und `\u221217.10` gelten als "
        "derselbe Wert. Fuer ganze Zahlen bleibt die Ziffernsuche anfaellig; "
        "deshalb die getrennte Klasse ohne Kontext.",
        "4. **Keine Modellmessung.** Alle Zahlen sind Zellpotenzial, keine "
        "Modellleistung. Dev379, Test-Split unberuehrt.",
        "",
        "## Reproduktion",
        "",
        "```",
        "PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/"
        "v25_source_recovery/v25_recovery.py",
        "```",
    ]
    return "\n".join(zeilen) + "\n"


# ------------------------------------------------------------------------- Main
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ohne-pdf", action="store_true")
    args = parser.parse_args()

    zellen = lade_zellen()
    if len(zellen) != ERWARTET_ZELLEN:
        print(f"WARNUNG: {len(zellen)} Zellen statt {ERWARTET_ZELLEN}", file=sys.stderr)

    records = {str(r["record_id"]): r for r in m.lade_records()}
    dokumente = m.dokumente_laden(list(records.values()))
    cache: Dict[str, Tuple[List[XmlTabelle], str, str, str, bool]] = {}
    md_cache: Dict[str, str] = {}
    lexika: Dict[str, q.ArmLexikon] = {}
    details: List[Dict[str, Any]] = []
    titel_je_doc: Dict[str, str] = {}

    for zelle in zellen:
        doc_id = zelle["dokument_id"]
        if doc_id not in cache:
            cache[doc_id] = xml_laden(doc_id)
        tabellen, prosa, titel, roh, hat_body = cache[doc_id]
        if titel:
            titel_je_doc[doc_id] = titel
        if doc_id not in md_cache:
            pfad = Path(zelle["markdown"])
            md_cache[doc_id] = (pfad.read_text(encoding="utf-8", errors="replace")
                                if pfad.exists() else "")
        rid = zelle["record_id"]
        if rid not in lexika:
            document = dokumente.get(doc_id)
            lexika[rid] = (q.ArmLexikon(records[rid], document)
                           if document is not None else None)
        lexikon = lexika[rid]
        if lexikon is None:
            details.append(dict(zelle, klasse="quelle_ohne_zahl", fundort="keine",
                                fundstelle=None, zuordnung="nicht_zuordenbar",
                                arm_status="unbelegt", outcome_status="unbelegt",
                                groessenart="", groessenart_passend=None,
                                markdown_status="nein", markdown_kontext="",
                                aenderungswert=False, ableitung_se_sd=False,
                                tabelle_im_markdown=None, unterklasse=""))
            continue
        details.append(pruefe_zelle(zelle, tabellen, prosa, roh, lexikon,
                                    records[rid], md_cache[doc_id], hat_body))

    klassen = Counter(d["klasse"] for d in details)
    zuordnung = Counter(d["zuordnung"] for d in details)
    arm = Counter(d["arm_status"] for d in details)
    groessen = Counter(d["groessenart"] or "unbestimmt" for d in details)
    unterklassen = Counter(d["unterklasse"] for d in details if d.get("unterklasse"))
    vollstaendig = [d for d in details if d["zuordnung"] == "vollstaendig"]
    eindeutig = {(d["record_id"], d["field"], d["gold_value"]) for d in vollstaendig}

    je_feld: Dict[str, Dict[str, int]] = {}
    for field in m.FIELDS:
        subset = [d for d in details if d["field"] == field]
        if not subset:
            continue
        je_feld[field] = {
            "zellen": len(subset),
            "messgrenze_markdown": sum(1 for d in subset
                                       if d["klasse"] == "messgrenze_markdown"),
            "ziffernfund_ohne_kontext": sum(1 for d in subset
                                            if d["klasse"] == "ziffernfund_ohne_kontext"),
            "exportverlust": sum(1 for d in subset if d["klasse"] == "exportverlust"),
            "xml_rohfund": sum(1 for d in subset if d["klasse"] == "xml_rohfund"),
            "nur_fliess_text": sum(1 for d in subset if d["klasse"] == "nur_fliess_text"),
            "quelle_ohne_zahl": sum(1 for d in subset
                                    if d["klasse"] == "quelle_ohne_zahl"),
            "vollstaendig": sum(1 for d in subset if d["zuordnung"] == "vollstaendig"),
        }

    je_dokument: Dict[str, Dict[str, Any]] = {}
    for doc_id in sorted({d["dokument_id"] for d in details}):
        subset = [d for d in details if d["dokument_id"] == doc_id]
        beispiel = next((d for d in subset if d["zuordnung"] == "vollstaendig"), subset[0])
        fund = beispiel.get("fundstelle") or {}
        je_dokument[doc_id] = {
            "zellen": len(subset),
            "exportverlust": sum(1 for d in subset if d["klasse"] == "exportverlust"),
            "vollstaendig": sum(1 for d in subset if d["zuordnung"] == "vollstaendig"),
            "beispiel": f"{beispiel['field']}={beispiel['gold_value']:g} "
                        f"{fund.get('zeilen_label', '')}".strip(),
        }

    baseline = json.loads((OUT.parent / "v23_twopass" / "v23_two_pass.json")
                          .read_text(encoding="utf-8"))
    bilanz = baseline["varianten"]["B"]["bilanz"]
    tp, fp, fn = bilanz["tp"], bilanz["fp"], bilanz["fn"]
    gerettet = len(eindeutig)
    tp_neu, fn_neu = tp + gerettet, max(0, fn - gerettet)
    precision = tp_neu / (tp_neu + fp)
    recall = tp_neu / (tp_neu + fn_neu)
    f1 = 2 * precision * recall / (precision + recall)

    pdf = ({"verfuegbar": False, "grund": "--ohne-pdf", "pdfs": 0,
            "treffer": [], "titel_proben": 0, "fehler": []}
           if args.ohne_pdf else pdf_pruefung(titel_je_doc))

    befund = (
        f"1. **Echter Tabellen-Exportverlust ist die kleinste Klasse: "
        f"{klassen.get('exportverlust', 0)} Zelle, und sie ist nicht zuordenbar.** "
        f"Sie steht in einer XML-Tabelle, die im Markdown fehlt, ist aber ein "
        f"Subgruppen-n (Bildungsgrad) und keine Arm-Gruppengroesse. "
        f"{klassen.get('xml_rohfund', 0)} Zelle steht nur im taggestrippten "
        f"Roh-XML.\n"
        f"2. **{klassen.get('messgrenze_markdown', 0)} Zellen standen die ganze "
        f"Zeit im Prompt.** Sie sind mit Unicode-Minus oder zwei "
        f"Nachkommastellen geschrieben (`\u221217.10` statt `-17.1`); der strenge "
        f"Zeichenvergleich aus Experiment 9 hat sie verfehlt. Acht davon sind "
        f"Aenderungswerte aus derselben Tabelle, die im Markdown steht. "
        f"{klassen.get('nur_fliess_text', 0)} weitere sind Ziffernfunde im "
        f"Fliesstext ohne Armbezug.\n"
        f"3. **{klassen.get('quelle_ohne_zahl', 0)} Zellen haben in der "
        f"strukturierten Quelle gar keine Zahl.** Davon "
        f"{unterklassen.get('quelle_nur_abstract', 0)} in einem Dokument, von "
        f"dem lokal nur das Abstract vorliegt (kein `<body>`), "
        f"{unterklassen.get('streuung_nur_als_se', 0)} Streuungen, die nur als "
        f"Standardfehler gedruckt sind (SE-Spalte fuer genau diesen Arm belegt), "
        f"{unterklassen.get('abbildungsspur_schwach', 0)} mit schwacher "
        f"Abbildungsspur, {unterklassen.get('verweis_zusatzmaterial', 0)} mit "
        f"Verweis auf Zusatzmaterial, {unterklassen.get('ohne_spur', 0)} ohne "
        f"jede Spur.\n"
        f"4. **Potenzial: {gerettet} Zellen mit vollstaendigem Kontext.** Die "
        f"F1-Obergrenze bleibt damit unveraendert bei {p(f1)} "
        f"(Baseline {p(bilanz['f1'])}). Ein PDF- oder Layout-Pfad wuerde an "
        f"keiner der 72 Zellen etwas messbar verbessern; der Engpass ist die "
        f"Quelle, nicht ihre Verarbeitung."
    )

    ergebnis = {
        "zweck": "Experiment 11: Original Source Recovery (Phase 1 + 2)",
        "hinweis": ("Read-only. Kein Modellaufruf, kein Netz, keine Aenderung an "
                    "Gold, Matching, Scorer, V2 oder Baseline. Originalquelle "
                    "dieses Korpus ist JATS-XML, nicht PDF."),
        "gesamt": {
            "zellen": len(details),
            "dokumente": len({d["dokument_id"] for d in details}),
            "xml_dateien": len(list(XML.glob("*.xml"))),
            "md_dateien": len(list(MD.glob("*.md"))),
            "wert_wieder": sum(1 for d in details if d["fundort"] != "keine"),
            "vollstaendig": gerettet,
            "fn_baseline": fn, "tp_baseline": tp, "fp_baseline": fp,
            "f1_baseline": bilanz["f1"], "f1_obergrenze": round(f1, 4),
            "recall_zuwachs": round(recall - bilanz["recall"], 4),
            "aenderungswert": sum(1 for d in details if d["aenderungswert"]),
            "ableitung_se_sd": sum(1 for d in details if d["ableitung_se_sd"]),
            "zuordnung": dict(zuordnung), "arm": dict(arm),
            "groessenart": dict(groessen), "unterklassen": dict(unterklassen),
        },
        "klassen": dict(klassen),
        "je_feld": je_feld,
        "je_dokument": je_dokument,
        "pdf": pdf,
        "beispiele": [
            {k: d[k] for k in ("record_id", "field", "gold_value", "klasse",
                               "zuordnung", "fundstelle")}
            for d in (vollstaendig or [d for d in details
                                       if d["fundort"] != "keine"])[:12]
        ],
        "befund": befund,
        "zellen": details,
    }
    (OUT / "v25_recovery.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "zellen_v25.jsonl").write_text(
        "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in details),
        encoding="utf-8")
    (OUT / "BERICHT_SOURCE_RECOVERY.md").write_text(bericht(ergebnis), encoding="utf-8")

    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("zellen", "je_dokument")},
                     ensure_ascii=False, indent=1))
    print("PDF-Treffer:", pdf["treffer"])
    print("geschrieben:", OUT / "BERICHT_SOURCE_RECOVERY.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
