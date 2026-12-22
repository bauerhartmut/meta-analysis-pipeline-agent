"""Welche Spalte einer Korrelationsmatrix gehoert zu welcher Zeile? Nur aus dem Aufbau der Tabelle, ohne Modell, ohne Netz.

Version 3 liest eine Spalte nur ueber ihren gedruckten Namen oder ihre Nummer. Hier wird eine Spalte so genannt wie ihre Zeile, wenn der Aufbau es beweist:
lueckenlose Diagonale, gleiche Nummern oder Treppenform. Neben der Diagonale duerfen nur Koeffizienten und leere Zellen stehen. Ohne Beweis: leer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..dokument import Tabelle, normal
from ..v2 import pruefung as v2
from ..v3 import ablesen

STERNE = re.compile(r"^[*⁎∗†‡§\s]*$")
NUMMER = re.compile(r"\(?(\d{1,2})\)?[.:]?")
MINDESTENS = 4


@dataclass
class Benannt(Tabelle):
    """Dieselbe Tabelle mit denselben Koordinaten; Spalten und Zeilen der Matrix tragen feste Namen."""
    spaltennamen: Dict[int, List[str]] = field(default_factory=dict)
    zeilennamen: Dict[int, List[str]] = field(default_factory=dict)

    def spaltenkopf(self, spalte: int) -> List[str]:
        return self.spaltennamen[spalte] if spalte in self.spaltennamen else super().spaltenkopf(spalte)

    def zeilenkopf(self, zeile: int) -> List[str]:
        return self.zeilennamen[zeile] if zeile in self.zeilennamen else super().zeilenkopf(zeile)


def _zeilen(t: Tabelle) -> Dict[int, List[str]]:
    """Zeilen mit Namen, ohne Statistikzeilen."""
    return {z: n for z in t.datenzeilen() if (n := v2.zeilenname(t, z)) and re.search(r"[A-Za-z]", " ".join(n)) and not any(ablesen.KEIN_R.match(x.strip()) for x in n)}


def _nur_sterne(t: Tabelle, s: int) -> bool:
    return s > 1 and t.spaltenkopf(s) == t.spaltenkopf(s - 1) != [] and all(STERNE.match(t.zelle(z, s) or "") for z in t.datenzeilen())


def _diagonale(t: Tabelle, zeilen, breite: int) -> Dict[int, int]:
    """Laengste Folge benachbarter Spalten, die je genau einen Strich oder eine 1 haben, in benachbarten Zeilen absteigend. Nur, wenn es genau eine gibt."""
    eins = {}
    for s in range(1, breite + 1):
        z = [i for i in t.datenzeilen() if ablesen.STRICH.match((t.zelle(i, s) or "").strip())]
        if len(z) == 1 and z[0] in zeilen and not any(ablesen.KEIN_R.match(x.strip()) for x in t.spaltenkopf(s)):
            eins[s] = z[0]
    reihenfolge = {z: i for i, z in enumerate(sorted(zeilen))}
    laeufe: List[Dict[int, int]] = []
    for s in sorted(eins):
        if laeufe and s - 1 in laeufe[-1] and reihenfolge[eins[s]] == reihenfolge[laeufe[-1][s - 1]] + 1:
            laeufe[-1][s] = eins[s]
        else:
            laeufe.append({s: eins[s]})
    lang = [x for x in laeufe if len(x) >= MINDESTENS]
    return lang[0] if len(lang) == 1 else {}


def _nummern(t: Tabelle, zeilen, zahl: Dict[int, int]) -> Dict[int, int]:
    """Jede Spaltennummer steht genau einmal ueber einer Spalte und genau einmal vor einer Zeile."""
    je: Dict[int, List[int]] = {}
    for z, n in zeilen.items():
        if (k := ablesen._nummer(n)) is not None:
            je.setdefault(k, []).append(z)
    if len(zahl) < MINDESTENS or len(set(zahl.values())) != len(zahl) or any(len(je.get(k, [])) != 1 for k in zahl.values()):
        return {}
    return {s: je[k][0] for s, k in zahl.items()}


def _treppe(t: Tabelle, zeilen, zahl: Dict[int, int]) -> Dict[int, int]:
    """Spalten 1 bis n, n Zeilen ohne Nummern. Zeile k ist genau rechts (oder genau links) von Spalte k gefuellt; die eigene Spalte ist leer."""
    n, folge = len(zahl), sorted(zeilen)
    if n < MINDESTENS or [zahl[s] for s in sorted(zahl)] != list(range(1, n + 1)) or len(folge) != n or any(ablesen._nummer(x) is not None for x in zeilen.values()):
        return {}
    voll = {(k, m) for k, z in enumerate(folge, 1) for s, m in zahl.items() if (t.zelle(z, s) or "").strip()}
    paare = {(k, m) for k in range(1, n + 1) for m in range(1, n + 1)}
    if voll in ({p for p in paare if p[1] > p[0]}, {p for p in paare if p[1] < p[0]}):
        return {s: folge[m - 1] for s, m in zahl.items()}
    return {}


def _nur_koeffizienten(t: Tabelle, zu: Dict[int, int]) -> bool:
    """Im Block nur Koeffizienten, und mindestens eine Haelfte ist lueckenlos gefuellt."""
    haelften = {True: [], False: []}
    folge = {z: i for i, z in enumerate(sorted(zu.values()))}
    for s, eigene in zu.items():
        for z in zu.values():
            if z != eigene:
                c = (t.zelle(z, s) or "").strip()
                if c and not ablesen.gedruckt(c):
                    return False
                haelften[folge[z] > folge[eigene]].append(bool(c))
    return all(haelften[True]) or all(haelften[False])


def _widerspruch(t: Tabelle, zeilen, zu: Dict[int, int]) -> bool:
    """Ein gedruckter Spaltenname ist woertlich der Name einer anderen Zeile."""
    for s, z in zu.items():
        kopf = [x for x in t.spaltenkopf(s)[-1:] if re.search(r"[A-Za-z]", x)]
        for x in kopf:
            gleich = {i for i, n in zeilen.items() if normal(ablesen._ohne_nummer(n[-1])) == normal(ablesen._ohne_nummer(x))}
            if gleich and z not in gleich:
                return True
    return False


def zuordnung(t: Tabelle) -> Dict[int, int]:
    """Spalte -> Zeile derselben Variable, sonst leer."""
    if not ablesen.ist_korrelationstabelle(t):
        return {}
    breite = max((len(z) for z in t.gitter), default=0)
    zeilen = _zeilen(t)
    zahl = {s: int(m.group(1)) for s in range(1, breite + 1) if (k := t.spaltenkopf(s)) and (m := NUMMER.fullmatch(k[-1].strip())) and not _nur_sterne(t, s)}
    wege = [w for w in (_diagonale(t, zeilen, breite), _nummern(t, zeilen, zahl), _treppe(t, zeilen, zahl)) if w]
    if not wege:
        return {}
    zu = max(wege, key=len)
    if any(w.get(s, z) != z for w in wege for s, z in zu.items()) or any(s not in zu for w in wege for s in w):
        return {}                                                   # zwei Nachweise widersprechen sich
    if len(set(zu.values())) != len(zu) or _widerspruch(t, zeilen, zu) or not _nur_koeffizienten(t, zu):
        return {}
    return zu


def benenne(t: Tabelle, zu: Optional[Dict[int, int]] = None) -> Optional[Benannt]:
    """Kopie, in der jede Spalte der Matrix wie ihre Zeile heisst. None ohne Beweis."""
    zu = zuordnung(t) if zu is None else zu
    if not zu:
        return None
    zeilen = _zeilen(t)
    erste = zeilen[min(zu.values())]
    namen = {z: n for z, n in zeilen.items()}
    if not any((t.zelle(min(zu.values()), s) or "").strip() for s in zu):      # leere erste Zeile ist eine Variable, keine Zwischenueberschrift
        namen = {z: n[1:] if len(n) > 1 and n[0] == erste[-1] else n for z, n in namen.items()}
    breite = max((len(z) for z in t.gitter), default=0)
    koepfe = {s: list(namen[z]) for s, z in zu.items()}
    koepfe.update({s: [] for s in range(1, breite + 1) if s not in zu})       # ausserhalb der Matrix liest dieser Weg nichts
    return Benannt(t.kennung, t.label, t.titel, t.fuss, t.gitter, t.kopfzeilen, koepfe, namen)


def als_zeile(t: Tabelle, zu: Dict[int, int], beschriftung: Optional[str]) -> Optional[str]:
    """Steht die Beschriftung nur ueber einer Spalte der Matrix, der Name der zugehoerigen Zeile. Sonst unveraendert."""
    if not isinstance(beschriftung, str):
        return beschriftung
    marke, zeilen = ablesen._marke(t), _zeilen(t)
    if any(ablesen._ist(beschriftung, n, marke) for n in zeilen.values()):
        return beschriftung
    treffer = {zu[s] for s in zu if ablesen._ist(beschriftung, t.spaltenkopf(s), marke)}
    return zeilen[treffer.pop()][-1] if len(treffer) == 1 else beschriftung
