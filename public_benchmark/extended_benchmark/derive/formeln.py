"""Formelregister (V2.2-O, Teil b).

Jede Formel nennt Ziel, benoetigte Eingaben und ob das Ergebnis eine Schaetzung
ist. Reihenfolge = Vorrang: exakte Formeln stehen vor Schaetzformeln.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Formel:
    id: str
    beschreibung: str
    ziel: str  # "standard_deviation" | "group_size" | "events"
    bedarf: tuple[str, ...]
    funktion: Callable[..., float]
    schaetzung: bool = False


def _sd_aus_se(*, se: float, n: float) -> float:
    """SD = SE * sqrt(n)."""
    return se * math.sqrt(n)


def _sd_aus_ki95(*, ci_lo: float, ci_hi: float, n: float) -> float:
    """SD = sqrt(n) * (obere - untere Grenze) / 3,92 (95-%-KI)."""
    return math.sqrt(n) * (ci_hi - ci_lo) / 3.92


def _sd_aus_t(*, diff: float, t: float, n: float) -> float:
    """SE = |diff| / t, dann SD = SE * sqrt(n)."""
    return abs(diff) / t * math.sqrt(n)


def _sd_aus_p(*, diff: float, p: float, n: float) -> float:
    """z aus dem zweiseitigen p, SE = |diff| / z, SD = SE * sqrt(n)."""
    p = min(max(p, 1e-12), 1 - 1e-12)
    z = statistics.NormalDist().inv_cdf(1 - p / 2)
    return abs(diff) / z * math.sqrt(n)


def _sd_aus_range(*, range_: float, n: float) -> float:
    """Schaetzung nach Wan et al.: range/4 bei 15<=n<=70, sonst range/6."""
    return range_ / (4 if 15 <= n <= 70 else 6)


def _sd_aus_iqr(*, iqr: float) -> float:
    """Schaetzung nach Wan et al.: SD ~ IQR / 1,35."""
    return iqr / 1.35


def _n_aus_gesamt(*, gesamt: float, gruppen: float) -> float:
    """n je Arm = Gesamtzahl / Gruppenzahl."""
    return gesamt / gruppen


def _events_aus_prozent(*, percent: float, n: float) -> float:
    """Ereignisse = Prozent/100 * n."""
    return percent / 100 * n


FORMELN: tuple[Formel, ...] = (
    Formel("sd_aus_se", "SD = SE * sqrt(n)", "standard_deviation", ("se", "n"), _sd_aus_se),
    Formel("sd_aus_ki95", "SD = sqrt(n) * (KI_oben - KI_unten) / 3,92", "standard_deviation",
           ("ci_lo", "ci_hi", "n"), _sd_aus_ki95),
    Formel("sd_aus_t", "SD = (|diff| / t) * sqrt(n)", "standard_deviation", ("diff", "t", "n"), _sd_aus_t),
    Formel("sd_aus_p", "SD = (|diff| / z(p)) * sqrt(n)", "standard_deviation", ("diff", "p", "n"), _sd_aus_p),
    Formel("sd_aus_range_wan", "SD ~ range/4 (bzw. /6), Wan et al.", "standard_deviation",
           ("range_", "n"), _sd_aus_range, schaetzung=True),
    Formel("sd_aus_iqr_wan", "SD ~ IQR/1,35, Wan et al.", "standard_deviation",
           ("iqr",), _sd_aus_iqr, schaetzung=True),
    Formel("n_aus_gesamt", "n = Gesamtzahl / Gruppenzahl", "group_size", ("gesamt", "gruppen"),
           _n_aus_gesamt),
    Formel("events_aus_prozent", "events = Prozent/100 * n", "events", ("percent", "n"),
           _events_aus_prozent),
)


def formeln_fuer(ziel: str, vorhanden) -> list[Formel]:
    """Formeln zum Ziel, deren Eingaben alle vorhanden sind (exakte zuerst)."""
    passend = [f for f in FORMELN if f.ziel == ziel and all(k in vorhanden for k in f.bedarf)]
    return [f for f in passend if not f.schaetzung] + [f for f in passend if f.schaetzung]
