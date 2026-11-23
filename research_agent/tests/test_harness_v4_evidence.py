"""Tests der Arm-Reparatur und Evidenzklassen (Phase 5)."""

from __future__ import annotations

from research_agent.harness_v4.candidates import Candidate
from research_agent.harness_v4.evidence import (
    ArmIndex,
    evidence_metrics,
    pair_arm_in_sentence,
    repair,
)
from research_agent.harness_v4.models import DocumentModel, FootnoteModel, SectionSpan, TableModel
from research_agent.harness_v4.semantics import Binder

RECORD = {
    "record_id": "test:5",
    "context": {
        "outcome": "score",
        "outcome_type": "continuous",
        "intervention": "cooling",
        "comparator": "normothermia",
    },
    "gold": {"cells": [
        {"field": "intervention_mean", "arm": "intervention", "value": 12.4},
        {"field": "comparator_mean", "arm": "comparator", "value": 8.2},
    ]},
}


def document(*, footnotes=(), sections=(), tables=()) -> DocumentModel:
    return DocumentModel(
        document_id="PMC_E",
        text="",
        parser_version="test",
        footnotes=list(footnotes),
        sections=list(sections),
        tables=list(tables),
    )


def candidate(value, *, header="", sentence="", section="", caption="", value_raw=None):
    return Candidate(
        candidate_id=f"PMC_E|table|{abs(hash((value, header, sentence, caption, section))):08d}",
        document_id="PMC_E",
        record_id="test:5",
        value_raw=value_raw if value_raw is not None else str(value),
        value_normalized=value,
        generation_path="prose" if sentence else "table",
        generation_paths=["prose" if sentence else "table"],
        source_refs=["PMC_E#section:results/para:001" if sentence else "PMC_E#table:1/row:01/col:02"],
        context={"header": header, "row_label": "", "sentence": sentence,
                 "section": section, "caption": caption},
    )


def bind_and_repair(doc, cand, record=RECORD):
    assignment = Binder(doc, record).bind(cand)
    repaired, verdicts = repair(doc, record, [cand], [assignment])
    return repaired[0], verdicts[0]


def test_fussnote_liefert_arm_als_e3_mit_beiden_source_ids():
    doc = document(footnotes=[FootnoteModel(
        footnote_id="PMC_E#fn:1", marker="1", text="Group A received cooling (intervention).",
        source_id="PMC_E#fn:1",
    )])
    cand = candidate(12.4, header="Group A / Mean")
    assignment, verdict = bind_and_repair(doc, cand)
    assert assignment.status == "resolved"
    assert assignment.arm == "intervention"
    assert assignment.field == "intervention_mean"
    assert verdict.evidence_class == "E3"
    assert verdict.status == "verified_with_context"
    assert "PMC_E#fn:1" in verdict.source_refs
    assert "PMC_E#table:1/row:01/col:02" in verdict.source_refs
    steps = [action.step for action in verdict.repair_actions]
    assert 3 in steps


def test_tabellenunterschrift_liefert_arm_als_e3():
    doc = document(tables=[TableModel(
        table_id="PMC_E#table:1", source_id="PMC_E#table:1",
        caption="Group B received usual care (control).",
    )])
    cand = candidate(8.2, header="Group B / Mean")
    assignment, verdict = bind_and_repair(doc, cand)
    assert assignment.arm == "comparator"
    assert verdict.evidence_class == "E3"
    assert "PMC_E#table:1" in verdict.source_refs
    assert any(action.step == 5 for action in verdict.repair_actions)


def test_unterschrift_gilt_nur_ohne_eigenen_arm_im_kopf():
    doc = document(tables=[TableModel(
        table_id="PMC_E#table:1", source_id="PMC_E#table:1",
        caption="Group A received cooling (intervention).",
    )])
    # Kopf nennt beide Arme: die Unterschrift darf nicht uebernehmen.
    cand = candidate(
        12.4, header="Intervention vs Control / Mean",
        caption="Group A received cooling (intervention).",
    )
    assignment, verdict = bind_and_repair(doc, cand)
    assert assignment.status == "ambiguous"
    assert assignment.field == ""
    assert verdict.status == "ambiguous"
    assert any(
        action.reason == "kopf_nennt_eigenen_arm"
        for action in verdict.repair_actions
    )


def test_methodenabschnitt_liefert_arm():
    doc = document(sections=[SectionSpan(
        section_id="PMC_E#section:participants/para:001", heading="Participants",
        text="Group A received cooling (intervention).",
        source_id="PMC_E#section:participants/para:001",
    )])
    cand = candidate(12.4, header="Group A / Mean")
    assignment, verdict = bind_and_repair(doc, cand)
    assert assignment.arm == "intervention"
    assert verdict.status == "verified_with_context"


def test_satz_mit_zwei_armen_wird_satzintern_gepaart():
    sentence = "The mean score was 12.4 in the intervention group and 8.2 in the control group."
    first = candidate(12.4, sentence=sentence)
    second = candidate(8.2, sentence=sentence)
    doc = document()
    assignments = [Binder(doc, RECORD).bind(item) for item in (first, second)]
    assert all(item.status == "ambiguous" for item in assignments)

    repaired, verdicts = repair(doc, RECORD, [first, second], assignments)
    by_value = {round(item.value, 1): item for item in repaired}
    assert by_value[12.4].arm == "intervention"
    assert by_value[12.4].field == "intervention_mean"
    assert by_value[8.2].arm == "comparator"
    assert by_value[8.2].field == "comparator_mean"
    assert all(verdict.status == "verified_with_context" for verdict in verdicts)
    assert all(
        any(action.step == 7 for action in verdict.repair_actions)
        for verdict in verdicts
    )


def test_paarung_nimmt_naechsten_arm_in_beide_richtungen():
    sentence = "12.4 in the intervention group and 8.2 in the control group."
    first = pair_arm_in_sentence(sentence, "12.4", RECORD)
    second = pair_arm_in_sentence(sentence, "8.2", RECORD)
    assert first is not None and first[0] == "intervention"
    assert second is not None and second[0] == "comparator"
    # Ohne Armnamen in Reichweite: keine Zuordnung.
    assert pair_arm_in_sentence("12.4 was observed.", "12.4", RECORD) is None
    # Vorwaertsregel: nur Arme vor der Zahl, hoechstens 60 Zeichen.
    assert pair_arm_in_sentence(
        sentence, "12.4", RECORD, window=60, preceding_only=True
    ) is None
    before = "Intervention 12.4, control 8.2."
    assert pair_arm_in_sentence(
        before, "12.4", RECORD, window=60, preceding_only=True
    )[0] == "intervention"
    assert pair_arm_in_sentence(
        before, "8.2", RECORD, window=60, preceding_only=True
    )[0] == "comparator"
    # Weiter als 120 Zeichen entfernt: keine Zuordnung.
    far = "Intervention " + "x" * 130 + " 12.4"
    assert pair_arm_in_sentence(far, "12.4", RECORD) is None


def test_ohne_armevidenz_wird_nicht_geraten():
    doc = document()
    cand = candidate(12.4, header="Mean", section="Results")
    assignment, verdict = bind_and_repair(doc, cand)
    assert assignment.status == "unresolved"
    assert assignment.field == ""
    assert verdict.status == "unsupported"
    assert verdict.evidence_class == ""
    assert verdict.repair_actions[-1].step == 8


def test_e1_fuer_strukturell_belegte_tabellenzelle():
    doc = document()
    cand = candidate(12.4, header="Intervention / Mean")
    assignment, verdict = bind_and_repair(doc, cand)
    assert assignment.status == "resolved"
    assert verdict.evidence_class == "E1"
    assert verdict.status == "verified"


def test_evidenzmetrik_zaehlt_klassen_und_reparaturerfolg():
    doc = document(footnotes=[FootnoteModel(
        footnote_id="PMC_E#fn:1", marker="1", text="Group A received cooling (intervention).",
        source_id="PMC_E#fn:1",
    )])
    repaired_cand = candidate(12.4, header="Group A / Mean")
    repaired_assignment, repaired_verdict = bind_and_repair(doc, repaired_cand)
    plain_cand = candidate(12.4, header="Intervention / Mean")
    plain_assignment, plain_verdict = bind_and_repair(doc, plain_cand)
    metrics = evidence_metrics(
        [RECORD],
        {"test:5": [repaired_assignment, plain_assignment]},
        {"test:5": [repaired_verdict, plain_verdict]},
    )
    assert metrics["accepted"] == 2
    assert metrics["by_class"] == {"E1": 1, "E2": 0, "E3": 1}
    assert metrics["repair_success"]["total"] == 1
    assert metrics["repair_success"]["hits"] == 1
    assert metrics["evidence_accuracy"]["hits"] == 2
