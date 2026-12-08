"""Deterministische Effekt- und Armlesung - ohne Modell.

Warum dieses Modul existiert: zwei Faelle sind keine Sprachaufgabe.

1. **Mittelwerttabellen mit ANOVA-Kopf** (S004). Der Modellpfad liest daraus
   null Zeilen, bei 24.000 und bei 60.000 Zeichen (Phase 5, belegt). Der
   Content-Stream liest dieselbe Tabelle Zelle fuer Zelle; die Arme sind in
   Phase E4 am gerenderten Bild zu 20/20 geprueft. Was fehlt, ist die
   Fallzahl je Arm - die Tabelle druckt nur `M (SD)`. Also werden die Arme
   gelesen und der Effekt bleibt leer: eine Zahl ohne n ist nicht rechenbar,
   und geraten wird nicht.

2. **Regressionstabellen mit ausgewiesenen Spalten** ("Coefficient", "SE",
   "p-value"). Hier ist die Spaltenbedeutung im Kopf benannt, also ist die
   Zuordnung Zahl -> Groesse eindeutig. Tabellen mit mehreren Koeffizienten
   je Zeile in Klammernform werden bewusst NICHT gelesen: dort ist ohne
   Spaltenkopf nicht entscheidbar, welche Klammer der Standardfehler ist.

Grundsaetze:

* Jede Zeile traegt ihren Beleg (`quote`, Zeichenposition) und ihre Herkunft
  (`extraction_kind='deterministic'`).
* Unsicherheit wird benannt (`confidence`), nicht geglaettet.
* Es wird nie ein Effekt gerechnet, wo eine Zutat fehlt.
* Dubletten (S004: Table 3 = Table 2) zaehlen einmal.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from ..models import StudyEffect

EXTRACTOR = "meta-deterministic/1"

_MUSTER_ZAHL = re.compile(r"^[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?$")
_SPALTEN = re.compile(r"\s{2,}")
# Tabellenbeschriftung: sie unterscheidet zwei Tabellen mit gleichem
# Zeilenlabel (S002: "Scale DVs" steht in A.11 und A.12 mit anderen Werten).
_CAPTION = re.compile(r"^\s*(Table|Tabelle)\s+[A-Z0-9][\w.\-]*\s*:")


def _zahl(text: str) -> Optional[float]:
    text = (text or "").strip().replace(",", ".")
    if not text or not _MUSTER_ZAHL.match(text):
        return None
    try:
        return float(text)
    except ValueError:
        return None


# --------------------------------------------------------------------------
# 1. Regressionstabellen mit benannten Spalten
# --------------------------------------------------------------------------

def _kopf_ist_regression(zeile: str) -> bool:
    tief = zeile.lower()
    hat_koeffizient = ("coefficient" in tief or "coef" in tief
                       or "estimate" in tief)
    hat_se = bool(re.search(r"(^|\s)se(\s|$)|standard\s*error", tief))
    return hat_koeffizient and hat_se


def _zeilen_span(text: str, roh: str, pos: int) -> Tuple[int, int]:
    """Span der GESTRIPPTEN Zeile im Volltext, gegen den Text geprueft.

    `quote` wird gestrippt gespeichert (`roh.strip()`). Der Span muss deshalb
    auf demselben gestrippten Text liegen: mit `pos` als Zeilenanfang zeigte
    er auf den fuehrenden Leerraum, und `validation.run_validation` konnte
    den Beleg nicht reproduzieren (quote_mismatch, 4 Blocker im Lauf
    2026-12-08). Der Zaehler `pos` unterstellt einen Ein-Zeichen-Umbruch;
    stimmt er nicht (CRLF, eingesprengte Bloecke), entscheidet die
    Textsuche. Kein Treffer -> (-1, -1), also "kein Beleg" statt falscher
    Span.
    """
    quote = (roh or "").strip()
    if not quote:
        return -1, -1
    links = len(roh) - len(roh.lstrip())
    treffer = text.find(roh) if text else -1
    kandidaten = [pos + links]
    if treffer >= 0:
        kandidaten.append(treffer + links)
    for start in kandidaten:
        if start >= 0 and text[start:start + len(quote)] == quote:
            return start, start + len(quote)
    return -1, -1


def regression_zeilen(text: str, quelle: str = "",
                      source_text_id: str = "") -> List[StudyEffect]:
    """Zeilen einer Tabelle, deren Kopf Koeffizient und SE benennt.

    Gelesen wird nur die Zeilenform `Label  wert  se [p]` mit mindestens zwei
    Leerzeichen als Spaltentrenner. Alles andere bleibt ungelesen - lieber
    keine Zeile als eine falsch zugeordnete Spalte.
    """
    zeilen = (text or "").splitlines()
    ergebnis: List[StudyEffect] = []
    versatz = 0
    i = 0
    caption = ""
    while i < len(zeilen):
        zeile = zeilen[i]
        if _CAPTION.match(zeile):
            caption = zeile.strip()
        if not _kopf_ist_regression(zeile):
            versatz += len(zeile) + 1
            i += 1
            continue
        # Kopf gefunden: Leerzeilen ueberspringen, dann die Datenzeilen bis
        # zur ersten Zeile lesen, die keine zwei Zahlen mehr traegt.
        j = i + 1
        pos = versatz + len(zeile) + 1
        while j < len(zeilen) and not zeilen[j].strip():
            pos += 1
            j += 1
        while j < len(zeilen) and zeilen[j].strip():
            roh = zeilen[j]
            teile = [t for t in _SPALTEN.split(roh.strip()) if t]
            zahlen = []
            label_teile = []
            for teil in teile:
                wert = _zahl(teil)
                if wert is None:
                    if zahlen:
                        break
                    label_teile.append(teil)
                else:
                    zahlen.append(wert)
            label = " ".join(label_teile).strip()
            if not label or len(zahlen) < 2:
                break  # Ende dieses Tabellenblocks, nicht der Tabelle selbst
            if label and len(zahlen) >= 2:
                effekt, se = zahlen[0], zahlen[1]
                if se > 0:
                    quote = roh.strip()
                    start, ende = _zeilen_span(text, roh, pos)
                    ergebnis.append(StudyEffect(
                        source_id=quelle,
                        source_text_id=source_text_id,
                        outcome=label,
                        comparison="",
                        effect_type="beta",
                        effect=effekt,
                        se=se,
                        # Die zweite Tabellenzahl ist die gedruckte
                        # Streuung, nicht aus einem Intervall gerechnet.
                        se_source="reported",
                        raw_value="%s (%s)" % (zahlen[0], zahlen[1]),
                        raw_unit="coefficient_with_se",
                        transformation="identity",
                        # Span deckt genau `quote`, nicht den Leerraum davor.
                        quote=quote,
                        quote_start=start,
                        quote_end=ende,
                        extractor=EXTRACTOR,
                        extraction_kind="deterministic",
                        section=caption,
                        # Der Spaltenkopf benennt beide Groessen; die
                        # Zuordnung ist damit belegt, nicht die Richtung.
                        confidence="exact",
                    ))
            pos += len(roh) + 1
            j += 1
        versatz = pos
        i = j
    return ergebnis


# --------------------------------------------------------------------------
# 2. Armwerte aus Mittelwerttabellen (Content-Stream)
# --------------------------------------------------------------------------

def _arm_zellen(pdf_pfad: str) -> List:
    from ..research.pdf_content import msd_zellen_contentstream

    return [z for z in msd_zellen_contentstream(str(pdf_pfad))
            if getattr(z, "faktor", "") and getattr(z, "level", "")]


def arm_zeilen(pdf_pfad: str, quelle: str = "",
               source_text_id: str = "") -> List[StudyEffect]:
    """Je Zeile und Faktor ein Armpaar, wenn genau zwei Stufen gelesen sind.

    Der Effekt bleibt `None`: die Tabelle nennt keine Fallzahl je Arm, und
    ohne n ist der standardisierte Mittelwertsunterschied nicht bestimmbar.
    Die Zeile traegt damit die Armwerte (das ist der Fortschritt) und
    benennt offen, was fehlt.
    """
    zellen = _arm_zellen(pdf_pfad)
    gruppen: Dict[Tuple[str, str], Dict[str, Tuple[float, float]]] = {}
    for zelle in zellen:
        zeile = str(getattr(zelle, "zeile", "") or "").strip()
        faktor = str(getattr(zelle, "faktor", "") or "").strip()
        stufe = str(getattr(zelle, "level", "") or "").strip()
        m = _zahl(str(getattr(zelle, "mittelwert", "") or ""))
        sd = _zahl(str(getattr(zelle, "streuung", "") or ""))
        if not (zeile and faktor and stufe) or m is None or sd is None:
            continue
        schluessel = (zeile, faktor)
        # Dublette: derselbe Wert in derselben Zeile/Faktor-Kombination wird
        # nur einmal gezaehlt (S004: Table 3 = Table 2).
        gruppen.setdefault(schluessel, {}).setdefault(stufe, (m, sd))

    ergebnis: List[StudyEffect] = []
    for (zeile, faktor), stufen in sorted(gruppen.items()):
        if len(stufen) != 2:
            continue  # einseitiger Arm: keine Rechnung, keine Zeile
        (label1, (m1, sd1)), (label2, (m2, sd2)) = sorted(stufen.items())
        ergebnis.append(StudyEffect(
            source_id=quelle,
            source_text_id=source_text_id,
            outcome=zeile,
            # Der Faktor gehoert in den Vergleich: sonst sind zwei Zeilen mit
            # gleichem Outcome (Message Source / Message Label) nicht zu
            # unterscheiden, und die Armzuordnung waere nicht mehr pruefbar.
            comparison="%s vs. %s (%s)" % (label1, label2, faktor),
            effect_type="",
            effect=None,
            se=None,
            arm1_label=label1, arm1_mean=m1, arm1_sd=sd1,
            arm2_label=label2, arm2_mean=m2, arm2_sd=sd2,
            raw_value="%s %.2f (%.2f) / %s %.2f (%.2f)"
                      % (label1, m1, sd1, label2, m2, sd2),
            raw_unit="arm_mean_sd",
            transformation="",
            quote="%s | %s" % (zeile, faktor),
            extractor=EXTRACTOR,
            extraction_kind="deterministic",
            confidence="uncertain",
            rejection_reason="Fallzahl je Arm nicht berichtet",
        ))
    return ergebnis


# --------------------------------------------------------------------------
# 3. Einstieg fuer den Extraktor
# --------------------------------------------------------------------------

def rows_for_document(pdf_pfad: str, text: str = "", quelle: str = "",
                      source_text_id: str = "") -> List[StudyEffect]:
    """Armwerte (PDF) plus Regressionstabellen (Text), ohne Modellaufruf."""
    rows: List[StudyEffect] = []
    if pdf_pfad:
        try:
            rows += arm_zeilen(pdf_pfad, quelle, source_text_id)
        except Exception:  # ein Lesefehler darf den Lauf nicht kippen
            pass
    if text:
        rows += regression_zeilen(text, quelle, source_text_id)
    return rows
