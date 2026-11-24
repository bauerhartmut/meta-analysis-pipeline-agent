# Phase 1 – 01 Tatsaechlicher V2-Datenfluss

HEAD `2cdb39b` (Nachfolger von `92d9816` via `89096b6`, `665f573`). Status: nur neue Dateien in `modular_audit_phase1/`, kein Produktionscode geaendert. Offline, read-only, kein Modellaufruf, kein Netz.

## Mermaid (belegt durch Code)

```mermaid
flowchart LR
  RAW[raw_data: yun_llm_meta_analysis, evidence_inference, ebm_nlp] --> AD[adapters: yun.py, common.py]
  AD --> BUILD[build_extended_benchmark.py: records/*.jsonl + manifest.json]
  BUILD --> REC[records: yun699_volltext_v2.jsonl, yun.jsonl, yun_dev.jsonl]
  PMC[pmc-oa-opendata S3] --> DL[download_pmc_oa.py: NXML zu Text+Tabellen]
  DL --> TXT[Artikeltexte: document.path]
  REC --> RUN[run_extended_extraction.py: load_records + waehle_records]
  TXT --> RUN
  RUN --> PROMPT[build_prompt: _kopf + Zeitpunktregel + Schema]
  PROMPT --> CALL[call / _call_once: Gateway, Retry, Token-Zaehler]
  CALL --> RAW2[content: Rohantwort je Record]
  RAW2 --> PARSE[parse_cells + _load_payload: Zellen filtern]
  PARSE --> PRED[runs/<run_id>/predictions.jsonl]
  PRED --> EVAL[evaluate_extended.py / harness_v3/evaluation.py: TP/FP/FN]
  PRED --> VAL[validate_predictions.py + yun_full/validator.py: nur Warnungen]
  EVAL --> ERR[analyze_errors.py: Klassen + Queue]
  EVAL --> META[yun_full/yun_metriken.py: Exact/Partial/Unknown]
  ANNO[annotate_timepoints.py: timepoint.target] --> PROMPT
  CAND[candidate_split.py] --> ERR
  PRE[precheck_gold.py] --> ERR
  JOBS[yun_full/jobs.py + retry_manager + wiederaufnahme + fehlerklassen] --> CALL
```

Deterministisch: alles ausser CALL (Modell, Temperatur, Cache, HTTP). Informationsverlust: Textlimit 45000, Tabellen ohne Pipe,elsius Prosa-Fenster, JSON-Cap, Greedy-Matching. Veraenderung/Filter: nur VAL (keine Korrektur) und analytische Outcome-Simulation (Teil 6, nicht implementiert). Neue Modellinfo entsteht nur in CALL.

## 12 Stationen

| Station | Modul/Funktion | Eingang | Ausgang | Abhaengigkeiten | Fehlerpotenzial | Beobachtbarkeit | Offline-Test | Risiko |
|---|---|---|---|---|---|---|---|---|
| 1 Rohdaten/Adapter | `adapters/yun.py`, `common.py` | annotated_rct_dataset.json, no_attributes_markdown | Records nach schema.json | common-Helfer | Split-Leck, Metadaten-Drift | manifest.json, Hashes | ja | hoch bei Record-Aenderung |
| 2 Record-Identitaet | `build_extended_benchmark.py` REQUIRED-Felder | Adapter-Records | record_id, dataset, task, document, context, gold | Adapter | Duplikat-ID, Split-Mix | ID-Eindeutigkeit, disjunkt-CSV | ja | hoch |
| 3 Fulltext | `download_pmc_oa.py`, document.path | PMCID, Lizenz | Text + Tabellen als JSON | S3, NXML-Parser | Lizenz-Skip, Tabelle ohne Pipe, Limit-Cut | state.jsonl, Fundstellenart | ja | mittel |
| 4 Kontext/Prompt | `build_prompt`, `_kopf`, `bestimme_version`, `versions.py` | Record + Text + target | Prompt-String + Version | annotate_timepoints, versions | falscher Zeitpunktzweig, Arm unklar, _cb-Mix | Prompt-Version, chosen/discarded | nur Lesung ohne Lauf | hoch |
| 5 Modellaufruf | `call`, `_call_once`, jobs, retry_manager, wiederaufnahme, fehlerklassen | Prompt, Modell, Tokenbudget | content, finish_reason, Tokens, elapsed | Gateway, Token-Zaehler | length, kein_json, Timeout, Cache, 429/503 | fehlerklasse, versuche.jsonl | nein | hoch |
| 6 Token/Zeit | `token_zaehler`, elapsed_s, suspected_cache | Gateway-Usage | Kosten, Latenz | call | Cache-Missdeutung, Budget-Cut | pilot_kosten.json | ja (Logs) | niedrig |
| 7 Parsing | `parse_cells`, `_load_payload` | content | cells[] Feld/Arm/Value | FIELDS-Tupel | Codefence, Feld/Arm-Filter, deutsches Komma | parse_error, keine_verwertbaren | ja falls content gespeichert | mittel |
| 8 Validierung | `parse_cells`-Filter, `validator.py`, `validate_predictions.py` | cells | Warnungen, validation.json (korrigiert:false) | Gold nur mit Flag | Ueberwarnung, Regel-Drift | validation.json | ja | niedrig solange nur Warnung |
| 9 Speicherung | `done_keys`, predictions.jsonl | cells + Meta | Zeile je (Record, Modell) | run_dir, jobs.jsonl | Duplikat, Split-Vermischung, Version falsch | run-Steckbrief, Hash | ja | mittel |
| 10 Evaluation | `evaluate_extended.py`, `harness_v3/evaluation.py` TOL 1e-6 Feld+Arm | Records + Predictions | TP/FP/FN, F1, MAE | Scorer, Toleranz | Matching-Artefakt, goldlose Records, Toleranzwahl | metriken.json, eval-JSON | ja | hoch bei Regelwechsel |
| 11 Diagnose | `analyze_errors.py`, yun_metriken, candidate_split, precheck | EVAL + Texte | Klassen, Queues, Reports | EVAL | Muster-Prioritaet, Positionsnaehe | error_cases.csv, teil5-CSV | ja | niedrig |
| 12 Nachverarbeitung | nur analytisch: Teil6-Outcome-Simulation, Teil8-Parser-Simulation | gespeicherte Predictions | Simulations-CSV, kein neuer Run | EVAL-Logik | Doppelzaehlung, Grundgesamtheit-Mix | simulation_*.csv | ja | mittel bis implementiert |

Kopplungen: Zeitpunkt betrifft 4+5+7+10 (Regeltext, Modellwahl, fehlendes Zeitfeld in v2, Scorer ohne Zeit). Arm betrifft 4+5+10 (Kontext, Modell, Matching). Length betrifft 5+7+11 (kein JSON, keine Zellen, FN-Klasse ii). Outcome betrifft 4+8+10 (Feldliste, Regel, FP-Klasse).
