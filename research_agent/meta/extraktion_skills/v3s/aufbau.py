"""Welche Spalte einer Korrelationsmatrix gehoert zu welcher Zeile? Nur aus dem Aufbau der Tabelle, ohne Modell, ohne Netz.

Version 3 liest eine Spalte nur ueber ihren gedruckten Namen oder ihre Nummer. Hier wird eine Spalte so genannt wie ihre Zeile, wenn der Aufbau es beweist:
lueckenlose Diagonale, gleiche Nummern oder Treppenform. Neben der Diagonale duerfen nur Koeffizienten und leere Zellen stehen. Ohne Beweis: leer.
"""
from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from ..dokument import Tabelle, normal
from ..v2 import pruefung as v2
from ..v3 import ablesen

STERNE = re.compile(r"^[*⁎∗†‡§\s]*$")
NUMMER = re.compile(r"[(\[]?(\d{1,2})[)\]]?[.:]?")
ZEILENNUMMER = re.compile(r"[(\[]?(\d{1,2})(?:[)\]]|\.(?!\d)|:|\s|$)")
INTERVALL = re.compile(r"^(.*?\d.*?)\s*[\[(]\s*([-−–]?\s?[\d.]+)\s*(?:[,;]|to)\s*([-−–]?\s?[\d.]+)\s*[\])]$")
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


def _eigen(t: Tabelle, z: int) -> List[str]:
    """Name nur aus den Zellen der Zeile, ohne Zwischenueberschrift. Leer bei einer Ueberschrift ueber die ganze Breite.
    `11. Tea` nach leerer erster Zelle ist ein Name und kein Wert."""
    zellen = t.gitter[z - 1]
    if len(zellen) > 1 and len(set(zellen)) == 1:
        return []
    return [x for x in t.zeilenkopf(z) if x in zellen] or [c for c in [next((c for c in zellen if c), "")] if re.search(r"[A-Za-z]{3}", c)]


def _name(t: Tabelle, z: int) -> List[str]:
    """Zwischenueberschrift (falls vorhanden) und eigener Name."""
    eigen = _eigen(t, z)
    return [x for x in t.zeilenkopf(z) if x not in t.gitter[z - 1]] + eigen if eigen else []


def _nummer_der_zeile(t: Tabelle, z: int) -> Optional[int]:
    eigen = _eigen(t, z)
    return int(m.group(1)) if eigen and (m := ZEILENNUMMER.match(eigen[0])) else None


def _strich(zelle: Optional[str]) -> bool:
    """Strich oder 1, auch mit Sternen (`1 ***`)."""
    return bool(ablesen.STRICH.match(re.sub(r"(?<=\S)[*⁎∗†‡§\s]+$", "", (zelle or "").strip())))


def _zeilen(t: Tabelle) -> Dict[int, List[str]]:
    """Zeilen mit Namen, ohne Statistikzeilen und ohne Ueberschriften ueber die ganze Breite."""
    return {z: n for z in t.datenzeilen() if (n := _name(t, z)) and re.search(r"[A-Za-z]", " ".join(n)) and not any(ablesen.KEIN_R.match(x.strip()) for x in n)}


def _nur_sterne(t: Tabelle, s: int) -> bool:
    return s > 1 and t.spaltenkopf(s) == t.spaltenkopf(s - 1) != [] and all(STERNE.match(t.zelle(z, s) or "") for z in t.datenzeilen())


def _diagonale(t: Tabelle, zeilen, breite: int, ist=lambda c: bool(ablesen.STRICH.match((c or "").strip()))) -> Dict[int, int]:
    """Laengste Folge benachbarter Spalten, die je genau einen Strich oder eine 1 haben, in benachbarten Zeilen absteigend. Nur, wenn es genau eine gibt."""
    eins = {}
    for s in range(1, breite + 1):
        z = [i for i in t.datenzeilen() if ist(t.zelle(i, s))]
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
    """Jede Spaltennummer steht genau einmal ueber einer Spalte und genau einmal vor einer Zeile, beide in derselben Reihenfolge.
    Eine Nummer ueber mehreren verbundenen Spalten bleibt unbenannt; getrennt wiederholte Nummern sind mehrere Bloecke und kein Beweis."""
    je: Dict[int, List[int]] = {}
    for z in zeilen:
        if (k := _nummer_der_zeile(t, z)) is not None:
            je.setdefault(k, []).append(z)
    orte: Dict[int, List[int]] = {}
    for s, k in sorted(zahl.items()):
        orte.setdefault(k, []).append(s)
    if any(o != list(range(o[0], o[0] + len(o))) for o in orte.values()):
        return {}
    einzeln = {o[0]: k for k, o in orte.items() if len(o) == 1}
    if len(einzeln) < MINDESTENS or any(len(je.get(k, [])) != 1 for k in einzeln.values()):
        return {}
    zu = {s: je[k][0] for s, k in sorted(einzeln.items())}
    return zu if list(zu.values()) == sorted(zu.values()) else {}


def _treppe(t: Tabelle, zeilen, zahl: Dict[int, int]) -> Dict[int, int]:
    """Fortlaufende Spalten, n Zeilen ohne Nummern. Zeile k ist genau rechts (oder genau links) von Spalte k gefuellt; die eigene Spalte ist leer.
    Es darf auch die immer leere Spalte fehlen: Spalten 1 bis n-1 links, 2 bis n rechts. Links muss dann die erste Zeile sonst etwas enthalten,
    sonst koennte sie eine Ueberschrift sein und die Treppe um eine Zeile verrutscht; dieselbe Gefahr besteht, wenn sie eine Variable ohne eigene Spalte ist."""
    n, folge, nummern = len(zeilen), sorted(zeilen), [zahl[s] for s in sorted(zahl)]
    if len(nummern) < MINDESTENS or nummern not in (list(range(1, n + 1)), list(range(1, n)), list(range(2, n + 1))) or any(_nummer_der_zeile(t, z) is not None for z in zeilen):
        return {}
    if nummern == list(range(1, n)) and not any(c and c not in zeilen[folge[0]] for c in t.gitter[folge[0] - 1]):
        return {}
    if nummern == list(range(1, n)):
        neben = [ablesen.gedruckt(t.zelle(folge[m], s)) for s, m in zahl.items()]
        if all(_strich(t.zelle(folge[m], s)) or w and _zahl(w.replace(",", ".")) >= 0.5 for (s, m), w in zip(zahl.items(), neben)):
            return {}                                               # direkt unter der Treppe nur hohe Werte: koennten 1 oder Alpha einer verrutschten Diagonale sein
    voll = {(k, m) for k, z in enumerate(folge, 1) for s, m in zahl.items() if (t.zelle(z, s) or "").strip()}
    paare = {(k, m) for k in range(1, n + 1) for m in nummern}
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
    wege = [w for w in (_diagonale(t, zeilen, breite) or _diagonale(t, zeilen, breite, _strich), _nummern(t, zeilen, zahl), _treppe(t, zeilen, zahl)) if w]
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
    leer = {zeilen[z][-1] for z in zu.values() if not any((t.zelle(z, s) or "").strip() for s in zu)}
    namen = {z: n[1:] if len(n) > 1 and n[0] in leer else n for z, n in zeilen.items()}     # leere Zeile der Matrix ist eine Variable, keine Zwischenueberschrift
    breite = max((len(z) for z in t.gitter), default=0)
    raus = {s for s in range(1, breite + 1) if s not in zu and any(ablesen.KEIN_R.match(x.strip()) for x in t.spaltenkopf(s))}
    gitter = [z if i <= t.kopfzeilen else ["" if s in raus else c for s, c in enumerate(z, 1)] for i, z in enumerate(t.gitter, 1)]     # Mittelwerte bestimmen nicht die ueblichen Nachkommastellen
    koepfe = {s: list(namen[z]) for s, z in zu.items()}
    koepfe.update({s: [] for s in range(1, breite + 1) if s not in zu})       # ausserhalb der Matrix liest dieser Weg nichts
    return Benannt(t.kennung, t.label, t.titel, t.fuss, gitter, t.kopfzeilen, koepfe, namen)


def als_zeile(t: Tabelle, zu: Dict[int, int], beschriftung: Optional[str]) -> Optional[str]:
    """Steht die Beschriftung nur ueber einer Spalte der Matrix, der Name der zugehoerigen Zeile. Sonst unveraendert."""
    if not isinstance(beschriftung, str):
        return beschriftung
    marke, zeilen = ablesen._marke(t), _zeilen(t)
    if any(ablesen._ist(beschriftung, n, marke) for n in zeilen.values()):
        return beschriftung
    treffer = {zu[s] for s in zu if ablesen._ist(beschriftung, t.spaltenkopf(s), marke)}
    return zeilen[treffer.pop()][-1] if len(treffer) == 1 else beschriftung


def _zahl(text: str) -> float:
    return float(re.sub(r"\s", "", text).replace("−", "-").replace("–", "-"))


def ohne_intervalle(t: Tabelle) -> Tabelle:
    """Kopie, in der `.38** [.30, .46]` nur noch `.38**` ist. Nur, wenn der Koeffizient im Intervall liegt; sonst bleibt die Zelle, wie sie ist."""
    def kurz(c: str) -> str:
        if ablesen.gedruckt(c) or not (m := INTERVALL.match((c or "").strip())) or not (r := ablesen.gedruckt(m.group(1))):
            return c
        try:
            unten, oben = _zahl(m.group(2)), _zahl(m.group(3))
        except ValueError:
            return c
        return m.group(1) if -1 <= unten <= _zahl(r.replace(",", ".")) <= oben <= 1 and unten < oben else c
    return dataclasses.replace(t, gitter=[z if i <= t.kopfzeilen else [kurz(c) for c in z] for i, z in enumerate(t.gitter, 1)])


def nummern_trennen(weitere: Sequence[str]) -> Tuple[List[str], List[int]]:
    """(Beschriftungen, blosse Nummern)."""
    nummern = [NUMMER.fullmatch(x.strip()) for x in weitere]
    return [x for x, m in zip(weitere, nummern) if not m], [int(m.group(1)) for m in nummern if m]


def nummern_passen(t: Tabelle, zu: Dict[int, int], zelle: Sequence[int], nummern: Sequence[int]) -> bool:
    """Jede Nummer ist die gedruckte Nummer der Zeile oder der Spalte dieser Zelle, auch ueber die Spalte derselben Variable."""
    z, s = zelle
    kopf = {i: int(m.group(1)) for i in {s, *zu} if (k := t.spaltenkopf(i)) and (m := NUMMER.fullmatch(k[-1].strip()))}
    erlaubt = {kopf.get(s), _nummer_der_zeile(t, z)} | {kopf.get(i) for i, j in zu.items() if j == z}
    if s in zu:
        erlaubt.add(_nummer_der_zeile(t, zu[s]))
    return all(n in erlaubt for n in nummern)
