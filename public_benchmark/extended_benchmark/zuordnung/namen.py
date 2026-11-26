"""Namenskandidaten fuer Arme und Outcomes (Auftrag P3a).

Sammelt moegliche Bezeichnungen aus Register, Tabellenkopf, Zeilenlabel,
Gruppenzeile, Caption und Fussnote. Jeder Kandidat traegt eine vollstaendige
Fundstelle und eine Quellenklassifikation. Es wird hier **nichts zugeordnet** -
das macht `namensaufloesung.py`.

Kein Referenzwert, keine Netz- oder Modellaufrufe.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .evidence_graph import Graph
from .spaltenfilter import ist_p_wert

# Woher ein Name stammt. `register` ist der Kontext des Records, alles andere
# kommt aus der Tabelle.
QUELLEN = ("register", "kopf", "zeilenlabel", "gruppenzeile", "caption", "fussnote")

# Woerter, die eine Kennzahl oder Formalie bezeichnen und nie ein Name sind.
# Nur Kennzahlen und Formalien. Rollenwoerter (control, intervention, group, arm)
# gehoeren **nicht** hierher: "Control" ist der haeufigste Armname ueberhaupt.
STOPP_WOERTER = {
    "mean", "median", "sd", "se", "sem", "ci", "ci95", "n", "nr", "no", "p",
    "value", "values", "total", "sum", "change", "changes", "difference",
    "differences", "table", "tables", "baseline", "follow", "up", "week",
    "weeks", "month", "months", "year", "years", "day", "days", "visit",
    "time", "point", "points", "unit", "units", "ratio", "percent",
    "percentage", "proportion", "number", "count", "counts", "na", "missing",
    "other", "none", "all",
}

MIN_ZEICHEN = 3
MAX_LAENGE = 120


@dataclass(frozen=True)
class Namenskandidat:
    """Ein Name mit Fundstelle, ohne Bewertung."""

    text: str
    quelle: str  # register | kopf | zeilenlabel | gruppenzeile | caption | fussnote
    dokument: str
    tabelle_id: str = ""
    zeile: int | None = None
    spalte: int | None = None
    detail: str = ""

    @property
    def fundstelle(self) -> str:
        ort = f"{self.dokument}"
        if self.tabelle_id:
            ort += f"/{self.tabelle_id}"
        if self.zeile is not None:
            ort += f" Z{self.zeile}"
        if self.spalte is not None:
            ort += f" S{self.spalte}"
        return ort

    def als_dict(self) -> dict:
        return {
            "text": self.text,
            "quelle": self.quelle,
            "dokument": self.dokument,
            "tabelle_id": self.tabelle_id,
            "zeile": self.zeile,
            "spalte": self.spalte,
            "detail": self.detail,
            "fundstelle": self.fundstelle,
        }


def _bereinige(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .;:,-")


def _ist_name(text: str) -> bool:
    """Grobe Plausibilitaet: kein Zahlenwert, keine Kennzahl, kein Formalismus."""
    if not text or len(text) < MIN_ZEICHEN or len(text) > MAX_LAENGE:
        return False
    if re.fullmatch(r"[-+]?\d+(?:[.,]\d+)?\s*%?", text):
        return False
    if re.fullmatch(r"[-–—]", text):
        return False
    woerter = re.findall(r"[A-Za-zÄÖÜäöüß]{2,}", text.lower())
    if not woerter:
        return False
    if all(w in STOPP_WOERTER for w in woerter):
        return False
    # Reine Kennzahlzeile wie "Mean (SD)" oder "n (%)" faellt hier durch.
    if re.fullmatch(r"(mean|median|sd|se|n|p)\s*(\(.*\))?", text.strip().lower()):
        return False
    # Auch Zeilenlabels mit Kennzahlklammer ("Age (years), mean (SD)") sind keine
    # Namen: die Klammer nennt die Statistik, nicht die Sache.
    if re.search(r"\(\s*(sd|se|sem|95\s*%\s*ci|ci|mean|median|n)\b", text.lower()):
        return False
    if re.search(r"\b(mean|median)\s*\(\s*(sd|se)\s*\)", text.lower()):
        return False
    return True


def _kopfzellen(graph: Graph) -> list[Namenskandidat]:
    kandidaten: list[Namenskandidat] = []
    gesehen: set[tuple[str, int]] = set()
    for spalte, kette in sorted(graph.kopf_je_spalte.items()):
        for tiefe, text in enumerate(kette):
            sauber = _bereinige(text)
            if not _ist_name(sauber):
                continue
            # P5a: p-Wert-Spalten sind Vergleichsspalten, keine Namen.
            if ist_p_wert(sauber):
                continue
            if (sauber.lower(), spalte) in gesehen:
                continue
            gesehen.add((sauber.lower(), spalte))
            kandidaten.append(Namenskandidat(
                text=sauber, quelle="kopf", dokument=graph.tabelle.dokument,
                tabelle_id=graph.tabelle.tabelle_id, spalte=spalte,
                detail=f"Kopfstufe {tiefe}",
            ))
    return kandidaten


def _zeilenkandidaten(graph: Graph) -> list[Namenskandidat]:
    kandidaten: list[Namenskandidat] = []
    for zeile in graph.tabelle.datenzeilen:
        for quelle, text in (("zeilenlabel", graph.label(zeile)),
                             ("gruppenzeile", graph.gruppe(zeile))):
            sauber = _bereinige(text)
            if not _ist_name(sauber):
                continue
            kandidaten.append(Namenskandidat(
                text=sauber, quelle=quelle, dokument=graph.tabelle.dokument,
                tabelle_id=graph.tabelle.tabelle_id, zeile=zeile,
                detail=f"Zeile {zeile}",
            ))
    return kandidaten


def _textkandidaten(graph: Graph) -> list[Namenskandidat]:
    kandidaten: list[Namenskandidat] = []
    for quelle, text in (("caption", graph.caption), ("caption", graph.abschnitt)):
        sauber = _bereinige(text)
        if _ist_name(sauber):
            kandidaten.append(Namenskandidat(
                text=sauber, quelle="caption", dokument=graph.tabelle.dokument,
                tabelle_id=graph.tabelle.tabelle_id,
                detail="Abschnittstitel" if text == graph.abschnitt else "Tabellenunterschrift",
            ))
    for note in graph.fussnoten:
        sauber = _bereinige(note)
        if _ist_name(sauber):
            kandidaten.append(Namenskandidat(
                text=sauber, quelle="fussnote", dokument=graph.tabelle.dokument,
                tabelle_id=graph.tabelle.tabelle_id, detail="Fussnote",
            ))
    return kandidaten


def tabellenkandidaten(graph: Graph) -> list[Namenskandidat]:
    """Alle Namenskandidaten einer Tabelle, in fester Quellenreihenfolge."""
    return _kopfzellen(graph) + _zeilenkandidaten(graph) + _textkandidaten(graph)


def registerkandidaten(record: dict) -> list[Namenskandidat]:
    """Arm- und Outcomekandidaten aus dem Registerkontext eines Records."""
    kandidaten: list[Namenskandidat] = []
    for feld in ("intervention", "comparator", "outcome"):
        sauber = _bereinige(record.get(feld, ""))
        if _ist_name(sauber):
            kandidaten.append(Namenskandidat(
                text=sauber, quelle="register", dokument=record.get("dokument", ""),
                detail=f"{record.get('record_id', '')}:{feld}",
            ))
    return kandidaten


def sammle(kandidaten: Iterable[Namenskandidat]) -> list[Namenskandidat]:
    """Duplikate entfernen: gleicher Text, gleiche Quelle, gleiche Fundstelle."""
    gesehen: set[tuple] = set()
    ergebnis: list[Namenskandidat] = []
    for k in kandidaten:
        schluessel = (k.text.lower(), k.quelle, k.dokument, k.tabelle_id, k.zeile, k.spalte)
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        ergebnis.append(k)
    return ergebnis
