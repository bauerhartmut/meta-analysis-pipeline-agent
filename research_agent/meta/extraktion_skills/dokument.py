"""Ein Artikel mit festen Koordinaten: Absaetze P1.., Tabellen T1.., Zeilen R1.., Spalten C1..

Modell und Codepruefung sehen dieselben Koordinaten. Die Pruefung liest die
Stelle aber immer selbst aus dem XML und nie aus der Modellantwort.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import cached_property
from typing import Dict, List, Optional, Tuple

ZAHL = r"[-−–]?\s?\d*[.,]?\d+"
WERT = re.compile(rf"^\W*(?:{ZAHL}.*|[-−–—]+|1)$")


def normal(text: str) -> str:
    """Vergleichsform: klein, nur Buchstaben und Ziffern."""
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


_BLOCK = {"p", "title", "sec", "td", "th", "tr", "label", "caption", "list-item", "break", "abstract"}


def glatt(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _stuecke(knoten):
    yield knoten.text or ""
    for kind in knoten:
        yield from _stuecke(kind)
        if kind.tag in _BLOCK:
            yield " "           # sonst klebt "depression.Methods" zusammen
        yield kind.tail or ""


def _text(knoten) -> str:
    return glatt("".join(_stuecke(knoten))) if knoten is not None else ""


def lies(xml: str):
    """Das <article>-Element eines PMC- oder Europe-PMC-Volltexts."""
    wurzel = ET.fromstring(xml)
    return wurzel if wurzel.tag == "article" else wurzel.find(".//article")


def _gitter(tabelle) -> List[List[str]]:
    """Tabellenzellen mit aufgeloesten colspan/rowspan."""
    offen: Dict[int, Tuple[int, str]] = {}
    zeilen = []
    for tr in tabelle.iter("tr"):
        zeile: List[str] = []

        def nachziehen():
            while len(zeile) in offen:
                s = len(zeile)
                rest, wert = offen[s]
                zeile.append(wert)
                if rest > 1:
                    offen[s] = (rest - 1, wert)
                else:
                    del offen[s]
        for zelle in tr:
            if zelle.tag not in ("td", "th"):
                continue
            nachziehen()
            wert = _text(zelle)
            for _ in range(int(zelle.get("colspan") or 1)):
                if int(zelle.get("rowspan") or 1) > 1:
                    offen[len(zeile)] = (int(zelle.get("rowspan")) - 1, wert)
                zeile.append(wert)
        nachziehen()
        zeilen.append(zeile)
    return zeilen


@dataclass
class Tabelle:
    kennung: str
    label: str
    titel: str
    fuss: str
    gitter: List[List[str]]
    kopfzeilen: int

    def zelle(self, zeile: int, spalte: int) -> Optional[str]:
        """Zelle mit 1-basierten Koordinaten, None ausserhalb der Tabelle."""
        if 1 <= zeile <= len(self.gitter) and 1 <= spalte <= len(self.gitter[zeile - 1]):
            return self.gitter[zeile - 1][spalte - 1]
        return None

    def spaltenkopf(self, spalte: int) -> List[str]:
        """Alle Kopfebenen ueber einer Spalte, von oben nach unten, ohne Wiederholung."""
        ebenen = [z[spalte - 1] for z in self.gitter[:self.kopfzeilen] if spalte <= len(z)]
        return [e for i, e in enumerate(ebenen) if e and e not in ebenen[:i]]

    def zeilenkopf(self, zeile: int) -> List[str]:
        """Zwischenueberschrift (falls vorhanden) und Beschriftung einer Zeile."""
        if not self.kopfzeilen < zeile <= len(self.gitter):
            return []
        z, eigen = self.gitter[zeile - 1], []
        for i, c in enumerate(z):
            if i and WERT.match(c) or not c and eigen:
                break
            if c and c not in eigen:
                eigen.append(c)
        abschnitt = ""
        for k in range(zeile - 2, self.kopfzeilen - 1, -1):
            v = self.gitter[k]
            if v and v[0] and (not any(v[1:]) or len(set(v)) == 1 and len(v) > 1):
                abschnitt = v[0]
                break
        # In einer Matrix kann auch eine leere Datenzeile so aussehen. Steht ihr Name in einem
        # Spaltenkopf, gilt sie nur dann als Ueberschrift, wenn die Zeilennamen sich wiederholen.
        if abschnitt and any(abschnitt in kopf for kopf in self.gitter[:self.kopfzeilen]):
            if sum(1 for v in self.gitter[self.kopfzeilen:] if v[:1] == z[:1]) < 2:
                abschnitt = ""
        return ([abschnitt] if abschnitt else []) + eigen

    def datenzeilen(self) -> range:
        return range(self.kopfzeilen + 1, len(self.gitter) + 1)


@dataclass
class Dokument:
    titel: str
    absaetze: Dict[str, Tuple[str, str]] = field(default_factory=dict)      # P -> (Ort, Text)
    tabellen: Dict[str, Tabelle] = field(default_factory=dict)

    kuerzel: Dict[str, List[str]] = field(default_factory=dict, repr=False)  # Zwischenspeicher der Langformen

    @cached_property
    def text(self) -> str:
        return "\n".join([t for _, t in self.absaetze.values()] + [f"{t.titel}\n{t.fuss}" for t in self.tabellen.values()])

    def ansicht(self) -> str:
        """Was das Modell zu sehen bekaeme: der ganze Text mit Koordinaten."""
        aus = [f"TITLE: {self.titel}"] + [f"[{k}] ({ort}) {t}" for k, (ort, t) in self.absaetze.items()]
        for t in self.tabellen.values():
            aus.append(f"\n[{t.kennung}] {t.label} {t.titel}")
            for i, z in enumerate(t.gitter, 1):
                aus.append(f"R{i}{' (header)' if i <= t.kopfzeilen else ''}: " + " | ".join(f"C{j}={c}" for j, c in enumerate(z, 1) if c))
            if t.fuss:
                aus.append(f"Note: {t.fuss}")
        return "\n".join(aus)


def lade(xml: str) -> Dokument:
    artikel = lies(xml)
    d = Dokument(_text(artikel.find("front/article-meta/title-group/article-title")))
    eltern = {kind: k for k in artikel.iter() for kind in k}

    def merke(ort, text):
        if text:
            d.absaetze[f"P{len(d.absaetze) + 1}"] = (ort, text)

    for a in artikel.findall("front/article-meta/abstract"):
        for p in a.findall(".//p") or [a]:
            merke("Abstract", _text(p))
    for p in artikel.findall("body//p"):
        ort, k, aussen = [], p, False
        while k in eltern:
            k = eltern[k]
            if k.tag in ("table-wrap", "p"):      # Tabellen eigens; verschachtelte Absaetze stecken im aeusseren
                aussen = True
            elif k.tag == "sec":
                ort.insert(0, _text(k.find("title")))
            elif k.tag == "fig":
                ort.append(_text(k.find("label")))
        if not aussen:
            merke(" > ".join(x for x in ort if x) or "Text", _text(p))
    for tw in artikel.iter("table-wrap"):
        for roh in tw.iter("table"):
            gitter = _gitter(roh)
            if not gitter:
                continue
            kopf = len(roh.findall("thead/tr"))
            if not kopf:                          # ohne thead: fuehrende Zeilen nur aus th, sonst die erste
                for tr in roh.iter("tr"):
                    if any(c.tag == "td" for c in tr):
                        break
                    kopf += 1
                kopf = max(1, kopf)
            # Zweite Kopfebene im Datenteil: erste Zelle leer, sonst nur Namen und keine Werte.
            while kopf < len(gitter) and not gitter[kopf][0] and any(gitter[kopf]) and not any(re.search(r"\d*\.\d|^\W*\d+\W*$|^[-−–—]+$", c) for c in gitter[kopf]):
                kopf += 1
            k = f"T{len(d.tabellen) + 1}"
            d.tabellen[k] = Tabelle(k, _text(tw.find("label")), _text(tw.find("caption")),
                                    " ".join(_text(x) for x in tw.findall("table-wrap-foot")), gitter, min(kopf, len(gitter)))
    return d
