"""Harness v3 - Baselinepruefung fuer Endpunktwerte.

Befund aus der R2-Messung: in ``yun2024:113``/``115`` fragt der Record nach
"Vegetable intake", das Modell liest 49,05 (10,62) aus Tabelle 1
"Participant characteristics at baseline". Der Beleg ist woertlich, der Arm
stimmt, die Statistik stimmt - die Zeile beschreibt aber das Alter. Als
``row_label`` traegt die Zelle nur das Gruppenschild "Background
characteristics"; das echte Zeilenschild steht in der Tabellenzeile. Diese
Suite sichert beide Richtungen: die Baseline-Zeile wird verworfen, die
Endpunktzeile derselben Tabelle bleibt, und ohne Endpunkt in der Frage oder
mit der Baseline-Eigenschaft als Endpunkt urteilt die Pruefung nicht.
"""

from __future__ import annotations

from research_agent.harness_v3.baseline_row import check_baseline_row
from research_agent.harness_v3.model_run import ReplayCandidateExtractor
from research_agent.harness_v3.pipeline import process_record
from research_agent.harness_v3.schema import Candidate, CandidateState, VerificationOutcome
from research_agent.harness_v3.verification import verify

from .harness_v3_data import index_for, record

BASELINE_MD = """# Nutrition trial

## Methods

A randomised parallel-group trial.

## Results

**Table 1.** Participant characteristics at baseline.

| Characteristic | Total | Control n=434 | Plus n=456 |
|---|---|---|---|
| Background characteristics | | | |
| | Age (years), mean (SD) | 49.05 (10.62) | 48.54 (10.30) |
| | Vegetable intake, mean (SD) | 173.28 (81.63) | 167.61 (83.71) |
"""

# Wie im Korpus: das Zeilenschild steht nicht in der ersten Spalte, die Zelle
# traegt als ``row_label`` deshalb nur das Gruppenschild.
BASELINE_RAW = "49.05 (10.62)"
OUTCOME_RAW = "173.28 (81.63)"


def _cell_id(index, header: str, text: str) -> str:
    return next(
        evidence_id for evidence_id, unit in index.units.items()
        if unit.kind.value == "table_cell"
        and unit.header == header and unit.text == text
    )


def _baseline_record(**overrides):
    values = dict(
        document_id="PMCBASELINE",
        intervention="Plus",
        comparator="Control",
        outcome="Vegetable intake",
        outcome_type="continuous",
    )
    values.update(overrides)
    return record(**values)


def _candidate(evidence_id: str, value: float, raw: str = "") -> Candidate:
    return Candidate(
        candidate_id="baseline", document_id="PMCBASELINE",
        raw_value=raw or f"{value}", value=value, field="comparator_mean",
        arm="comparator", statistic="arithmetic_mean", source_type="model",
        evidence_ids=[evidence_id],
    )


def test_alterszeile_ist_eine_baseline_eigenschaft():
    judgement = check_baseline_row(
        49.05, field_kind="mean", outcome="Vegetable intake",
        label="Age (years), mean (SD)",
    )
    assert judgement.state == "baseline_eigenschaft"
    assert judgement.reason == "zeile_beschreibt_eine_baseline_eigenschaft"
    assert judgement.rejected is True


def test_baseline_eigenschaft_als_endpunkt_schuetzt_die_zeile():
    judgement = check_baseline_row(
        49.05, field_kind="mean", outcome="Age", label="Age (years), mean (SD)"
    )
    assert judgement.state == "endpunktzeile"
    assert judgement.shared == ["age"]
    assert judgement.rejected is False


def test_ohne_endpunkt_in_der_frage_urteilt_die_pruefung_nicht():
    judgement = check_baseline_row(
        49.05, field_kind="mean", outcome="", label="Age (years), mean (SD)"
    )
    assert judgement.state == "stumm"
    assert judgement.reason == "kein_endpunkt_in_der_frage"


def test_bmi_und_body_mass_index_gelten_als_derselbe_endpunkt():
    """Richtige BMI-Zeile darf nicht an der Schreibweise scheitern."""
    for outcome, label in (
        ("BMI", "Body mass index (kg/m2), mean (SD)"),
        ("Body mass index", "BMI, mean (SD)"),
    ):
        judgement = check_baseline_row(
            26.4, field_kind="mean", outcome=outcome, label=label
        )
        assert judgement.state == "endpunktzeile", (outcome, label)
        assert judgement.shared == ["bmi"]


def test_gender_und_sex_gelten_als_derselbe_endpunkt():
    judgement = check_baseline_row(
        12.0, field_kind="mean", outcome="Sex", label="Gender, n (%)"
    )
    assert judgement.state == "endpunktzeile"
    assert judgement.rejected is False


def test_bmi_zeile_bleibt_fuer_andere_endpunkte_baseline():
    """Die Kanonisierung darf die Verwerfung nicht abschalten."""
    judgement = check_baseline_row(
        26.4, field_kind="mean", outcome="Vegetable intake",
        label="Body mass index (kg/m2), mean (SD)",
    )
    assert judgement.state == "baseline_eigenschaft"
    assert judgement.rejected is True


def test_endpunktzeile_bleibt_unbeanstandet():
    judgement = check_baseline_row(
        173.28, field_kind="mean", outcome="Vegetable intake",
        label="Vegetable intake, mean (SD)",
    )
    assert judgement.state == "endpunktzeile"
    assert judgement.reason == "zeile_nennt_keine_baseline_eigenschaft"


def test_ohne_zeilenschild_urteilt_die_pruefung_nicht():
    judgement = check_baseline_row(49.05, field_kind="mean", outcome="Vegetable intake")
    assert judgement.state == "stumm"
    assert judgement.reason == "kein_zeilenschild"


def test_zeile_traegt_nur_das_gruppenschild():
    """Der Korpusfall: ``row_label`` ist das Gruppenschild, nicht das Alter."""
    index = index_for(BASELINE_MD, "PMCBASELINE")
    unit = index.get(_cell_id(index, "Control n=434", BASELINE_RAW))
    assert unit.row_label == "Background characteristics"


def test_verifikation_verwirft_baseline_zeile_als_mittelwert():
    index = index_for(BASELINE_MD, "PMCBASELINE")
    rec = _baseline_record()
    candidate = _candidate(_cell_id(index, "Control n=434", BASELINE_RAW), 49.05)
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.REJECTED
    assert "zeile_beschreibt_baseline_eigenschaft" in result.reasons
    assert result.checks["baseline"] == "baseline_eigenschaft"


def test_verifikation_laesst_endpunktzeile_derselben_tabelle_durch():
    index = index_for(BASELINE_MD, "PMCBASELINE")
    rec = _baseline_record()
    candidate = _candidate(_cell_id(index, "Control n=434", OUTCOME_RAW), 173.28)
    result = verify(candidate, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.VERIFIED
    assert result.checks["baseline"] == "endpunktzeile"


def test_baselinepruefung_ist_abschaltbar():
    index = index_for(BASELINE_MD, "PMCBASELINE")
    rec = _baseline_record()
    candidate = _candidate(_cell_id(index, "Control n=434", BASELINE_RAW), 49.05)
    assert verify(candidate, index, context=rec["context"]).outcome is VerificationOutcome.REJECTED
    without = verify(candidate, index, context=rec["context"], baseline_check=False)
    assert without.outcome is VerificationOutcome.VERIFIED
    assert "baseline" not in without.checks


def test_pipeline_entfernt_baseline_zeile_aus_den_zellen():
    rec = _baseline_record(record_id="rb")
    index = index_for(BASELINE_MD, "PMCBASELINE")
    answer = {"cells": [{
        "field": "comparator_mean", "raw_value": "49.05",
        "evidence_id": _cell_id(index, "Control n=434", BASELINE_RAW),
        "statistic": "arithmetic_mean",
    }]}
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    result = process_record(
        rec, text_override=(BASELINE_MD, "PMCBASELINE|markdown"), extractor=extractor
    )
    assert not [
        cell for cell in result.cells
        if cell.state == CandidateState.FOUND.value and cell.field == "comparator_mean"
    ]
    assert any("zeile_beschreibt_baseline_eigenschaft" in item.reasons
               for item in result.verifications)
