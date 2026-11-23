"""Tests der semantischen Rekonstruktion (Phase 4)."""

from __future__ import annotations

from research_agent.harness_v4.candidates import Candidate, SemanticHypothesis
from research_agent.harness_v4.document import build_document
from research_agent.harness_v4.semantics import Binder, Assignment, semantic_metrics

RECORD = {
    "record_id": "test:1",
    "context": {
        "outcome": "Body mass index",
        "outcome_type": "continuous",
        "intervention": "treatment",
        "comparator": "placebo",
    },
    "gold": {"cells": [
        {"field": "intervention_mean", "arm": "intervention", "value": 12.4},
        {"field": "comparator_mean", "arm": "comparator", "value": 8.2},
    ]},
}

DOCUMENT = build_document("# Results\n\nText.\n", "PMC_TEST")


def make(value, *, header="", row_label="", sentence="", section="", caption="", unit="",
         cell_number="", hypotheses=None, table_id=""):
    return Candidate(
        candidate_id=f"PMC_TEST|table|{abs(hash((value, header, sentence, section))):08d}",
        document_id="PMC_TEST",
        record_id="test:1",
        value_raw=str(value),
        value_normalized=value,
        generation_path="table",
        generation_paths=["table"],
        source_refs=["PMC_TEST#cell"],
        unit_raw=unit,
        context={
            "header": header,
            "row_label": row_label,
            "sentence": sentence,
            "section": section,
            "caption": caption,
            "cell_number": cell_number,
            "table_id": table_id,
        },
        hypotheses=hypotheses or [],
    )


def bind(candidate, record=RECORD):
    return Binder(DOCUMENT, record).bind(candidate)


def test_kopfhierarchie_arm_und_mittelwert_ergeben_feld():
    assignment = bind(make(12.4, header="Intervention / Mean", row_label="Week 12"))
    assert assignment.status == "resolved"
    assert assignment.field == "intervention_mean"
    assert assignment.arm == "intervention"
    assert assignment.statistic == "mean"
    assert assignment.timepoint == "week 12"


def test_zwei_arme_im_kopf_bleiben_ambig():
    assignment = bind(make(12.4, header="Intervention vs Control / Mean"))
    assert assignment.status == "ambiguous"
    assert assignment.field == ""
    assert set(assignment.alternatives) == {"intervention_mean", "comparator_mean"}
    assert assignment.reason == "mehrere_arme_im_kopf"


def test_endpunkt_kommt_aus_zeile_und_caption_nicht_aus_der_sektion():
    row_hit = bind(make(
        12.4, header="Mean", row_label="Body mass index", table_id="PMC_TEST#table:01",
        section="Other outcome",
    ))
    assert row_hit.endpoint_match is True
    assert row_hit.outcome_overlap >= 1
    row_overrides_section = bind(make(
        12.4, header="Mean", row_label="Waist circumference",
        table_id="PMC_TEST#table:01", section="Body mass index",
    ))
    assert row_overrides_section.endpoint_match is False
    assert row_overrides_section.outcome_overlap == 0
    # Ohne lokale Zeile ist die Abschnittsueberschrift die einzige Stelle.
    section_fallback = bind(make(
        12.4, header="Mean", row_label="", table_id="PMC_TEST#table:01",
        section="Body mass index",
    ))
    assert section_fallback.endpoint_match is True
    caption_hit = bind(make(
        12.4, header="Mean", row_label="", table_id="PMC_TEST#table:01",
        caption="Body mass index at week 12",
    ))
    assert caption_hit.endpoint_match is True


def test_prosa_endpunkt_nur_im_satz_nicht_in_der_sektion():
    sentence_hit = bind(make(
        12.4, sentence="Body mass index rose.", section="Other",
    ))
    assert sentence_hit.endpoint_match is True
    section_only = bind(make(
        12.4, sentence="It rose.", section="Body mass index",
    ))
    assert section_only.endpoint_match is False


COOLING_RECORD = {
    "record_id": "test:2",
    "context": {
        "outcome": "Glasgow outcome score",
        "outcome_type": "continuous",
        "intervention": "Deep-cooling",
        "comparator": "Mild-cooling",
    },
    "gold": {"cells": []},
}


def test_arm_alias_aus_record_kontext_schlaegt_lexikon():
    deep = bind(
        make(9.0, header="Deep-cooling / n"), record=COOLING_RECORD,
    )
    assert deep.arm == "intervention"
    mild = bind(
        make(10.0, header="Mild-cooling / n"), record=COOLING_RECORD,
    )
    assert mild.arm == "comparator"


ENV_RECORD = {
    "record_id": "test:3",
    "context": {
        "outcome": "Body mass index",
        "outcome_type": "continuous",
        "intervention": "Intervention + targeting environmental-level factors",
        "comparator": "Control",
    },
    "gold": {"cells": []},
}


def test_arm_alias_greift_nicht_in_langer_beschreibung():
    assignment = bind(make(
        12.4, header="Mean",
        row_label="Basic additionally targeting environmental level factors processes",
    ), record=ENV_RECORD)
    assert assignment.arm == ""
    assert assignment.status == "unresolved"


def test_arm_alias_beide_arme_bleiben_ambig():
    both = bind(
        make(9.0, header="Deep-cooling vs Mild-cooling / Mean"),
        record=COOLING_RECORD,
    )
    assert both.status == "ambiguous"
    assert both.arm == ""


def test_ereignis_werttyp_wird_nicht_als_prozent_ausgegeben():
    counter = Candidate(
        candidate_id="PMC_TEST|table|counter", document_id="PMC_TEST",
        record_id="test:1", value_raw="17", value_normalized=17.0,
        generation_path="table", generation_paths=["table"],
        source_refs=["PMC_TEST#cell"],
        context={"header": "Intervention / n/N (%)", "value_type": "n_over_N"},
    )
    binary_record = {**RECORD, "context": {**RECORD["context"], "outcome_type": "binary"}}
    assignment = bind(counter, record=binary_record)
    assert assignment.statistic == "events"
    assert assignment.field == "intervention_events"
    continuous = bind(counter)
    assert continuous.status == "ambiguous"
    assert continuous.reason == "ereignis_ohne_binaeren_endpunkt"
    percentage = Candidate(
        candidate_id="PMC_TEST|table|percent", document_id="PMC_TEST",
        record_id="test:1", value_raw="73.9", value_normalized=73.9,
        generation_path="table", generation_paths=["table"],
        source_refs=["PMC_TEST#cell"],
        context={"header": "Intervention / n/N (%)", "value_type": "percentage"},
    )
    assignment = bind(percentage)
    assert assignment.status == "unresolved"
    assert assignment.reason == "prozent_ist_keine_zielgroesse"


def test_n_ueber_n_arm_aus_caption():
    doc = build_document(
        """# Results

Table 1. Intervention group response.

| Group | n/N (%) |
|---|---|
| Response | 5/10 (50.0) |
| No response | 5/10 (50.0) |
""",
        "PMC_NCAP",
    )
    binary = {**RECORD, "context": {**RECORD["context"], "outcome_type": "binary"}}
    table = doc.tables[0]
    candidate = Candidate(
        candidate_id="PMC_NCAP|table|1", document_id="PMC_NCAP",
        record_id="test:1", value_raw="5", value_normalized=5.0,
        generation_path="table", generation_paths=["table"],
        source_refs=["PMC_NCAP#cell"],
        context={
            "header": "n/N (%)", "value_type": "n_over_N",
            "table_id": table.table_id, "caption": "1 Intervention group response.",
        },
    )
    assignment = Binder(doc, binary).bind(candidate)
    assert assignment.arm == "intervention"
    assert assignment.field == "intervention_events"
    assert "bildunterschrift" in assignment.rule or "tabellenkontext" in assignment.rule


def test_n_ueber_n_arm_aus_beiden_captions_bleibt_offen():
    doc = build_document(
        """# Results

Table 1. Intervention group versus control group response.

| Group | n/N (%) |
|---|---|
| Response | 5/10 (50.0) |
| No response | 5/10 (50.0) |
""",
        "PMC_NCAP2",
    )
    binary = {**RECORD, "context": {**RECORD["context"], "outcome_type": "binary"}}
    table = doc.tables[0]
    candidate = Candidate(
        candidate_id="PMC_NCAP2|table|1", document_id="PMC_NCAP2",
        record_id="test:1", value_raw="5", value_normalized=5.0,
        generation_path="table", generation_paths=["table"],
        source_refs=["PMC_NCAP2#cell"],
        context={
            "header": "n/N (%)", "value_type": "n_over_N",
            "table_id": table.table_id,
            "caption": "1 Intervention group versus control group response.",
        },
    )
    assignment = Binder(doc, binary).bind(candidate)
    assert assignment.arm == ""
    assert assignment.status == "ambiguous"
    assert "mehrere_arme" in assignment.reason


def test_zeitpunkt_arten_getrennt():
    baseline = bind(make(10.0, header="Intervention / Mean", row_label="Baseline"))
    follow = bind(make(12.4, header="Intervention / Mean", row_label="Week 12"))
    change = bind(make(2.4, header="Intervention / Mean change"))
    assert baseline.timepoint_kind == "baseline"
    assert follow.timepoint_kind == "follow_up"
    assert change.timepoint_kind == "change"


def test_baseline_und_follow_up_werden_getrennt():
    baseline = bind(make(10.0, header="Intervention / Mean", row_label="Baseline"))
    follow_up = bind(make(12.4, header="Intervention / Mean", row_label="Week 12"))
    assert baseline.timepoint == "baseline"
    assert follow_up.timepoint == "week 12"
    assert baseline.status == follow_up.status == "resolved"


def test_negative_aenderung_bleibt_kandidat():
    assignment = bind(make(
        -3.2,
        sentence="The mean change from baseline was -3.2 points in the treatment group.",
        section="Intervention group",
    ))
    assert assignment.value == -3.2
    assert assignment.status == "resolved"
    assert assignment.field == "intervention_mean"
    assert assignment.timepoint == "baseline"


def test_prozent_ist_keine_zielgroesse():
    assignment = bind(make(24.5, header="n (%)", cell_number="2/2"))
    assert assignment.statistic == "percentage"
    assert assignment.status == "unresolved"
    assert assignment.reason == "prozent_ist_keine_zielgroesse"


def test_p_wert_ist_keine_zielgroesse():
    assignment = bind(make(0.5, header="Adjusted P value"))
    assert assignment.statistic == "p_value"
    assert assignment.status == "unresolved"
    assert assignment.reason == "p_wert_ist_keine_zielgroesse"


def test_arm_aus_abschnitt_wenn_der_satz_ihn_nicht_nennt():
    assignment = bind(make(
        12.4, sentence="The mean score was 12.4.", section="Intervention group",
    ))
    assert assignment.status == "resolved"
    assert assignment.field == "intervention_mean"
    assert assignment.rule.startswith("arm_aus_abschnitt")


def test_endpunkt_wird_erkannt_aber_nicht_erzwungen():
    hit = bind(make(27.5, header="Intervention / Mean", section="Body mass index"))
    assert hit.endpoint_match is True
    assert hit.endpoint == "Body mass index"
    miss = bind(make(27.5, header="Intervention / Mean", section="Discussion"))
    assert miss.endpoint_match is False
    assert miss.status == "resolved"
    assert "endpunkt_unbekannt" in miss.reason


def test_mittelwert_mit_streuung_im_kopf_ist_der_mittelwert():
    assignment = bind(make(3.1, header="Mean (SD)"))
    assert assignment.statistic == "mean"
    assert assignment.rule.endswith("mittelwert_mit_streuung")
    # Der Arm fehlt weiterhin - entschieden wird nur die Groessenart.
    assert assignment.status == "unresolved"
    assert assignment.reason == "arm_fehlt"


def test_mehrdeutige_statistik_wird_nicht_entschieden():
    assignment = bind(make(3.1, header="Mean / SD"))
    assert assignment.status == "ambiguous"
    assert assignment.reason == "mehrere_arten_im_kopf"
    assert set(assignment.alternatives) == {
        "intervention_mean", "intervention_standard_deviation",
        "comparator_mean", "comparator_standard_deviation",
    }


def test_semantik_metrik_trennt_entschieden_und_mehrdeutig():
    correct = Assignment(
        candidate_id="a", document_id="PMC_TEST", record_id="test:1",
        value=12.4, field="intervention_mean", arm="intervention",
        status="resolved", endpoint_match=True,
    )
    wrong = Assignment(
        candidate_id="b", document_id="PMC_TEST", record_id="test:1",
        value=8.2, field="intervention_mean", arm="intervention",
        status="resolved",
    )
    ambiguous = Assignment(
        candidate_id="c", document_id="PMC_TEST", record_id="test:1",
        value=8.2, status="ambiguous",
        alternatives=["intervention_mean", "comparator_mean"],
    )
    unresolved = Assignment(
        candidate_id="d", document_id="PMC_TEST", record_id="test:1",
        value=1.0, status="unresolved",
    )
    metrics = semantic_metrics([RECORD], {"test:1": [correct, wrong, ambiguous, unresolved]})
    assert metrics["key_recall"]["hits"] == 1
    assert metrics["key_recall_ambiguous"]["hits"] == 2
    assert metrics["precision"]["hits"] == 1
    assert metrics["precision"]["total"] == 2
    assert metrics["assignments"] == {"resolved": 2, "ambiguous": 1, "unresolved": 1}
    assert metrics["not_measurable"] == [
        "timepoint", "population", "statistic", "unit", "endpoint",
    ]
