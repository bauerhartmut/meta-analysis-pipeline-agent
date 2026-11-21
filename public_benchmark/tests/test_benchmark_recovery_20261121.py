"""Tests der einheitlichen Yun-Bewertung (benchmark_recovery_20261121).

Geprueft werden die Definitionen aus `metriken_20261121.py`: fehlende
Vorhersagen sind im End-to-End-Umfang FN und im Conditional-Umfang gar nicht
enthalten, Dubletten sind in der Feld-und-Arm-Logik FP und in der Feld-Logik
verworfen, Zellen aus Records ohne Goldannotation sind kein FP. Dazu kommt ein
Abgleich mit dem echten Referenzlauf, damit die Rekonstruktion von 0,8369 nicht
nur behauptet ist.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent
REPO = BENCH.parent
ANALYSE = BENCH / "extended_benchmark" / "analysis" / "benchmark_recovery_20261121"
sys.path.insert(0, str(ANALYSE))

from metriken_20261121 import bewerte, bewerte_yun_alt, indiziere  # noqa: E402

ZELLE = lambda feld, arm, wert: {"field": feld, "arm": arm, "value": wert}  # noqa: E731


def record(rid: str, zellen: list[tuple[str, str, float]]) -> dict:
    return {
        "record_id": rid,
        "gold": {"cells": [ZELLE(feld, arm, wert) for feld, arm, wert in zellen]},
    }


def zeile(rid: str, zellen: list[tuple[str, str, float]]) -> dict:
    return {
        "record_id": rid,
        "predicted": {"cells": [ZELLE(feld, arm, wert) for feld, arm, wert in zellen]},
    }


def test_fehlende_vorhersage_ist_end_to_end_fn_und_nicht_fp() -> None:
    records = [
        record("a", [("intervention_mean", "intervention", 10.0)]),
        record("b", [("comparator_mean", "comparator", 20.0)]),
    ]
    predictions = indiziere([zeile("a", [("intervention_mean", "intervention", 10.0)])])

    ende = bewerte(records, predictions, umfang="end_to_end")
    assert (ende["tp"], ende["fp"], ende["fn"]) == (1, 0, 1)
    assert ende["fn_ohne_vorhersage"] == 1
    assert ende["records_bewertet"] == 2

    bedingt = bewerte(records, predictions, umfang="conditional")
    assert (bedingt["tp"], bedingt["fp"], bedingt["fn"]) == (1, 0, 0)
    assert bedingt["records_bewertet"] == 1
    assert bedingt["goldzellen_bewertbar"] == 1


def test_umfaenge_haben_verschiedene_nenner() -> None:
    records = [record(f"r{i}", [("intervention_mean", "intervention", 1.0)]) for i in range(4)]
    predictions = indiziere([zeile("r0", [("intervention_mean", "intervention", 1.0)])])

    ende = bewerte(records, predictions, umfang="end_to_end")
    bedingt = bewerte(records, predictions, umfang="conditional")
    assert ende["goldzellen"] == bedingt["goldzellen"] == 4
    assert ende["goldzellen_bewertbar"] == 4
    assert bedingt["goldzellen_bewertbar"] == 1
    assert ende["recall"] == pytest.approx(0.25)
    assert bedingt["recall"] == pytest.approx(1.0)


def test_dublette_ist_fp_in_feld_arm_logik() -> None:
    records = [record("a", [("intervention_mean", "intervention", 5.0)])]
    predictions = indiziere([
        zeile("a", [
            ("intervention_mean", "intervention", 5.0),
            ("intervention_mean", "intervention", 5.0),
        ])
    ])
    k = bewerte(records, predictions, modus="feld_arm", umfang="end_to_end")
    assert (k["tp"], k["fp"], k["fn"]) == (1, 1, 0)
    assert k["fp_dublette"] == 1
    assert k["precision"] == pytest.approx(0.5)


def test_feld_logik_verwirft_dublette_statt_sie_zu_zaehlen() -> None:
    records = [record("a", [("intervention_mean", "intervention", 5.0)])]
    predictions = indiziere([
        zeile("a", [
            ("intervention_mean", "intervention", 5.0),
            ("intervention_mean", "intervention", 5.0),
        ])
    ])
    k = bewerte(records, predictions, modus="feld", umfang="end_to_end")
    assert (k["tp"], k["fp"], k["fn"]) == (1, 0, 0)
    assert k["dubletten_verworfen"] == 1


def test_record_ohne_goldzelle_zaehlt_nicht_als_fp() -> None:
    records = [record("leer", [])]
    predictions = indiziere([
        zeile("leer", [
            ("intervention_mean", "intervention", 3.0),
            ("comparator_mean", "comparator", 4.0),
        ])
    ])
    k = bewerte(records, predictions, umfang="end_to_end")
    assert (k["tp"], k["fp"], k["fn"]) == (0, 0, 0)
    assert k["zellen_ohne_gold"] == 2
    assert k["records_ohne_gold"] == 1


def test_fp_aufteilung_summiert_zur_fp_zahl() -> None:
    records = [
        record("a", [
            ("intervention_mean", "intervention", 5.0),
            ("comparator_mean", "comparator", 7.0),
        ])
    ]
    predictions = indiziere([
        zeile("a", [
            ("intervention_mean", "intervention", 5.0),
            ("intervention_mean", "intervention", 5.0),
            ("comparator_mean", "comparator", 8.0),
            ("intervention_events", "intervention", 12.0),
        ])
    ])
    k = bewerte(records, predictions, modus="feld_arm", umfang="end_to_end")
    assert k["fp"] == 3
    assert k["fp_dublette"] + k["fp_wert"] + k["fp_fremdschluessel"] == k["fp"]
    assert (k["fp_dublette"], k["fp_wert"], k["fp_fremdschluessel"]) == (1, 1, 1)


def test_tp_plus_fn_ist_goldzellen_bewertbar() -> None:
    records = [
        record("a", [
            ("intervention_mean", "intervention", 5.0),
            ("intervention_group_size", "intervention", 40),
        ]),
        record("b", [("comparator_mean", "comparator", 9.0)]),
    ]
    predictions = indiziere([
        zeile("a", [("intervention_mean", "intervention", 5.0)]),
        zeile("b", [("comparator_mean", "comparator", 1.0)]),
    ])
    for modus in ("feld_arm", "feld"):
        for umfang in ("end_to_end", "conditional"):
            k = bewerte(records, predictions, modus=modus, umfang=umfang)
            assert k["tp"] + k["fn"] == k["goldzellen_bewertbar"], (modus, umfang)


def test_yun_alt_handfall() -> None:
    """Drei Goldzellen, eine richtig, eine falsch, eine fehlend, eine ohne Gold."""
    records = [
        record("a", [
            ("intervention_mean", "intervention", 5.0),
            ("comparator_mean", "comparator", 7.0),
            ("intervention_group_size", "intervention", 40.0),
        ])
    ]
    predictions = indiziere([
        zeile("a", [
            ("intervention_mean", "intervention", 5.0),
            ("comparator_mean", "comparator", 9.0),
            ("intervention_events", "intervention", 12.0),
        ])
    ])
    k = bewerte_yun_alt(records, predictions)
    assert (k["richtig"], k["falsch"], k["fehlend"], k["ohne_gold"]) == (1, 1, 1, 1)
    assert k["precision"] == pytest.approx(0.5)
    assert k["recall"] == pytest.approx(1 / 3, abs=1e-4)
    assert k["precision_inkl_zellen_ohne_gold"] == pytest.approx(1 / 3, abs=1e-4)


def test_alter_referenzlauf_ergibt_8369() -> None:
    """Der gespeicherte 20-Record-Lauf muss die Altzahl reproduzieren."""
    pfad = BENCH / "extended_benchmark" / "runs" / "yun20_8000_glm_cb_20261116" / "predictions.jsonl"
    records_pfad = BENCH / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
    if not pfad.exists() or not records_pfad.exists():
        pytest.skip("Referenzlauf oder Recorddatei fehlt")

    zeilen = [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]
    alle = {r["record_id"]: r for r in
            (json.loads(z) for z in records_pfad.read_text(encoding="utf-8").splitlines() if z.strip())}
    records = [alle[z["record_id"]] for z in zeilen]
    k = bewerte_yun_alt(records, indiziere(zeilen))
    assert (k["richtig"], k["falsch"], k["fehlend"]) == (59, 4, 15)
    assert k["f1"] == pytest.approx(0.8369, abs=1e-4)
    assert k["precision"] == pytest.approx(0.9365, abs=1e-4)
    assert k["recall"] == pytest.approx(0.7564, abs=1e-4)


def test_goldbasis_der_rekonstruktion_ist_unveraendert() -> None:
    """Der Gold-Hash der 20 Records muss dem festgehaltenen Stand entsprechen."""
    bericht = ANALYSE / "benchmark_reconstruction.json"
    if not bericht.exists():
        pytest.skip("Rekonstruktionsbericht fehlt")

    daten = json.loads(bericht.read_text(encoding="utf-8"))
    gespeichert = daten["lauf"]["yun20_8000_glm_cb_20261116"]

    import hashlib

    records_pfad = BENCH / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
    alle = {r["record_id"]: r for r in
            (json.loads(z) for z in records_pfad.read_text(encoding="utf-8").splitlines() if z.strip())}
    lauf = BENCH / "extended_benchmark" / "runs" / "yun20_8000_glm_cb_20261116" / "predictions.jsonl"
    if not lauf.exists():
        pytest.skip("Referenzlauf fehlt")
    zeilen = [json.loads(z) for z in lauf.read_text(encoding="utf-8").splitlines() if z.strip()]
    teile = []
    for rid in sorted(str(z["record_id"]) for z in zeilen):
        for zelle in sorted(
            ((alle[rid].get("gold") or {}).get("cells")) or [],
            key=lambda c: (str(c.get("field")), str(c.get("arm")), str(c.get("value"))),
        ):
            teile.append(f"{rid}|{zelle.get('field')}|{zelle.get('arm')}|{zelle.get('value')}")
    aktuell = hashlib.sha256("\n".join(teile).encode("utf-8")).hexdigest()
    assert aktuell == gespeichert["gold_hash"]
