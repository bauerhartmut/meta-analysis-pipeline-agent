"""Liest eine Korrelation aus einer Tabelle, nur anhand gedruckter Beschriftungen. Ohne Modell, ohne Netz.

Der Code raet nie: Passt eine Beschriftung nicht genau einmal, enthaelt er sich mit Grund.
Die Leseregeln stehen in analysis/extraktion_v3_20261221/ENTWURF.md.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .. import pruefung as v1
from ..dokument import Dokument, Tabelle, normal
from ..v2 import pruefung as v2

GELESEN, OFFEN = "gelesen", "offen"
WERTFORM = re.compile(r"(?i)^(?:(?:r|rs|rho|ρ|τ|tau)\s?=\s?)?([-−–]?)\s?((?:0|1)?[.,]\d+)\s*(?:[*⁎∗†‡§#+]|\s)*[a-e]{0,2}\s*(?:[(,;]?\s?p\s?[<>=≤≥].*|\(\s?[<>≤≥]\s?0?\.\d+\s?\))?$")
STRICH = re.compile(r"^(?:[-−–—]+|1(?:[.,]0+)?)$")
# Statistiken, die keine Korrelation sind. Verglichen wird der ganze Namensteil, Fussnotenziffer am Ende erlaubt.
KEIN_R = re.compile(r"(?i)^(?:p|p[- ]?values?|sig\.?(?: \(?2-tailed\)?)?|n|se|s\.e\.|std\.? error|sd|m|mean|mean \(sd\)|m \(sd\)|m/%|median|range|skewness|kurtosis|(?:95 ?% ?)?(?:wald )?ci"
                    r"|95 ?% ?confidence interval|b|β|beta|unstandardi[sz]ed.*|standardi[sz]ed.*|or|aor|hr|rr|b/or.*|t|z|f|df|χ2|χ2-value|vif|r ?2|r²|δr2|adjusted r ?2|ave|cr|α|cronbach.*)[\s*]*\d?$")
R_NAME = re.compile(r"(?i)^(?:r|rs|rho|ρ|τ|tau|coef\.?|(?:pearson|spearman|kendall)\b.*|correlation(?: coefficients?)?)\s?\d?$")
KORRELATION = re.compile(r"(?i)correlat|pearson|spearman|kendall")
ANDERES = re.compile(r"(?i)heterotrait|\bHTMT\b|partial(?:ly)?[\s-]+correlat|partial r\b|path (?:coefficient|analys)|factor loading")


@dataclass
class Lesung:
    zustand: str
    grund: str
    tabelle: str = ""
    wert: Optional[str] = None                                      # gedruckte Ziffernfolge mit "-" als Minuszeichen
    zellen: List[Tuple[int, int]] = field(default_factory=list)     # (Zeile, Spalte), 1-basiert


def gedruckt(zelle: Optional[str]) -> Optional[str]:
    """`−0.160 **` -> `-0.160`. Nur eindeutige Koeffizienten, sonst None."""
    m = WERTFORM.match((zelle or "").strip().replace("\u200b", ""))
    if not m or abs(v1.koeffizient(m.group(2))) > 1:
        return None
    return ("-" if m.group(1) else "") + m.group(2)


def _nummer(teile: Sequence[str]) -> Optional[int]:
    m = re.match(r"\(?(\d{1,2})(?:\)|\.(?!\d)|:|\s|$)", teile[0]) if teile else None
    return int(m.group(1)) if m else None


def _diagonale(t: Tabelle, spalten: Dict[int, int]) -> Dict[int, int]:
    """Spalte -> Zeile der Variable mit sich selbst. Leer, wenn die Diagonale nicht lueckenlos und eindeutig ist."""
    aus = {}
    for s in sorted(spalten):
        treffer = [z for z in t.datenzeilen() if STRICH.match((t.zelle(z, s) or "").strip())]
        if len(treffer) != 1:
            return {}
        aus[s] = treffer[0]
    paare = sorted(aus.items())
    lueckenlos = all(s2 - s1 == 1 and z2 > z1 and z2 - z1 == paare[1][1] - paare[0][1] for (s1, z1), (s2, z2) in zip(paare, paare[1:]))
    return aus if len(paare) >= 3 and lueckenlos else {}


def spalten(t: Tabelle) -> Tuple[Dict[int, List[str]], str]:
    """(Spalte -> Namensteile, Fehler). Nummern nur ueber Zeilennummer oder Diagonale."""
    breite = max((len(z) for z in t.gitter), default=0)
    namen = {s: t.spaltenkopf(s) for s in range(1, breite + 1)}
    zahl = {s: int(m.group(1)) for s, k in namen.items() if k and (m := re.fullmatch(r"\(?(\d{1,2})\)?[.:]?", k[-1].strip()))}
    if not zahl:
        return namen, ""
    zeilen = {z: v2.zeilenname(t, z) for z in t.datenzeilen()}
    je_nummer: Dict[int, List[int]] = {}
    for z, k in zeilen.items():
        if (n := _nummer(k)) is not None:
            je_nummer.setdefault(n, []).append(z)
    diagonal = _diagonale(t, zahl)
    ziel: Dict[int, int] = {}
    fehler = ""
    if len(set(zahl.values())) != len(zahl):
        fehler = "Spaltennummern kommen mehrfach vor"
    elif je_nummer:
        if all(len(je_nummer.get(n, [])) == 1 for n in zahl.values()):
            ziel = {s: je_nummer[n][0] for s, n in zahl.items()}
            if diagonal and diagonal != ziel:
                ziel, fehler = {}, "Spaltennummern und Diagonale widersprechen sich"
        else:
            fehler = "Spaltennummern gehören nicht eindeutig zu nummerierten Zeilen"
    elif diagonal:
        ziel = diagonal
    else:
        fehler = "Spalten sind nur nummeriert, ohne Nachweis, welche Variable gemeint ist"
    return {s: k + zeilen[ziel[s]] if s in ziel else k[:-1] if s in zahl else k for s, k in namen.items()}, fehler


def _marke(t: Tabelle) -> str:
    """Fussnotenziffer, die alle Zeilennamen tragen, sonst leer."""
    namen = [n[0] for n in (v2.zeilenname(t, z) for z in t.datenzeilen()) if n]
    marken = {m.group(1) if (m := re.search(r"[A-Za-z)] ?(\d)$", n)) else "" for n in namen}
    return marken.pop() if len(set(namen)) >= 3 and len(marken) == 1 else ""


def _ohne_nummer(text: str) -> str:
    return re.sub(r"^\s*\(?\d{1,2}(?:\)|[.:](?!\d)|(?=\s))\s*", "", text)


def _formen(teile: Sequence[str], marke: str) -> set:
    texte = [re.sub(r"[+]", " plus ", x) for x in teile]
    texte += [" ".join(texte)] + [" ".join(texte[i:]) for i in range(1, len(texte))]
    if marke:
        texte += [re.sub(rf"(?<=[A-Za-z)]) ?{marke}$", "", x) for x in texte]
    return {normal(f) for x in texte for f in (x, _ohne_nummer(x))} - {""}


def _ist(beschriftung: str, teile: Sequence[str], marke: str) -> bool:
    b = re.sub(r"[+]", " plus ", beschriftung)
    if not re.search(r"[A-Za-z]", b):
        return False                                                # eine blosse Nummer ist keine Beschriftung
    return bool({normal(b), normal(_ohne_nummer(b))} - {""} & _formen(teile, marke))


def ist_korrelationstabelle(t: Tabelle) -> bool:
    kopf = " ".join([t.titel, t.fuss] + [c for z in t.gitter[:t.kopfzeilen] for c in z])
    if ANDERES.search(kopf):
        return False
    namen = [x for z in t.datenzeilen() for x in v2.zeilenname(t, z)] + [x for z in t.gitter[:t.kopfzeilen] for x in z]
    if KORRELATION.search(kopf) or any(R_NAME.match(x.strip()) for x in namen):
        return True
    zahl = {s: s for s in range(1, max(map(len, t.gitter), default=0) + 1) if re.fullmatch(r"\(?\d{1,2}\)?[.:]?", (t.spaltenkopf(s) or [""])[-1].strip())}
    return bool(_diagonale(t, zahl))


def _nachkommastellen(t: Tabelle) -> int:
    """Uebliche Zahl der Nachkommastellen. Mehr davon kann eine angeklebte Fussnotenziffer sein."""
    laengen = Counter(len(re.split("[.,]", w)[1]) for z in t.datenzeilen() for c in t.gitter[z - 1] if (w := gedruckt(c)))
    return max(laengen, key=lambda k: (laengen[k], k)) if laengen else 0


def lies_tabelle(t: Tabelle, a: Optional[str], b: Optional[str], weitere: Sequence[str] = ()) -> Lesung:
    """Wert am Schnittpunkt der Beschriftungen. `a` oder `b` darf None sein, wenn nur Titel oder Fussnote die Variable nennt."""
    def offen(grund, zellen=()):
        return Lesung(OFFEN, grund, t.kennung, None, list(zellen))
    genannt = [x for x in (a, b) if x]
    if not genannt:
        return offen("keine Beschriftung genannt")
    if len(genannt) == 2 and normal(a) == normal(b):
        return offen("beide Beschriftungen sind gleich")
    if not ist_korrelationstabelle(t):
        return offen("die Tabelle ist nicht als Korrelationstabelle erkennbar")
    marke, (kopf, fehler) = _marke(t), spalten(t)
    zeilen = {z: v2.zeilenname(t, z) for z in t.datenzeilen()}
    r_spalten = {s for s, k in kopf.items() if k and not any(KEIN_R.match(x.strip()) for x in k)}
    r_zeilen = {z for z, k in zeilen.items() if k and not any(KEIN_R.match(x.strip()) for x in k)}
    zusatz = [x for x in weitere if x]

    def treffer(namen: Dict[int, List[str]], x: str) -> set:
        return {i for i, k in namen.items() if _ist(x, k, marke)}
    # Steht eine Beschriftung nicht in der Tabelle, aber als Ganzes in ihrer Ueberschrift, nennt die Ueberschrift die Variable: wie null behandeln.
    nur_titel = [x for x in genannt if len(normal(x)) >= 3 and not treffer(zeilen, x) and not treffer(kopf, x) and f" {normal(x)} " in f" {normal(t.titel)} "]
    if nur_titel:
        if len(nur_titel) == len(genannt):
            return offen("beide Beschriftungen stehen nur in der Überschrift")
        genannt = [x for x in genannt if x not in nur_titel]
        a, b = genannt[0], None
    fuer = {x: (treffer(zeilen, x), treffer(kopf, x)) for x in genannt + zusatz}
    fehlt = [x for x, (z, s) in fuer.items() if not z and not s]
    if fehlt:
        return offen("so nicht in der Tabelle gedruckt: " + "; ".join(fehlt) + (f" ({fehler})" if fehler else ""))

    def zellen(als_zeile: List[str], als_spalte: List[str], zusatz: Sequence[str]) -> set:
        z = set(r_zeilen).intersection(*(fuer[x][0] for x in als_zeile))
        s = set(r_spalten).intersection(*(fuer[x][1] for x in als_spalte))
        paare = {(i, j) for i in z for j in s if j > _namensspalten(t, i)}
        for x in zusatz:                                            # jede weitere Beschriftung muss an der Zelle stehen
            paare = {(i, j) for i, j in paare if i in fuer[x][0] or j in fuer[x][1]}
        return paare

    def richtungen_mit(zusatz: Sequence[str]) -> List[set]:
        if len(genannt) == 2:
            return [zellen([a], [b], zusatz), zellen([b], [a], zusatz)]
        # ohne zweite Beschriftung muss eine weitere die andere Achse festlegen
        x = genannt[0]
        return [{(i, j) for i, j in zellen([x], [], zusatz) if any(j in fuer[y][1] for y in zusatz)},
                {(i, j) for i, j in zellen([], [x], zusatz) if any(i in fuer[y][0] for y in zusatz)}]
    richtungen = richtungen_mit(zusatz)
    for paare in richtungen:
        if len(paare) > 1:
            return offen("die Beschriftungen passen zu mehreren Zellen", sorted(paare))
    orte = sorted(set().union(*richtungen))
    if not orte:
        # Passt ohne genau eine weitere Beschriftung genau eine gefuellte Zelle, wird sie nur gezeigt, nie gelesen.
        ohne = {}
        for x in zusatz:
            r = richtungen_mit([y for y in zusatz if y != x])
            voll = sorted(o for o in set().union(*r) if gedruckt(t.zelle(*o))) if all(len(p) <= 1 for p in r) else []
            if len({v1.koeffizient(gedruckt(t.zelle(*o))) for o in voll}) == 1:
                ohne[x] = voll
        if len(ohne) == 1:
            (x, voll), = ohne.items()
            return offen(f"passt nur ohne die weitere Beschriftung: {x}", voll)
        return offen("die Beschriftungen kreuzen sich in keiner Zelle" + (f" ({fehler})" if fehler else ""))
    werte = {o: gedruckt(t.zelle(*o)) for o in orte}
    unlesbar = [o for o in orte if werte[o] is None and re.search(r"\d", t.zelle(*o) or "")]
    if unlesbar:
        return offen("in der Zelle steht kein eindeutiger Koeffizient", unlesbar)
    voll = [o for o in orte if werte[o]]
    if not voll:
        return offen("die Zelle ist leer", orte)
    if len({v1.koeffizient(werte[o]) for o in voll}) > 1:
        return offen("beide Hälften der Tabelle drucken verschiedene Werte", voll)
    if any(len(re.split("[.,]", werte[o])[1].rstrip("0")) > _nachkommastellen(t) for o in voll):
        return offen("ungewöhnlich viele Nachkommastellen, vielleicht eine Fußnotenziffer", voll)
    grund = "genau eine Zelle passt" if len(voll) == 1 else "beide Hälften drucken denselben Wert"
    return Lesung(GELESEN, grund + (f"; nur in der Überschrift: {nur_titel[0]}" if nur_titel else ""), t.kennung, werte[voll[0]], voll)


def _namensspalten(t: Tabelle, zeile: int) -> int:
    """Letzte Spalte, die noch zum Zeilennamen gehoert."""
    name, bis = set(v2.zeilenname(t, zeile)), 0
    for j, c in enumerate(t.gitter[zeile - 1], 1):
        if c and c not in name or not c and bis:
            break
        bis = j if c else bis
    return bis


GESAMT = re.compile(r"(?i)\b(?:total|global|overall|sum|composite|full scale)\b")


def teilwert(d: Dokument, e: Lesung, variablen: List[str]) -> str:
    """Name der Zeile oder Spalte, wenn die gefragte Variable nur in der Ueberschrift darueber steht und kein Gesamtwert gemeint ist."""
    t, (z, s) = d.tabellen[e.tabelle], e.zellen[0]
    for teile in (v2.zeilenname(t, z), spalten(t)[0][s]):
        letzter, darueber = teile[-1], " ".join(teile[:-1])
        if GESAMT.search(letzter) or R_NAME.match(letzter.strip()) or v1.WELLE.search(letzter):
            continue
        if any(v1.passt(v, darueber, d) and not v1.passt(v, letzter, d) for v in variablen):
            return letzter
    return ""


def moegliche_stellen(d: Dokument, a: str, b: str) -> List[Lesung]:
    """Zellen, deren Beschriftungen zu beiden Variablen passen. Nur ein Hinweis bei Enthaltungen, nie ein Ergebnis."""
    aus = []
    for t in d.tabellen.values():
        if not ist_korrelationstabelle(t):
            continue
        kopf, _ = spalten(t)
        namen = {" ".join(k) for k in list(kopf.values()) + [v2.zeilenname(t, z) for z in t.datenzeilen()] if k}
        for x in sorted(n for n in namen if v1.passt(a, n, d)):
            for y in sorted(n for n in namen if v1.passt(b, n, d)):
                e = lies_tabelle(t, x, y)
                if e.zustand == GELESEN and not teilwert(d, e, [a, b]) and not any(e.zellen == f.zellen and e.tabelle == f.tabelle for f in aus):
                    aus.append(e)
    return aus


KOORDINATE = re.compile(r"(?i)\bT(?:able)?\s?(\d+)\W{1,4}R(?:ow)?\s?(\d+)\W{1,4}C(?:ol(?:umn)?)?\s?(\d+)\b")


def _verwandt(d: Dokument, variable: str, name: str) -> bool:
    """Mindestens ein tragendes Wort gemeinsam. Nur gut genug fuer einen Hinweis."""
    return v1.passt(variable, name, d) or bool(v1._woerter(variable) & v1._woerter(name))


def in_begruendung(d: Dokument, grund: str, a: str, b: str) -> List[Lesung]:
    """Gefuellte Zellen, auf die eine Begruendung selbst zeigt: per Koordinate oder mit zwei gedruckten Beschriftungen."""
    aus: List[Lesung] = []

    def merke(e: Lesung):
        if e.zustand == GELESEN and not teilwert(d, e, [a, b]) and not any(e.zellen == f.zellen and e.tabelle == f.tabelle for f in aus):
            aus.append(e)
    text = f" {normal(re.sub('[+]', ' plus ', grund))} "
    for t in d.tabellen.values():
        if not ist_korrelationstabelle(t):
            continue
        kopf = spalten(t)[0]
        zeilen = {z: v2.zeilenname(t, z) for z in t.datenzeilen()}
        for nr, z, s in (map(int, m) for m in KOORDINATE.findall(grund)):
            if t.kennung == f"T{nr}" and zeilen.get(z) and kopf.get(s):
                x, y = " ".join(zeilen[z]), " ".join(kopf[s])
                if any(_verwandt(d, a, m) and _verwandt(d, b, n) for m, n in ((x, y), (y, x))):    # eine Zelle in der Zeile von A allein ist kein Widerspruch
                    merke(lies_tabelle(t, x, y))                    # auch, wenn nur die leere Spiegelzelle genannt ist
        marke, namen = _marke(t), set()
        for k in list(kopf.values()) + list(zeilen.values()):
            for x in k:                                             # der Name muss als Ganzes in der Begruendung stehen
                if re.search(r"[A-Za-z]{2}", x) and not R_NAME.match(x.strip()) and any(f" {f} " in text for f in _formen([x], marke)):
                    namen.add(x)
        for x in sorted(n for n in namen if _verwandt(d, a, n)):
            for y in sorted(n for n in namen if _verwandt(d, b, n)):
                merke(lies_tabelle(t, x, y))
    return aus
