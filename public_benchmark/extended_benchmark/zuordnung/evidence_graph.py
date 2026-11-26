"""Evidenzgraph (Auftrag P2).

Statt eine Zahl sofort einem Arm zuzuweisen, werden zuerst die strukturellen
Beziehungen einer Tabelle erfasst: Kopfzelle deckt Spalte, Zeilenlabel gehoert
zur Zeile, Caption/Fussnote gehoert zur Tabelle, Abschnittstitel umgibt sie.
Jede Zuordnung muss anschliessend ueber einen dieser Belege laufen.

Keine Referenzwerte, keine Netz- oder Modellaufrufe.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..xmlkandidaten.parser import Tabelle, Zelle

ZAHL = re.compile(r"(?<![\d.,])-?\d+(?:[.,]\d+)?(?![\d])")
PLUSMINUS = re.compile(r"[±]|\+/-|\+-")


@dataclass(frozen=True)
class Beleg:
    """Ein struktureller Beleg mit Fundstelle."""

    art: str  # kopf | zeilenlabel | caption | fussnote | abschnitt
    text: str
    zeile: int | None = None
    spalte: int | None = None
    detail: str = ""


@dataclass
class Graph:
    """Knoten und Kanten einer Tabelle, ohne Bewertung."""

    tabelle: Tabelle
    kopf_je_spalte: dict[int, tuple[str, ...]] = field(default_factory=dict)
    label_je_zeile: dict[int, str] = field(default_factory=dict)
    gruppe_je_zeile: dict[int, str] = field(default_factory=dict)
    caption: str = ""
    abschnitt: str = ""
    fussnoten: list[str] = field(default_factory=list)

    def kopf(self, spalte: int) -> tuple[str, ...]:
        return self.kopf_je_spalte.get(spalte, ())

    def label(self, zeile: int) -> str:
        return self.label_je_zeile.get(zeile, "")

    def gruppe(self, zeile: int) -> str:
        """Text der Gruppenzeile (Zeitsprung, Blocktitel), die ueber dieser Zeile steht."""
        return self.gruppe_je_zeile.get(zeile, "")

    def belege_der_zelle(self, zeile: int, spalte: int) -> list[Beleg]:
        """Alle Belege, die zu einer Rasterzelle gehoeren (ohne Bewertung)."""
        belege: list[Beleg] = []
        kette = self.kopf(spalte)
        if kette:
            belege.append(Beleg("kopf", " | ".join(kette), zeile=None, spalte=spalte,
                                detail=f"Spalte {spalte}"))
        label = self.label(zeile)
        if label:
            belege.append(Beleg("zeilenlabel", label, zeile=zeile, spalte=None,
                                detail=f"Zeile {zeile}"))
        gruppe = self.gruppe(zeile)
        if gruppe and gruppe != label:
            belege.append(Beleg("gruppenzeile", gruppe, zeile=zeile, spalte=None,
                                detail=f"Gruppenzeile ueber Zeile {zeile}"))
        if self.caption:
            belege.append(Beleg("caption", self.caption, detail="Tabellenunterschrift"))
        if self.abschnitt:
            belege.append(Beleg("abschnitt", self.abschnitt, detail="Abschnittstitel"))
        for note in self.fussnoten:
            belege.append(Beleg("fussnote", note, detail="Fussnote"))
        return belege


def _einzelzellzeilen(tabelle: Tabelle) -> list[tuple[int, str]]:
    """Zeilen mit nur einem verschiedenen Text (auch ueber colspans hinweg).

    Zahlen im Text sind erlaubt - Gruppenzeilen heissen haeufig "4-month
    follow-up"; ohne verschiedene Wertespalten tragen sie keine Daten. Eine
    ueber die Zeile gespannte Zelle erscheint im Raster mehrfach mit gleichem
    Text und zaehlt deshalb als eine Zelle.
    """
    treffer: list[tuple[int, str]] = []
    for zeile in tabelle.datenzeilen:
        texte = {z.text.strip() for z in tabelle.raster[zeile] if z is not None and z.text.strip()}
        if len(texte) == 1:
            treffer.append((zeile, next(iter(texte))))
    return treffer


def _trenne_gruppen_und_noten(tabelle: Tabelle) -> tuple[dict[int, str], list[str]]:
    """Einzelzellzeilen vor den Daten sind Gruppenzeilen, danach Fussnoten.

    Gruppenzeilen ("4-month follow-up", "Vegetable intake") gelten fuer die
    folgenden Datenzeilen; Fussnoten stehen nach der letzten Datenzeile.
    """
    einzel = _einzelzellzeilen(tabelle)
    if not einzel:
        return {}, []
    breit = [zeile for zeile in tabelle.datenzeilen
             if len({z.text.strip() for z in tabelle.raster[zeile]
                     if z is not None and z.text.strip()}) >= 2]
    letzte = max(breit) if breit else -1
    gruppen = {zeile: text for zeile, text in einzel if zeile < letzte}
    noten = [text for zeile, text in einzel if zeile > letzte]
    return gruppen, noten


def baue_graph(tabelle: Tabelle) -> Graph:
    g = Graph(tabelle=tabelle, caption=tabelle.caption, abschnitt=tabelle.abschnitt)
    for spalte in range(tabelle.spalten_anzahl):
        g.kopf_je_spalte[spalte] = tabelle.header_kette(spalte)
    for zeile in tabelle.datenzeilen:
        label = ""
        for z in tabelle.raster[zeile]:
            if z is not None and z.text and z.zeilenspanne_start:
                label = z.text
                break
        g.label_je_zeile[zeile] = label
    gruppen, noten = _trenne_gruppen_und_noten(tabelle)
    aktuell = ""
    for zeile in tabelle.datenzeilen:
        if zeile in gruppen:
            aktuell = gruppen[zeile]
            continue
        if aktuell:
            g.gruppe_je_zeile[zeile] = aktuell
    g.fussnoten = noten
    return g


# --------------------------------------------------------------------------
# Zellrollen: welche Zahl in einer Zelle ist welche Kennzahl?
# --------------------------------------------------------------------------


def _rolle_aus_hinweis(hinweis: str) -> str:
    """Kennzahl aus einem Texthinweis (Kopf oder Zeilenlabel)."""
    text = (hinweis or "").lower()
    if re.search(r"\bsd\b|standard deviation", text):
        return "sd"
    if re.search(r"\bse\b|standard error", text):
        return "se"
    if re.search(r"\bci\b|confidence", text):
        return "ci_unten"
    if re.search(r"\b(mean|median|mittelwert)\b", text):
        return "mean"
    if re.fullmatch(r"\s*n\s*(=\s*\d+)?\s*", text):
        return "n"
    return ""


def rollen_im_zelltext(
    zelltext: str,
    kopfkette: tuple[str, ...],
    zeilenlabel: str = "",
) -> list[tuple[str, str]]:
    """(Zahltext, Rolle) in Textreihenfolge.

    Rollen: mean, sd, se, ci_unten, ci_oben, n, events, percent, unbekannt.
    Die Rolle kommt aus der Schreibweise (``12±6``, ``12 (6)``), aus dem
    Spaltenkopf **und** aus dem Zeilenlabel - viele Tabellen stellen die
    Kennzahl in die Zeile ("Mean", "SD") und den Arm in den Kopf.
    """
    kopf = (" ".join(kopfkette) + " " + (zeilenlabel or "")).lower()
    text = zelltext
    zahlen = [(m.group(0), m.start()) for m in ZAHL.finditer(text)]
    rollen: list[tuple[str, str]] = []

    if "±" in text or PLUSMINUS.search(text):
        # mean ± sd
        if len(zahlen) >= 2:
            return [(zahlen[0][0], "mean"), (zahlen[1][0], "sd")] + [
                (z, "unbekannt") for z, _ in zahlen[2:]]
        return [(zahlen[0][0], "unbekannt")]

    klammer = re.match(r"^\s*(-?\d+(?:[.,]\d+)?)\s*\((?P<innen>[^)]*)\)", text)
    if klammer and len(zahlen) >= 2:
        innen = klammer.group("innen")
        if len(ZAHL.findall(innen)) >= 2:
            rollen = [(zahlen[0][0], "mean"), (zahlen[1][0], "ci_unten"), (zahlen[2][0], "ci_oben")]
            return rollen + [(z, "unbekannt") for z, _ in zahlen[3:]]
        if re.fullmatch(r"\s*n\s*(=\s*\d+)?\s*", (zeilenlabel or kopf).strip()):
            # Klammer nach einer Zahl ist keine Stichprobe: Rolle bleibt offen.
            return [(zahlen[0][0], "unbekannt"), (zahlen[1][0], "unbekannt")] + [
                (z, "unbekannt") for z, _ in zahlen[2:]]
        rolle = _rolle_aus_hinweis(kopf) or "unbekannt"
        if rolle == "unbekannt" and "%" in kopf:
            rolle = "percent"
        return [(zahlen[0][0], "mean" if rolle in ("sd", "se", "ci_unten") else rolle),
                (zahlen[1][0], rolle)] + [(z, "unbekannt") for z, _ in zahlen[2:]]

    if len(zahlen) == 1:
        zahl = zahlen[0][0]
        if "%" in text:
            rolle = "percent"
        elif re.fullmatch(r"\s*n\s*=\s*-?\d+(?:[.,]\d+)?\s*", text, re.I):
            rolle = "n"
        elif re.search(r"\bsd\b|standard deviation", kopf):
            rolle = "sd"
        elif re.search(r"\bse\b|standard error", kopf):
            rolle = "se"
        elif re.search(r"\bci\b|confidence", kopf):
            rolle = "ci_unten"
        else:
            rolle = _rolle_aus_hinweis(kopf) or "unbekannt"
        return [(zahl, rolle)]

    return [(z, "unbekannt") for z, _ in zahlen]


def rolle_an_position(
    zelltext: str,
    kopfkette: tuple[str, ...],
    position: int,
    zeilenlabel: str = "",
) -> tuple[str, str]:
    """Rolle der Zahl, die an dieser Textposition beginnt."""
    rollen = rollen_im_zelltext(zelltext, kopfkette, zeilenlabel)
    for i, m in enumerate(ZAHL.finditer(zelltext)):
        if m.start() == position:
            return rollen[i] if i < len(rollen) else ("", "unbekannt")
    return "", "unbekannt"


def kopf_enthaelt_arm(graph: Graph, spalte: int, arm_namen: list[str], zeile: int | None = None) -> str:
    """Welcher Arm steht im Kopf dieser Spalte? Leerstring, wenn keiner."""
    for name in arm_namen:
        if not name:
            continue
        for teil in graph.kopf(spalte):
            if name.lower() in teil.lower():
                return name
    return ""
