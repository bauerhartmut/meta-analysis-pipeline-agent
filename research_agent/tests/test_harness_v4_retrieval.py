"""Phase 2: Multi-Channel-Retrieval (v4).

Geprueft werden Query Expansion, Kanalverhalten, die Vereinigung ohne
Verdraengung, die ehrliche Nicht-Verfuegbarkeit von Kanaelen und die
Recall-Messung gegen Gold (nur Diagnose).
"""

from __future__ import annotations

from research_agent.harness_v4.document import build_document
from research_agent.harness_v4.retrieval import (
    CHANNELS,
    DocumentRetrievalIndex,
    expand_query,
    retrieval_metrics,
    retrieve_record,
)

DOCUMENT = """# Results

Table 1. Scores by group.

| | Intervention | | | Comparator | | |
|---|---|---|---|---|---|---|
| | n | Mean | SD | n | Mean | SD |
|---|---|---|---|---|---|---|---|
| Score | 12 | 5.1 | 1.2 | 10 | 4.8 | 1.0 |

The mean score was 4.8 points in the placebo group.

## Abstract

Body mass index was measured at baseline.
"""

RECORD = {
    "record_id": "test:1",
    "context": {
        "outcome": "score",
        "intervention": "treatment group",
        "comparator": "placebo group",
    },
    "timepoint": {"target": "week 12"},
    "gold": {"cells": [
        {"field": "comparator_mean", "arm": "comparator", "value": 4.8},
        {"field": "intervention_mean", "arm": "intervention", "value": 5.1},
        {"field": "intervention_mean", "arm": "intervention", "value": 99.0},
    ]},
}


def _index() -> DocumentRetrievalIndex:
    return DocumentRetrievalIndex.from_document(build_document(DOCUMENT, "PMC_RET"))


def test_query_expansion_kennt_abkuerzungen_und_plural():
    plan = expand_query("Body Mass Index")
    assert "bmi" in plan.terms
    assert "scores" in expand_query("scores").terms
    assert "score" in expand_query("scores").terms
    assert plan.lexicon_version.startswith("v4-lexicon/")


def test_tabellenkanal_findet_zelle_mit_kopfkontext():
    index = _index()
    report = retrieve_record(index, RECORD)
    hits = report["comparator_mean"]["A"].hits
    values = [hit.text for hit in hits]
    assert "4.8" in values
    hit = next(hit for hit in hits if hit.text == "4.8")
    assert "Comparator" in hit.header
    assert "Mean" in hit.header


def test_prosa_kanal_findet_zahl_im_satz():
    index = _index()
    report = retrieve_record(index, RECORD)
    hits = report["comparator_mean"]["C"].hits
    assert any("4.8" in hit.text for hit in hits)


def test_vereinigung_verdraengt_keinen_kanal():
    index = _index()
    report = retrieve_record(index, RECORD)
    channels_with_value = {
        channel for channel in ("A", "C")
        if any("4.8" in hit.text for hit in report["comparator_mean"][channel].hits)
    }
    assert channels_with_value == {"A", "C"}


def test_nicht_verfuegbare_kanaele_werden_ausgewiesen():
    index = _index()
    report = retrieve_record(index, RECORD)
    # Abstract ist vorhanden, Supplemente nicht.
    assert report["comparator_mean"]["D"].available
    assert not report["comparator_mean"]["E"].available
    assert report["comparator_mean"]["E"].reason == "keine_supplemente_im_korpus"
    assert set(report["comparator_mean"]) == set(CHANNELS)


def test_retrieval_trifft_kein_semantisches_urteil():
    index = _index()
    report = retrieve_record(index, RECORD)
    hit = report["comparator_mean"]["A"].hits[0]
    assert not hasattr(hit, "arm")
    assert not hasattr(hit, "field")
    assert not hasattr(hit, "status")


def test_recall_misst_wert_und_kontext_getrennt():
    index = _index()
    reports = {"test:1": retrieve_record(index, RECORD)}
    metrics = retrieval_metrics([RECORD], reports)
    assert metrics["gold_cells"] == 3
    assert metrics["value_recall"]["hits"] == 2  # 4.8 und 5.1
    assert metrics["context_recall"]["hits"] == 2  # beide in Tabellenzellen mit Kopf
    assert metrics["audit_misses"][0]["value"] == 99.0
    assert metrics["per_channel"]["A"]["value_hits"] == 2


def test_kontext_zaehlt_nur_den_satz_mit_der_zahl():
    document = build_document(
        """# Results

Table 1. Values.

| Group | n | Mean |
|---|---|---|
| A | 5 | 1.2 |

The mean score in the treatment group is reported below.
The observed value was 7.7 points.
""",
        "PMC_SATZ",
    )
    index = DocumentRetrievalIndex.from_document(document)
    record = {
        "record_id": "test:2",
        "context": {"outcome": "score", "intervention": "treatment", "comparator": "placebo"},
        "gold": {"cells": [
            {"field": "comparator_mean", "arm": "comparator", "value": 7.7},
        ]},
    }
    metrics = retrieval_metrics([record], {"test:2": retrieve_record(index, record)})
    assert metrics["value_recall"]["hits"] == 1
    # "mean" und "treatment" stehen in einem anderen Satz - kein Kontextbeleg.
    assert metrics["context_recall"]["hits"] == 0


def test_ohne_treffer_ist_recall_null_und_kein_absturz():
    empty = DocumentRetrievalIndex.from_document(build_document("# Results\n\nNo numbers here.\n", "PMC_EMPTY"))
    metrics = retrieval_metrics([RECORD], {"test:1": retrieve_record(empty, RECORD)})
    assert metrics["value_recall"]["hits"] == 0
    assert metrics["context_recall"]["hits"] == 0
