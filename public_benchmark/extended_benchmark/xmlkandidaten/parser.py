"""Toleranter XML-Leser und Tabellenraster (Auftrag P1).

Kein Bezug auf Referenzwerte, keine Netz-, keine Modellaufrufe. Der Leser
baut aus jedem Dokument einen einfachen Baum; Tabellen werden ueber
``thead``/``tbody``/``tfoot``, mehrzeilige Koepfe und ``rowspan``/``colspan``
in ein Raster ueberfuehrt, in dem jede Zelle ihre Rasterposition kennt.

Oeffentliche Schnittstelle:
    lade_dokument(pfad) -> Dokument
    Dokument.tabellen -> list[Tabelle]
    Tabelle.raster -> list[list[Zelle | None]]
    Tabelle.header_kette(spalte) -> tuple[str, ...]
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

MAX_SPANNE = 200
ERSATZZEICHEN = "\ufffd"
LEERZELLE = re.compile(r"\s+")


# --------------------------------------------------------------------------
# Baum
# --------------------------------------------------------------------------


@dataclass(eq=False)  # Identitaet statt Strukturvergleich (eltern-Zyklus)
class Knoten:
    tag: str
    attrib: dict[str, str] = field(default_factory=dict)
    kinder: list["Knoten"] = field(default_factory=list)
    text: str = ""
    tail: str = ""
    eltern: "Knoten | None" = None

    def finde(self, tag: str) -> "Knoten | None":
        for kind in self.kinder:
            if kind.tag == tag:
                return kind
        return None

    def finde_alle(self, tag: str) -> list["Knoten"]:
        return [k for k in self.kinder if k.tag == tag]

    def alle(self, tag: str) -> list["Knoten"]:
        treffer = []
        for kind in self.kinder:
            if kind.tag == tag:
                treffer.append(kind)
            treffer.extend(kind.alle(tag))
        return treffer

    def elternkette(self) -> list["Knoten"]:
        kette, k = [], self.eltern
        while k is not None:
            kette.append(k)
            k = k.eltern
        return kette


def _aus_element(el: ET.Element, eltern: Knoten | None = None) -> Knoten:
    k = Knoten(el.tag, dict(el.attrib), [], el.text or "", el.tail or "", eltern)
    k.kinder = [_aus_element(kind, k) for kind in el]
    return k


class _HtmlLeser(HTMLParser):
    """Rueckfall fuer defektes XML: baut denselben Baum, sammelt Warnungen."""

    def __init__(self, warnungen: list[str]) -> None:
        super().__init__(convert_charrefs=True)
        self.warnungen = warnungen
        self.wurzel = Knoten("dokument")
        self.stapel = [self.wurzel]

    def handle_starttag(self, tag: str, attrs) -> None:
        k = Knoten(tag, {a: (b or "") for a, b in attrs}, [], "", "", self.stapel[-1])
        self.stapel[-1].kinder.append(k)
        if tag not in ("break", "br", "img", "meta", "link", "hr"):
            self.stapel.append(k)

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.stapel) - 1, 0, -1):
            if self.stapel[i].tag == tag:
                del self.stapel[i:]
                return
        self.warnungen.append(f"unerwartetes Ende </{tag}>")

    def handle_data(self, daten: str) -> None:
        if not daten:
            return
        aktuell = self.stapel[-1]
        if aktuell.kinder:
            letztes = aktuell.kinder[-1]
            letztes.tail += daten
        else:
            aktuell.text += daten


def _text_von(k: Knoten, warnungen: list[str], tiefe: int = 0) -> str:
    """Zelltext: ``break`` wird Leerzeichen, verschachtelte Tabelle markiert."""
    if k.tag == "break":
        return " "
    teile = [k.text]
    for kind in k.kinder:
        if kind.tag in ("table", "table-wrap") and tiefe >= 0:
            warnungen.append("verschachtelte Tabelle im Zelltext")
        teile.append(_text_von(kind, warnungen, tiefe + 1))
        teile.append(kind.tail)
    return "".join(teile)


def _normalisiere(text: str) -> str:
    return LEERZELLE.sub(" ", text).strip()


# --------------------------------------------------------------------------
# Raster
# --------------------------------------------------------------------------


@dataclass
class Zelle:
    text: str
    zeile: int
    spalte: int
    rowspan: int
    colspan: int
    tag: str  # td oder th
    reihenfolge: int
    zeilenspanne_start: bool  # True = Ankerzelle, False = von oben links ueberdeckt


@dataclass
class Tabelle:
    dokument: str
    tabelle_id: str
    label: str
    caption: str
    abschnitt: str
    status: str  # ok | warnung | defekt
    warnungen: list[str]
    raster: list[list[Zelle | None]]
    header_zeilen: list[int]
    kopf_roh: list[list[str]]
    xml_pfad: str

    @property
    def zeilen_anzahl(self) -> int:
        return len(self.raster)

    @property
    def spalten_anzahl(self) -> int:
        return max((len(z) for z in self.raster), default=0)

    def zelle(self, zeile: int, spalte: int) -> Zelle | None:
        if 0 <= zeile < len(self.raster):
            zeile_liste = self.raster[zeile]
            if 0 <= spalte < len(zeile_liste):
                return zeile_liste[spalte]
        return None

    def header_kette(self, spalte: int) -> tuple[str, ...]:
        """Kopftexte von oben nach unten, ohne Wiederholungen durch Spans."""
        kette: list[str] = []
        for zeile in self.header_zeilen:
            z = self.zelle(zeile, spalte)
            if z is None or not z.text:
                continue
            if kette and kette[-1] == z.text:
                continue
            kette.append(z.text)
        return tuple(kette)

    @property
    def datenzeilen(self) -> list[int]:
        return [i for i in range(self.zeilen_anzahl) if i not in self.header_zeilen]


@dataclass
class Dokument:
    pfad: str
    dokument_id: str
    status: str
    warnungen: list[str]
    tabellen: list[Tabelle]
    quelltext_groesse: int
    tabellen_nur_grafik: int = 0  # table-wrap mit Abbildung, ohne <table>-Inhalt

    @property
    def anzahl_tabellen(self) -> int:
        return len(self.tabellen)


def _spanne(z: Knoten, name: str, warnungen: list[str]) -> int:
    wert = z.attrib.get(name, "1")
    try:
        zahl = int(str(wert).strip() or "1")
    except ValueError:
        warnungen.append(f"ungueltiger {name}={wert!r}")
        return 1
    if zahl < 1:
        return 1
    if zahl > MAX_SPANNE:
        warnungen.append(f"{name}={zahl} gekappt auf {MAX_SPANNE}")
        return MAX_SPANNE
    return zahl


def _zeilen_von(tabelle: Knoten) -> list[Knoten]:
    """Alle tr in Dokumentreihenfolge, Abschnitte thead/tbody/tfoot zuerst."""
    zeilen: list[Knoten] = []
    for kind in tabelle.kinder:
        if kind.tag == "tr":
            zeilen.append(kind)
        elif kind.tag in ("thead", "tbody", "tfoot"):
            zeilen.extend(k for k in kind.kinder if k.tag == "tr")
    if not zeilen:
        # Manche Tabellen haben tr tiefer verschachtelt (defekt, aber lesbar).
        zeilen = tabelle.alle("tr")
    return zeilen


def _raster(tabelle: Knoten, warnungen: list[str]) -> tuple[list[list[Zelle | None]], list[int], list[list[str]]]:
    trs = _zeilen_von(tabelle)
    belegt: dict[tuple[int, int], Zelle] = {}
    reihenfolge = 0
    max_spalte = 0
    kopf_roh: list[list[str]] = []
    for r, tr in enumerate(trs):
        spalte = 0
        texte: list[str] = []
        for zelle in [k for k in tr.kinder if k.tag in ("td", "th")]:
            while (r, spalte) in belegt:
                spalte += 1
            rs = _spanne(zelle, "rowspan", warnungen)
            cs = _spanne(zelle, "colspan", warnungen)
            text = _normalisiere(_text_von(zelle, warnungen))
            if ERSATZZEICHEN in text:
                warnungen.append(f"Ersatzzeichen in Zelle ({ERSATZZEICHEN})")
            z = Zelle(text, r, spalte, rs, cs, zelle.tag, reihenfolge, True)
            reihenfolge += 1
            texte.append(text)
            for dr in range(rs):
                for dc in range(cs):
                    ziel = (r + dr, spalte + dc)
                    if ziel in belegt:
                        warnungen.append(f"Zellueberlappung bei ({ziel[0]},{ziel[1]})")
                        continue
                    belegt[ziel] = z if (dr == 0 and dc == 0) else Zelle(
                        text, r + dr, spalte + dc, 1, 1, z.tag, z.reihenfolge, False)
            spalte += cs
            max_spalte = max(max_spalte, spalte)
        kopf_roh.append(texte)
    if not belegt:
        return [], [], kopf_roh
    zeilen_max = max(r for r, _ in belegt) + 1
    raster: list[list[Zelle | None]] = [[None] * max_spalte for _ in range(zeilen_max)]
    for (r, c), z in belegt.items():
        raster[r][c] = z

    # Kopfzeilen: thead, sonst fuehrende Zeilen, die nur th enthalten.
    thead = tabelle.finde("thead")
    header: list[int] = []
    if thead is not None:
        header = [i for i, tr in enumerate(trs) if tr in thead.finde_alle("tr")]
        if not header:
            header = [i for i, tr in enumerate(trs) if 0 == i]
    if not header:
        for i, tr in enumerate(trs[:3]):
            zellen = [k for k in tr.kinder if k.tag in ("td", "th")]
            if zellen and all(k.tag == "th" for k in zellen):
                header.append(i)
            elif zellen:
                break
    return raster, header, kopf_roh


def _abschnitt(knoten: Knoten) -> str:
    for eltern in [knoten, *knoten.elternkette()]:
        if eltern.tag == "sec":
            titel = eltern.finde("title")
            if titel is not None:
                return _normalisiere(_text_von(titel, []))
    for eltern in knoten.elternkette():
        if eltern.tag in ("body", "article"):
            titel = eltern.finde("title")
            if titel is not None:
                return _normalisiere(_text_von(titel, []))
    return ""


def _baue_tabelle(wrap: Knoten, tabelle: Knoten, dokument_id: str, pfad: str) -> Tabelle:
    warnungen: list[str] = []
    raster, header, kopf_roh = _raster(tabelle, warnungen)
    status = "ok"
    if not raster:
        status = "defekt"
        warnungen.append("keine Zellen erkannt")
    elif warnungen:
        status = "warnung"
    label = ""
    caption = ""
    if wrap is not tabelle:
        lab = wrap.finde("label")
        if lab is not None:
            label = _normalisiere(_text_von(lab, []))
        cap = wrap.finde("caption")
        if cap is not None:
            caption = _normalisiere(_text_von(cap, []))
    if not header:
        warnungen.append("ohne Kopfzeile")
        if status == "ok":
            status = "warnung"
    # Rechteckigkeit pruefen (Luecken im Raster).
    luecken = sum(1 for zeile in raster for z in zeile if z is None)
    if luecken:
        warnungen.append(f"{luecken} Rasterluecken")
        status = "warnung" if status == "ok" else status
    # Deckt die Kopfzeile alle Datenspalten ab? Sonst ist die Kopfzuordnung
    # spaltenverschoben (haeufig bei konvertierten JATS-Tabellen).
    breite = max((len(zeile) for zeile in raster), default=0)
    for index in header:
        if index >= len(kopf_roh):
            continue
        deckung = sum(max(1, (z.colspan if z else 1)) for zeile in [raster[index]] for z in zeile if z)
        if breite and deckung < breite:
            warnungen.append(f"Kopf deckt {deckung} von {breite} Spalten")
            status = "warnung" if status == "ok" else status
            break
    return Tabelle(
        dokument=dokument_id,
        tabelle_id=(wrap.attrib.get("id") or tabelle.attrib.get("id") or f"tabelle{len(dokument_id)}"),
        label=label,
        caption=caption,
        abschnitt=_abschnitt(wrap if wrap is not tabelle else tabelle),
        status=status,
        warnungen=warnungen,
        raster=raster,
        header_zeilen=header,
        kopf_roh=kopf_roh,
        xml_pfad=pfad,
    )


def _tabellen_finden(wurzel: Knoten) -> list[tuple[Knoten, Knoten]]:
    """(wrap, table)-Paare; Tabellen ohne wrap werden ebenfalls erfasst."""
    paare: list[tuple[Knoten, Knoten]] = []
    in_wrap: set[int] = set()
    for wrap in wurzel.alle("table-wrap"):
        for tabelle in wrap.alle("table"):
            paare.append((wrap, tabelle))
            in_wrap.add(id(tabelle))
    for tabelle in wurzel.alle("table"):
        if id(tabelle) not in in_wrap:
            paare.append((tabelle, tabelle))
    return paare


def lade_dokument(pfad: str | Path) -> Dokument:
    """Liest ein Dokument; faellt bei defektem XML auf einen toleranten Leser zurueck."""
    pfad = Path(pfad)
    roh = pfad.read_bytes()
    warnungen: list[str] = []
    text = None
    for kodierung in ("utf-8", "latin-1"):
        try:
            text = roh.decode(kodierung)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = roh.decode("utf-8", errors="replace")
        warnungen.append("Kodierung unbekannt, Ersatzzeichen eingesetzt")
    if ERSATZZEICHEN in text:
        warnungen.append("Ersatzzeichen im Dokumenttext")

    wurzel: Knoten
    status = "ok"
    try:
        wurzel = _aus_element(ET.fromstring(text))
    except ET.ParseError as fehler:
        warnungen.append(f"XML defekt ({fehler}); toleranter Leser")
        leser = _HtmlLeser(warnungen)
        leser.feed(text)
        leser.close()
        wurzel = leser.wurzel
        status = "warnung"

    paare = _tabellen_finden(wurzel)
    tabellen = [_baue_tabelle(wrap, tabelle, pfad.stem, pfad.name) for wrap, tabelle in paare]
    mit_tabelle = {id(wrap) for wrap, _ in paare}
    nur_grafik = sum(1 for wrap in wurzel.alle("table-wrap")
                     if id(wrap) not in mit_tabelle and wrap.alle("graphic"))
    if any(t.status == "defekt" for t in tabellen) and status == "ok":
        status = "warnung"
    return Dokument(
        pfad=str(pfad),
        dokument_id=pfad.stem,
        status=status,
        warnungen=warnungen,
        tabellen=tabellen,
        quelltext_groesse=len(roh),
        tabellen_nur_grafik=nur_grafik,
    )
