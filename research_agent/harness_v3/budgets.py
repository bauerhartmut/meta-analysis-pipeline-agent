"""Stufe: Adaptive Rechenbudgets (Auftrag §14).

Die Schwierigkeit wird aus **messbaren** Eigenschaften bestimmt, nicht aus
Modell-Confidence: Anzahl Tabellen, Zeilen, Arme, Zeitpunkte, Kopfzeilen-
tiefe, Crossover-Hinweis, Zahl der Konflikte, Zahl der Felder ohne Kandidat.
Ein Record bekommt daraus eine Klasse und ein Budget (Modellaufrufe, Tokens,
Verifikationslaeufe, adversarialer Pruefer).

Die Budgets sind Obergrenzen, keine Versprechen. Ein "nicht loesbar" heisst:
die Evidenz fehlt oder die Zuordnung ist nicht eindeutig ->
``HUMAN_REVIEW_REQUIRED``, kein weiterer Tokeneinsatz.

Erfasst wird der Verbrauch je Record und je korrekt extrahierter Zelle
(``Usage.cost_per_correct_cell``). Kosten ohne Ertrag sind damit sichtbar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable

from .evidence_index import EvidenceIndex
from .semantic import classify_design
from .schema import DifficultyClass

# Budgets je Klasse: (Modellaufrufe, Antwort-Tokens, Verifikationslaeufe, adversarial)
BUDGET_TABLE: Dict[DifficultyClass, Dict[str, Any]] = {
    DifficultyClass.EASY: {
        "max_model_calls": 1, "max_answer_tokens": 2000,
        "verification_passes": 1, "adversarial": False,
    },
    DifficultyClass.MEDIUM: {
        "max_model_calls": 3, "max_answer_tokens": 6000,
        "verification_passes": 1, "adversarial": False,
    },
    DifficultyClass.HARD: {
        "max_model_calls": 5, "max_answer_tokens": 12000,
        "verification_passes": 2, "adversarial": True,
    },
    DifficultyClass.CONFLICT: {
        "max_model_calls": 4, "max_answer_tokens": 10000,
        "verification_passes": 2, "adversarial": True,
    },
    DifficultyClass.UNRESOLVABLE: {
        "max_model_calls": 0, "max_answer_tokens": 0,
        "verification_passes": 0, "adversarial": False,
        "action": "HUMAN_REVIEW_REQUIRED",
    },
}


@dataclass
class Budget:
    difficulty: DifficultyClass
    features: Dict[str, Any]
    max_model_calls: int = 0
    max_answer_tokens: int = 0
    verification_passes: int = 0
    adversarial: bool = False
    action: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "difficulty": self.difficulty.value,
            "features": self.features,
            "max_model_calls": self.max_model_calls,
            "max_answer_tokens": self.max_answer_tokens,
            "verification_passes": self.verification_passes,
            "adversarial": self.adversarial,
            "action": self.action,
        }


@dataclass
class Usage:
    model_calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    seconds: float = 0.0
    cells_total: int = 0
    cells_correct: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_calls": self.model_calls,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "tokens_total": self.tokens_in + self.tokens_out,
            "seconds": round(self.seconds, 3),
            "cells_total": self.cells_total,
            "cells_correct": self.cells_correct,
            "tokens_per_record": self.tokens_in + self.tokens_out,
            "cost_per_correct_cell": round(
                (self.tokens_in + self.tokens_out) / self.cells_correct, 2
            ) if self.cells_correct else None,
        }


def measure_features(record: Dict[str, Any], index: EvidenceIndex,
                     candidate_count: int = 0, conflict_count: int = 0,
                     not_found_count: int = 0) -> Dict[str, Any]:
    """Messbare Merkmale eines Records (kein Modell, keine Confidence)."""
    tables = index.tables()
    header_depth = max(
        (len(t.header_rows) for t in index.table_objects.values()), default=0
    )
    rows = sum(len(t.rows) for t in index.table_objects.values())
    arms = set()
    timepoints = set()
    for table in index.table_objects.values():
        for unit in table.footnotes:
            timepoints.add(unit.text.lower()[:40])
    design, _evidence = classify_design(index.text)
    for table in index.table_objects.values():
        for col in table.header:
            lowered = (col or "").lower()
            for term in ("intervention", "treatment", "control", "placebo"):
                if term in lowered:
                    arms.add(term)
            if any(token in lowered for token in ("week", "month", "day", "baseline")):
                timepoints.add(lowered)
    return {
        "tables": len(tables),
        "rows": rows,
        "header_depth": header_depth,
        "arms_in_headers": len(arms),
        "timepoints": len(timepoints),
        "design": design,
        "characters": len(index.text),
        "candidates": candidate_count,
        "conflicts": conflict_count,
        "fields_without_candidate": not_found_count,
    }


def assess(record: Dict[str, Any], index: EvidenceIndex,
           candidate_count: int = 0, conflict_count: int = 0,
           not_found_count: int = 0) -> Budget:
    """Klasse und Budget aus den gemessenen Merkmalen."""
    features = measure_features(record, index, candidate_count, conflict_count, not_found_count)
    if features["tables"] == 0 or features["characters"] == 0:
        difficulty = DifficultyClass.UNRESOLVABLE
    elif conflict_count > 0:
        difficulty = DifficultyClass.CONFLICT
    elif (
        features["design"] in ("crossover", "multi_arm", "cluster_rct", "factorial")
        or features["arms_in_headers"] >= 3
        or features["timepoints"] >= 2
        or features["header_depth"] >= 2
    ):
        difficulty = DifficultyClass.HARD
    elif features["tables"] >= 2 or features["fields_without_candidate"] >= 4:
        difficulty = DifficultyClass.MEDIUM
    else:
        difficulty = DifficultyClass.EASY
    limits = BUDGET_TABLE[difficulty]
    return Budget(difficulty=difficulty, features=features, **{
        key: limits[key] for key in
        ("max_model_calls", "max_answer_tokens", "verification_passes", "adversarial", "action")
        if key in limits
    })


def budget_summary(budgets: Iterable[Budget]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for budget in budgets:
        counts[budget.difficulty.value] = counts.get(budget.difficulty.value, 0) + 1
    return counts
