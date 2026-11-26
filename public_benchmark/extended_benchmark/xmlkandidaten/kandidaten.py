"""Numerische Kandidaten aus Tabellenrastern (Auftrag P1).

Jeder Kandidat traegt seine vollstaendige strukturelle Herkunft: Dokument,
Tabelle, Abschnitt, Zeilen- und Spaltenindex im Raster, Originalzelltext,
rekonstruierte Header-Kette, XML-Pfad, Spans, Parsing-Status, Warnungen und
eine Parser-Konfidenz.

Bewusst **nicht** enthalten: Arm-, Outcome- oder Zeitpunktzuordnung. Das ist
P2. Keine Referenzwerte, keine Netzaufrufe.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .parser import Dokument, Tabelle, Zelle

ZAHL = re.compile(r"(?<![\d.,])-?\d+(?:[.,]\d+)?(?![\d])")
STATISTIK_WORT = re.compile(r"\b(sd|se|ci|mean|median|n|%|range|iqr|p)\b", re.I)


@dataclass(frozen=True)
class Kandidat:
    dokument: str
    tabelle_id: str
    abschnitt: str
    zeile: int
    spalte: int
    zelltext: str
    header_kette: tuple[str, ...]
    xml_pfad: str
    rowspan: int
    colspan: int
    status: str
    konfidenz: float
    warnungen: tuple[str, ...]
    zahl: float
    zahl_text: str
    position: int
    zeilenlabel: str
    hat_statistik_label: bool

    def als_dict(self) -> dict:
        daten = asdict(self)
        daten["header_kette"] = list(self.header_kette)
        daten["warnungen"] = list(self.warnungen)
        return daten


def zahl_wert(text: str) -> float | None:
    """Wandelt eine gedruckte Zahl in einen Wert; Trenner werden erkannt."""
    roh = text.strip().replace(" ", "").replace("\u00a0", "")
    if not roh:
        return None
    if "," in roh and "." in roh:
        if roh.rfind(".") > roh.rfind(","):
            roh = roh.replace(",", "")
        else:
            roh = roh.replace(".", "").replace(",", ".")
    elif "," in roh:
        roh = roh.replace(",", ".")
    try:
        return float(roh)
    except ValueError:
        return None


def _konfidenz(tabelle: Tabelle, kette: tuple[str, ...], zelle: Zelle) -> float:
    if tabelle.status == "defekt":
        return 0.0
    wert = 1.0
    if not kette:
        wert -= 0.4
    if tabelle.status == "warnung":
        wert -= 0.2
    if not zelle.zeilenspanne_start:
        wert -= 0.1
    return round(max(wert, 0.0), 2)


def kandidaten_aus_tabelle(tabelle: Tabelle) -> list[Kandidat]:
    """Alle Zahlen in Datenzeilen, je Zahl ein Kandidat."""
    ergebnis: list[Kandidat] = []
    for zeile in tabelle.datenzeilen:
        zeilenlabel = ""
        for z in tabelle.raster[zeile]:
            if z is not None and z.text and z.zeilenspanne_start:
                zeilenlabel = z.text
                break
        for spalte in range(tabelle.spalten_anzahl):
            zelle = tabelle.zelle(zeile, spalte)
            if zelle is None or not zelle.text or not zelle.zeilenspanne_start:
                continue
            kette = tabelle.header_kette(spalte)
            kopf_text = " | ".join(kette)
            label = bool(STATISTIK_WORT.search(kopf_text) or STATISTIK_WORT.search(zelle.text))
            for treffer in ZAHL.finditer(zelle.text):
                wert = zahl_wert(treffer.group(0))
                if wert is None:
                    continue
                ergebnis.append(Kandidat(
                    dokument=tabelle.dokument,
                    tabelle_id=tabelle.tabelle_id,
                    abschnitt=tabelle.abschnitt,
                    zeile=zeile,
                    spalte=spalte,
                    zelltext=zelle.text,
                    header_kette=kette,
                    xml_pfad=tabelle.xml_pfad,
                    rowspan=zelle.rowspan,
                    colspan=zelle.colspan,
                    status=tabelle.status,
                    konfidenz=_konfidenz(tabelle, kette, zelle),
                    warnungen=tuple(tabelle.warnungen),
                    zahl=wert,
                    zahl_text=treffer.group(0),
                    position=treffer.start(),
                    zeilenlabel=zeilenlabel,
                    hat_statistik_label=label,
                ))
    return ergebnis


def kandidaten_aus_dokument(dokument: Dokument) -> list[Kandidat]:
    ergebnis: list[Kandidat] = []
    for tabelle in dokument.tabellen:
        ergebnis.extend(kandidaten_aus_tabelle(tabelle))
    return ergebnis


@dataclass
class Strukturbericht:
    dokumente: int = 0
    dokumente_mit_warnung: int = 0
    tabellen: int = 0
    tabellen_ok: int = 0
    tabellen_warnung: int = 0
    tabellen_defekt: int = 0
    tabellen_ohne_header: int = 0
    tabellen_mit_spanne: int = 0
    tabellen_nur_grafik: int = 0
    cellen: int = 0
    kandidaten: int = 0
    kandidaten_mit_headerkette: int = 0
    kandidaten_mit_statistik_label: int = 0
    warnungen: dict[str, int] = field(default_factory=dict)
    je_dokument: list[dict] = field(default_factory=list)


def struktur_bericht(dokumente: list[Dokument]) -> Strukturbericht:
    bericht = Strukturbericht(dokumente=len(dokumente))
    for dok in dokumente:
        if dok.status != "ok":
            bericht.dokumente_mit_warnung += 1
        kand = kandidaten_aus_dokument(dok)
        bericht.kandidaten += len(kand)
        bericht.kandidaten_mit_headerkette += sum(1 for k in kand if k.header_kette)
        bericht.kandidaten_mit_statistik_label += sum(1 for k in kand if k.hat_statistik_label)
        bericht.tabellen += len(dok.tabellen)
        bericht.tabellen_nur_grafik += getattr(dok, "tabellen_nur_grafik", 0)
        for tabelle in dok.tabellen:
            bericht.cellen += sum(1 for zeile in tabelle.raster for z in zeile if z is not None)
            if tabelle.status == "ok":
                bericht.tabellen_ok += 1
            elif tabelle.status == "warnung":
                bericht.tabellen_warnung += 1
            else:
                bericht.tabellen_defekt += 1
            if not tabelle.header_zeilen:
                bericht.tabellen_ohne_header += 1
            if any(z and (z.rowspan > 1 or z.colspan > 1) for zeile in tabelle.raster for z in zeile):
                bericht.tabellen_mit_spanne += 1
            for w in tabelle.warnungen:
                schluessel = re.sub(r"\d+", "N", w)[:60]
                bericht.warnungen[schluessel] = bericht.warnungen.get(schluessel, 0) + 1
        bericht.je_dokument.append({
            "dokument": dok.dokument_id,
            "status": dok.status,
            "tabellen": len(dok.tabellen),
            "tabellen_nur_grafik": getattr(dok, "tabellen_nur_grafik", 0),
            "kandidaten": len(kand),
        })
    return bericht
