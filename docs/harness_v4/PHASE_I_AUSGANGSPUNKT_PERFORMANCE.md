# Phase I – Technischer Ausgangspunkt (Performance-Modus)

Stand: 23.11.2026 · HEAD `7ef137c` · Keine Modellaufrufe, keine Gold-/Matching-/Metrikveraenderung, keine geschuetzten Dateien.

## 1. Git-Stand

- Lokale Kette seit Auftrag: `c87bab3`, `86d1ab8`, `3644578`, `fd03fcf`, `4d5ea34`, `dc24b09`, `5273563`, `1f6c5ad`, `9e5a977`, `3e547ea`, `7ef137c`.
- Remote `origin/master` = `83fbfe1` (Public-Export, 9 Dateien). Kein gemeinsamer Vorfahr im vorliegenden Klon, Zaehlung 885/1. Kein Push, kein Force-Push, kein History-Rewrite.
- Arbeitskopie enthaelt geaenderte Bench-/Review-Reste ausserhalb Harness, keine Harness-Aenderung in Arbeit.
- Eingefrorene Arbeitsbasis fuer diesen Auftrag: HEAD `7ef137c`.

## 2. Pipeline (B6-Stand, unveraendert)

Aktiver Stand: B6 mit n/N-Arm aus Caption/Kopfzeile.

- Phase 1 Dokumentmodell: `research_agent/harness_v4/document/` (`build_document`, Zeilen-/Segment-IDs, Tabellen-, Prosa-Struktur).
- Phase 2 Retrieval: `research_agent/harness_v4/retrieval/` (5 Kanaele, `DocumentRetrievalIndex`, `retrieve_record`, Lexikon `LEXICON_VERSION`).
- Phase 3 Kandidaten: `research_agent/harness_v4/candidates/` (`generate_table`, `generate_prose`, `generate_endpoint`, `merge_paths`; Pfade `table/prose/endpoint`, `union.PATHS`).
- Phase 4 Semantik: `research_agent/harness_v4/semantics/binder.py` (`bind_candidates`, `_arm`, `_statistic`, `_n_over_n_arm`, `_build_arm_aliases`, `_texts` aus Kopf/Zeile/Satz/Abschnitt/Caption).
- Phase 5 Evidenz: `research_agent/harness_v4/evidence/` (`repair`, `evidence_metrics`, Klassen E1/E2/E3, Stufen 3/5/7).
- Phase 6 Resolution: `research_agent/harness_v4/resolution/resolve.py` (`resolve_record`, Regel Evidenzklasse vor Unterstuetzung vor Plausibilitaet, Gleichstand bleibt offen).
- CLI: `research_agent/harness_v4/cli.py` (`evidence`, `resolve`, `semantics`, `candidates`, `retrieve`, `inspect`; Splits dev/validation/holdout/all mit Holdout-Sperre).
- Kernbausteine (`orchestrator.py` u.a.) unangetastet; Aenderungen nur via `research_agent/patches/` plus `scripts/pruefe_report_patch.py`, kein Quellcode im Repo-Bericht.

## 3. Evaluationsdaten und Goldstandard (unveraendert)

- Dev-Split: 379 Records, 67 Dokumente, 1.471 Goldzellen.
- Matching: Feld inklusive Arm plus Wert, Toleranz 1e-6 (`research_agent/harness_v3/evaluation.py`, `TOLERANCE`, `score_cells`, `merge_predictions`).
- Goldquelle: `yun_llm_meta_analysis/evaluation/data/annotated_rct_dataset.json` (Version in `stufe0_experiment_config_v1.json` dokumentiert).
- B6-Artefakte: `data/harness_v4/phaseB_b6g_dev379/` (`evidence.json`, `resolution.json`), Diagnose `data/harness_v4/phaseA_diagnose_b6g/` (`fehlermatrix.jsonl`, `zusammenfassung.json`), Erstursachen `data/harness_v4/phaseB_erstursache_vergleich/` (`erstursachen.jsonl`, `zusammenfassung.json`, `bericht.md`).
- Referenz-Skript Erstursachen: `scripts/v4_phaseB_erstursache_vergleich.py`, reproduzierbar ohne Netz.

## 4. Historische Vergleichsstaende

- V2: `predictions_nachzug_20261122.jsonl` (Modellpfad, Prompt `v2_timepoint_cb` / `v6_percell_timepoint`, 32k).
- V3: `model_run_dev40b_20261122/answers.jsonl` (SYSTEM_PROMPT + `build_messages`, 2k, alle Pruefungen an).
- B6: v4-Kette ohne Modellpfad, Stand B6g.
- Dev-40-Slice (132 Goldzellen): V2 75/33/57 F1 0,6250; V3 55/3/77 F1 0,5789; B6 10/6/122 F1 0,1351.
- 25er-Slice (76 Goldzellen): V2 F1 0,7534; V3 F1 0,7717; neu F1 0,7597. Genau ein Lauf, Budget verbraucht, keine weiteren Laeufe auf diesen Records.
- B6 Dev 379: Key-Recall 0,3487 (513/1.471), Zell-Recall 0,0999 (147/1.471), Zell-Precision 0,5385 (147/273).

## 5. Fehleranalysen auffindbar

- `docs/harness_v4/PHASE_A_BESTANDSAUFNAHME.md`, `PHASE_A_DIAGNOSE.md`
- `docs/harness_v4/PHASE_B_ZEILENBINDUNG.md`
- `docs/harness_v4/FEHLERKETTENANALYSE.md` (958 ohne Schluessel: 100 Quelle, 39 Kandidat, 819 Bindung)
- `docs/harness_v4/ERSTURSACHE_UND_SYSTEMVERGLEICH.md` (8 Erstursachen der 819)
- `docs/harness_v4/PROJEKTSTAND.md`, `NEGATIVBEFUND_25ER_MODELLVERSUCH.md`, `FORENSISCHE_ABSCHLUSSPRUEFUNG.md`, `OPEN_ISSUES.md`

## 6. Reproduktion des Ausgangspunkts (ohne Netz)

```bash
git log --oneline -12
git rev-parse HEAD
git status --short
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli evidence --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl --split dev --limit 0 --out data/harness_v4/phaseB_b6g_dev379
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli resolve --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl --split dev --limit 0 --out data/harness_v4/phaseB_b6g_dev379
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_erstursache_vergleich.py
pytest research_agent/tests/test_harness_v4_*.py research_agent/tests/test_harness_v3_*.py -q
python scripts/pruefe_report_patch.py
```

## 7. Abgrenzung

- Git-Divergenz und V4-Architektur-No-Go werden nicht erneut untersucht.
- Eingriff nur, wenn sie ein konkretes Phase-III-Experiment blockieren.
- Naechster Schritt: Phase II Klassifikation mit Pipeline-Zuordnung und Priorisierung.
