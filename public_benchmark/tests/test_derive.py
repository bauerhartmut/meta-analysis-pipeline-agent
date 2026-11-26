"""Tests fuer das Ableitungsmodul (V2.2-O).

Formeln, Rundungsintervall, Ueberschreibschutz, Mehrdeutigkeit. Kein Netz,
kein Modell.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.derive import (  # noqa: E402
    Fundstelle, Statistik, Zahl, halbbreite_aus_text, leite_ab,
)

FUND = Fundstelle("PMC1", "markdown_tabelle", "Table 2 | Zeile x | Spalte y", "Kontext")


def _zahl(wert: float, halb: float = 0.05) -> Zahl:
    return Zahl(wert=wert, fundstelle=FUND, halbbreite=halb)


def test_sd_aus_se() -> None:
    stat = Statistik("intervention", {"se": _zahl(2.1), "n": _zahl(40, 0.5)})
    ab = leite_ab("standard_deviation", stat)
    assert ab.status == "derived"
    assert ab.formel_id == "sd_aus_se"
    assert math.isclose(ab.wert, 2.1 * math.sqrt(40), rel_tol=1e-12)
    lo, hi = ab.intervall
    assert lo < ab.wert < hi
    assert ab.schaetzung is False


def test_sd_aus_ki95() -> None:
    stat = Statistik("comparator", {"ci_lo": _zahl(1.2, 0.05), "ci_hi": _zahl(3.4, 0.05), "n": _zahl(40, 0.5)})
    ab = leite_ab("standard_deviation", stat)
    assert ab.status == "derived"
    assert ab.formel_id == "sd_aus_ki95"
    assert math.isclose(ab.wert, math.sqrt(40) * 2.2 / 3.92, rel_tol=1e-12)


def test_vorhandene_zelle_wird_nicht_ueberschrieben() -> None:
    stat = Statistik("intervention", {"sd": _zahl(9.9), "se": _zahl(1.0), "n": _zahl(100, 0.5)})
    ab = leite_ab("standard_deviation", stat)
    assert ab.status == "vorhanden"
    assert ab.wert == 9.9


def test_keine_formel_anwendbar() -> None:
    stat = Statistik("intervention", {"mean": _zahl(5.0)})
    ab = leite_ab("standard_deviation", stat)
    assert ab.status == "not_derivable"
    assert ab.wert is None
    assert "se" in ab.begruendung or "n" in ab.begruendung


def test_zwei_exakte_formeln_mit_verschiedenem_ergebnis_sind_mehrdeutig() -> None:
    stat = Statistik("intervention", {
        "se": _zahl(1.0), "ci_lo": _zahl(1.0), "ci_hi": _zahl(3.0), "n": _zahl(100, 0.5),
    })
    ab = leite_ab("standard_deviation", stat)
    assert ab.status == "ambiguous"
    assert ab.wert is None


def test_gruppengroesse_aus_gesamt() -> None:
    stat = Statistik("intervention", {"gesamt": _zahl(45, 0.5), "gruppen": _zahl(3, 0.5)})
    ab = leite_ab("group_size", stat)
    assert ab.status == "derived"
    assert math.isclose(ab.wert, 15.0)
    assert ab.intervall[1] > 15.0 > ab.intervall[0]


def test_events_aus_prozent() -> None:
    stat = Statistik("comparator", {"percent": _zahl(34, 0.5), "n": _zahl(2771, 0.5)})
    ab = leite_ab("events", stat)
    assert ab.status == "derived"
    assert math.isclose(ab.wert, 0.34 * 2771, rel_tol=1e-12)


def test_halbbreite_aus_stellen() -> None:
    assert halbbreite_aus_text("12") == 0.5
    assert halbbreite_aus_text("12,5") == 0.05
    assert halbbreite_aus_text("1,234.5") == 0.05
    assert halbbreite_aus_text("83.71") == 0.005
