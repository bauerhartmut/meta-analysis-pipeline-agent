"""Gemeinsame Fixtures fuer die Harness-v3-Tests (kein Testmodul)."""

from __future__ import annotations

from typing import Any, Dict

from research_agent.harness_v3.evidence_index import EvidenceIndex
from research_agent.harness_v3.parsing import parse_markdown

MAIN_MD = """# Blood pressure trial

## Methods

This was a randomised parallel-group trial. Patients were randomised to
amlodipine or placebo.

## Results

Systolic blood pressure was lower in the amlodipine group at week 12.

**Table 1.** Blood pressure at week 12

| Variables | Amlodipine | Placebo | P value |
|---|---|---|---|
| Systolic blood pressure | 128.4 (12.1) | 134.2 (13.5) | 0.03 |
| Age | 56.2 (8.1) | 55.8 (7.9) | 0.65 |
| N | 120 | 118 | |

Values are mean (SD).

## Discussion

The effect is plausible.
"""

BINARY_MD = """# Responder trial

## Methods

Randomised parallel-group trial of drug versus control.

## Results

**Table 2.** Responders at 24 weeks

| Outcomes | Drug | Control |
|---|---|---|
| Responders, n (%) | 42 (35) | 28 (24) |
| N | 120 | 117 |
"""

REGION_MD = """# Regional trial

## Results

**Table 1.** Events by region

|  | Eastern Europe | Latin America | North America | Overall |
|---|---|---|---|---|
| Clinical scenario | (n = 24) | (n = 8) | (n = 57) | (n = 167) |
| Enrolment myocardial infarction | 8 (33) | 4 (50) | 24 (42) | 64 (38) |
| Ischaemic event | 7 (29) | 0 (0) | 8 (14) | 34 (20) |
"""

CONTINUED_MD = """# Long table

## Results

**Table 3.** Adverse events

| Event | Drug | Placebo |
|---|---|---|
| Headache | 12 | 9 |

**Table 3 (continued).** Adverse events

| Event | Drug | Placebo |
|---|---|---|
| Nausea | 7 | 5 |
"""

CROSSOVER_MD = """# Crossover trial

## Methods

This was a randomised crossover trial with two treatment periods.

## Results

**Table 1.** Pain score at week 6

| Variables | Intervention | Control |
|---|---|---|
| Pain score | 5.2 (1.1) | 6.4 (1.3) |
"""

MULTIARM_MD = """# Three-arm trial

## Results

**Table 1.** Change in HbA1c

| Variables | Drug A | Drug B | Placebo |
|---|---|---|---|
| HbA1c, % | 7.1 (0.8) | 7.4 (0.9) | 7.9 (1.0) |
"""

IQR_MD = """# IQR trial

## Results

Pain score at week 12: median (IQR) 4 (3) in the intervention group.

**Table 1.** Pain score at week 12 (median, IQR)

| Variables | Intervention | Control |
|---|---|---|
| Pain score | 4 (3) | 5 (2) |
"""


def record(
    document_id: str = "PMC9000001",
    path: str = "docs/PMC9000001.md",
    intervention: str = "amlodipine",
    comparator: str = "placebo",
    outcome: str = "systolic blood pressure",
    outcome_type: str = "continuous",
    record_id: str = "r1",
    target: str = "",
    gold: Any = None,
) -> Dict[str, Any]:
    return {
        "record_id": record_id,
        "dataset": "fixture",
        "task": "numeric_extraction",
        "document": {
            "id": document_id,
            "kind": "markdown",
            "path": path,
            "split": "dev",
        },
        "context": {
            "intervention": intervention,
            "comparator": comparator,
            "outcome": outcome,
            "outcome_type": outcome_type,
        },
        "gold": {"cells": list(gold or [])},
        "timepoint": {"target": target, "status": "Regel"},
    }


def index_for(text: str, document_id: str = "PMC9000001") -> EvidenceIndex:
    return EvidenceIndex.from_parsed(parse_markdown(text, document_id))
