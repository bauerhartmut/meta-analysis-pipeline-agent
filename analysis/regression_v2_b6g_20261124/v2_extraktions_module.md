# V2-Datenextraktion: Module und Aufgaben im Harness

Stand: 24.11.2026. Quelle: `public_benchmark/extended_benchmark/` und `yun_full/`.
V2 bezeichnet die LLM-Extraktionspipeline fuer numerische RCT-Ergebnisse (Yun-Task),
nicht ein Verzeichnis namens harness_v2. Referenz-Promptfamilie: `v2_timepoint`
(Ende der Intervention, kein Baseline, kein Follow-up), spaeter `v6_target_fallback`.

## Grundsaetze

- Ein Record = ein Vergleich (Intervention, Comparator, Outcome, Outcome-Typ) plus Dokument.
- 8 Felder: `intervention_group_size`, `intervention_events`, `intervention_mean`,
  `intervention_standard_deviation`, je einmal mit `comparator_*`.
- JSON-only, keine Erfindung: Fehlt ein Wert, fehlt die Zelle. Kein Rechnen, kein Umrechnen.
- Records, Gold und Predictions bleiben getrennt. Bewertung und Diagnose lesen nur.

## End-to-End-Fluss

1. Rohdaten -> Records -> Volltext -> Prompt -> Modell -> Parsing -> Predictions -> Bewertung -> Diagnose.
2. Jeder Schritt ist ein eigenes Modul, offline nachrechenbar ausser dem Modellaufruf.

## 1. Records und Adapter

- `adapters/common.py`: Helfer fuer alle Adapter. Zahlen parsen, Zellen bauen, Hashes,
  JSONL schreiben. Regel: fehlend bleibt fehlend.
- `adapters/yun.py`: Yun 2024 (699 Records, 120 Artikel) nach `schema.json`.
  Eingefrorener C1-Testsplit (249 Records) ohne Flag ausgeschlossen.
- `adapters/evidence_inference.py`: Evidence Inference 2.0 (Evidenzrichtung plus Beleg).
  Label per Mehrheit, alle Spannen bleiben erhalten. Nicht Teil von V2-numerisch, teilt sich aber Schema und Runner-Prinzip.
- `adapters/ebm_nlp.py`: EBM-NLP (PICO-Spannen). Ebenfalls Nachbaraufgabe, kein V2-Feld.
- `build_extended_benchmark.py`: Baut `records/*.jsonl` plus `manifest.json` (Zaehlungen, Hashes, Lizenzen).
  Veraendert keine Rohdaten, erfindet keine Werte.
- `schema.json`, `predictions_schema.json`: Record- und Vorhersageformat
  (`record_id`, `dataset`, `predicted.cells[]` mit `field`, `arm`, `value`).

## 2. Volltext und Kontext

- `download_pmc_oa.py`: PMC-Open-Access ueber S3-Bucket `pmc-oa-opendata`.
  Lizenzfilter (nur CC0/CC BY/CC BY-SA), XML zu Titel, Abstract, Abschnitten,
  Tabellen (Label, Caption, Kopf, Zeilen, Fussnoten), Supplement. Zustand in
  `records/pmc_oa/state.jsonl`, fortsetzbar ohne Doppelarbeit.
- Record-Feld `document.path`: Runner liest genau diesen Text (Prompt-Limit Standard 45000 Zeichen).
- `records/yun699_volltext_v2.jsonl`: V2-Goldbasis mit Volltextpfaden.

## 3. Prompt-Bau und Lauf

- `run_extended_extraction.py`: Zentrales V2-Modul.
  - `build_prompt`: Kopf (Textausschnitt, Intervention, Comparator, Outcome), Feldliste,
    Zeitpunktregel, JSON-Schema. Varianten per Flag: `v2_timepoint` (Standard),
    `v3_abs_count` (Ereignisse absolut), `v4_last_timepoint`, `v5_target_timepoint`,
    `v6_target_fallback` (Zielzeitpunkt plus naechster berichteter Zeitpunkt, seit 15.11.2026 Standard),
    `v7_zellzeitpunkt` (ein Zeitpunkt je Antwort), `v8_quellenzeile` (Quellenzeile zuerst).
  - `call` / `_call_once`: HTTP an Gateway, Modelle `qwen30`, `glm`, `qwen`, `deepseek`,
    Retry bei 429/500/502/503/504, Token-Zaehler, `suspected_cache` bei unter 1 s.
  - `parse_cells`: Feld/Arm/Value pruefen, nur erlaubte Felder, Zahl parsen, Zeitlabel behalten.
    Leere Liste ist kein Fehler. Kaputtes JSON ist ein Ausfall mit Retry.
  - `done_keys`, `--ids`, `--limit`, `--workers`, `--dry-run`, `--save-content`:
    Fortsetzung ohne Doppelarbeit, gezielte Records, keine Pharmauswahl ohne Freigabe.
  - Ausgabe: `runs/<run_id>/predictions.jsonl` je (Record, Modell) mit Status, Laufzeit,
    Parserfehler, Prompt-Version, Zellen.
- `run_stage_extraction.py` plus `stage_extraction.py`: Prototyp nur fuer Ereignisfelder.
  Stufe 1 nennt Zeilenlabel und Spaltenkopf, Stufe 2 liest die Zahl an genau dieser Stelle.
  Belegpruefung `beleg_im_text` ohne Modell. Ergebnis: keine Verbesserung, nicht uebernommen.
- `yun_full/jobs.py`: Journal `jobs.jsonl` und Sperre `harness.lock` gegen Doppelstart (nur `retry-strategie neu`).
- `yun_full/retry_manager.py`: Synchroner Retry fuer einen Aufruf, Backoff mit Jitter, ohne Netz testbar.
- `yun_full/wiederaufnahme.py`: Auftragsebene nach Anbieterausfall (503/429/Timeout).
  Endgueltige Klassen (`auth`, `anfrage_ungueltig`, `budget_im_reasoning`) nie wiederholen.
- `yun_full/fehlerklassen.py`: Eine Stelle fuer Was und Ob-Retry. Reine Funktion, kein Netz.
- `yun_full/laufzeit_telemetrie.py`, `lauf_status.py`: Laufzeit und Status je Auftrag.

## 4. Bewertung

- `evaluate_extended.py`: Drei Aufgaben getrennt.
  - `evaluate_numeric`: Zell-Precision/Recall/F1 (Feld plus Arm plus Wert, TOL),
    MAE ueber Feld-Arm-Paare unabhaengig von Toleranz, Armvertauschung, Record-Exaktheit, Feldtabelle.
  - `evaluate_evidence`: Label-Genauigkeit, Macro-F1, Spannen-F1 ueber IoU.
  - `evaluate_pico`: Token-F1 je Element, Macro-F1.
  - Kein Gesamtscore ueber Aufgaben.
- `research_agent/harness_v3/evaluation.py`: Scorer fuer Regression (Feld plus Arm, TOL 1e-6,
  Greedy-Verbrauch je Record, End-to-End plus Conditional). Von Teil 1–10 verwendet.
- `yun_full/yun_metriken.py`: Yun-Zaehweise Exact/Partial/Unknown, ohne Punktschaetzer.
- `evaluate_fallback.py`, `evaluate_stage_extraction.py`, `check_timepoints.py`:
  Zieltreue vs Rueckfall, Stufen-Metriken, Zeitpunkt-Labels ohne Korrektur.
- `versions.py`: Kanonische Prompt-Namen (`v2_timepoint`, `v6_target_fallback` Referenz),
  Cache-Suffix `_cb` entfernt, Status historisch/verworfen/referenz.

## 5. Diagnose und Qualitaet

- `analyze_errors.py`: Jede Vorhersage gegen Gold, feste Fehlerklassen, vier Ausgaben
  (`error_analysis.json/.md`, `error_cases.csv`, `human_review_queue.csv`).
  Metriken gegen `eval/*.metrics.json` geprueft, Unbelegtes als nicht eindeutig.
- `validate_predictions.py` plus `yun_full/validator.py`: Nur Warnungen (z.B. Events groesser Gruppe,
  negativ), keine Korrektur. Mit `--gegen-gold` messbar, sonst produktionstauglich ohne Gold.
- `annotate_timepoints.py`: Zielmesszeitpunkt je Dev-Record mit Beleg, Gold unveraendert,
  sonst Abbruch. Runner liest `yun.jsonl` und filtert Split.
- `candidate_split.py`: Steht jede Goldzahl woertlich im Text (Schreibweisen, Tausender, Minus),
  mit Belegposition. Ohne Modell.
- `precheck_gold.py` plus `precheck_stufen.py`: Doppelangaben und Standortzahlen nur per Textvergleich.
- `yun_full/*diagnose*, *pruefe*, *messe*, *zaehle*, *vergleiche*`: Einmal-Analysen zu Budget,
  Repair-Gewinn, Aufblaehung, Content-Platz, Arm-Bindung, Kapazitaet. Kein Laufersatz.

## Was V2 tut und was nicht

- V2 tut: Volltext lesen, 8 Zahlen dem richtigen Arm zuordnen, Zeitpunkt einhalten, Luecken lassen.
- V2 tut nicht: kein Rechnen, kein Schaetzen, kein Korrigieren, kein Finetuning, kein Holdout-Tuning.
- B6g (regelbasiert, `data/harness_v4/phaseB_b6g_dev379/`) ist Diagnosebasis, kein V2-Ersatz.
  Teil 10 zeigt Oracle-Obergrenze +0,0056 F1, deterministisch negativ.

## Mini-Karte fuer neue Agenten

- Neue Records: `adapters/*` plus `build_extended_benchmark.py`.
- Neuer Prompt: `run_extended_extraction.py::build_prompt` plus `versions.py`.
- Neuer Lauf: `run_extended_extraction.py --records ... --ids ... --run-id ... --dry-run` zuerst.
- Neue Bewertung: `evaluate_extended.py` fuer Benchmark, `harness_v3/evaluation.py` fuer Regression.
- Neue Diagnose: `analyze_errors.py`, `validate_predictions.py`, `yun_full/validator.py`.
- Keine Aenderung an Gold, Records oder fremden Runs. Jeder Schritt mit Artefakt und Commit.
