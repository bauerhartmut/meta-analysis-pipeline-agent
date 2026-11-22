"""Harness v3 - Armplatzpruefung fuer Gruppengroessen.

Befund aus der R2-Messung: in ``yun2024:110``-``115`` stehen die
Gruppengroessen 456/459 in einer Prosa-Aufzaehlung, und das Modell ordnet die
Zahl dem falschen Arm zu. Der Spaltenkopf belegt dort keinen Arm - die
Bindung im Dokument schon. Diese Suite sichert beide Richtungen: die Zahl im
anderen Arm wird verworfen, die Zahl im eigenen Arm bleibt, und ohne Bindung
urteilt die Pruefung nicht.
"""

from __future__ import annotations

from research_agent.harness_v3.arm_swap import (
    check_arm_placement,
    collect_bindings,
    list_bindings,
    prose_bindings,
    resolve_label,
    table_bindings,
)
from research_agent.harness_v3.pipeline import process_record
from research_agent.harness_v3.model_run import ReplayCandidateExtractor
from research_agent.harness_v3.schema import Candidate, CandidateState, VerificationOutcome
from research_agent.harness_v3.verification import verify

from .harness_v3_data import index_for, record

# Der Korpusfall PMC4319071: Prosa nennt basic=456 / plus=459, Tabelle 1
# nennt "Basic n=459" / "Plus n=456". Genau dieser Widerspruch macht die
# Zuordnung pruefbar.
TRIAL_MD = """
## Methods

A randomized controlled trial was conducted with a basic (tailored intervention
targeting individual cognition and self-regulation processes; n=456), plus (basic
intervention additionally targeting environmental-level factors; n=459), and
control (generic nutrition information; n=434) group.

**Table 1.** Participant characteristics at baseline.

| Characteristic | Total n=1349 | Control n=434 | Basic n=459 | Plus n=456 |
|---|---|---|---|---|
| Age (years), mean (SD) | 49.05 (10.62) | 50.01 (10.40) | 48.63 (11.10) | 48.54 (10.30) |
"""

BASIC = "Individual cognition and self-regulation processes intervention"
PLUS = "Intervention + targeting environmental-level factors"


def _trial_record(**overrides):
    values = dict(
        document_id="PMCT", outcome="Vegetable intake", outcome_type="continuous",
        intervention=PLUS, comparator=BASIC,
    )
    values.update(overrides)
    return record(**values)


def _prose_evidence(index) -> str:
    return next(
        evidence_id for evidence_id, unit in index.units.items()
        if "456" in unit.text and unit.kind.value in ("section", "paragraph")
    )


def _group_size_candidate(index, value, field_name, arm) -> Candidate:
    return Candidate(
        candidate_id="arm-swap", document_id="PMCT", raw_value=str(value),
        value=float(value), field=field_name, arm=arm, statistic="count",
        source_type="model", evidence_ids=[_prose_evidence(index)],
    )


def test_prosa_bindet_jede_gruppengroesse_an_ihren_arm():
    bindings = {binding.label: binding.value for binding in prose_bindings(TRIAL_MD)}
    assert bindings["basic"] == 456.0
    assert bindings["plus"] == 459.0
    assert bindings["control"] == 434.0


def test_prosa_ignoriert_tabellenzeilen_als_armnamen():
    for binding in prose_bindings(TRIAL_MD):
        assert "|" not in binding.label
        assert any(char.isalpha() for char in binding.label)


def test_tabellenkopf_bindet_arm_und_gruppengroesse():
    index = index_for(TRIAL_MD, "PMCT")
    bindings = {binding.label: binding.value for binding in table_bindings(index)}
    assert bindings == {"Control": 434.0, "Basic": 459.0, "Plus": 456.0}


def test_armname_wird_ueber_die_beschreibung_gebunden():
    index = index_for(TRIAL_MD, "PMCT")
    bindings = table_bindings(index) + prose_bindings(index.text)
    assert resolve_label(BASIC, bindings) == "basic"
    assert resolve_label(PLUS, bindings) == "plus"
    assert resolve_label("Control", bindings) == "control"


def test_gruppengroesse_im_anderen_arm_wird_erkannt():
    """456 steht laut Tabelle beim Plus-Arm - gefragt ist hier Basic."""
    index = index_for(TRIAL_MD, "PMCT")
    placement = check_arm_placement(456.0, "comparator", _trial_record()["context"], index)
    assert placement.state == "anderer_arm"
    assert placement.reason == "gruppengroesse_steht_beim_anderen_arm"
    assert placement.own_value == 459.0
    assert placement.matched_label == "Plus"


def test_gruppengroesse_eines_dritten_arms_wird_erkannt():
    """Intervention ist Plus, Vergleich ist Control - Basic ist keiner von beiden."""
    index = index_for(TRIAL_MD, "PMCT")
    context = _trial_record(comparator="Control")["context"]
    placement = check_arm_placement(459.0, "intervention", context, index)
    assert placement.state == "dritter_arm"
    assert placement.reason == "gruppengroesse_gehoert_zu_drittem_arm:Basic"
    assert placement.matched_label == "Basic"


def test_gruppengroesse_des_eigenen_arms_wird_bestaetigt():
    index = index_for(TRIAL_MD, "PMCT")
    placement = check_arm_placement(
        459.0, "comparator", _trial_record()["context"], index
    )
    assert placement.state == "eigener_arm"
    assert placement.own_value == 459.0
    assert placement.conflict is True, "Prosa und Tabelle widersprechen sich hier"


def test_ohne_bindung_urteilt_die_pruefung_nicht():
    index = index_for("## Methods\n\nTen patients were included.\n", "PMCN")
    placement = check_arm_placement(
        10.0, "intervention", {"intervention": "drug", "comparator": "placebo"}, index
    )
    assert placement.state == "stumm"
    assert placement.rejected is False


# Holdout-Befund PMC5056957 (yun2024:158-163): ein Methodenfragment bindet
# "n=35", und der Vergleichsarm "Usual PE and sport programmes" traf es ueber
# das Kuerzel "PE". Die echten 459/425 galten dann als Widerspruch.
PE_FRAGMENT_MD = """
## Results

Intervention strategies were delivered as planned. The majority of intervention
group PE teachers completed the programme (n=35 schools).
"""


def test_kurzes_kuerzel_bindet_keinen_arm():
    assert prose_bindings(PE_FRAGMENT_MD), "Fixture muss eine Prosa-Bindung haben"
    index = index_for(PE_FRAGMENT_MD, "PMCX")
    context = {
        "intervention": "Multi-component physical activity",
        "comparator": "Usual PE and sport programmes",
    }
    assert resolve_label(context["comparator"], collect_bindings(index)) == ""
    placement = check_arm_placement(459.0, "comparator", context, index)
    assert placement.state == "stumm"
    assert placement.rejected is False


def test_gleiches_schild_fuer_beide_arme_urteilt_nicht():
    """PMC5976949: beide Arme loesten auf 'GDM1' auf, Control 25 galt als dritter Arm."""
    index = index_for(TRIAL_MD, "PMCT")
    context = {"intervention": "Plus", "comparator": "plus group"}
    bindings = collect_bindings(index)
    assert resolve_label(context["comparator"], bindings) == "plus"
    placement = check_arm_placement(434.0, "comparator", context, index)
    assert placement.state == "stumm"
    assert placement.reason == "arme_im_dokument_nicht_unterscheidbar"


def test_andere_groessenart_wird_nicht_geprueft():
    index = index_for(TRIAL_MD, "PMCT")
    placement = check_arm_placement(
        456.0, "intervention", _trial_record()["context"], index, field_kind="mean"
    )
    assert placement.state == "stumm"
    assert placement.reason == "kein_gruppengroessenfeld"


def test_aufzaehlung_bindet_arme_in_textreihenfolge():
    text = (
        "Of the 150 patients registered, the remaining 149 patients, consisting "
        "of 50, 49, and 50 patients in groups H0, H1, and H2, received the study drug."
    )
    bindings = {binding.label: binding.value for binding in list_bindings(text)}
    assert bindings == {"H0": 50.0, "H1": 49.0, "H2": 50.0}


def test_aufzaehlung_bestaetigt_eigenen_arm():
    text = (
        "## Results\n\nThe remaining 149 patients, consisting of 50, 49, and 50 "
        "patients in groups H0, H1, and H2, received the study drug.\n"
    )
    index = index_for(text, "PMCL")
    context = {"intervention": "H2 (haloperidol 2 mg)", "comparator": "H0 (saline)"}
    assert check_arm_placement(50.0, "intervention", context, index).state == "eigener_arm"
    assert check_arm_placement(49.0, "intervention", context, index).state != "eigener_arm"


def test_verifikation_verwirft_gruppengroesse_im_anderen_arm():
    index = index_for(TRIAL_MD, "PMCT")
    rec = _trial_record()
    result = verify(
        _group_size_candidate(index, 456, "comparator_group_size", "comparator"),
        index, context=rec["context"],
    )
    assert result.outcome is VerificationOutcome.REJECTED
    assert "gruppengroesse_falscher_arm" in result.reasons
    assert result.checks["armplatz"] == "anderer_arm"


def test_verifikation_laesst_gruppengroesse_des_eigenen_arms_durch():
    index = index_for(TRIAL_MD, "PMCT")
    rec = _trial_record()
    result = verify(
        _group_size_candidate(index, 459, "comparator_group_size", "comparator"),
        index, context=rec["context"],
    )
    assert result.outcome is VerificationOutcome.VERIFIED
    assert result.checks["armplatz"] == "eigener_arm"


def test_armplatzpruefung_ist_abschaltbar():
    index = index_for(TRIAL_MD, "PMCT")
    rec = _trial_record()
    candidate = _group_size_candidate(index, 456, "comparator_group_size", "comparator")
    assert verify(candidate, index, context=rec["context"]).outcome is VerificationOutcome.REJECTED
    without = verify(candidate, index, context=rec["context"], arm_check=False)
    assert without.outcome is VerificationOutcome.VERIFIED
    assert "armplatz" not in without.checks


def test_pipeline_verwirft_falsch_platzierten_belegten_wert():
    index = index_for(TRIAL_MD, "PMCT")
    rec = _trial_record()
    answer = {"cells": [{
        "field": "comparator_group_size", "raw_value": "456",
        "evidence_id": _prose_evidence(index), "statistic": "count",
    }]}
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    result = process_record(rec, text_override=(TRIAL_MD, "PMCT|markdown"), extractor=extractor)
    assert not [
        cell for cell in result.cells
        if cell.state == CandidateState.FOUND.value
        and cell.field == "comparator_group_size" and cell.value == 456.0
    ]
    assert any("gruppengroesse_falscher_arm" in item.reasons for item in result.verifications)


def test_pipeline_behaelt_korrekten_wert_bei_abgeschalteter_pruefung():
    index = index_for(TRIAL_MD, "PMCT")
    rec = _trial_record()
    answer = {"cells": [{
        "field": "comparator_group_size", "raw_value": "456",
        "evidence_id": _prose_evidence(index), "statistic": "count",
    }]}
    extractor = ReplayCandidateExtractor({rec["record_id"]: answer})
    result = process_record(
        rec, text_override=(TRIAL_MD, "PMCT|markdown"), extractor=extractor,
        arm_check=False,
    )
    found = [
        cell for cell in result.cells
        if cell.state == CandidateState.FOUND.value
        and cell.field == "comparator_group_size"
    ]
    assert [cell.value for cell in found] == [456.0]
