"""Passen die genannten Beschriftungen zur Frage? Ohne Modell, ohne Netz, ohne Kenntnis eines Vergleichswerts.

- `ergaenze`: Fehlt der Beschriftung nur ein erklaerter Fussnotenbuchstabe oder ein Zusatz in Klammern und kommt genau
  eine gedruckte Beschriftung in Frage, gilt diese. Sonst bleibt alles, wie das Modell es schrieb.
- `besser`: Druckt dieselbe Tabelle eine Beschriftung, die mehr Woerter der gefragten Variable traegt als die gewaehlte,
  ist die Wahl verdaechtig. Das ist ein Grund nachzufragen, nie einer, selbst umzuwaehlen.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple

from .. import pruefung as v1
from ..dokument import Dokument, Tabelle, normal
from ..v2 import pruefung as v2
from ..v3 import ablesen
from . import aufbau

LEER = {"scale", "score", "scores", "total", "index", "short", "version", "global", "with", "variable", "the", "and", "for", "from", "item", "single", "level", "levels", "questionnaire"}
MINDESTANTEIL = 0.5                                                 # Hinweis gegen eine unerklaerte Abkuerzung erst ab diesem Anteil der Woerter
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


def _kuerzel(text: str) -> List[str]:
    return KUERZEL.findall(re.sub(r"(?<=[A-Z])[TPW]\d\b", "", text))


def _nach_endung(d: Dokument, k: str) -> List[str]:
    """`a Trait anxiety subscale (STAI-T, ...)`: Bei `X-Y` beginnt die Langform mit dem Buchstaben der Endung. Hoechstens vier Woerter direkt vor der Klammer."""
    m = re.fullmatch(r"[A-Z][A-Za-z]+-([A-Z])", k)
    return [x.group(1) for x in re.finditer(rf"(?<![\w-])({m.group(1)}[a-z]+(?:\s[a-z][a-z-]*){{0,3}})\s?\({re.escape(k)}(?![\w-])", d.text)] if m else []


def _langformen(d: Dokument, k: str) -> List[str]:
    """Wie in Version 1, dazu `KURZ: the lang`. Hoechstens zwei Woerter mehr als Buchstaben, damit kein Fliesstext mitkommt.
    Keine Langform ist eine Aufzaehlung mit dem Kuerzel selbst (`CRT and IGT performance`) oder nur ein anderes Kuerzel ist (Aufzaehlung `PCEB, PBEB`)."""
    alle = v1.langformen(d, k) + _nach_endung(d, k) + [m.group(1) for m in re.finditer(rf"(?<![\w-]){re.escape(k)}\s*[:=]\s*[Tt]he\s+([A-Z][A-Za-z\s–-]{{3,60}})", d.text) if m.group(1)[0] == k[0]]
    return [" ".join(x.split()[:len(k) + 2]) for x in alle if not re.match(rf"{re.escape(k)}\s+(?:and|or)\b", x) and not KUERZEL.fullmatch(x.strip())]


def _getragen(beschriftung: str, d: Dokument, der_frage: Sequence[str] = ()) -> set:
    """Woerter der Beschriftung und ihrer erklaerten Kuerzel. In einer Langform wird nur ein Kuerzel weiter aufgeloest, das auch
    in der Frage steht (`AIL` = `AI leadership` bei einer Frage nach `AI leadership`)."""
    texte = [ablesen._ohne_nummer(re.sub(r"^\s*\d{1,2}(?=[A-Za-z])", "", beschriftung))]
    texte += [lang for k in _kuerzel(texte[0]) for lang in _langformen(d, k)]
    texte += [lang for x in texte[1:] for k in _kuerzel(x) if k in der_frage for lang in _langformen(d, k)]
    return set().union(*(_staemme(x) | _staemme(re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])", "", x)) for x in texte))      # `Re-Appraisal` ist auch `Reappraisal`


def _fassungen(variable: str, d: Dokument) -> List[set]:
    """Die Woerter der Variable, dazu je Kuerzel eine Fassung, in der es durch seine Langform ersetzt ist. Die uebrigen Woerter bleiben."""
    return [_staemme(variable)] + [_staemme(re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])", lambda _: lang, variable)) for k in _kuerzel(variable) for lang in _langformen(d, k)]


def _treffer(variable: str, namen_: List[str], d: Dokument) -> Tuple[float, set]:
    """Anteil und Menge der tragenden Woerter der Variable, die die Namen (auch ueber erklaerte Kuerzel) zusammen tragen."""
    traegt = set().union(*(_getragen(n, d, _kuerzel(variable)) for n in namen_))
    return max(((len(w & traegt) / len(w), w & traegt) for w in _fassungen(variable, d) if w), key=lambda x: x[0], default=(0.0, set()))


def naehe(variable: str, beschriftung: str, d: Dokument) -> float:
    return _treffer(variable, [beschriftung], d)[0]


def fehlt_ganz(variable: str, d: Dokument) -> bool:
    """Von der Variable steht kein einziges tragendes Wort irgendwo in der Arbeit, auch nicht ueber ein erklaertes Kuerzel."""
    fassungen = [w for w in _fassungen(variable, d) if w]
    zellen = " ".join(c for t in d.tabellen.values() for z in t.gitter for c in z)
    da = {w[:6] for w in normal(" ".join([d.titel, d.text, zellen, *(ort for ort, _ in d.absaetze.values())])).split()}
    return bool(fassungen) and not any(w & da for w in fassungen)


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
    gleich = {zeile: [zeile], spalte: [spalte]}                     # Zeile und Spalte derselben Variable zaehlen zusammen
    for s2, z2 in aufbau.zuordnung(t).items():
        paar = [" ".join(v2.zeilenname(t, z2)), " ".join(ablesen.spalten(t)[0][s2])]
        if z2 == z:
            gleich[zeile] = gleich[zeile] + paar
        if s2 == s:
            gleich[spalte] = gleich[spalte] + paar
    gewaehlt = {normal(n) for g in gleich.values() for n in g}
    andere = [n for k in namen(t) if normal(n := " ".join(k)) not in gewaehlt]
    belegt = True
    for variable, name in ((variable_a, x), (variable_b, y)):
        eigen, traegt = _treffer(variable, gleich[name], d)
        belegt &= eigen > 0
        # Eine nirgends erklaerte Abkuerzung sagt nichts; dann braucht der Hinweis mehr als ein einzelnes gemeinsames Wort.
        unerklaert = not eigen and all(KUERZEL.fullmatch(w) and not _langformen(d, w) for n in gleich[name] for w in re.findall(r"[A-Za-z][A-Za-z-]*", n))
        # Besser ist, was mehr Woerter der Variable traegt. Traegt die gewaehlte schon die Haelfte, muss die andere alle diese auch tragen.
        besser_ = [(n, anteil) for n in andere for anteil, w in [_treffer(variable, [n], d)] 
                   if anteil > eigen and (anteil >= MINDESTANTEIL or not unerklaert) and (eigen < MINDESTANTEIL or traegt <= w)]
        if besser_:
            return max(besser_, key=lambda b: b[1])[0], belegt
    return "", belegt
