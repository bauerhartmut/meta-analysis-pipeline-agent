"""Kommandozeile fuer Harness v3.

    python -m research_agent.harness_v3.cli audit   --records <jsonl>
    python -m research_agent.harness_v3.cli benchmark --records <jsonl> \\
        --predictions <jsonl> [--variants A B] [--out DIR]
    python -m research_agent.harness_v3.cli pipeline --records <jsonl> \\
        [--limit N] [--rules off|hard|all] [--out DIR] [--checkpoint FILE]
    python -m research_agent.harness_v3.cli splits  --records <jsonl>
    python -m research_agent.harness_v3.cli rules
    python -m research_agent.harness_v3.cli model-run  --records <jsonl> \\
        --out DIR [--model gwdg/glm-5.3] [--split dev] [--limit 40]
    python -m research_agent.harness_v3.cli model-eval --records <jsonl> \\
        --answers DIR/answers.jsonl --out DIR [--split dev]

``model-run`` ist der **einzige** Pfad mit Netz- und Modellaufruf; er ist eine
explizite Freigabeentscheidung (Kosten, Rate-Limit). Alle anderen Unterkommandos
arbeiten auf vorhandenen Dateien. ``pipeline`` ruft kein Modell, solange kein
Extraktor uebergeben wird (in dieser CLI keiner).

Der Holdout ist der Messsplit: ``--split holdout`` (und ``all``, das ihn
enthaelt) verlangt ``--holdout-freigabe``. Ohne diese Freigabe bricht der Lauf
mit ``Holdout-Sperre`` ab, statt versehentlich gegen die Messung zu entwickeln.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence

from .checkpoint import Checkpoint, write_results
from .evaluation import (
    HoldoutViolation,
    SelftestFailure,
    aggregate_metrics,
    assert_holdout_clearance,
    document_split,
    load_jsonl,
    merge_predictions,
    rule_sweep,
    selftest,
    split_report,
)
from .goldgaps import classify_missing
from .ingestion import duplicate_report, ingest
from .model_run import (
    DEFAULT_MODEL,
    DEFAULT_REASONING_EFFORT,
    MAX_ANSWER_TOKENS,
    evaluate_answers,
    load_answers,
    render_markdown,
    run_answers,
    select_records,
)
from .pipeline import pipeline_summary, run_pipeline
from .rules import RuleSet, rule_catalog


def _stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _write_json(path: Path, payload: Dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    target = path
    if target.exists():
        target = path.with_name(f"{path.stem}-{_stamp()}{path.suffix}")
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def _benchmark_markdown(data: Dict[str, Any]) -> str:
    lines: List[str] = ["# Harness v3 — Benchmark", ""]
    lines.append(f"Erzeugt: {datetime.now():%Y-%m-%d %H:%M} · Selbsttest: "
                 f"{'bestanden' if data.get('selftest', {}).get('ok') else 'nicht gelaufen'}")
    lines.append("")
    if data.get("table"):
        lines.append("| Variante | Umfang | TP | FP | FN | Precision | Recall | F1 |")
        lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
        for row in data["table"]:
            def f(value):
                return "—" if value is None else f"{value:.4f}"
            lines.append(
                f"| {row['variant']} | {row['scope']} | {row['tp']} | {row['fp']} | "
                f"{row['fn']} | {f(row['precision'])} | {f(row['recall'])} | {f(row['f1'])} |"
            )
        lines.append("")
    for result in data.get("variants", []):
        if result.get("status") == "requires_run":
            lines.append(
                f"- **{result['variant']}** ({result['description']}): nicht offline "
                f"messbar — {result['requires']}. Keine Zahl ausgewiesen."
            )
        if result.get("filter"):
            flt = result["filter"]
            lines.append(
                f"- Filter {result['variant']}: Treffer TP {flt['hits'].get('tp', 0)} / "
                f"FP {flt['hits'].get('fp', 0)} · Regeln {', '.join(flt['rule_set'])}"
            )
    lines.append("")
    evidence = data.get("evidence") or {}
    if evidence:
        lines.append("## Evidenz und Kosten")
        lines.append("")
        lines.append(f"- Evidenzabdeckung: {evidence.get('evidence_coverage')} "
                     f"({evidence.get('reason') or 'je Zelle erfasst'})")
        cost = data.get("cost") or {}
        lines.append(f"- Antwort-Tokens je Record: {cost.get('tokens_per_record')} · "
                     f"Sekunden je Record: {cost.get('seconds_per_record')}")
        lines.append("")
    errors = data.get("errors") or {}
    if errors.get("clusters"):
        lines.append("## FP nach Fehlerklasse")
        lines.append("")
        lines.append("| Klasse | Anzahl | Anteil |")
        lines.append("|---|---:|---:|")
        for cluster in errors["clusters"]:
            lines.append(f"| {cluster['error_class']} | {cluster['count']} | {cluster['share']:.4f} |")
        lines.append("")
    return "\n".join(lines)


def cmd_audit(args: argparse.Namespace) -> int:
    records = load_jsonl(args.records)
    documents, notes = ingest(records, repo_root=args.repo_root)
    split = document_split(records)
    payload = {
        "records": len(records),
        "documents": duplicate_report(documents),
        "notes": notes,
        "splits": split_report(records, split),
        "rules": rule_catalog(),
    }
    out = _write_json(Path(args.out or f"data/harness_v3/audit-{_stamp()}.json"), payload)
    print(json.dumps({k: payload[k] for k in ("records", "documents")},
                     ensure_ascii=False, indent=2))
    print(f"geschrieben: {out}")
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    records = load_jsonl(args.records)
    rows = load_jsonl(args.predictions)
    predictions = merge_predictions(rows)
    payload: Dict[str, Any] = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records_file": str(args.records),
        "predictions_file": str(args.predictions),
        "merged_rows": len(predictions),
        "raw_rows": len(rows),
    }
    if not args.skip_selftest:
        try:
            payload["selftest"] = selftest(records, predictions)
        except SelftestFailure as failure:
            print(f"ABBRUCH: {failure}", file=sys.stderr)
            return 2
    payload.update(
        aggregate_metrics(
            records, predictions, repo_root=args.repo_root, variants=args.variants
        )
    )
    if args.gaps:
        payload["gold_gaps"] = classify_missing(records, predictions, repo_root=args.repo_root)
    out_dir = Path(args.out or f"data/harness_v3/benchmark-{_stamp()}")
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = _write_json(out_dir / "benchmark.json", payload)
    md_path = out_dir / "benchmark.md"
    md_path.write_text(_benchmark_markdown(payload), encoding="utf-8")
    for row in payload.get("table", []):
        print(f"{row['variant']} {row['scope']}: TP {row['tp']} FP {row['fp']} "
              f"FN {row['fn']} F1 {row['f1']}")
    print(f"geschrieben: {json_path}\n            {md_path}")
    return 0


def _rule_set(name: str) -> RuleSet:
    if name == "hard":
        return RuleSet.hard()
    if name == "all":
        return RuleSet.all()
    return RuleSet.inactive()


def cmd_pipeline(args: argparse.Namespace) -> int:
    records = load_jsonl(args.records)
    rule_set = _rule_set(args.rules)
    checkpoint = None
    if args.checkpoint:
        checkpoint = Checkpoint(
            path=Path(args.checkpoint),
            config={
                "version": "harness-v3/1",
                "rules": sorted(rule_set.enabled),
                "extractor": "null",
                "prompt": "keine",
            },
            overwrite=args.overwrite,
        )
        records = checkpoint.pending(records)
    results = run_pipeline(
        records, repo_root=args.repo_root, rule_set=rule_set, limit=args.limit,
        progress=lambda r: print(f"{r.record_id}: {r.state} ({len(r.cells)} Zellen)", flush=True)
        if args.verbose else None,
    )
    payload = [result.to_dict() for result in results]
    summary = pipeline_summary(results)
    out_dir = Path(args.out or f"data/harness_v3/pipeline-{_stamp()}")
    written, summary_path = write_results(payload, out_dir)
    if checkpoint is not None:
        for result in results:
            checkpoint.record(result.record_id, result.to_dict())
        print(json.dumps(checkpoint.stats(), ensure_ascii=False))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"geschrieben: {written}\n            {summary_path}")
    return 0


def cmd_rule_sweep(args: argparse.Namespace) -> int:
    records = load_jsonl(args.records)
    predictions = merge_predictions(load_jsonl(args.predictions))
    rows = rule_sweep(records, predictions, repo_root=args.repo_root)
    payload = {"generated": datetime.now().isoformat(timespec="seconds"), "rows": rows}
    out = _write_json(Path(args.out or f"data/harness_v3/rule-sweep-{_stamp()}.json"), payload)
    print(f"{'Regel':<28} {'TP-Treffer':>10} {'FP-Treffer':>10} {'F1':>9} {'delta':>9}")
    for row in rows:
        f1 = "—" if row["f1"] is None else f"{row['f1']:.4f}"
        print(f"{row['rule']:<28} {row['hits_tp']:>10} {row['hits_fp']:>10} "
              f"{f1:>9} {row['delta_f1']:>+9.4f}")
    print(f"geschrieben: {out}")
    return 0


def _note_holdout(split: str) -> None:
    """Freigabe ist erteilt; der Lauf bleibt eine Messung."""
    if split in ("holdout", "all"):
        print(
            f"Holdout-Freigabe gesetzt: Split {split!r} ist eine Messung, "
            "keine Entwicklungsgrundlage.",
            file=sys.stderr,
        )


def cmd_model_run(args: argparse.Namespace) -> int:
    assert_holdout_clearance(args.split, args.holdout_freigabe)
    _note_holdout(args.split)
    records = load_jsonl(args.records)
    chosen = select_records(records, split=args.split, limit=args.limit)
    if not chosen:
        print(f"keine Records im Split {args.split!r}", file=sys.stderr)
        return 2
    out_dir = Path(args.out)
    answers_path = out_dir / "answers.jsonl"

    def progress(position: int, total: int, row: Dict[str, Any], cells: int) -> None:
        print(
            f"[{position}/{total}] {row['record_id']}: {row['status']} "
            f"zellen={cells} tokens={row['prompt_tokens']}+{row['completion_tokens']} "
            f"{row['elapsed_s']}s",
            flush=True,
        )

    written = run_answers(
        chosen, answers_path,
        repo_root=args.repo_root, model=args.model,
        temperature=args.temperature, max_tokens=args.max_tokens,
        reasoning_effort=args.reasoning_effort,
        resume=not args.fresh, progress=progress,
    )
    meta = {
        "model": args.model,
        "split": args.split,
        "records": len(chosen),
        "neu_geschrieben": len(written),
        "answers": str(answers_path),
        "temperature": args.temperature,
        "max_tokens": args.max_tokens,
        "reasoning_effort": args.reasoning_effort,
        "holdout_freigabe": bool(args.holdout_freigabe),
    }
    meta_path = _write_json(out_dir / "run_meta.json", meta)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"geschrieben: {answers_path}\n            {meta_path}")
    return 0


def cmd_model_eval(args: argparse.Namespace) -> int:
    assert_holdout_clearance(args.split, args.holdout_freigabe)
    _note_holdout(args.split)
    records = load_jsonl(args.records)
    if args.split != "all":
        mapping = document_split(records)
        records = [
            record for record in records
            if mapping.get(str((record.get("document") or {}).get("id") or "")) == args.split
        ]
    answers = load_answers(args.answers)
    missing = [r for r in records if str(r.get("record_id") or "") not in answers]
    records = [r for r in records if str(r.get("record_id") or "") in answers]
    if not records:
        print("keine Antworten zu den Records gefunden", file=sys.stderr)
        return 2

    # Fuenf Varianten auf denselben Antworten: alle Pruefungen, je eine ohne
    # Baseline- und ohne Prozentpruefung, nur die Endpunktpruefung, keine. So
    # ist der Beitrag jeder Pruefung isoliert messbar, ohne zweiten Netzlauf.
    variants: List[tuple] = [
        ("E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung)",
         True, True, True, True),
    ]
    if not args.only_endpoint_check:
        variants.append(("E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt)",
                         True, True, True, False))
        variants.append(("E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt)",
                         True, True, False, True))
        variants.append(("E1 nur Endpunktpruefung", True, False, False, False))
        variants.append(("E0 ohne Pruefungen", False, False, False, False))
    labels: List[str] = [variant[0] for variant in variants]
    payloads = [
        evaluate_answers(
            records, args.answers, repo_root=args.repo_root,
            endpoint_check=endpoint, arm_check=arm, percent_check=percent,
            baseline_check=baseline,
        )
        for _label, endpoint, arm, percent, baseline in variants
    ]
    out_dir = Path(args.out or f"data/harness_v3/model-eval-{_stamp()}")
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records_file": str(args.records),
        "answers_file": str(args.answers),
        "split": args.split,
        "holdout_freigabe": bool(args.holdout_freigabe),
        "records": len(records),
        "ohne_antwort": len(missing),
        "variants": [
            {"label": label, **payload}
            for label, payload in zip(labels, payloads)
        ],
    }
    json_path = _write_json(out_dir / "eval.json", payload)
    md_path = out_dir / "eval.md"
    md_path.write_text(render_markdown(labels, payloads, split=args.split), encoding="utf-8")
    for label, result in zip(labels, payloads):
        block = result["metrics"]["end_to_end"]
        print(
            f"{label}: TP {block['tp']} FP {block['fp']} FN {block['fn']} "
            f"F1 {block['f1']} Evidenz {result['coverage']['evidence_coverage']} "
            f"Arm verworfen {result['arm']['rejected_cells']} "
            f"Prozent verworfen {result['percent']['rejected_cells']} "
            f"Baseline verworfen {result['baseline']['rejected_cells']} "
            f"Endpunkt verworfen {result['endpoint']['rejected_cells']}"
        )
    print(f"geschrieben: {json_path}\n            {md_path}")
    return 0


def cmd_splits(args: argparse.Namespace) -> int:
    records = load_jsonl(args.records)
    split = document_split(records)
    print(json.dumps(split_report(records, split), ensure_ascii=False, indent=2))
    return 0


def cmd_rules(_args: argparse.Namespace) -> int:
    for rule in rule_catalog():
        print(f"{rule['rule_id']}  {rule['severity']:<10} {rule['description']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Harness v3 (offline, evidenzgebunden)")
    parser.add_argument("--repo-root", default=".")
    sub = parser.add_subparsers(dest="command", required=True)

    audit = sub.add_parser("audit", help="Ingestion, Dubletten, Splits, Regelkatalog")
    audit.add_argument("--records", required=True)
    audit.add_argument("--out", default=None)
    audit.set_defaults(func=cmd_audit)

    bench = sub.add_parser("benchmark", help="Varianten auf vorhandenen Predictions messen")
    bench.add_argument("--records", required=True)
    bench.add_argument("--predictions", required=True)
    bench.add_argument("--variants", nargs="+", default=["A", "B"])
    bench.add_argument("--out", default=None)
    bench.add_argument("--gaps", action="store_true", help="Goldluecken mitklassifizieren")
    bench.add_argument("--skip-selftest", action="store_true")
    bench.set_defaults(func=cmd_benchmark)

    pipe = sub.add_parser("pipeline", help="v3-Pipeline ohne Modellaufruf")
    pipe.add_argument("--records", required=True)
    pipe.add_argument("--limit", type=int, default=None)
    pipe.add_argument("--rules", choices=("off", "hard", "all"), default="off")
    pipe.add_argument("--out", default=None)
    pipe.add_argument("--checkpoint", default=None)
    pipe.add_argument("--overwrite", action="store_true")
    pipe.add_argument("--verbose", action="store_true")
    pipe.set_defaults(func=cmd_pipeline)

    sweep = sub.add_parser("rule-sweep", help="jede Regel einzeln messen (TP/FP-Kosten)")
    sweep.add_argument("--records", required=True)
    sweep.add_argument("--predictions", required=True)
    sweep.add_argument("--out", default=None)
    sweep.set_defaults(func=cmd_rule_sweep)

    model_run = sub.add_parser("model-run", help="Modelllauf je Record (Netz, Kosten)")
    model_run.add_argument("--records", required=True)
    model_run.add_argument("--out", required=True)
    model_run.add_argument("--model", default=DEFAULT_MODEL)
    model_run.add_argument(
        "--split", choices=("dev", "validation", "holdout", "all"), default="dev"
    )
    model_run.add_argument(
        "--holdout-freigabe", action="store_true",
        help="Holdout ausdruecklich freigeben (Messsplit, keine Entwicklungsgrundlage)",
    )
    model_run.add_argument("--limit", type=int, default=40)
    model_run.add_argument("--temperature", type=float, default=0.0)
    model_run.add_argument("--max-tokens", type=int, default=MAX_ANSWER_TOKENS)
    model_run.add_argument(
        "--reasoning-effort", default=DEFAULT_REASONING_EFFORT,
        choices=("low", "medium", "high", "none"),
        help="GLM 5.3 denkt bei 'none' weiter, bis der Deckel erreicht ist (gemessen)",
    )
    model_run.add_argument("--fresh", action="store_true", help="vorhandene Antworten ignorieren")
    model_run.set_defaults(func=cmd_model_run)

    model_eval = sub.add_parser("model-eval", help="gespeicherte Antworten durch v3 messen")
    model_eval.add_argument("--records", required=True)
    model_eval.add_argument("--answers", required=True)
    model_eval.add_argument("--out", default=None)
    model_eval.add_argument(
        "--split", choices=("dev", "validation", "holdout", "all"), default="dev"
    )
    model_eval.add_argument(
        "--holdout-freigabe", action="store_true",
        help="Holdout ausdruecklich freigeben (Messsplit, keine Entwicklungsgrundlage)",
    )
    model_eval.add_argument("--only-endpoint-check", action="store_true")
    model_eval.set_defaults(func=cmd_model_eval)

    splits = sub.add_parser("splits", help="Dev/Validation/Holdout auf Dokumentebene")
    splits.add_argument("--records", required=True)
    splits.set_defaults(func=cmd_splits)

    rules = sub.add_parser("rules", help="Regelkatalog")
    rules.set_defaults(func=cmd_rules)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except HoldoutViolation as exc:
        print(f"Holdout-Sperre: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
