"""Kommandozeile fuer Harness v4.

    python -m research_agent.harness_v4.cli inspect --document <pfad> --id PMC123
    python -m research_agent.harness_v4.cli retrieve --records <jsonl> \
        --split dev --limit 40 --out data/harness_v4/phase2_retrieval_dev40

``inspect`` baut das Dokumentmodell (Phase 1). ``retrieve`` faehrt die fuenf
Kanaele und misst Retrieval Recall gegen Gold. ``candidates`` faehrt die vier
Pfade der Phase 3, vereinigt sie und misst Candidate Recall - nur Diagnose,
kein Produktivpfad. Kein Modellaufruf in allen Befehlen.

Der Holdout ist auch hier Messsplit: ``--split holdout`` und ``all`` verlangen
``--holdout-freigabe``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence

from ..harness_v3.evaluation import (
    HoldoutViolation,
    assert_holdout_clearance,
    document_split,
    load_jsonl,
)
from .candidates import (
    CandidateFactory,
    audit,
    candidate_recall,
    generate_endpoint,
    generate_prose,
    generate_table,
    merge_paths,
)
from .candidates.union import PATHS
from .document import build_document
from .evidence import evidence_metrics, repair
from .resolution import resolution_metrics, resolve_record
from .semantics import bind_candidates, semantic_metrics
from .retrieval import (
    CHANNELS,
    DocumentRetrievalIndex,
    LEXICON_VERSION,
    retrieve_record,
    retrieval_metrics,
)


def _select(records: Sequence[Dict[str, Any]], split: str, limit: int | None) -> List[Dict[str, Any]]:
    if split == "all":
        chosen = list(records)
    else:
        mapping = document_split(records)
        chosen = [
            record for record in records
            if mapping.get(str((record.get("document") or {}).get("id") or "")) == split
        ]
    chosen.sort(key=lambda record: str(record.get("record_id") or ""))
    return chosen[:limit] if limit else chosen


def cmd_inspect(args: argparse.Namespace) -> int:
    path = Path(args.document)
    if not path.exists():
        print(f"Dokument fehlt: {path}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8", errors="replace")
    document = build_document(
        text,
        args.id or path.stem,
        parser_source=args.parser,
        path=str(path),
        title=path.stem,
    )
    report = {"structure": document.structure_report(), "verify": document.verify()}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / f"{document.document_id.replace(':', '_')}.json"
        target.write_text(
            json.dumps(document.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"geschrieben: {target}")
    return 0 if report["verify"]["ok"] else 1


def _markdown(payload: Dict[str, Any]) -> str:
    metrics = payload["metrics"]
    lines = [
        "# v4 Phase 2 - Multi-Channel-Retrieval",
        "",
        f"Erzeugt: {payload['generated']} · Split **{payload['split']}** · "
        f"{payload['records']} Records · Lexikon `{LEXICON_VERSION}`",
        "",
        "## Retrieval Recall",
        "",
        "| Umfang | im Kanal | zurueck | Wert-Recall | Kontext-Treffer | Kontext-Recall |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    def f(value):
        return "—" if value is None else f"{value:.4f}"

    block = metrics["value_recall"]
    context = metrics["context_recall"]
    lines.append(
        f"| alle Kanaele | — | {block['hits']} / {metrics['gold_cells']} | "
        f"{f(block['share'])} | {context['hits']} / {metrics['gold_cells']} | "
        f"{f(context['share'])} |"
    )
    for channel in CHANNELS:
        row = metrics["per_channel"][channel]
        lines.append(
            f"| Kanal {channel} | {row['available_hits']} | {row['value_hits']} | "
            f"{f(row['value_share'])} | {row['context_hits']} | {f(row['context_share'])} |"
        )
    lines += ["", "## Treffer und Verfuegbarkeit", ""]
    lines.append(f"- Treffer gesamt: {metrics['hits']['total']} "
                 f"({metrics['hits']['per_channel']})")
    lines.append(f"- nicht verfuegbare Kanaele je Goldzelle: "
                 f"{metrics['unavailable_cells'] or 'keine'}")
    lines += ["", "## Audit: Goldzellen ohne Wert-Treffer (erste 30)", ""]
    misses = metrics["audit_misses"]
    if misses:
        lines.append("| Record | Feld | Arm | Wert |")
        lines.append("|---|---|---|---:|")
        for miss in misses:
            lines.append(
                f"| `{miss['record_id']}` | {miss['field']} | {miss['arm']} | "
                f"{miss['value']:g} |"
            )
    else:
        lines.append("keine")
    lines += ["", "## Dokumente", ""]
    for entry in payload["documents"]:
        lines.append(
            f"- `{entry['document_id']}`: {entry['cells']} Zellen, "
            f"{entry['availability']}"
        )
    return "\n".join(lines) + "\n"


def cmd_retrieve(args: argparse.Namespace) -> int:
    assert_holdout_clearance(args.split, args.holdout_freigabe)
    if args.split in ("holdout", "all"):
        print(
            f"Holdout-Freigabe gesetzt: Split {args.split!r} ist eine Messung.",
            file=sys.stderr,
        )
    records = load_jsonl(args.records)
    chosen = _select(records, args.split, args.limit)
    if not chosen:
        print(f"keine Records im Split {args.split!r}", file=sys.stderr)
        return 2

    started = time.monotonic()
    cache: Dict[str, Dict[str, Any]] = {}
    reports: Dict[str, Any] = {}
    indexes: Dict[str, Any] = {}
    serialized: List[Dict[str, Any]] = []
    for record in chosen:
        document_meta = record.get("document") or {}
        document_id = str(document_meta.get("id") or "")
        relative = str(document_meta.get("path") or "")
        if document_id not in cache:
            path = Path(relative)
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            document = build_document(text, document_id, path=relative)
            index = DocumentRetrievalIndex.from_document(document)
            cache[document_id] = {
                "index": index,
                "cells": document.structure_report()["cells"],
                "availability": {
                    channel: state[0]
                    for channel, state in index.availability.items()
                },
            }
        index = cache[document_id]["index"]
        report = retrieve_record(index, record, limit=args.per_channel)
        record_id = str(record.get("record_id") or "")
        reports[record_id] = report
        indexes[record_id] = index
        serialized.append({
            "record_id": record_id,
            "document_id": document_id,
            "fields": {
                field: {channel: result.to_dict() for channel, result in channels.items()}
                for field, channels in report.items()
            },
        })

    metrics = retrieval_metrics(chosen, reports, indexes)
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records_file": str(args.records),
        "split": args.split,
        "holdout_freigabe": bool(args.holdout_freigabe),
        "records": len(chosen),
        "documents": [
            {
                "document_id": document_id,
                "cells": entry["cells"],
                "availability": entry["availability"],
            }
            for document_id, entry in sorted(cache.items())
        ],
        "config": {
            "lexicon_version": LEXICON_VERSION,
            "per_channel": args.per_channel,
            "channels": list(CHANNELS),
        },
        "metrics": metrics,
        "timing": {"seconds": round(time.monotonic() - started, 2)},
        "runs": serialized,
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "retrieval.json"
    md_path = out_dir / "retrieval.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_markdown(payload), encoding="utf-8")
    print(json.dumps({
        "records": len(chosen),
        "gold_cells": metrics["gold_cells"],
        "value_recall": metrics["value_recall"],
        "context_recall": metrics["context_recall"],
        "per_channel": {
            channel: {
                "value_share": metrics["per_channel"][channel]["value_share"],
                "context_share": metrics["per_channel"][channel]["context_share"],
            }
            for channel in CHANNELS
        },
        "hits": metrics["hits"]["total"],
        "seconds": payload["timing"]["seconds"],
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {json_path}\n            {md_path}")
    return 0


def _candidates_for(document: Any, record: Dict[str, Any], document_id: str) -> Any:
    record_id = str(record.get("record_id") or "")
    factory = CandidateFactory(document_id, record_id)
    return merge_paths({
        "table": generate_table(document, record, factory),
        "prose": generate_prose(document, record, factory),
        "endpoint": generate_endpoint(document, record, factory),
    })


def _semantics_markdown(payload: Dict[str, Any]) -> str:
    def f(value: Any) -> str:
        return "—" if value is None else f"{value:.4f}".replace(".", ",")

    metrics = payload["metrics"]
    counts = metrics["assignments"]
    lines = [
        "# Semantische Rekonstruktion (Phase 4)",
        "",
        f"Records: {payload['records']} · Dokumente: {payload['documents']} · "
        f"Zuordnungen: {sum(counts.values())} · Laufzeit: {payload['timing']['seconds']} s",
        "",
        "## Bindung",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| Goldzellen | {metrics['gold_cells']} |",
        f"| Key-Recall (entschieden) | {f(metrics['key_recall']['share'])} "
        f"({metrics['key_recall']['hits']}/{metrics['gold_cells']}) |",
        f"| Key-Recall (inkl. mehrdeutig) | {f(metrics['key_recall_ambiguous']['share'])} "
        f"({metrics['key_recall_ambiguous']['hits']}/{metrics['gold_cells']}) |",
        f"| Precision (entschieden, werttreffend) | {f(metrics['precision']['share'])} "
        f"({metrics['precision']['hits']}/{metrics['precision']['total']}) |",
        f"| entschieden | {counts.get('resolved', 0)} |",
        f"| mehrdeutig | {counts.get('ambiguous', 0)} |",
        f"| ungeloest | {counts.get('unresolved', 0)} |",
        f"| Endpunkt im Kontext (entschieden) | {f(metrics['resolved_endpoint_match_share'])} |",
        f"| Zeitpunkt bekannt (entschieden) | {f(metrics['resolved_timepoint_share'])} |",
        f"| Population bekannt (entschieden) | {f(metrics['resolved_population_share'])} |",
        "",
        "Nicht messbar in yun699: " + ", ".join(metrics["not_measurable"]) + ".",
        "",
        "## Je Feld",
        "",
        "| Feld | Gold | entschieden | mehrdeutig |",
        "|---|---:|---:|---:|",
    ]
    for field_name, row in metrics["per_field"].items():
        lines.append(
            f"| {field_name} | {row['gold']} | {row['resolved']} | {row['ambiguous']} |"
        )
    lines += ["", "## Gruende", "", "| Grund | Anzahl |", "|---|---:|"]
    for reason, count in list(metrics["reasons"].items())[:15]:
        lines.append(f"| {reason} | {count} |")
    return "\n".join(lines) + "\n"


def cmd_semantics(args: argparse.Namespace) -> int:
    assert_holdout_clearance(args.split, args.holdout_freigabe)
    records = load_jsonl(args.records)
    chosen = _select(records, args.split, args.limit)
    if not chosen:
        print(f"keine Records im Split {args.split!r}", file=sys.stderr)
        return 2

    started = time.monotonic()
    documents: Dict[str, Any] = {}
    assignments_by_record: Dict[str, Any] = {}
    serialized: List[Dict[str, Any]] = []
    for record in chosen:
        document_meta = record.get("document") or {}
        document_id = str(document_meta.get("id") or "")
        relative = str(document_meta.get("path") or "")
        if document_id not in documents:
            path = Path(relative)
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            documents[document_id] = build_document(text, document_id, path=relative)
        document = documents[document_id]
        record_id = str(record.get("record_id") or "")
        merged = _candidates_for(document, record, document_id)
        assignments = bind_candidates(document, record, merged.candidates)
        assignments_by_record[record_id] = assignments

        counts: Dict[str, int] = {}
        for assignment in assignments:
            counts[assignment.status] = counts.get(assignment.status, 0) + 1
        samples: List[Dict[str, Any]] = []
        for status in ("resolved", "ambiguous"):
            taken = 0
            for assignment in assignments:
                if assignment.status != status:
                    continue
                samples.append(assignment.to_dict())
                taken += 1
                if taken >= args.samples:
                    break
        entry: Dict[str, Any] = {
            "record_id": record_id,
            "document_id": document_id,
            "counts": {
                "candidates": len(merged.candidates),
                "merged_duplicates": merged.merged,
                **counts,
            },
        }
        if args.dump == "full":
            entry["assignments"] = [a.to_dict() for a in assignments]
        else:
            entry["samples"] = samples
        serialized.append(entry)

    metrics = semantic_metrics(chosen, assignments_by_record)
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records_file": str(args.records),
        "split": args.split,
        "records": len(chosen),
        "documents": len(documents),
        "schema": "v4-semantics/1",
        "config": {"dump": args.dump, "samples": args.samples},
        "metrics": metrics,
        "timing": {"seconds": round(time.monotonic() - started, 2)},
        "runs": serialized,
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "semantics.json"
    md_path = out_dir / "semantics.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_semantics_markdown(payload), encoding="utf-8")
    print(json.dumps({
        "records": len(chosen),
        "gold_cells": metrics["gold_cells"],
        "key_recall": metrics["key_recall"],
        "key_recall_ambiguous": metrics["key_recall_ambiguous"],
        "precision": metrics["precision"],
        "assignments": metrics["assignments"],
        "seconds": payload["timing"]["seconds"],
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {json_path}\n            {md_path}")
    return 0


def _evidence_markdown(payload: Dict[str, Any]) -> str:
    def f(value: Any) -> str:
        return "—" if value is None else f"{value:.4f}".replace(".", ",")

    sem = payload["metrics"]["semantics"]
    ev = payload["metrics"]["evidence"]
    lines = [
        "# Evidenz und Reparatur (Phase 5)",
        "",
        f"Records: {payload['records']} · Dokumente: {payload['documents']} · "
        f"Laufzeit: {payload['timing']['seconds']} s",
        "",
        "## Wirkung der Reparatur",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| Key-Recall (entschieden) | {f(sem['key_recall']['share'])} "
        f"({sem['key_recall']['hits']}/{sem['gold_cells']}) |",
        f"| Key-Recall inkl. mehrdeutig | {f(sem['key_recall_ambiguous']['share'])} |",
        f"| Precision (entschieden, werttreffend) | {f(sem['precision']['share'])} "
        f"({sem['precision']['hits']}/{sem['precision']['total']}) |",
        f"| entschieden | {sem['assignments'].get('resolved', 0)} |",
        f"| mehrdeutig | {sem['assignments'].get('ambiguous', 0)} |",
        f"| ungeloest | {sem['assignments'].get('unresolved', 0)} |",
        "",
        "## Evidenz",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| akzeptiert | {ev['accepted']} |",
        f"| Evidence Accuracy (Feld und Wert) | {f(ev['evidence_accuracy']['share'])} "
        f"({ev['evidence_accuracy']['hits']}/{ev['evidence_accuracy']['total']}) |",
        f"| E1 Zelle | {ev['by_class'].get('E1', 0)} |",
        f"| E2 Satz | {ev['by_class'].get('E2', 0)} |",
        f"| E3 zusammengesetzt | {ev['by_class'].get('E3', 0)} |",
        f"| Reparaturerfolg | {ev['repair_success']['hits']}/{ev['repair_success']['total']} "
        f"({f(ev['repair_success']['share'])}) |",
        "",
        "| Stufe | Versuche | Erfolge |",
        "|---|---:|---:|",
    ]
    for step, row in ev["repair_steps"].items():
        lines.append(f"| {step} | {row['versuche']} | {row['erfolge']} |")
    lines += [
        "",
        "Stufe 3 Fussnote, Stufe 5 Methoden/Unterschrift, Stufe 7 satzinterne Paarung.",
        "",
        ev["note"],
        "",
    ]
    return "\n".join(lines)


def cmd_evidence(args: argparse.Namespace) -> int:
    assert_holdout_clearance(args.split, args.holdout_freigabe)
    records = load_jsonl(args.records)
    chosen = _select(records, args.split, args.limit)
    if not chosen:
        print(f"keine Records im Split {args.split!r}", file=sys.stderr)
        return 2

    started = time.monotonic()
    documents: Dict[str, Any] = {}
    assignments_by_record: Dict[str, Any] = {}
    verdicts_by_record: Dict[str, Any] = {}
    serialized: List[Dict[str, Any]] = []

    for record in chosen:
        document_meta = record.get("document") or {}
        document_id = str(document_meta.get("id") or "")
        relative = str(document_meta.get("path") or "")
        if document_id not in documents:
            path = Path(relative)
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            documents[document_id] = build_document(text, document_id, path=relative)
        document = documents[document_id]
        record_id = str(record.get("record_id") or "")
        merged = _candidates_for(document, record, document_id)
        assignments = bind_candidates(document, record, merged.candidates)
        repaired, verdicts = repair(document, record, merged.candidates, assignments)
        assignments_by_record[record_id] = repaired
        verdicts_by_record[record_id] = verdicts

        counts: Dict[str, int] = {}
        for assignment in repaired:
            counts[assignment.status] = counts.get(assignment.status, 0) + 1
        repaired_count = sum(
            1 for before, after in zip(assignments, repaired)
            if before.status != "resolved" and after.status == "resolved"
        )
        samples: List[Dict[str, Any]] = []
        for before, after, verdict in zip(assignments, repaired, verdicts):
            if before.status == "resolved" or after.status != "resolved":
                continue
            samples.append({
                "assignment": after.to_dict(),
                "verdict": verdict.to_dict(),
            })
            if len(samples) >= args.samples:
                break
        entry: Dict[str, Any] = {
            "record_id": record_id,
            "document_id": document_id,
            "counts": {**counts, "repariert": repaired_count},
            "samples": samples,
        }
        if args.dump == "full":
            entry["assignments"] = [item.to_dict() for item in repaired]
            entry["verdicts"] = [item.to_dict() for item in verdicts]
        serialized.append(entry)

    metrics = {
        "semantics": semantic_metrics(chosen, assignments_by_record),
        "evidence": evidence_metrics(chosen, assignments_by_record, verdicts_by_record),
    }
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records_file": str(args.records),
        "split": args.split,
        "records": len(chosen),
        "documents": len(documents),
        "schema": "v4-evidence/1",
        "config": {"dump": args.dump, "samples": args.samples},
        "metrics": metrics,
        "timing": {"seconds": round(time.monotonic() - started, 2)},
        "runs": serialized,
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "evidence.json"
    md_path = out_dir / "evidence.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_evidence_markdown(payload), encoding="utf-8")
    print(json.dumps({
        "records": len(chosen),
        "gold_cells": metrics["semantics"]["gold_cells"],
        "key_recall": metrics["semantics"]["key_recall"],
        "key_recall_ambiguous": metrics["semantics"]["key_recall_ambiguous"],
        "precision": metrics["semantics"]["precision"],
        "evidence_accuracy": metrics["evidence"]["evidence_accuracy"],
        "by_class": metrics["evidence"]["by_class"],
        "repair_success": metrics["evidence"]["repair_success"],
        "repair_steps": metrics["evidence"]["repair_steps"],
        "seconds": payload["timing"]["seconds"],
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {json_path}\n            {md_path}")
    return 0


def _resolution_markdown(payload: Dict[str, Any]) -> str:
    def f(value: Any) -> str:
        return "—" if value is None else f"{value:.4f}".replace(".", ",")

    metrics = payload["metrics"]
    lines = [
        "# Konfliktaufloesung (Stufe 6)",
        "",
        f"Records: {payload['records']} · Dokumente: {payload['documents']} · "
        f"Laufzeit: {payload['timing']['seconds']} s",
        "",
        "## Zellmetrik",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| Goldzellen | {metrics['gold_cells']} |",
        f"| Recall | {f(metrics['recall']['share'])} "
        f"({metrics['recall']['hits']}/{metrics['gold_cells']}) |",
        f"| Precision | {f(metrics['precision']['share'])} "
        f"({metrics['precision']['hits']}/{metrics['precision']['total']}) |",
        f"| entschieden | {metrics['cells'].get('resolved', 0)} |",
        f"| offen (conflicting) | {metrics['cells'].get('conflicting', 0)} |",
        f"| nicht gefunden | {metrics['cells'].get('not_found', 0)} |",
        f"| Konflikte aufgeloest | {metrics['conflicts']['aufgeloest']} |",
        f"| Konflikte offen | {metrics['conflicts']['offen']} |",
        "",
        "## Je Feld",
        "",
        "| Feld | Gold | Recall | entschieden | korrekt |",
        "|---|---:|---:|---:|---:|",
    ]
    for field_name, row in metrics["per_field"].items():
        lines.append(
            f"| {field_name} | {row['gold']} | {row['recall']} | {row['resolved']} | {row['correct']} |"
        )
    lines += [
        "",
        "Regeln: Evidenzklasse vor Unterstuetzung vor Plausibilitaet; "
        "Gleichstand bleibt offen.",
        "",
    ]
    return "\n".join(lines)


def cmd_resolve(args: argparse.Namespace) -> int:
    assert_holdout_clearance(args.split, args.holdout_freigabe)
    records = load_jsonl(args.records)
    chosen = _select(records, args.split, args.limit)
    if not chosen:
        print(f"keine Records im Split {args.split!r}", file=sys.stderr)
        return 2

    started = time.monotonic()
    documents: Dict[str, Any] = {}
    cells_by_record: Dict[str, Any] = {}
    conflicts_by_record: Dict[str, Any] = {}
    serialized: List[Dict[str, Any]] = []
    for record in chosen:
        document_meta = record.get("document") or {}
        document_id = str(document_meta.get("id") or "")
        relative = str(document_meta.get("path") or "")
        if document_id not in documents:
            path = Path(relative)
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            documents[document_id] = build_document(text, document_id, path=relative)
        document = documents[document_id]
        record_id = str(record.get("record_id") or "")
        merged = _candidates_for(document, record, document_id)
        assignments = bind_candidates(document, record, merged.candidates)
        repaired, verdicts = repair(document, record, merged.candidates, assignments)
        cells, conflicts = resolve_record(record, repaired, verdicts)
        cells_by_record[record_id] = cells
        conflicts_by_record[record_id] = conflicts

        samples = [
            conflict.to_dict() for conflict in conflicts if not conflict.resolved
        ][:args.samples]
        entry: Dict[str, Any] = {
            "record_id": record_id,
            "document_id": document_id,
            "cells": {cell.field: cell.to_dict() for cell in cells},
            "conflicts": {"total": len(conflicts), "open": len(samples)},
            "samples": samples,
        }
        serialized.append(entry)

    metrics = resolution_metrics(chosen, cells_by_record, conflicts_by_record)
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records_file": str(args.records),
        "split": args.split,
        "records": len(chosen),
        "documents": len(documents),
        "schema": "v4-resolution/1",
        "metrics": metrics,
        "timing": {"seconds": round(time.monotonic() - started, 2)},
        "runs": serialized,
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "resolution.json"
    md_path = out_dir / "resolution.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_resolution_markdown(payload), encoding="utf-8")
    print(json.dumps({
        "records": len(chosen),
        "gold_cells": metrics["gold_cells"],
        "recall": metrics["recall"],
        "precision": metrics["precision"],
        "cells": metrics["cells"],
        "conflicts": metrics["conflicts"],
        "seconds": payload["timing"]["seconds"],
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {json_path}\n            {md_path}")
    return 0


def cmd_candidates(args: argparse.Namespace) -> int:
    assert_holdout_clearance(args.split, args.holdout_freigabe)
    records = load_jsonl(args.records)
    chosen = _select(records, args.split, args.limit)
    if not chosen:
        print(f"keine Records im Split {args.split!r}", file=sys.stderr)
        return 2

    started = time.monotonic()
    documents: Dict[str, Any] = {}
    candidates_by_record: Dict[str, Any] = {}
    serialized: List[Dict[str, Any]] = []
    totals = {"candidates": 0, "merged": 0, "ambiguous": 0, "cells": 0, "covered_cells": 0,
              "prose": 0, "covered_prose": 0, "endpoints": 0}

    for record in chosen:
        document_meta = record.get("document") or {}
        document_id = str(document_meta.get("id") or "")
        relative = str(document_meta.get("path") or "")
        if document_id not in documents:
            path = Path(relative)
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            documents[document_id] = build_document(text, document_id, path=relative)
        document = documents[document_id]
        record_id = str(record.get("record_id") or "")
        factory = CandidateFactory(document_id, record_id)
        paths = {
            "table": generate_table(document, record, factory),
            "prose": generate_prose(document, record, factory),
            "endpoint": generate_endpoint(document, record, factory),
        }
        merged = merge_paths(paths)
        report = audit(document, merged.candidates)
        candidates_by_record[record_id] = merged.candidates

        totals["candidates"] += len(merged.candidates)
        totals["merged"] += merged.merged
        totals["ambiguous"] += merged.ambiguous_sources
        audit_data = report.to_dict()
        totals["cells"] += report.numeric_cells
        totals["covered_cells"] += report.covered_cells
        totals["prose"] += report.numeric_prose_sections
        totals["covered_prose"] += report.covered_prose_sections
        totals["endpoints"] += sum(report.endpoint_coverage.values())

        entry: Dict[str, Any] = {
            "record_id": record_id,
            "document_id": document_id,
            "counts": merged.to_dict(),
            "audit": audit_data,
        }
        if args.dump == "full":
            entry["candidates"] = [candidate.to_dict() for candidate in merged.candidates]
        else:
            samples: List[Dict[str, Any]] = []
            for path in PATHS:
                taken = 0
                for candidate in merged.candidates:
                    if candidate.generation_path != path:
                        continue
                    samples.append(candidate.to_dict())
                    taken += 1
                    if taken >= args.samples:
                        break
            entry["samples"] = samples
        serialized.append(entry)

    metrics = candidate_recall(chosen, candidates_by_record)
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records_file": str(args.records),
        "split": args.split,
        "records": len(chosen),
        "documents": len(documents),
        "config": {"paths": list(PATHS), "dump": args.dump, "samples": args.samples},
        "paths": metrics["per_path"],
        "metrics": metrics,
        "volume": {
            **totals,
            "cell_coverage": round(totals["covered_cells"] / totals["cells"], 4)
            if totals["cells"] else None,
            "prose_coverage": round(totals["covered_prose"] / totals["prose"], 4)
            if totals["prose"] else None,
            "endpoint_slots": totals["endpoints"],
        },
        "timing": {"seconds": round(time.monotonic() - started, 2)},
        "runs": serialized,
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "candidates.json"
    md_path = out_dir / "candidates.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_candidates_markdown(payload), encoding="utf-8")
    print(json.dumps({
        "records": len(chosen),
        "candidates": totals["candidates"],
        "value_recall": metrics["value_recall"],
        "kind_recall": metrics["kind_recall"],
        "key_recall": metrics["key_recall"],
        "per_path": {
            path: row["key_recall"] for path, row in metrics["per_path"].items()
        },
        "seconds": payload["timing"]["seconds"],
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {json_path}\n            {md_path}")
    return 0


def _candidates_markdown(payload: Dict[str, Any]) -> str:
    def f(value: Any) -> str:
        return "—" if value is None else f"{value:.4f}".replace(".", ",")

    metrics = payload["metrics"]
    volume = payload["volume"]
    lines = [
        "# Kandidaten (Phase 3)",
        "",
        f"Records: {payload['records']} · Dokumente: {payload['documents']} · "
        f"Kandidaten: {volume['candidates']} · Laufzeit: {payload['timing']['seconds']} s",
        "",
        "## Candidate Recall",
        "",
        "| Umfang | Wert-Recall | Arten-Recall | Key-Recall |",
        "|---|---:|---:|---:|",
        f"| Vereinigung | {f(metrics['value_recall']['share'])} "
        f"({metrics['value_recall']['hits']}/{metrics['value_recall']['gold']}) | "
        f"{f(metrics['kind_recall']['share'])} | {f(metrics['key_recall']['share'])} "
        f"({metrics['key_recall']['hits']}/{metrics['key_recall']['gold']}) |",
    ]
    for path in PATHS:
        row = metrics["per_path"][path]
        lines.append(
            f"| {path} allein | {f(row['value_recall']['share'])} | "
            f"{f(row['kind_recall']['share'])} | {f(row['key_recall']['share'])} |"
        )
    lines += [
        "",
        f"Nur von genau einem Pfad gedeckt: {metrics['covered_by_exactly_one_path']} · "
        f"von keinem Pfad gedeckt: {metrics['covered_by_no_path']}",
        "",
        "## Abdeckung und Vereinigung",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| numerische Zellen | {volume['cells']} |",
        f"| davon mit Kandidat | {volume['covered_cells']} ({f(volume['cell_coverage'])}) |",
        f"| numerische Prosaabschnitte | {volume['prose']} |",
        f"| davon mit Kandidat | {volume['covered_prose']} ({f(volume['prose_coverage'])}) |",
        f"| Feld-Slots mit Hypothese | {volume['endpoint_slots']} von {payload['records'] * 8} |",
        f"| exakte Dubletten zusammengefuehrt | {volume['merged']} |",
        f"| Stellen mit mehreren Kandidaten | {volume['ambiguous']} |",
        "",
        "## Pfade",
        "",
        "- `table`: jede numerische Zelle strukturell, mit Kopfpfad, Zeilenschild, Fussnoten.",
        "- `prose`: Zahlen aus Prosa (Tabellenblock maskiert), satzweise typisiert.",
        "- `endpoint`: je Zielfeld passende Spalten vollstaendig, kein Top-k.",
        "- `audit`: keine Kandidaten; zaehlt numerische Stellen ohne Abdeckung.",
        "",
        "Wert-Recall: Kandidat mit dem Goldwert. Arten-Recall: zusaetzlich passt die",
        "Groessenart. Key-Recall: zusaetzlich Feld und Arm - das ist die Bindungsarbeit",
        "der Phase 4, nicht der Phase 3.",
        "",
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Harness v4 (Struktur und Retrieval)")
    sub = parser.add_subparsers(dest="command", required=True)

    inspect = sub.add_parser("inspect", help="Dokumentmodell bauen und pruefen")
    inspect.add_argument("--document", required=True)
    inspect.add_argument("--id", default="")
    inspect.add_argument("--parser", choices=("markdown", "jats"), default="markdown")
    inspect.add_argument("--out", default=None)
    inspect.set_defaults(func=cmd_inspect)

    retrieve = sub.add_parser("retrieve", help="fuenf Kanaele plus Recall-Audit")
    retrieve.add_argument("--records", required=True)
    retrieve.add_argument("--split", choices=("dev", "validation", "holdout", "all"), default="dev")
    retrieve.add_argument("--limit", type=int, default=40)
    retrieve.add_argument("--per-channel", type=int, default=30)
    retrieve.add_argument("--out", required=True)
    retrieve.add_argument(
        "--holdout-freigabe", action="store_true",
        help="Holdout ausdruecklich freigeben (Messsplit)",
    )
    retrieve.set_defaults(func=cmd_retrieve)

    candidates = sub.add_parser("candidates", help="vier Pfade, Vereinigung, Candidate Recall")
    candidates.add_argument("--records", required=True)
    candidates.add_argument("--split", choices=("dev", "validation", "holdout", "all"), default="dev")
    candidates.add_argument("--limit", type=int, default=40)
    candidates.add_argument("--out", required=True)
    candidates.add_argument("--dump", choices=("summary", "full"), default="summary")
    candidates.add_argument("--samples", type=int, default=3)
    candidates.add_argument(
        "--holdout-freigabe", action="store_true",
        help="Holdout ausdruecklich freigeben (Messsplit)",
    )
    candidates.set_defaults(func=cmd_candidates)

    semantics = sub.add_parser("semantics", help="Kandidaten semantisch binden")
    semantics.add_argument("--records", required=True)
    semantics.add_argument("--split", choices=("dev", "validation", "holdout", "all"), default="dev")
    semantics.add_argument("--limit", type=int, default=40)
    semantics.add_argument("--out", required=True)
    semantics.add_argument("--dump", choices=("summary", "full"), default="summary")
    semantics.add_argument("--samples", type=int, default=3)
    semantics.add_argument(
        "--holdout-freigabe", action="store_true",
        help="Holdout ausdruecklich freigeben (Messsplit)",
    )
    semantics.set_defaults(func=cmd_semantics)

    evidence = sub.add_parser("evidence", help="Arm-Evidenz reparieren und belegen")
    evidence.add_argument("--records", required=True)
    evidence.add_argument("--split", choices=("dev", "validation", "holdout", "all"), default="dev")
    evidence.add_argument("--limit", type=int, default=40)
    evidence.add_argument("--out", required=True)
    evidence.add_argument("--dump", choices=("summary", "full"), default="summary")
    evidence.add_argument("--samples", type=int, default=3)
    evidence.add_argument(
        "--holdout-freigabe", action="store_true",
        help="Holdout ausdruecklich freigeben (Messsplit)",
    )
    evidence.set_defaults(func=cmd_evidence)

    resolve = sub.add_parser("resolve", help="Konflikte belegen und eine Zelle je Feld waehlen")
    resolve.add_argument("--records", required=True)
    resolve.add_argument("--split", choices=("dev", "validation", "holdout", "all"), default="dev")
    resolve.add_argument("--limit", type=int, default=40)
    resolve.add_argument("--out", required=True)
    resolve.add_argument("--samples", type=int, default=3)
    resolve.add_argument(
        "--holdout-freigabe", action="store_true",
        help="Holdout ausdruecklich freigeben (Messsplit)",
    )
    resolve.set_defaults(func=cmd_resolve)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except HoldoutViolation as exc:
        print(f"Holdout-Sperre: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
