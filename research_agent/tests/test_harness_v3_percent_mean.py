"""Harness v3 - Prozentwertpruefung fuer Mittelfelder.

Befund aus der R2-Messung: in ``yun2024:127``/``128``/``130`` steht in der
Prosa "29, 24, and 54 % in groups H1, H2, and H0", und das Modell macht daraus
einen Mittelwert (``intervention_mean``/``comparator_mean``). Ein Anteil von
Patienten mit einem Ereignis ist kein arithmetischer Mittelwert. Diese Suite
sichert beide Richtungen: der gebundene Prozentwert wird verworfen, der echte
Mittelwert und der Mittelwert von Prozentwerten bleiben, und ohne
Prozentbindung urteilt die Pruefung nicht.
"""

from __future__ import annotations

from research_agent.harness_v3.model_run import ReplayCandidateExtractor
from research_agent.harness_v3.percent_mean import (
    check_percent_mean,
    percent_run,
)
from research_agent.harness_v3.pipeline import process_record
from research_agent.harness_v3.schema import Candidate, CandidateState, VerificationOutcome
from research_agent.harness_v3.verification import verify

from .harness_v3_data import MAIN_MD, index_for, record

PONV_MD = """# PONV trial

## Results

PONV occurred within 24 h in 29 % of the haloperidol group and 54 % of the
placebo group (P = 0.003).
"""

PONV_LIST = (
    "Overall, the frequency of PONV within 24 h was 29, 24, and 54 % in "
    "groups H1, H2, and H0, respectively."
)


def _ponv_record(**overrides):
    values = dict(
        document_id="PMCPONV",
        intervention="haloperidol",
        comparator="placebo",
        outcome="the incidence of postoperative nausea and vomiting (PONV)",
        outcome_type="binary",
    )
    values.update(overrides)
    return record(**values)


def _section(index, needle: str) -> str:
    return next(
        evidence_id for evidence_id, unit in index.units.items()
        if needle in unit.text and unit.kind.value in ("section", "paragraph")
    )


def test_einzelner_prozentwert_wird_gebunden():
    judgement = check_percent_mean(
        54.0, field_kind="mean", statistic="percentage",
        text="PONV occurred in 54 % of the placebo group.",
    )
    assert judgement.state == "prozentwert"
    assert judgement.reason == "prozentwert_ist_ein_anteil_kein_mittelwert"
    assert judgement.matched == "54"
    assert judgement.rejected is True


def test_aufzaehlung_bindet_alle_drei_prozentwerte():
    for value in (29.0, 24.0, 54.0):
        judgement = check_percent_mean(
            value, field_kind="mean", statistic="percentage", text=PONV_LIST
        )
        assert judgement.state == "prozentwert", value
        assert judgement.rejected is True


def test_mittelwertkennzeichnung_schuetzt_prozentwert():
    judgement = check_percent_mean(
        45.0, field_kind="mean", text="Ejection fraction, mean (SD) 45 %"
    )
    assert judgement.state == "mittelwert_prozent"
    assert judgement.rejected is False
    assert judgement.marker


def test_spaltenkopf_mit_mittelwert_schuetzt_prozentwert():
    judgement = check_percent_mean(
        45.0, field_kind="mean", text="45 %",
        headers=["Ejection fraction, mean (%)"],
    )
    assert judgement.state == "mittelwert_prozent"
    assert judgement.rejected is False


def test_wert_ohne_prozentzeichen_wird_nicht_geprueft():
    judgement = check_percent_mean(
        128.4, field_kind="mean", text="Systolic blood pressure 128.4 (12.1)"
    )
    assert judgement.state == "kein_prozentwert"
    assert judgement.rejected is False


def test_streuung_in_klammern_bindet_nicht():
    """``45.2 (12.3) %`` ist Mittelwert plus Streuung, kein blosser Anteil."""
    assert percent_run(45.2, "Change 45.2 (12.3) %") is None
    judgement = check_percent_mean(45.2, field_kind="mean", text="Change 45.2 (12.3) %")
    assert judgement.state == "kein_prozentwert"


def test_andere_groessenart_bleibt_stumm():
    judgement = check_percent_mean(
        54.0, field_kind="events", text="54 % of patients had an event"
    )
    assert judgement.state == "stumm"
    assert judgement.reason == "kein_mittelfeld"


def test_verifikation_verwirft_prozentwert_im_mittelfeld():
    index = index_for(PONV_MD, "PMCPONV")
    rec = _ponv_record()
    candidate = Candidate(
        candidate_id="prozent", document_id="PMCPONV", raw_value="54 %",
        value=54.0, field="comparator_mean", arm="comparator",
        statistic="percentage", source_type="model",
        evidence_ids=[_section(index, "PONV occurred within 24 h")],
    )
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.REJECTED
    assert "prozentwert_ist_kein_mittelwert" in result.reasons
    assert result.checks["prozent"] == "prozentwert"


def test_verifikation_laesst_echten_mittelwert_durch():
    index = index_for(MAIN_MD)
    rec = record()
    cell_id = next(
        evidence_id for evidence_id, unit in index.units.items()
        if unit.kind.value == "table_cell"
        and unit.header == "Amlodipine" and unit.text == "128.4 (12.1)"
    )
    candidate = Candidate(
        candidate_id="mittelwert", document_id="PMC9000001", raw_value="128.4",
        value=128.4, field="intervention_mean", arm="intervention",
        statistic="arithmetic_mean", source_type="model", evidence_ids=[cell_id],
    )
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.VERIFIED
    assert result.checks["prozent"] == "kein_prozentwert"


def test_prozentpruefung_ist_abschaltbar():
    index = index_for(PONV_MD, "PMCPONV")
    rec = _ponv_record()
    candidate = Candidate(
        candidate_id="prozent", document_id="PMCPONV", raw_value="54 %",
        value=54.0, field="comparator_mean", arm="comparator",
        statistic="percentage", source_type="model",
        evidence_ids=[_section(index, "PONV occurred within 24 h")],
    )
    assert verify(candidate, index, context=rec["context"]).outcome is VerificationOutcome.REJECTED
    without = verify(candidate, index, context=rec["context"], percent_check=False)
    assert without.outcome is VerificationOutcome.VERIFIED
    assert "prozent" not in without.checks


def test_pipeline_verwirft_prozentwert_als_mittelwert():
    rec = _ponv_record()
    answer = {"cells": [{
        "field": "comparator_mean", "raw_value": "54 %",
        "evidence_id": _section(index_for(PONV_MD, "PMCPONV"), "PONV occurred"),
        "statistic": "percentage",
    }]}
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    result = process_record(rec, text_override=(PONV_MD, "PMCPONV|markdown"), extractor=extractor)
    assert not [
        cell for cell in result.cells
        if cell.state == CandidateState.FOUND.value and cell.field == "comparator_mean"
    ]
    assert any("prozentwert_ist_kein_mittelwert" in item.reasons for item in result.verifications)


def test_pipeline_behaelt_zelle_bei_abgeschalteter_pruefung():
    rec = _ponv_record()
    answer = {"cells": [{
        "field": "comparator_mean", "raw_value": "54 %",
        "evidence_id": _section(index_for(PONV_MD, "PMCPONV"), "PONV occurred"),
        "statistic": "percentage",
    }]}
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    result = process_record(
        rec, text_override=(PONV_MD, "PMCPONV|markdown"), extractor=extractor,
        percent_check=False,
    )
    found = [
        cell for cell in result.cells
        if cell.state == CandidateState.FOUND.value and cell.field == "comparator_mean"
    ]
    assert [cell.value for cell in found] == [54.0]
