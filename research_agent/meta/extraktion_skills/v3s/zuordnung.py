"""Passen die genannten Beschriftungen zur Frage? Ohne Modell, ohne Netz, ohne Kenntnis eines Vergleichswerts.

- `ergaenze`: Fehlt der Beschriftung nur ein erklaerter Fussnotenbuchstabe oder ein Zusatz in Klammern und kommt genau
  eine gedruckte Beschriftung in Frage, gilt diese. Sonst bleibt alles, wie das Modell es schrieb.
- `besser`: Druckt dieselbe Tabelle eine Beschriftung, die mehr Woerter der gefragten Variable traegt als die gewaehlte,
  ist die Wahl verdaechtig. Das ist ein Grund nachzufragen, nie einer, selbst umzuwaehlen.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from .. import pruefung as v1
from ..dokument import Dokument, Tabelle, normal
from ..v2 import pruefung as v2
from ..v3 import ablesen

LEER = {"scale", "score", "scores", "total", "index", "short", "version", "global", "with", "variable", "the", "and", "for", "from", "item", "single", "level", "levels", "questionnaire"}
KUERZEL = re.compile(r"(?<![A-Za-z])[A-Z][A-Za-z]*[A-Z][A-Za-z]*(?:-[A-Z]+)*(?![A-Za-z])")


def namen(t: Tabelle) -> List[List[str]]:
    """Alle gedruckten Zeilen- und Spaltennamen (als Ebenen), ohne Statistikspalten und blosse Nummern."""
    alle = [v2.zeilenname(t, z) for z in t.datenzeilen()] + list(ablesen.spalten(t)[0].values())
    aus = []
    for k in alle:
        if k and k not in aus and re.search(r"[A-Za-z]{2}", " ".join(k)) and not any(ablesen.KEIN_R.match(x.strip()) or ablesen.R_NAME.match(x.strip()) for x in k):
            aus.append(k)
    return aus


def _staemme(text: str) -> set:
    return {w[:6] for w in normal(text).split() if len(w) >= 3 and not w.isdigit() and w not in LEER}


def _mit_langform(text: str, d: Dokument) -> List[str]:
    return [text] + [lang for k in KUERZEL.findall(re.sub(r"(?<=[A-Z])[TPW]\d\b", "", text)) for lang in v1.langformen(d, k)]


def naehe(variable: str, beschriftung: str, d: Dokument) -> float:
    """Anteil der tragenden Woerter der Variable, den die Beschriftung (auch ueber erklaerte Kuerzel) traegt."""
    traegt = set().union(*(_staemme(x) for x in _mit_langform(beschriftung, d)))
    return max((len(w & traegt) / len(w) for x in _mit_langform(variable, d) if (w := _staemme(x))), default=0.0)


def _fussbuchstabe(t: Tabelle, buchstabe: str) -> bool:
    return bool(re.search(rf"(?:^|[\s.;,]){buchstabe}\s?[A-Z(]", t.fuss))


def ergaenze(t: Tabelle, beschriftung: Optional[str]) -> Optional[str]:
    if not beschriftung or not re.search(r"[A-Za-z]", beschriftung):
        return beschriftung
    teile = [x for k in namen(t) for x in k]
    ziel, marke = normal(ablesen._ohne_nummer(beschriftung)), ablesen._marke(t)
    if any(ablesen._ist(beschriftung, k, marke) for k in namen(t)):
        return beschriftung
    treffer: Dict[str, str] = {}
    for x in teile:
        eigen = ablesen._ohne_nummer(x).strip()
        m = re.fullmatch(r"(.*[A-Za-z)])([a-h])", eigen)
        formen = {normal(re.sub(r"\s*\([^()]*\)", "", eigen))}
        if m and _fussbuchstabe(t, m.group(2)):
            formen |= {normal(m.group(1)), normal(re.sub(r"\s*\([^()]*\)", "", m.group(1)))}
        if ziel in formen:
            treffer[normal(eigen)] = x
    return next(iter(treffer.values())) if len(treffer) == 1 else beschriftung


def besser(d: Dokument, e: ablesen.Lesung, variable_a: str, variable_b: str) -> Tuple[str, bool]:
    """(verdaechtig: gedruckte Beschriftung, die besser passt, sonst leer; belegt: beide Variablen tragen ein gemeinsames Wort)."""
    t = d.tabellen[e.tabelle]
    z, s = e.zellen[0]
    zeile, spalte = " ".join(v2.zeilenname(t, z)), " ".join(ablesen.spalten(t)[0][s])
    if ablesen.R_NAME.match(spalte.strip()) or not spalte:
        spalte = t.titel
    x, y = max(((zeile, spalte), (spalte, zeile)), key=lambda p: naehe(variable_a, p[0], d) + naehe(variable_b, p[1], d))
    gewaehlt = {normal(zeile), normal(spalte)}
    belegt = True
    for variable, name in ((variable_a, x), (variable_b, y)):
        eigen = naehe(variable, name, d)
        belegt &= eigen > 0
        andere = [n for k in namen(t) if normal(n := " ".join(k)) not in gewaehlt]
        beste = max(andere, key=lambda n: naehe(variable, n, d), default="")
        if beste and naehe(variable, beste, d) > eigen:
            return beste, belegt
    return "", belegt
