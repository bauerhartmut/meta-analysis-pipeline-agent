"""Deterministische Umrechnung roher Ergebniswerte nach Hedges' g.

Ein Pool vergleicht nur Groessen derselben Skala. Papers berichten aber, was
sie gemessen haben: Mittelwerte mit Streuung, Regressionskoeffizienten mit
Standardfehler, Odds Ratios mit Intervall, Korrelationen. Dieses Modul macht
daraus den standardisierten Mittelwertsunterschied - und zwar nachvollziehbar:
jede Funktion nennt die Regel, die sie angewandt hat, und liefert `None`,
sobald eine Zutat fehlt. Geschaetzt wird nichts.

Referenzen der Formeln:

* Zwei-Gruppen-Mittelwerte: Cohen's d aus der gepoolten Streuung, danach die
  kleine-Stichproben-Korrektur J(df) = 1 - 3/(4 df - 1) und
  V_g = J^2 * ((n1+n2)/(n1 n2) + d^2 / (2 (n1+n2))) (Hedges 1981; Borenstein
  et al. 2009, Kap. 4).
* t-Wert: d = t * sqrt(1/n1 + 1/n2) mit derselben Varianzformel; das ist der
  Weg, den `metafor::escalc(measure="SMD", ti=...)` rechnet.
* Odds Ratio: d = ln(OR) * sqrt(3)/pi, V_d = V_lnOR * 3/pi^2
  (Hasselblad & Hedges 1995; Chinn 2000), optional mit J-Korrektur.
* Korrelation: d = 2r / sqrt(1 - r^2) mit V_r = (1-r^2)^2/(n-1)
  (Borenstein et al. 2009, Kap. 6).
* 2x2-Tafel: ln(OR) mit Haldane-Anscombe-Korrektur (+0.5 je Zelle) bei
  Nullzellen (Haldane 1956; Anscombe 1956).

Der moduleigene Name der Regel landet als `method` in `Conversion` und damit
im Zeilenfeld `transformation`; `pooling.standardize` gibt ihn nicht weiter,
aber ein Audit kann ihn aus `convert` direkt abfragen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple

# ln(OR) -> d (Hasselblad & Hedges): sqrt(3)/pi
LOG_OR_TO_D = math.sqrt(3.0) / math.pi
# Varianz-Faktor derselben Transformation: 3/pi^2
VAR_LOG_OR_TO_D = 3.0 / (math.pi ** 2)

METHOD_MEANS = "means_to_g_j"
METHOD_T = "t_to_g_j"
METHOD_DIFFERENCE = "difference_to_t_to_g_j"
METHOD_D = "d_to_g_j"
METHOD_OR = "log_or_to_g_j"
METHOD_R = "r_to_g_j"
METHOD_2X2 = "two_by_two_to_log_or_to_g_j"


def arm_werte(row) -> bool:
    """Vier gedruckte Armwerte (M und SD je Arm) - eine Armzeile ohne Effekt.

    Eine Tabelle, die "M (SD)" je Bedingung druckt, nennt keinen Effekt. Die
    Zeile ist darum nicht "ohne Effektwert" unbrauchbar: `g_from_means` rechnet
    aus den Armwerten, sobald eine Fallzahl je Arm da ist. Geprueft werden nur
    die vier Zahlen, nie eine Ableitung daraus.
    """
    if not hasattr(row, "get"):
        return False
    for key in ("arm1_mean", "arm1_sd", "arm2_mean", "arm2_sd"):
        wert = row.get(key)
        if wert in (None, ""):
            return False
        try:
            float(wert)
        except (TypeError, ValueError):
            return False
    return True


@dataclass(frozen=True)
class Conversion:
    """Ergebnis einer Umrechnung: Wert, Praezision, Regel und Begruendung."""

    g: Optional[float]
    se: Optional[float]
    method: str
    note: str = ""

    def __bool__(self) -> bool:
        return self.g is not None and self.se is not None


def hedges_j(df: float) -> Optional[float]:
    """Kleine-Stichproben-Korrektur J(df) = 1 - 3/(4 df - 1).

    Exakt die Form, die auch `metafor` verwendet (nicht die Gamma-Naeherung):
    bei df <= 0 ist sie nicht definiert und die Umrechnung entfaellt.
    """
    try:
        df = float(df)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(df) or df <= 0:
        return None
    j = 1.0 - 3.0 / (4.0 * df - 1.0)
    return j if j > 0 else None


def _variance_d(d: float, n1: float, n2: float) -> float:
    """V_d = (n1+n2)/(n1 n2) + d^2 / (2 (n1+n2))."""
    return (n1 + n2) / (n1 * n2) + d * d / (2.0 * (n1 + n2))


def _checked(*werte) -> bool:
    """Alle Zutaten positiv und endlich?"""
    for wert in werte:
        try:
            zahl = float(wert)
        except (TypeError, ValueError):
            return False
        if not math.isfinite(zahl) or zahl <= 0:
            return False
    return True


def _finish(d: float, var_d: float, n1: Optional[float],
            n2: Optional[float], method: str,
            note: str = "") -> Conversion:
    """J-Korrektur und Standardfehler, oder unkorrigiert wenn df fehlt."""
    if n1 and n2 and n1 + n2 - 2 > 0:
        j = hedges_j(n1 + n2 - 2)
        if j is not None:
            return Conversion(j * d, math.sqrt(j * j * var_d), method, note)
    # Ohne Fallzahl gibt es kein df und damit kein J. Die Zahl bleibt d; das
    # wird benannt, nicht verschwiegen.
    return Conversion(d, math.sqrt(var_d), method,
                      (note + " ohne J-Korrektur (df unbekannt)").strip())


# ---------------------------------------------------------------- Mittelwerte

def g_from_means(m1: float, sd1: float, n1: float,
                 m2: float, sd2: float, n2: float) -> Conversion:
    """Zwei Arme mit Mittelwert, Streuung und Fallzahl -> Hedges' g."""
    if not _checked(n1, n2, sd1, sd2):
        return Conversion(None, None, METHOD_MEANS,
                          "Streuung oder Fallzahl fehlt/nicht positiv")
    try:
        m1, m2 = float(m1), float(m2)
    except (TypeError, ValueError):
        return Conversion(None, None, METHOD_MEANS, "Mittelwert fehlt")
    df = n1 + n2 - 2
    if df <= 0:
        return Conversion(None, None, METHOD_MEANS, "df <= 0")
    sd_pooled = math.sqrt(((n1 - 1) * sd1 * sd1 + (n2 - 1) * sd2 * sd2) / df)
    if sd_pooled <= 0:
        return Conversion(None, None, METHOD_MEANS, "gepoolte Streuung ist 0")
    d = (m1 - m2) / sd_pooled
    return _finish(d, _variance_d(d, n1, n2), n1, n2, METHOD_MEANS)


# ---------------------------------------------------------------- t-Wert

def g_from_t(t: float, n1: float, n2: float) -> Conversion:
    """t-Wert zweier unabhaengiger Gruppen -> Hedges' g."""
    if not _checked(n1, n2):
        return Conversion(None, None, METHOD_T, "Fallzahl je Arm fehlt")
    try:
        t = float(t)
    except (TypeError, ValueError):
        return Conversion(None, None, METHOD_T, "t ist keine Zahl")
    if not math.isfinite(t):
        return Conversion(None, None, METHOD_T, "t ist nicht endlich")
    d = t * math.sqrt(1.0 / n1 + 1.0 / n2)
    return _finish(d, _variance_d(d, n1, n2), n1, n2, METHOD_T)


def g_from_difference(effect: float, se: float, n1: float, n2: float,
                      label: str = "beta") -> Conversion:
    """Regressionskoeffizient (oder Mittelwertsdifferenz) + SE -> g.

    Der Weg ist `t = b / SE_b`, danach wie `g_from_t`. Das unterstellt, dass
    die Differenz aus zwei unabhaengigen Gruppen mit n1/n2 stammt - genau die
    Annahme, unter der ein b mit diesem SE berichtet wird.
    """
    if not _checked(se, n1, n2):
        return Conversion(None, None, METHOD_DIFFERENCE,
                          "SE oder Fallzahl je Arm fehlt")
    try:
        effect = float(effect)
    except (TypeError, ValueError):
        return Conversion(None, None, METHOD_DIFFERENCE, "Effekt ist keine Zahl")
    t = effect / float(se)
    conv = g_from_t(t, n1, n2)
    return Conversion(conv.g, conv.se, METHOD_DIFFERENCE,
                      ("%s: t = b/SE" % label) + ("; " + conv.note if conv.note else ""))


# ---------------------------------------------------------------- Cohen's d

def g_from_d(d: float, n1: Optional[float] = None,
             n2: Optional[float] = None) -> Conversion:
    """Bereits standardisiertes d -> Hedges' g (J-Korrektur, falls df bekannt)."""
    try:
        d = float(d)
    except (TypeError, ValueError):
        return Conversion(None, None, METHOD_D, "d ist keine Zahl")
    if not math.isfinite(d):
        return Conversion(None, None, METHOD_D, "d ist nicht endlich")
    if n1 and n2:
        return _finish(d, _variance_d(d, n1, n2), n1, n2, METHOD_D)
    return Conversion(None, None, METHOD_D,
                      "Fallzahl je Arm fehlt: SE_d nicht bestimmbar")


# ---------------------------------------------------------------- Odds Ratio

def g_from_or(odds_ratio: float, ci_low: Optional[float] = None,
              ci_high: Optional[float] = None,
              se_log_or: Optional[float] = None, ci_level: float = 0.95,
              n1: Optional[float] = None,
              n2: Optional[float] = None) -> Conversion:
    """Odds Ratio (+ Intervall oder SE_lnOR) -> Hedges' g.

    Bevorzugt wird das berichtete Intervall auf dem berichteten Niveau; nur
    wenn keins da ist, zaehlt ein mitgelieferter Standardfehler des ln(OR).
    """
    try:
        or_value = float(odds_ratio)
    except (TypeError, ValueError):
        return Conversion(None, None, METHOD_OR, "OR ist keine Zahl")
    if not math.isfinite(or_value) or or_value <= 0:
        return Conversion(None, None, METHOD_OR, "OR muss positiv sein")
    var_log_or = None
    if ci_low is not None and ci_high is not None:
        try:
            low, high = float(ci_low), float(ci_high)
        except (TypeError, ValueError):
            return Conversion(None, None, METHOD_OR, "Intervall ist keine Zahl")
        if low > 0 and high > low:
            z = _z_for_level(ci_level)
            if z:
                var_log_or = ((math.log(high) - math.log(low)) / (2.0 * z)) ** 2
    if var_log_or is None and se_log_or is not None:
        try:
            se = float(se_log_or)
        except (TypeError, ValueError):
            return Conversion(None, None, METHOD_OR, "SE_lnOR ist keine Zahl")
        if se > 0:
            var_log_or = se * se
    if var_log_or is None or var_log_or <= 0:
        return Conversion(None, None, METHOD_OR,
                          "weder Intervall noch SE_lnOR verwendbar")
    d = math.log(or_value) * LOG_OR_TO_D
    var_d = var_log_or * VAR_LOG_OR_TO_D
    return _finish(d, var_d, n1, n2, METHOD_OR)


# ---------------------------------------------------------------- Korrelation

def g_from_r(r: float, n: float) -> Conversion:
    """Korrelation r + N -> Hedges' g (ueber d = 2r/sqrt(1-r^2))."""
    try:
        r, n = float(r), float(n)
    except (TypeError, ValueError):
        return Conversion(None, None, METHOD_R, "r oder N ist keine Zahl")
    if not -1.0 < r < 1.0 or n <= 1:
        return Conversion(None, None, METHOD_R, "r ausserhalb (-1, 1) oder N <= 1")
    d = 2.0 * r / math.sqrt(1.0 - r * r)
    var_r = (1.0 - r * r) ** 2 / (n - 1.0)
    var_d = 4.0 * var_r / ((1.0 - r * r) ** 3)
    j = hedges_j(n - 2.0)
    if j is None:
        return Conversion(None, None, METHOD_R, "df <= 0")
    return Conversion(j * d, math.sqrt(j * j * var_d), METHOD_R)


# ---------------------------------------------------------------- 2x2-Tafel

def log_or_from_2x2(events_t: float, n_t: float,
                    events_c: float, n_c: float,
                    correct: bool = True) -> Tuple[Optional[float],
                                                   Optional[float], str]:
    """ln(OR) und Varianz aus einer 2x2-Tafel, Haldane-Anscombe bei 0-Zellen.

    Rueckgabe: (log_or, var_log_or, note). Die Korrektur wird nur angewandt,
    wenn eine Zelle 0 ist - sonst waere sie eine unnoetige Verzerrung.
    """
    try:
        events_t, n_t = float(events_t), float(n_t)
        events_c, n_c = float(events_c), float(n_c)
    except (TypeError, ValueError):
        return None, None, "Zellwerte sind keine Zahlen"
    if n_t <= 0 or n_c <= 0 or not 0 <= events_t <= n_t or not 0 <= events_c <= n_c:
        return None, None, "Zellwerte unplausibel"
    a, b = events_t, n_t - events_t
    c, d = events_c, n_c - events_c
    note = ""
    if a == 0 or b == 0 or c == 0 or d == 0:
        if not correct:
            return None, None, "Nullzelle ohne Korrektur: ln(OR) undefiniert"
        a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
        note = "Haldane-Anscombe +0.5 (Nullzelle)"
    log_or = math.log((a * d) / (b * c))
    var = 1.0 / a + 1.0 / b + 1.0 / c + 1.0 / d
    return log_or, var, note


def g_from_2x2(events_t: float, n_t: float, events_c: float, n_c: float,
               correct: bool = True) -> Conversion:
    """2x2-Kontingenztafel -> ln(OR) -> Hedges' g."""
    log_or, var_log_or, note = log_or_from_2x2(events_t, n_t, events_c, n_c,
                                               correct=correct)
    if log_or is None:
        return Conversion(None, None, METHOD_2X2, note)
    d = log_or * LOG_OR_TO_D
    var_d = var_log_or * VAR_LOG_OR_TO_D
    conv = _finish(d, var_d, n_t, n_c, METHOD_2X2, note)
    return conv


def _z_for_level(level: float) -> Optional[float]:
    """Zweiseitiger Normalquantil zum Konfidenzniveau (ohne scipy noetig)."""
    try:
        level = float(level if level is not None else 0.95)
    except (TypeError, ValueError):
        return None
    if not 0.5 < level < 1.0:
        return None
    try:
        from scipy.stats import norm
        return float(norm.ppf(1.0 - (1.0 - level) / 2.0))
    except Exception:  # pragma: no cover - scipy ist deklarierte Abhaengigkeit
        return {0.9: 1.6449, 0.95: 1.96, 0.99: 2.5758}.get(round(level, 4), 1.96)
