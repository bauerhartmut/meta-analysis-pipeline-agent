"""Harness v3 - Endpunktpruefung und replaybarer Modellpfad.

Der Kern dieser Suite ist der Befund aus dem Korpus (``yun2024:3``): ein
woertlich belegter Wert aus der Tabelle "Diarrhea Duration" darf fuer den
Endpunkt "body weight gain" nicht als ``FOUND`` durchgehen. Die uebrigen Tests
sichern die Gegenrichtung: eine passende oder gar keine Endpunktangabe darf
nicht verworfen werden, und eine Modellantwort ohne gueltige Beleg-ID erzeugt
keinen Kandidaten.
"""

from __future__ import annotations

import pytest

from research_agent.harness_v3.endpoints import check_endpoint
from research_agent.harness_v3.evaluation import score_cells
from research_agent.harness_v3.model_run import (
    ReplayCandidateExtractor,
    candidates_from_answer,
    predictions_from_results,
    select_records,
)
from research_agent.harness_v3.pipeline import process_record
from research_agent.harness_v3.schema import Candidate, CandidateState, VerificationOutcome
from research_agent.harness_v3.verification import verify

from .harness_v3_data import MAIN_MD, index_for, record

WEIGHT_MD = """
# Juice trial

## Results

**Table 2.** Diarrhea duration

| Variables | White Grape Juice | Water |
|---|---|---|
| Diarrhea duration (hr) | 64.17 (38.95) | 53.47 (33.35) |
| Weight loss (kg) | 1.2 (0.4) | 0.9 (0.3) |

**Table 3.** Body weight gain at week 8

| Variables | White Grape Juice | Water |
|---|---|---|
| Body weight gain (g) | 50.6 (7.4) | -0.7 (6.1) |
"""


def _cell_id(index, text: str) -> str:
    return next(
        evidence_id for evidence_id, unit in index.units.items()
        if unit.kind.value == "table_cell" and unit.text == text
    )


def _wrong_table_candidate(index, field_name="intervention_standard_deviation") -> Candidate:
    cell_id = _cell_id(index, "64.17 (38.95)")
    from research_agent.harness_v3.schema import number_value

    return Candidate(
        candidate_id="wrong-table",
        document_id="PMCW",
        raw_value="38.95",
        value=number_value("38.95"),
        field=field_name,
        arm="intervention",
        statistic="standard_deviation",
        source_type="model",
        evidence_ids=[cell_id],
    )


def test_gewichtszunahme_ist_keine_baseline_eigenschaft():
    from research_agent.harness_v3.semantic import is_non_endpoint_row

    assert is_non_endpoint_row("Weight gain (kg)") is False
    assert is_non_endpoint_row("Weight loss (kg)") is False
    assert is_non_endpoint_row("Weight (kg)") is True
    assert is_non_endpoint_row("Age (years)") is True


def test_endpunktpruefung_erkennt_falsche_tabelle():
    index = index_for(WEIGHT_MD, "PMCW")
    rec = record(
        document_id="PMCW", intervention="White Grape Juice", comparator="Water",
        outcome="The mean body weight gain", outcome_type="continuous",
    )
    result = verify(_wrong_table_candidate(index), index, context=rec["context"])
    assert result.outcome is VerificationOutcome.REJECTED
    assert "tabelle_beschreibt_anderen_endpunkt" in result.reasons
    assert result.checks["endpunkt"] == "anderer_endpunkt"


def test_endpunktpruefung_akzeptiert_passende_tabelle():
    index = index_for(WEIGHT_MD, "PMCW")
    rec = record(
        document_id="PMCW", intervention="White Grape Juice", comparator="Water",
        outcome="body weight gain", outcome_type="continuous",
    )
    cell_id = _cell_id(index, "50.6 (7.4)")
    candidate = Candidate(
        candidate_id="right-table", document_id="PMCW", raw_value="50.6", value=50.6,
        field="intervention_mean", arm="intervention", statistic="arithmetic_mean",
        source_type="model", evidence_ids=[cell_id],
    )
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.VERIFIED
    assert result.checks["endpunkt"] == "match"


def test_endpunktpruefung_erkennt_gewichtszunahme_gegen_gewichtsverlust():
    index = index_for(WEIGHT_MD, "PMCW")
    rec = record(
        document_id="PMCW", intervention="White Grape Juice", comparator="Water",
        outcome="body weight gain", outcome_type="continuous",
    )
    cell_id = _cell_id(index, "1.2 (0.4)")
    candidate = Candidate(
        candidate_id="polarity", document_id="PMCW", raw_value="1.2", value=1.2,
        field="intervention_mean", arm="intervention", statistic="arithmetic_mean",
        source_type="model", evidence_ids=[cell_id],
    )
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.REJECTED
    assert any(reason.startswith("richtung:") for reason in result.reasons)


def test_endpunktpruefung_schweigt_bei_generischer_quelle():
    text = (
        "**Table 1.**\n\n"
        "| | Intervention | Control |\n|---|---|---|\n"
        "| Mean (SD) | 12.3 | 14.1 |\n"
    )
    index = index_for(text, "PMCG")
    rec = record(document_id="PMCG", outcome="body weight gain")
    cell_id = _cell_id(index, "12.3")
    candidate = Candidate(
        candidate_id="silent", document_id="PMCG", raw_value="12.3", value=12.3,
        field="intervention_mean", arm="intervention", statistic="arithmetic_mean",
        evidence_ids=[cell_id],
    )
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.VERIFIED
    assert result.checks["endpunkt"] in ("silent", "match")


def test_gruppengroesse_ist_endpunktunabhaengig():
    verdict = check_endpoint(
        "body weight gain", caption="Table 1. Baseline characteristics",
        row_label="Age (years)", field_kind="group_size",
    )
    assert verdict.state == "silent"
    assert verdict.reason == "gruppengroesse_endpunktunabhaengig"


def test_endpunktpruefung_ist_abschaltbar():
    index = index_for(WEIGHT_MD, "PMCW")
    rec = record(
        document_id="PMCW", intervention="White Grape Juice", comparator="Water",
        outcome="The mean body weight gain", outcome_type="continuous",
    )
    candidate = _wrong_table_candidate(index)
    assert verify(candidate, index, context=rec["context"]).outcome is VerificationOutcome.REJECTED
    without = verify(candidate, index, context=rec["context"], endpoint_check=False)
    assert without.outcome is VerificationOutcome.VERIFIED
    assert "endpunkt" not in without.checks


def test_endpunktpruefung_unterscheidet_systolisch_und_diastolisch():
    verdict = check_endpoint(
        "systolic blood pressure", caption="Table 1. Blood pressure",
        row_label="Diastolic blood pressure",
    )
    assert verdict.state == "mismatch"
    assert verdict.reason == "richtung:systolic_gegen_diastolic"


def test_endpunktpruefung_erkennt_abkuerzung():
    """Befund aus yun2024:150: Frage nennt den Endpunkt ausgeschrieben, Tabelle TNR."""
    verdict = check_endpoint(
        "Total nasal resistance",
        caption="Comparison of TNR values of study groups in their own and with control group",
        row_label="Preoperative",
    )
    assert verdict.state == "match"
    assert verdict.reason == "akronym_gefunden"


def test_endpunktpruefung_akzeptiert_oberbegriff():
    verdict = check_endpoint(
        "systolic blood pressure", caption="Table 1. Blood pressure at week 12",
        row_label="Systolic blood pressure",
    )
    assert verdict.state == "match"


MIXED_MD = """
**Table 1.** Diarrhea duration

| Variables | White Grape Juice | Water |
|---|---|---|
| Diarrhea duration (hr) | 12.3 (3.1) | 9.9 (2.2) |

**Table 2.** Body weight gain

| Variables | White Grape Juice | Water |
|---|---|---|
| Body weight gain (g) | 12.3 (4.4) | 8.8 (3.3) |
"""


def test_endpunktpruefung_nutzt_passende_von_mehreren_belegen():
    """Ein Wert in zwei Tabellen: die passende Stelle entscheidet, nicht die letzte."""
    index = index_for(MIXED_MD, "PMCM")
    rec = record(
        document_id="PMCM", intervention="White Grape Juice", comparator="Water",
        outcome="body weight gain", outcome_type="continuous",
    )
    ids = [
        evidence_id for evidence_id, unit in index.units.items()
        if unit.kind.value == "table_cell" and unit.text == "12.3 (3.1)"
    ] + [
        evidence_id for evidence_id, unit in index.units.items()
        if unit.kind.value == "table_cell" and unit.text == "12.3 (4.4)"
    ]
    candidate = Candidate(
        candidate_id="mixed", document_id="PMCM", raw_value="12.3", value=12.3,
        field="intervention_mean", arm="intervention", statistic="arithmetic_mean",
        evidence_ids=ids,
    )
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.VERIFIED
    assert result.checks["endpunkt"] == "match"


def test_prosa_beleg_belegt_den_arm():
    text = (
        "## Methods\n\n"
        "In total, 456 participants were randomly assigned to the intervention "
        "group and 434 to the control group.\n"
    )
    index = index_for(text, "PMCP")
    rec = record(document_id="PMCP", intervention="snack", comparator="control")
    paragraph_id = next(
        evidence_id for evidence_id, unit in index.units.items()
        if unit.kind.value in ("paragraph", "section") and "456" in unit.text
    )
    candidate = Candidate(
        candidate_id="prose", document_id="PMCP", raw_value="456", value=456.0,
        field="intervention_group_size", arm="intervention", statistic="count",
        evidence_ids=[paragraph_id],
    )
    result = verify(candidate, index, context=rec["context"])
    assert result.checks.get("arm") == "ok"
    assert result.outcome is VerificationOutcome.VERIFIED


def test_modellkandidat_gewinnt_bei_gleichem_wert():
    """Bei identischem Wert bleibt die vom Modell genannte Zelle der Traeger."""
    from research_agent.harness_v3.candidates import extract_candidates

    text = (
        "**Table 1.** First\n\n"
        "| Variables | White Grape Juice | Water |\n|---|---|---|\n"
        "| A | 64.17 (38.95) | 53.47 (33.35) |\n\n"
        "**Table 2.** Second\n\n"
        "| Variables | White Grape Juice | Water |\n|---|---|---|\n"
        "| B | 50.6 (38.95) | -0.7 (6.1) |\n"
    )
    index = index_for(text, "PMCD")
    rec = record(document_id="PMCD", intervention="White Grape Juice", comparator="Water")
    target = next(
        evidence_id for evidence_id, unit in index.units.items()
        if unit.kind.value == "table_cell" and unit.text == "50.6 (38.95)"
    )
    answer = {"cells": [{
        "field": "intervention_standard_deviation", "raw_value": "38.95",
        "evidence_id": target, "statistic": "standard_deviation",
    }]}
    candidates, _ = extract_candidates(
        index, rec, document_id="PMCD",
        extractor=ReplayCandidateExtractor({rec["record_id"]: answer}),
        hit_ids_by_field={field: [target] for field in ("intervention_standard_deviation",)},
    )
    hit = next(
        c for c in candidates
        if c.field == "intervention_standard_deviation" and c.value == 38.95
    )
    assert hit.source_type == "model"
    assert hit.evidence_ids[0] == target


def test_belegauswahl_bevorzugt_zellen_vor_prosa():
    from research_agent.harness_v3.model_run import evidence_bundle
    from research_agent.harness_v3.retrieval import retrieve_record

    index = index_for(MAIN_MD)
    rec = record()
    retrieval = retrieve_record(index, rec, limit=10)
    _lines, ids = evidence_bundle(index, retrieval)
    kinds = [index.get(evidence_id).kind.value for evidence_id in ids]
    assert "table_cell" in kinds
    first_prose = next(
        (position for position, kind in enumerate(kinds)
         if kind in ("section", "paragraph")),
        len(kinds),
    )
    assert all(kind in ("table_cell", "table_row") for kind in kinds[:first_prose])


def test_modellvorrang_verdraengt_heuristik_nur_fuer_das_feld():
    """Modellzelle schlaegt Heuristik im selben Feld, andere Felder bleiben."""
    from research_agent.harness_v3.candidates import extract_candidates

    index = index_for(MAIN_MD)
    rec = record()
    cell_id = _cell_id(index, "128.4 (12.1)")
    answer = {"cells": [{
        "field": "intervention_mean", "raw_value": "128.4",
        "evidence_id": cell_id, "statistic": "arithmetic_mean",
    }]}
    candidates, _ = extract_candidates(
        index, rec, document_id=rec["document"]["id"],
        extractor=ReplayCandidateExtractor({rec["record_id"]: answer}),
        hit_ids_by_field={"intervention_mean": [cell_id]},
    )
    means = [c for c in candidates if c.field == "intervention_mean" and c.value is not None]
    assert {round(c.value, 4) for c in means} == {128.4}, "Alter 56.2 darf nicht mehr konkurrieren"
    assert [c for c in candidates if c.field == "intervention_group_size" and c.value], \
        "ausgelassene Felder bleiben beim Tabellenpfad"


def test_replay_extractor_liest_nur_belegte_werte():
    index = index_for(MAIN_MD)
    cell_id = _cell_id(index, "128.4 (12.1)")
    rec = record()
    answer = {
        "cells": [
            {"field": "intervention_mean", "raw_value": "128.4", "evidence_id": cell_id,
             "statistic": "arithmetic_mean"},
            {"field": "intervention_mean", "raw_value": "999", "evidence_id": "fehlt"},
            {"field": "median_shift", "raw_value": "1", "evidence_id": cell_id},
        ]
    }
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    got = extractor.extract(rec, "intervention_mean", [], index)
    assert len(got) == 1
    assert got[0].value == 128.4
    assert got[0].evidence_ids == [cell_id]
    assert got[0].source_type == "model"


def test_modellantwort_ohne_json_liefert_keine_kandidaten():
    index = index_for(MAIN_MD)
    assert candidates_from_answer(record(), None, index) == []
    assert candidates_from_answer(record(), {"cells": "keine Liste"}, index) == []


def test_pipeline_verwirft_belegten_wert_aus_falscher_tabelle():
    rec = record(
        document_id="PMCW", intervention="White Grape Juice", comparator="Water",
        outcome="The mean body weight gain", outcome_type="continuous",
    )
    index = index_for(WEIGHT_MD, "PMCW")
    cell_id = _cell_id(index, "64.17 (38.95)")
    answer = {"cells": [{
        "field": "intervention_standard_deviation", "raw_value": "38.95",
        "evidence_id": cell_id, "statistic": "standard_deviation",
    }]}
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    result = process_record(
        rec, text_override=(WEIGHT_MD, "PMCW|markdown"), extractor=extractor
    )
    assert not [
        cell for cell in result.cells
        if cell.state == CandidateState.FOUND.value and cell_id in cell.evidence_ids
    ]
    rejected = [
        item for item in result.verifications
        if "tabelle_beschreibt_anderen_endpunkt" in item.reasons
    ]
    assert rejected, "die Zelle muss als falscher Endpunkt widerlegt sein"


def test_pipeline_modellzelle_zaehlt_als_treffer():
    rec = record(
        outcome="systolic blood pressure",
        gold=[{"field": "intervention_mean", "arm": "intervention", "value": 128.4}],
    )
    index = index_for(MAIN_MD)
    cell_id = _cell_id(index, "128.4 (12.1)")
    answer = {"cells": [{
        "field": "intervention_mean", "raw_value": "128.4",
        "evidence_id": cell_id, "statistic": "arithmetic_mean",
    }]}
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    result = process_record(rec, text_override=(MAIN_MD, "PMC9000001|markdown"), extractor=extractor)
    found = [cell for cell in result.cells if cell.state == CandidateState.FOUND.value]
    assert any(cell.field == "intervention_mean" and cell.value == 128.4 for cell in found)
    assert all(cell.evidence_ids for cell in found)
    metrics = score_cells([rec], predictions_from_results([result]))
    assert metrics["end_to_end"]["tp"] == 1


def test_split_auswahl_laesst_holdout_aussen_vor():
    records = [
        record(record_id="d1", document_id="PMC1"),
        record(record_id="d2", document_id="PMC2"),
        record(record_id="d3", document_id="PMC3"),
    ]
    chosen = select_records(records, split="dev", limit=None)
    assert all(item["document"]["id"] != "PMC9" for item in chosen)
    assert [item["record_id"] for item in chosen] == sorted(
        item["record_id"] for item in chosen
    )
