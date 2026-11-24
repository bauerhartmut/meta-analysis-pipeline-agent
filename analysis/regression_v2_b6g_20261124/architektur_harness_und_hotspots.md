# Harness-Architektur und Fehler-Hotspots

Stand: 24.11.2026. Quellen: Code (read-only gelesen), `modular_audit_phase1/01_architektur.md`, `04_potenzialanalyse.md`, `07_priorisierung.md`, `ERGEBNIS.md`, Phase-1b-Ergebnisse (`c2b8cd2`).

## 1. Gesamtbild: zwei Systeme in einem Repo

Das Repository enthält zwei getrennte, aber verbundene Systeme:

1. **Research Agent** (`research_agent/`): autonomer Literaturrecherche-Agent. Sucht Studien, bewertet Evidenz, baut Metaanalysen, schreibt Reports mit Prüfspur. Läuft über `run.py` / `research_agent/main.py` mit Dashboard.
2. **Benchmark-Harness** (`research_agent/harness_v3/`, `research_agent/harness_v4/`, `public_benchmark/`): misst, wie gut Extraktion und Auflösung funktionieren. Der Harness ruft im Standardpfad **kein Modell** — er ist deterministisch, kostenlos und reproduzierbar. Nur die V2-Extraktionsläufe (`run_extended_extraction.py`) rufen das Gateway.

Datenablage: `data/harness_v4/` (Phasen 0–6, Phase-A-Diagnosen, Phase-B-Läufe b1–b6g, Dev379-Resolution), Records unter `public_benchmark/extended_benchmark/records/`, Analysen unter `analysis/regression_v2_b6g_20261124/`.

## 2. Research Agent: Module

| Modul | Aufgabe |
|---|---|
| `main.py` | Einstieg: Logging, InstanceLock (ein Writer je Datenbank, schützt vor geteiltem Rate-Limit), Dashboard-Start |
| `program.py` | Forschungsprogramm statt Frageliste: Dekomposition, Allokation nach Grenznutzen, Stoppregeln; bewusst ohne LLM-Calls |
| `orchestrator.py` | Steuerung der Recherchezyklen (gitignored, geschützt; Änderungen nur via `research_agent/patches/` + `scripts/pruefe_report_patch.py`) |
| `agents/` | Rollen als Prompt-Templates + LLM-Call-Muster (`base.py`, `evidence_scorer.py`) |
| `llm/` | Engine, Token-Zähler (Kosten/Latenz, Cache-Erkennung) |
| `memory/` | Retrieval über gespeichertes Wissen |
| `coverage/` | Fulltext-Beschaffung je DOI (Statuskette DISCOVERED → EXTRAHIERT), lokale Inbox vor Netzversuch |
| `experiments/` | Simulations-Labor: Design → Script → Review → Smoke-Test → Run (Sandbox, ohne Netz/Secrets) → Repair → Audit → Judge |
| `evals/` | `meta_benchmark`, `quality_eval`, `report_eval`, `stat_repro` (Reproduzierbarkeit) |
| `dashboard/` | Web-Dashboard (Server, API-Manifest, Standalone) |
| `dataset.py` | Exportiert Wissensbasis als JSONL (Fine-Tuning) und Q&A-Paare |
| `goldstandard_abgleich.py`, `goldstandard_kappa.py` | Abgleich gegen Goldstandard, Inter-Rater-Kappa |
| `instance_guard.py`, `safety.py` | Ein-Instanz-Schutz, Leitplanken |

## 3. Meta-Schicht: von der Studie zum Pool

`research_agent/meta/` (Auswahl, je Datei eine Stufe):

- `screening.py`, `studies.py`, `designs.py`, `design_gates.py` — Studienauswahl und Design-Erkennung
- `pdf_text.py`, `evidence.py`, `quote_gaps.py` — Textbelege, Zitatlücken
- `baseline_columns.py`, `effect_columns.py`, `targets.py`, `outcome_labels.py` — welche Spalten/Felder wohin gehören
- `arm_level.py`, `arm_text.py`, `arm_change.py` — Interventions- vs. Comparator-Arm
- `rob2_signalling.py`, `grade.py` — Bias-Risiko und Evidenzgrad
- `rve_weights.py`, `pool_gates.py`, `verified_pool.py`, `validation.py` — Gewichtung, Freigabe-Gates, verifizierter Pool
- `benchmark.py` — Goldstandard-Abgleich (Pool-Abweichung mit Toleranzen 0,15/0,30, Studien-k, SE/CI-Quote)
- `extraction.py`, `pooling.py`, `report.py` — **geschützt und gitignored**: Änderungen nur als Prosa-Eintrag in `research_agent/patches/` (Anlass, Ankerpunkt, Wirkung, Prüfung), Sicherung in `local_patches/`, Nachweis per `python scripts/pruefe_report_patch.py` (Exit 0 = wirksam)

## 4. Harness v3: 10-Stufen-Pipeline je Record

`research_agent/harness_v3/pipeline.py` — feste Reihenfolge: Ingestion → Parsing → Evidence Index → Retrieval → Candidate Extraction → Evidence Verification → Semantic Validation → Deterministic Validation → Conflict Resolution → Final Output. Keine Zelle ohne Beleg wird FOUND, nichts wird überschrieben, fehlende Felder bleiben sichtbar.

| Modul | Aufgabe |
|---|---|
| `ingestion.py`, `parsing.py` | Dokument laden (JATS/Markdown), parsen |
| `evidence_index.py`, `graph.py` | Belegstellen-Index, Record-Graph |
| `retrieval.py`, `candidates.py` | Belegstellen suchen, Kandidaten extrahieren |
| `verification.py`, `semantic.py` | Belegprüfung, Design-Erkennung |
| `rules.py` | Regelsatz, deterministische Validierung |
| `conflicts.py`, `arm_swap.py`, `percent_mean.py`, `baseline_row.py` | Konfliktauflösung, Arm-Vertauschung, Prozent-/Mittelwert-Fälle |
| `budgets.py`, `checkpoint.py`, `errors.py`, `goldgaps.py` | Budgets, Checkpoints (Fingerprint-Abbruch statt Vermischung), Fehlerklassen, Goldlücken |
| `evaluation.py`, `endpoints.py`, `model_run.py`, `cli.py` | Scorer (Feld+Arm, TOL 1e-6), Endpunkte, Modelllauf-Anbindung, CLI; `assert_holdout_clearance` schützt den Holdout |

## 5. Harness v4: dokumentenbasierte Phasen

`research_agent/harness_v4/` — Phasen 0 (Inventur) bis 6 (Resolution), auswertbar auf Dev379 und Dev40, Holdout nur mit `--holdout-freigabe`:

- `document/build.py` — Dokumentmodell (Phase 1)
- `retrieval/` — fünf Kanäle (Index, Expansion, Metriken), Recall gegen Gold
- `candidates/` — vier Generierungspfade (Endpoint, Prosa, Tabelle, Audit), Union, Candidate-Recall nur als Diagnose
- `semantics/binder.py` — Bindung Kandidat → Goldfeld
- `evidence/` — Metriken und Reparatur
- `resolution/` — finale Auflösung je Record (`resolve_record`), inkl. Metriken
- `cli.py` — `inspect`, `retrieve`, `candidates`; kein Befehl ruft ein Modell

Ergebnisbasis: `data/harness_v4/phaseB_b6g_dev379/resolution.json` (Dev379), `phaseB_b6_dev379` (B6-Baseline).

## 6. V2-Benchmark-Pipeline: 12 Stationen

`public_benchmark/extended_benchmark/` — der vermessene Produktivpfad (vollständig belegt in `01_architektur.md`):

1. Adapter (`adapters/yun.py`) → 2. Record-Identität (`build_extended_benchmark.py`) → 3. Fulltext (`download_pmc_oa.py`, Limit 45000) → 4. Prompt (`build_prompt`, Zeitpunktzweig, `versions.py`) → 5. Modellauf (`call`, Retry, Fehlerklassen) → 6. Token/Zeit → 7. Parsing (`parse_cells`) → 8. Validierung (nur Warnungen; V2.1-Outcome-Filter als opt-in Streichung) → 9. Speicherung (`predictions.jsonl`) → 10. Evaluation (Scorer Feld+Arm TOL 1e-6) → 11. Diagnose (`analyze_errors.py`, Metriken) → 12. Nachverarbeitung (Simulationen, kein neuer Run).

Deterministisch ist alles außer Station 5. Informationsverlust: 45k-Limit, Tabellen ohne Pipe, JSON-Cap, Greedy-Matching, kein Zeitfeld pro Zelle in V2.

## 7. Wo die meisten Fehler entstehen (Dev379, V2: 1086 TP / 261 FP / 385 FN)

| Rang | Klasse | Umfang | Entstehungsort (Station/Modul) | Stand des Hebels |
|---|---|---|---|---|
| 1 | Stilles Weglassen, keine Ausgabe (FN) | 206: ii 94 (length 56, stop 28, Timeout 10) + iii 112 in 59 Records | Station 5 Modellauf (`call`, finish_reason) + Station 4 Prompt (`build_prompt`) | Phase 1b: length 56+10 größter Einzelhebel → `PRAEGNANZ`-Vorschlag; group_size-Prosa 125 Fälle → `N_EXPLIZIT`-Vorschlag |
| 2 | Other-FP (Gold mit anderem Wert) | 173, darunter Mean 106 | Mix aus Station 3 (Limit/Kontext), 4, 5, 10 (Matching) | Kein deterministischer Filter ohne Gold möglich, neuer Lauf nötig |
| 3 | Zeitpunkt (FN) | 81 + 121 ohne Zeitfeld + 10 V2/V6-Schnittmenge | Station 4 (v2-Zweig kennt kein Zeitfeld) | V6 zeigt +3 TP bei +83 FP → NO-GO |
| 4 | Outcome-FP (Feld nicht gefragt) | 76, davon 18 regelwidrig | Station 8 (`validate_predictions.py`, `validator.py`) | V2.1 Minimalvariante umgesetzt: −18 FP Dev / −26 disjunkt, 0 TP-Verlust |
| 5 | Änderungswert (FN) | 40 + andere N 6 + sonst 41 | Station 4 (post-test-Regel, prompt-sensitiv) | Neuer Lauf nötig |
| 6 | Arm vertauscht | 12 FP + 11 FN | Station 4/5/10 (Kontext, Modell, Matching) | Nur Warnung (CONDITIONAL), keine Auto-Korrektur |
| — | Parser / Retry | +0 gemessen (32 stop-Zeilen, 19 Records) | Station 7 / Station 5 | Kein Hebel, geschlossen |

Kurz gesagt: Fast alle Fehler entstehen in Station 4 (Prompt) und 5 (Modellauf) — also dort, wo neue Modellinformation entsteht. Alles davor (Adapter, Records, Fulltext) und danach (Parsing, Validierung, Evaluation, Diagnose) ist deterministisch und verursacht keine Fehler, sondern misst oder begrenzt sie nur. Die Evaluation (Station 10) ist rein messend; ihre einzige bekannte Unschärfe ist die FP-Basis (261 Hauptteil vs. 268 Teil6 durch 7 goldlose Zellen).

## 8. Offene Punkte

- [ ] Freigabe: `PRAEGNANZ` als ersten V2.2-Challenger mit Flag umsetzen und gaten.
- [ ] Danach: `N_EXPLIZIT` mit FP-Tor evaluieren.
- [ ] Blockiert ohne Freigabe: jeder Modelllauf, jeder Pipeline-Diff.
