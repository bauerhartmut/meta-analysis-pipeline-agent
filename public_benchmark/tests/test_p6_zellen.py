"""Tests fuer den P6-Nachtrag: Zellidentitaet in der Auswertung.

Drei Regeln: keine inhaltliche Deduplizierung, keine Vermischung von Records,
keine stille Auswahl bei Konflikten.
"""

from __future__ import annotations

import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.zuordnung.validator import Zuordnung  # noqa: E402
from extended_benchmark.zuordnung.zellidentitaet import (  # noqa: E402
    zell_schluessel,
    zellbefunde,
)


def _z(**abweichungen) -> Zuordnung:
    basis = dict(
        dokument="PMC1", tabelle_id="t1", zeile=1, spalte=1, zahl=1.0,
        zahl_text="1.0", position=0, zelltext="1.0", kopfkette=("Mean",),
        zeilenlabel="BMI", orientierung="arme_in_spalten", arm="intervention",
        arm_status="bound", outcome="Body mass index", outcome_status="bound",
        zeitpunkt="", zeitpunkt_status="unbound", statistik="mean",
        status="bound", begruendung="belegt", record_id="r1",
    )
    basis.update(abweichungen)
    return Zuordnung(**basis)


def test_gleicher_wert_in_zwei_zellen_bleibt_getrennt() -> None:
    a = _z(zeile=1, spalte=1, zahl=12.4)
    b = _z(zeile=2, spalte=1, zahl=12.4)
    befunde = zellbefunde([a, b])
    assert len(befunde) == 2
    assert all(b.status == "eindeutig" for b in befunde)


def test_zwei_records_sind_zwei_zellen() -> None:
    a = _z(record_id="r1")
    b = _z(record_id="r2")
    assert zell_schluessel(a) != zell_schluessel(b)
    assert len(zellbefunde([a, b])) == 2


def test_konflikt_wird_ausgewiesen_nicht_aufgeloest() -> None:
    a = _z(arm="intervention")
    b = _z(arm="comparator", position=5, zahl=1.0)
    befunde = zellbefunde([a, b])
    assert len(befunde) == 1
    assert befunde[0].status == "konflikt"
    assert befunde[0].arme == ("comparator", "intervention")
    assert "keine Auswahl" in befunde[0].begruendung


def test_zwei_positionen_einer_zelle_ergeben_eine_zelle() -> None:
    a = _z(position=0)
    b = _z(position=5, zahl=2.0, statistik="ci_unten")
    befunde = zellbefunde([a, b])
    assert len(befunde) == 1
    assert befunde[0].bindungen == 2
    assert befunde[0].zahlen == (1.0, 2.0)


def test_nicht_gebundene_zaehlen_nicht() -> None:
    a = _z()
    b = _z(status="ambiguous", zeile=9)
    befunde = zellbefunde([a, b])
    assert len(befunde) == 1
    assert befunde[0].zeile == 1
