"""Deterministische Skalennormalisierung fuer Effektzeilen (Phase 2C §3).

Der Extraktor liest Zahlen, wie sie im Paper stehen. Ob "+81.2 %" ein
Odds-Ratio von 1.812 meint (Prozentveraenderung der Odds) oder eine
 Prozentpunktdifferenz, entscheidet nicht das Modell, sondern diese Regel -
und sie entscheidet nur, wenn der Satz es hergibt. S003 zeigt den Schaden:
die Zeile trug 0.812 (der Prozentwert als Proportion), die Konversion
machte daraus g = -0.1148, ein fuer OR > 1 unmoeglicher Wert.

Regeln (bewusst eng):

  1. Steht im Zitat eine Odds-Prozentangabe ("the odds ... is +81.2%") und
     traegt die Zeile den Prozentwert statt des OR, wird OR = 1 + p/100
     gesetzt und die Transformation woertlich vermerkt.
  2. Steht "percentage point(s)" im Zitat, ist die Einheit absolut
     (percentage_points) - keine Umrechnung.
  3. Alles andere bleibt unveraendert (None). Es wird nie geraten: ohne
     Prozentangabe im Zitat und ohne passende Rohwerte gibt es keine
     Transformation.

Reine Funktionen, kein Modellaufruf, keine Netzwerkabhaengigkeit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

# "the odds of greater agreement is +81.2%" - Zahl und Prozentzeichen im
# selben Satz wie "odds". Der Satz darf nicht ueber einen Punkt hinauslaufen,
# sonst wuerde die Prozentangabe eines spaeteren Satzes mitgezogen.
_ODDS_PERCENT_RE = re.compile(
    r"\bodds\b[^.\n]{0,120}?([+\-\u2212]?\d{1,3}(?:[.,]\d+)?)\s*%",
    re.IGNORECASE,
)

_PERCENT_POINTS_RE = re.compile(
    r"percentage\s*-?\s*points?|percentage\s+points?|\bpp\b",
    re.IGNORECASE,
)

# Ab hier gelten zwei Zahlen als dieselbe (Rundung im Text, 1 % relativ).
TOL = 0.012


@dataclass
class Normalisation:
    """Was die Zeile ist und wie sie gelesen werden muss."""

    effect_type: str
    effect: float
    raw_value: str
    raw_unit: str
    transformation: str
    note: str = ""


def _zahl(text: str) -> Optional[float]:
    try:
        return float(str(text).replace(",", ".").replace("\u2212", "-").strip())
    except (TypeError, ValueError):
        return None


def _gleich(a: Optional[float], b: Optional[float], tol: float = TOL) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= max(1e-6, tol * abs(b))


def percent_odds(quote: str) -> Optional[tuple[float, str]]:
    """Die Prozentangabe einer Odds-Aussage im Zitat, mit ihrer Schreibweise."""
    treffer = _ODDS_PERCENT_RE.search(quote or "")
    if not treffer:
        return None
    wert = _zahl(treffer.group(1))
    if wert is None:
        return None
    return wert, treffer.group(1)


def normalize(effect_type: str, effect: Optional[float], quote: str = "",
              raw_unit: str = "", raw_value: str = "") -> Optional[Normalisation]:
    """Die Zeile auf ihre berichtete Skala bringen - oder None.

    None heisst: keine belegte Transformation. Der Aufrufer laesst die Zeile
    dann unveraendert; es wird nichts angenommen.
    """
    typ = str(effect_type or "").strip().lower()
    raw_unit = str(raw_unit or "").strip().lower()

    if typ in ("mean_diff", "md", "mean_difference", "diff", "") and effect is not None:
        if raw_unit == "percentage_points" or _PERCENT_POINTS_RE.search(quote or ""):
            return Normalisation(
                effect_type="mean_diff", effect=float(effect),
                raw_value=raw_value or ("%g" % effect),
                raw_unit="percentage_points", transformation="identity",
                note="Prozentpunktdifferenz (absolut), keine Umrechnung",
            )
        return None

    if typ not in ("or", "odds_ratio", "oddsratio") or effect is None:
        return None

    gefunden = percent_odds(quote)
    if not gefunden:
        return None
    prozent, schreibweise = gefunden
    odds_ratio = 1.0 + prozent / 100.0

    # Zwei belegte Lesarten: die Zeile traegt den Prozentwert (0.812 fuer
    # +81.2 %) oder den Prozentwert ohne Division (81.2). Das OR selbst ist
    # bereits richtig und braucht keine Transformation.
    if _gleich(effect, odds_ratio):
        return None
    if not (_gleich(effect, prozent / 100.0) or _gleich(effect, prozent)):
        # Die Zeile passt weder zum OR noch zum Prozentwert: keine Regel.
        return None

    return Normalisation(
        effect_type="or", effect=round(odds_ratio, 6),
        raw_value=raw_value or schreibweise,
        raw_unit="percent_odds_change",
        transformation="OR=1+p/100",
        note="Prozentveraenderung der Odds (%s %%) als Odds-Ratio gelesen"
             % schreibweise,
    )
