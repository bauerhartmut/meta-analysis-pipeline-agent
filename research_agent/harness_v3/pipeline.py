"""Stufe 10: Final Output - die Pipeline je Record.

Reihenfolge (Auftrag §3):

    Ingestion -> Parsing -> Evidence Index -> Retrieval -> Candidate Extraction
    -> Evidence Verification -> Semantic Validation -> Deterministic Validation
    -> Conflict Resolution -> Final Output

Was die Pipeline **nicht** tut:

* Sie ruft kein Modell, solange kein ``CandidateExtractor`` uebergeben wird.
  Der Standardpfad ist deterministisch, kostenlos und reproduzierbar.
* Sie gibt keine Zelle ohne Beleg als ``FOUND`` aus. Ohne Belegstelle ist
  der Zustand ``INSUFFICIENT_EVIDENCE``.
* Sie ueberschreibt nichts: Ergebnisse werden vom Aufrufer geschrieben
  (``checkpoint.write_results``), und ein Checkpoint mit anderem
  Fingerabdruck bricht ab, statt sich zu mischen.
* Sie fuellt fehlende Felder nicht auf. ``NOT_FOUND`` bleibt sichtbar.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .budgets import Budget, Usage, assess
from .candidates import extract_candidates
from .conflicts import resolve_all
from .evidence_index import EvidenceIndex
from .graph import build_record_graph
from .ingestion import document_id_for
from .parsing import parse_document
from .retrieval import retrieve_record
from .rules import RuleSet, apply_rules, validate_candidates
from .schema import (
    Candidate,
    CandidateState,
    FinalCell,
    RecordResult,
    VerificationOutcome,
)
from .semantic import detect_design, semantic_findings
from .verification import CombinedVerifier, verify_all


def load_document(record: Dict[str, Any], repo_root: Path | str = ".") -> Tuple[str, str]:
    """Dokumenttext und Parserquelle aus dem Record-Pfad."""
    document = record.get("document") or {}
    path = str(document.get("path") or "")
    document_id = document_id_for(record)
    if not path:
        return "", document_id
    source = Path(repo_root) / path
    try:
        text = source.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "", document_id
    parser = "jats" if source.suffix.lower() in (".xml", ".nxml") else "markdown"
    return text, f"{document_id}|{parser}"


def process_record(
    record: Dict[str, Any],
    repo_root: Path | str = ".",
    *,
    rule_set: Optional[RuleSet] = None,
    extractor: Optional[Any] = None,
    verifier: Optional[CombinedVerifier] = None,
    text_override: Optional[str] = None,
    endpoint_check: bool = True,
    arm_check: bool = True,
    percent_check: bool = True,
    baseline_check: bool = True,
) -> RecordResult:
    """Ein Record durch alle Stufen; gibt ein vollstaendiges Ergebnis.

    ``endpoint_check``, ``arm_check``, ``percent_check`` und
    ``baseline_check`` sind absichtlich schaltbar: nur so laesst sich messen,
    was die Pruefungen entfernen und was sie kosten (``model-eval``).
    """
    started = time.monotonic()
    rules = rule_set or RuleSet.inactive()
    text, document_key = text_override if text_override is not None else load_document(record, repo_root)
    document_id = document_key.split("|")[0] if document_key else document_id_for(record)
    parser = document_key.split("|")[1] if "|" in document_key else "markdown"
    record_id = str(record.get("record_id") or "")
    context = record.get("context") or {}

    result = RecordResult(record_id=record_id, document_id=document_id)
    if not text.strip():
        result.state = CandidateState.INSUFFICIENT_EVIDENCE.value
        result.notes.append("dokument_fehlt_oder_leer")
        return result

    parsed = parse_document(text, document_id, parser_source=parser)
    index = EvidenceIndex.from_parsed(parsed)
    if not index.units:
        result.state = CandidateState.INSUFFICIENT_EVIDENCE.value
        result.notes.append("keine_evidenzeinheiten")
        result.usage = Usage(seconds=time.monotonic() - started).to_dict()
        return result

    retrieval = retrieve_record(index, record)
    hit_ids = {field_name: [h.evidence_id for h in res.hits]
               for field_name, res in retrieval.items()}

    candidates, stats = extract_candidates(
        index, record, document_id=document_id, extractor=extractor,
        hit_ids_by_field=hit_ids,
    )
    verifications = verify_all(
        [c for c in candidates if c.value is not None], index, context, verifier,
        endpoint_check=endpoint_check, arm_check=arm_check,
        percent_check=percent_check, baseline_check=baseline_check,
    )
    resolutions = resolve_all(candidates, verifications, index)
    findings = validate_candidates(candidates, index, rules)
    blocked = apply_rules(findings, rules)

    design = detect_design(text)
    outcome = str(context.get("outcome") or "")
    candidate_by_id = {c.candidate_id: c for c in candidates}
    verification_by_candidate = {v.candidate_id: v for v in verifications}

    cells: List[FinalCell] = []
    for resolution in resolutions:
        base = FinalCell(
            field=resolution.field,
            arm=resolution.arm,
            value=resolution.value,
            state=resolution.state.value,
            evidence_ids=list(resolution.evidence_ids),
        )
        if resolution.state is CandidateState.FOUND and resolution.candidate_id:
            candidate = candidate_by_id.get(resolution.candidate_id)
            verification = verification_by_candidate.get(resolution.candidate_id)
            base.raw_value = candidate.raw_value if candidate else ""
            base.statistic = candidate.statistic if candidate else ""
            base.unit = candidate.unit_normalized if candidate else ""
            base.verification = (
                verification.outcome.value if verification else VerificationOutcome.INSUFFICIENT_EVIDENCE.value
            )
            cell_findings = [f for f in findings if f.candidate_id == resolution.candidate_id]
            unit = index.get(resolution.evidence_ids[0]) if resolution.evidence_ids else None
            cell_findings += semantic_findings(
                field_name=resolution.field,
                arm=resolution.arm,
                statistic=base.statistic,
                unit_original=base.unit,
                header=unit.header if unit else "",
                row_label=unit.row_label if unit else "",
                evidence_ids=resolution.evidence_ids,
                timepoint=candidate.timepoint if candidate else "",
                context=design,
            )
            base.findings = cell_findings
            if resolution.candidate_id in blocked:
                base.state = CandidateState.INSUFFICIENT_EVIDENCE.value
                base.verification = VerificationOutcome.REJECTED.value
                base.note = f"regel:{blocked[resolution.candidate_id]}"
        elif resolution.state is CandidateState.CONFLICTING_EVIDENCE:
            base.note = f"konflikt:{resolution.cause.value}"
        cells.append(base)

    found = [c for c in cells if c.state == CandidateState.FOUND.value]
    result.cells = cells
    result.candidates = candidates
    result.verifications = verifications
    result.findings = findings
    result.conflicts = [r.to_dict() for r in resolutions
                        if r.state is CandidateState.CONFLICTING_EVIDENCE]
    result.state = CandidateState.FOUND.value if found else CandidateState.NOT_FOUND.value
    if not found and any(c.state == CandidateState.CONFLICTING_EVIDENCE.value for c in cells):
        result.state = CandidateState.CONFLICTING_EVIDENCE.value

    budget: Budget = assess(
        record, index,
        candidate_count=stats.candidates,
        conflict_count=len(result.conflicts),
        not_found_count=stats.not_found,
    )
    result.difficulty = budget.difficulty.value
    result.budget = budget.to_dict()
    if budget.difficulty.value == "nicht_loesbar":
        result.notes.append("HUMAN_REVIEW_REQUIRED")

    result.graph = build_record_graph(
        record_id, document_id, cells, candidates, verifications, index,
        context={
            "outcome": outcome,
            "timepoint": str((record.get("timepoint") or {}).get("target") or ""),
        },
    ).to_dict()

    usage = Usage(cells_total=len(found))
    usage.seconds = time.monotonic() - started
    result.usage = usage.to_dict()
    result.notes.append(
        f"tables:{stats.tables_seen};kandidaten:{stats.candidates};"
        f"mehrdeutig:{stats.ambiguous};fehlend:{stats.not_found}"
    )
    return result


def run_pipeline(
    records: Sequence[Dict[str, Any]],
    repo_root: Path | str = ".",
    *,
    rule_set: Optional[RuleSet] = None,
    extractor: Optional[Any] = None,
    limit: Optional[int] = None,
    progress: Optional[Callable[[RecordResult], None]] = None,
    endpoint_check: bool = True,
    arm_check: bool = True,
    percent_check: bool = True,
    baseline_check: bool = True,
) -> List[RecordResult]:
    selected = list(records)[:limit] if limit else list(records)
    out: List[RecordResult] = []
    for record in selected:
        result = process_record(
            record, repo_root, rule_set=rule_set, extractor=extractor,
            endpoint_check=endpoint_check, arm_check=arm_check,
            percent_check=percent_check, baseline_check=baseline_check,
        )
        out.append(result)
        if progress:
            progress(result)
    return out


def pipeline_summary(results: Sequence[RecordResult]) -> Dict[str, Any]:
    states: Dict[str, int] = {}
    difficulties: Dict[str, int] = {}
    cells_by_state: Dict[str, int] = {}
    with_findings = 0
    for result in results:
        states[result.state] = states.get(result.state, 0) + 1
        difficulties[result.difficulty] = difficulties.get(result.difficulty, 0) + 1
        for cell in result.cells:
            cells_by_state[cell.state] = cells_by_state.get(cell.state, 0) + 1
        if result.findings:
            with_findings += 1
    return {
        "records": len(results),
        "record_states": states,
        "cell_states": cells_by_state,
        "difficulty": difficulties,
        "records_with_findings": with_findings,
        "dod": {
            "every_cell_has_evidence": all(
                cell.evidence_ids for result in results for cell in result.cells
                if cell.state == CandidateState.FOUND.value
            ),
            "no_missing_value_as_null": all(
                cell.value is not None for result in results for cell in result.cells
                if cell.state == CandidateState.FOUND.value
            ),
        },
    }
