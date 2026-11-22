"""Stufe 7d: Prozentwert statt Mittelwert (Befund aus der R2-Messung).

Die Verifikation prueft, ob der Wert woertlich dasteht, zum Arm und zum
Endpunkt passt. Sie prueft nicht, ob die **Groessenart** stimmt: im R2-Lauf
stehen sechs der FP in Mittelfeldern (``intervention_mean``/
``comparator_mean``), obwohl das Dokument einen **Anteil** nennt - "the total
incidence of PONV over 24 h was 29 %, 24 %, and 54 % in groups H1, H2, and H0".
Ein Anteil von Patienten mit einem Ereignis ist kein arithmetischer Mittelwert
eines kontinuierlichen Endpunkts.

Diese Pruefung beantwortet deshalb die Frage: **Ist die Zahl im Beleg ein
Prozentwert, und nennt das Dokument sie trotzdem einen Mittelwert?**

Zwei deterministische Schritte:

1. **Bindung** - der Wert steht im Belegtext unmittelbar vor ``%`` oder in
   einer Aufzaehlung, die mit ``%`` endet ("29, 24, and 54 %"). Nur eine
   solche Bindung zaehlt; eine Prozentangabe im Spaltenkopf allein bindet
   keinen Wert.
2. **Gegenbeleg** - nennt die Umgebung (Zelle, Spaltenkopf, Zeilenschild,
   Caption) ausdruecklich einen Mittelwert ("mean", "average", ``±``,
   "(SD)", "(SE)"), dann ist ein Mittelwert von Prozentwerten gemeint und die
   Pruefung urteilt nicht.

Befund je Kandidat:

* ``prozentwert``       - der Wert ist ein Anteil, das Feld verlangt einen
                          Mittelwert. Das ist ein harter Verwerfungsgrund.
* ``mittelwert_prozent`` - Prozentwert, aber das Dokument weist ihn als
                          Mittelwert aus; keine Aussage.
* ``kein_prozentwert``  - der Wert ist an kein Prozentzeichen gebunden; keine
                          Aussage.
* ``stumm``             - kein Mittelfeld oder kein Zahlenwert; keine Aussage.

Die Pruefung liest kein Gold und kein Modell. Sie urteilt nur bei belegter
Prozentbindung ohne Mittelwertkennzeichnung - lieber stumm als ein falscher
Verwerfungsgrund. Eine Zelle "45.2 (12.3) %" bindet bewusst nicht: die
Streuung in Klammern steht zwischen Zahl und Prozentzeichen.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Optional

TOLERANCE = 1e-6

# Eine Zahl, Dezimalkomma oder -punkt. Dieselbe Form steht im Prozentlauf und
# im Vergleich mit dem Kandidatenwert; deshalb einmal definiert.
NUMBER = r"\d{1,4}(?:[.,]\d{1,4})?"
# Zahl vor "%", auch als Aufzaehlung "29, 24, and 54 %". Die Wiederholung ist
# begrenzt: eine lange Zahlenreihe ist eine Tabelle, keine Prozentliste.
PERCENT_RUN = re.compile(
    rf"(?P<run>{NUMBER}(?:\s*(?:,\s*(?:and\s+)?|\s+and\s+){NUMBER}){{0,5}})\s*%"
)
# Ausdrueckliche Mittelwertkennzeichnung. "(SD)"/"(SE)" und "±" zaehlen mit:
# "45 (12) %" ist dann als Streuung um einen Mittelwert lesbar.
MEAN_MARKER = re.compile(
    r"\bmeans?\b|\baverage[sd]?\b|\bmedian\b|±|plus[- ]minus|"
    r"\(\s*s\.?\s*d\.?\s*\)|\(\s*s\.?\s*e\.?\s*\)|\bstandard\s+deviation\b|"
    r"\bstandard\s+error\b",
    re.I,
)

WINDOW_BEFORE = 120
WINDOW_AFTER = 60

STATE_PERCENT = "prozentwert"
STATE_MEAN_PERCENT = "mittelwert_prozent"
STATE_NO_PERCENT = "kein_prozentwert"
STATE_SILENT = "stumm"


@dataclass
class PercentMean:
    """Befund: ist dieser Mittelwert im Dokument ein Prozentwert?"""

    state: str = STATE_SILENT
    reason: str = ""
    matched: str = ""
    marker: str = ""

    @property
    def rejected(self) -> bool:
        return self.state == STATE_PERCENT

    def to_dict(self) -> dict:
        return {
            "state": self.state,
            "reason": self.reason,
            "matched": self.matched,
            "marker": self.marker,
        }


def percent_run(value: Optional[float], text: str, tolerance: float = TOLERANCE) -> Optional[re.Match]:
    """Erster Prozentlauf im Text, der diesen Wert enthaelt."""
    if value is None or not text:
        return None
    for match in PERCENT_RUN.finditer(text):
        numbers = (
            float(token.replace(",", "."))
            for token in re.findall(NUMBER, match.group("run"))
        )
        if any(abs(number - value) <= tolerance for number in numbers):
            return match
    return None


def check_percent_mean(
    value: Optional[float],
    *,
    field_kind: str,
    text: str = "",
    headers: Iterable[str] = (),
    labels: Iterable[str] = (),
    captions: Iterable[str] = (),
    tolerance: float = TOLERANCE,
) -> PercentMean:
    """Ist dieser Wert ein Prozentwert, obwohl das Feld einen Mittelwert will?"""
    if field_kind != "mean":
        return PercentMean(state=STATE_SILENT, reason="kein_mittelfeld")
    if value is None:
        return PercentMean(state=STATE_SILENT, reason="kein_zahlenwert")

    match = percent_run(value, text, tolerance)
    if match is None:
        return PercentMean(state=STATE_NO_PERCENT, reason="wert_nicht_an_prozentzeichen_gebunden")

    window = " ".join(
        text[max(0, match.start() - WINDOW_BEFORE):match.end() + WINDOW_AFTER].split()
    )
    context = " ".join(
        [window] + [str(part) for part in (*headers, *labels, *captions) if part]
    )
    marker = MEAN_MARKER.search(context)
    if marker:
        return PercentMean(
            state=STATE_MEAN_PERCENT,
            reason="prozentwert_ist_als_mittelwert_ausgewiesen",
            matched=match.group("run").strip(),
            marker=marker.group(0),
        )
    return PercentMean(
        state=STATE_PERCENT,
        reason="prozentwert_ist_ein_anteil_kein_mittelwert",
        matched=match.group("run").strip(),
    )
