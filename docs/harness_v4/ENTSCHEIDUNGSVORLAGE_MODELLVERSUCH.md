# Entscheidungsvorlage: kontrollierter Modellversuch nach Stufe-1-No-Go

Stand: 23.11.2026 · Basis: Stufe 0 (`c87bab3`, Config `stufe0-v1`), Stufe 1 (`86d1ab8`, 15 Fälle, No-Go)
Status: Vorlage zur Freigabe, kein Lauf ausgeführt, keine Modellaufrufe erfolgt.

## 1. Anlass und Bindung an Stufe 1

Stufe 1 auf der bereinigten 25er-Menge ergab 6 V2-exklusive Fälle, alle in PMC4486927, alle primär B/C (Endpunkt ETVR vs. SVR/EVR, Population BMI > 30). Schwelle für strukturelle Architektur (6 strukturelle in 3+ Dokumenten) verfehlt. Ein Regel-Umbau würde nur Sonderregeln für ein Dokument erzeugen.

Der Versuch prüft genau diese Hypothese: Löst ein unveränderter Modellpfad die 6 Fälle plus die 2 V3-exklusiven (PMC4493951, H1/H2), ohne die 7 strukturellen B6-Treffer zu verlieren? Er ist diagnostisch, keine Abnahme. Eine Überlegenheit auf Dev-40 oder Dev-379 ist damit nicht belegt.

## 2. Festgelegter Versuchsumfang

- Records: bereinigte 25 aus `stufe0-v1` (Liste in `stufe1_diagnose_25.json`). Keine der 15 ausgeschlossenen `yun_test186`-Records. Keine Validation, kein Holdout.
- Dokumente: u. a. PMC4486927, PMC4493951, PMC4183415, PMC4319071 (kanonische IDs aus `yun699_volltext_v2.jsonl`).
- Gold/Matching/Metrik: unverändert. Zellregel Feld inklusive Arm plus Wert, Toleranz 1e-6 (`research_agent/harness_v3/evaluation.py`, `TOLERANCE`). Auswertung: TP/FP/FN, Precision/Recall/F1, gepaarte Gewinne/Verluste vs. V2 und vs. V3, Dokument-Bootstrap (10.000, dokumentgruppiert), Permutationstest p < 0,05, McNemar nur berichtend.
- Verboten: Prompt-Tuning auf diesen 25, Nachoptimierung nach Sichtung, Testzugriff, neue Heuristiken parallel zum Lauf.

## 3. Eingefrorene Laufparameter (vor Freigabe zu pinnen)

- Provider: vorhandener Gateway-Pfad der V2/V3-Läufe (kein Providerwechsel im Versuch). Exakter Modellname und Version: `gwdg/glm-5.3`, zusätzlich exakte Modellversionskennung des Gateways zum Laufzeitpunkt protokollieren (derzeit nur `gwdg/glm-5.3` in `run_meta.json` und `predictions_nachzug_20261122.jsonl` dokumentiert; ohne Pin kein Lauf).
- Prompt: unverändert. System: `research_agent/harness_v3/model_run.py`, `SYSTEM_PROMPT` (vier Regeln, JSON-only). User: `build_messages` (Kontext, Feldliste, Belegstellen, Antwortform). Hash: `prompt_sha = sha256(user-Text)` je Record, in `PromptBundle` gespeichert. Vor dem Lauf: `SYSTEM_PROMPT`-Hash und drei Beispiel-`prompt_sha` (yun2024:123, yun2024:124, yun2024:130) im Laufmanifest ablegen. Jede Abweichung erfordert eine neue Versuchsversion.
- Inferenz: Temperatur 0,0, `max_tokens` 2000, `reasoning_effort` low (wie `model_run_dev40b_20261122/run_meta.json`). V2-Referenz nutzte `max_tokens` 32000 im Gateway; für diesen Versuch gilt 2000, keine Änderung ohne neue Version. Seed: setzen, sofern vom Gateway unterstützt; sonst im Manifest als `seed: nicht unterstützt` dokumentieren.
- JSON-Schema (Antwort): `{"cells":[{"field": enum 8 Felder, "raw_value": string wie im Text, "evidence_id": string, "statistic": enum arithmetic_mean/median/standard_deviation/standard_error/iqr/confidence_interval/event_count/count/percentage, "timepoint": string}]}`. Unbekannte Felder, fehlende Beleg-ID oder nicht-numerische `raw_value` erzeugen keinen Kandidaten (`candidates_from_answer`).
- Eingabe: Evidence-Bündel aus `evidence_bundle` (beste Treffer je Feld mit Zahl, keine ganze Tabelle als Beleg, deterministische Reihenfolge). Kein Gold im Prompt.
- Prüfungen nachgelagert: Endpoint-, Arm-, Prozent-, Baseline-Checks wie in V3 (`run_pipeline` mit allen vier Prüfungen an). Keine neuen Prüfungen in diesem Versuch.

## 4. Cache, Rohantworten, Reproduzierbarkeit

- Request-Cache: je Record die vollständigen `messages`, `prompt_sha`, `evidence_ids`, Modellversion, Parameter speichern.
- Response-Cache: Rohantwort je Record unverändert speichern (inkl. HTTP-Status, `finish_reason`, Tokenzahlen, `elapsed_s`, `suspected_cache`, Retry-Grund), analog `predictions_nachzug_20261122.jsonl`.
- Rohantworten: zusätzlich als `answers.jsonl` im Format von `model_run_dev40b_20261122` ablegen; keine Nachbearbeitung von Hand.
- Cache-Key je Record: `sha256(Modellversion | prompt_sha | Temperatur | max_tokens | reasoning_effort | Seed | Eingabe-Hash)`, wobei Eingabe-Hash = `sha256(record_id | document.id | document.text_hash)`. Text-Hash aus der Volltextdatei (`markdown_v2`), nicht aus dem Record allein.
- Manifest: Modellversionskennung, Prompt-Hashes, Parameter, Record-/Dokument-IDs, Goldversion (`dataset_version 1bc768d4...`), Matching-/Metrikversion, Code-Commit, Reproduktionsbefehl. Validierung/Holdout bleiben gesperrt.

## 5. Budget und Risiken

- Kosten: ein Lauf auf 25 Records, Vorbild V3 dev40b (33,2 s, ca. 96.891 Tokens gesamt für 40 Records). Größenordnung: klein, aber Gateway-Rate-Limits beachten. Maximal ein Lauf für diese Frage; Wiederholung nur bei technischem Fehler mit gleichem Key.
- Risiken: (a) Auch das Modell löst die 6 Fälle nicht (dann bleibt nur menschliche Annotation oder neue Evidenz). (b) Modell löst sie, aber verliert strukturelle Treffer (dann kein Netto-Gewinn). (c) 25er-Set enthält 24 Test-Records: Ergebnis ist Kontaminations-nah und darf nie als Dev-Abnahme oder Freigabe verwendet werden. (d) Keine Seed-Unterstützung: dann keine Exaktheitsbehauptung über Wiederholbarkeit hinaus.

## 6. Abnahme dieses Versuchs

Erfolg nur wenn zugleich: mindestens 8 Netto-Zellgewinne vs. V2 und vs. V3 auf den 25, mindestens +0,05 F1 vs. stärkstem System, Precision höchstens 0,02 unter V2, 95-%-KI der gepaarten F1-Differenz über 0, Permutationstest p < 0,05. Jeder verlorene V2-Treffer mit Beleg und Ursache dokumentieren. Sonst gilt: diagnostisch nützlich, aber kein Architekturauftrag.

## 7. Freigabe-Checkliste (vor Start abzuhaken)

- [ ] Modellversionskennung gepinnt und im Manifest eingetragen
- [ ] `SYSTEM_PROMPT`-Hash und drei Beispiel-`prompt_sha` abgelegt
- [ ] Parameter (Temperatur 0,0, max_tokens 2000, reasoning low, Seed-Status) eingetragen
- [ ] Record-Liste = bereinigte 25, kein Test186-Eintrag, Validation/Holdout gesperrt
- [ ] JSON-Schema und vier Prüfungen bestätigt unverändert
- [ ] Cache-Key-Regel und Rohantwort-Pfade festgelegt
- [ ] Ausdrückliche Freigabe für genau einen Lauf erteilt (Netz-/Modellaufruf)

## 8. Reproduktion (erst nach Freigabe)

```bash
PYTHONIOENCODING=utf-8 python -m research_agent.harness_v3.model_run --help
PYTHONIOENCODING=utf-8 python scripts/v4_phaseB_erstursache_vergleich.py
```

Artefakte nach Lauf: Laufmanifest, `answers.jsonl`, `eval.json`, Auswertung mit Kennzahlen und gepaarter Bilanz, Commit-ID. Bis dahin bleibt diese Vorlage der einzige neue Artefakt.

## 9. Nachtrag: offline gepinnte Werte (23.11.2026, kein Lauf)

- `SYSTEM_PROMPT`-SHA256: `e6e3242bf7be6d4d5c8f885a48a2a242b2910c7ed8dd382af56da78419d45461` (aus `research_agent/harness_v3/model_run.py`).
- Antwortschema-SHA256: `c99738b97c343272d74700c1d36865b155ce99e567b3e40879c5d82c4718e972`.
- Dokument-Hashes (`markdown_v2`): PMC4486927 `3da0dd46...ec9d8f` (25.885 Bytes), PMC4493951 `4f512441...6b8f6b1` (21.927), PMC4183415 `bfa5bf23...631f37` (37.693), PMC4319071 `77ed2e10...beda302` (68.997).
- Manifest-Entwurf: `docs/harness_v4/modellversuch_manifest_entwurf_v1.json` (Status ENTWURF).
- Offen: exakte Gateway-Modellversionskennung und je-Record `prompt_sha` (werden erst im freigegebenen Lauf aus den gefrorenen `messages` erzeugt). Kein Code geändert, keine Secrets verwendet.
