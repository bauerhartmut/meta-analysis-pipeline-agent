# Umsetzung seit Arbeitsauftrag (ab `db69784`) und Testergebnisse

Stand: 23.11.2026 · Ausgangscommit Arbeitsauftrag: `db69784` · HEAD bei Erstellung: `5273563`
Alle Zahlen unten stammen aus Commits, JSON-Artefakten oder Test-Logs; keine Schätzungen.

## 1. Ausgangslage (`db69784`)

Phase B: Bindungsverluste nach erster Ursache sortiert, Systeme vergleichbar gemacht.
Dev-Split: 379 Records, 67 Dokumente, 1.471 Goldzellen. Aktiver Stand B6 (n/N-Arm aus Caption/Kopfzeile).

## 2. Was seitdem umgesetzt wurde (7 Commits)

### 2.1 `a60cfb6` — Projektstand auf Erstursachenanalyse und Systemvergleich bringen
- Datei: `docs/harness_v4/PROJEKTSTAND.md` (69 Einfügungen, 7 Löschungen).
- Inhalt: 958-Zerlegung (100 Quellenverlust, 39 Kandidatenverlust, 819 Bindungsverlust), acht erste Ursachen der 819 (u. a. `semantik_ohne_hypothese` 363 / 44,32 %, `goldstatistik_nicht_erkannt` 158, `goldarm_nicht_erkannt` 111, `feld_anders_gebunden` 52), V2/V3/B6-Vergleich auf identischen Records.
- B6-Kennzahlen festgehalten: Key-Recall 0,3487 (513/1.471), Zell-Recall 0,0999 (147/1.471), Zell-Precision 0,5385 (147/273), Kandidaten-Precision 0,4409.

### 2.2 `c87bab3` — Stufe 0: Divergenz, Überlappung, Protokoll einfrieren
- Neu: `docs/harness_v4/STUFE0_VORBEDINGUNGEN.md`, `docs/harness_v4/stufe0_experiment_config_v1.json` (`experiment_version stufe0-v1`).
- Befunde: Divergenz 877/1 ohne Merge-Base, Remote nur Public-Export (kein Harness-Code); Dev-40 als Test-Slice belegt (39/40 `split=test`, 15/40 in `yun_test186`); bereinigte 25er-Menge eingefroren (Record-Liste in Config).
- Kein Branch bei unsauberem Arbeitsverzeichnis, keine Codeänderung, kein Modellaufruf.

### 2.3 `86d1ab8` — Stufe 1: Read-only-Diagnose, No-Go
- Neu: `docs/harness_v4/STUFE1_DIAGNOSE_DEV40.md`, `docs/harness_v4/stufe1_diagnose_25.json`.
- Methode: read-only auf vorhandenen V2/V3/B6-Artefakten plus Volltexten, Zellregel Feld inkl. Arm plus Wert, Toleranz 1e-6. Keine Modellaufrufe.
- Ergebnis: 15 statt Auftragsquote 32 untersuchbar (6 V2-exklusiv, 7 V2&B6, 2 V3-exklusiv). Alle 6 V2-exklusiven in 1 Dokument (PMC4486927), primär B/C (ETVR vs. SVR/EVR, BMI > 30), 0 primär strukturell. Schwelle (6 strukturelle in 3+ Dokumenten) verfehlt → No-Go, keine Stufe-3-Architektur.
- 25er-Kennzahlen: V2 F1 0,7534 (55/15/21), V3-Replay F1 0,7717 (49/2/27), B6 7 TP.

### 2.4 `3644578` — Entscheidungsvorlage Modellversuch
- Neu: `docs/harness_v4/ENTSCHEIDUNGSVORLAGE_MODELLVERSUCH.md`.
- Festlegung: genau ein Lauf auf den 25, Provider/Gateway-Pfad wie V2/V3, Modell `gwdg/glm-5.3`, unveränderter Prompt (`SYSTEM_PROMPT` + `build_messages`, `prompt_sha` je Record), Temperatur 0,0, `max_tokens` 2000, `reasoning_effort` low, Seed-Status dokumentieren, JSON-Schema und vier V3-Prüfungen unverändert, Cache-/Rohantwort-/Cache-Key-Regeln, Verbote (kein Prompt-Tuning, keine Nachoptimierung, kein Testzugriff), Abnahmeschwelle (≥ +8 Netto, ≥ +0,05 F1, Precision-Halt, KI > 0, p < 0,05).

### 2.5 `fd03fcf` — Manifest-Entwurf mit gepinnten Hashes
- Neu/aktualisiert: `docs/harness_v4/modellversuch_manifest_entwurf_v1.json` plus Nachtrag in Entscheidungsvorlage.
- Offline gepinnt: `SYSTEM_PROMPT`-SHA256 `e6e3242b…45461`, Antwortschema-SHA256 `c99738b9…2e972`, vier Dokument-Hashes (`markdown_v2`): PMC4486927 `3da0dd46…ec9d8f` (25.885 Bytes), PMC4493951 `4f512441…6b8f6b` (21.927), PMC4183415 `bfa5bf23…631f37` (37.693), PMC4319071 `77ed2e10…beda302` (68.997).
- Offen bis Freigabe: Gateway-Modellversionskennung, je-Record `prompt_sha`. Kein Lauf, keine Secrets.

### 2.6 `4d5ea34` — 25er-Eingabedatei und Laufbereitschaft
- Neu: `data/harness_v4/modellversuch_records_25.jsonl` (25 Records, SHA dokumentiert).
- Telemetrie des letzten Laufs ausgewertet (V3 dev40b: 40/40 ok, 96.891 Tokens, 33,2 s), Laufbefehl vorbereitet. Kein Netz-/Modellaufruf.

### 2.7 `dc24b09` — Genau ein freigegebener Modellauf plus Auswertung
- Neu: `data/harness_v3/model_run_25_20261123/answers.jsonl` (25/25 `ok`), `run_meta.json`, `data/harness_v3/model_eval_25_20261123.json`, `docs/harness_v4/MODELLVERSUCH_AUSWERTUNG_25.md`.
- Telemetrie: 65.610 Tokens, 36,3 s, 0 Fehler.
- Ergebnis (76 Goldzellen): V2 55/15/21 F1 0,7534; V3 49/2/27 F1 0,7717; neu 49/4/27 F1 0,7597. Gepaart neu vs. V2: 2 Gewinne, 8 Verluste, Netto −6 (verloren u. a. alle 6 V2-exklusiven plus 40/37 aus yun2024:100). Neu vs. V3: 0/0, Netto 0. Schwelle verfehlt, keine Statistik-Tests bei negativer Bilanz.

### 2.8 `5273563` — Negativbefund
- Neu: `docs/harness_v4/NEGATIVBEFUND_25ER_MODELLVERSUCH.md`.
- Hält fest: No-Go bestätigt, Stufen 2–4 gesperrt, Lauf-Budget verbraucht, V2-Promptdifferenz (`v2_timepoint_cb`, `v6_percell_timepoint`, 32k vs. V3 2k) nur als offene Spur dokumentiert, 24/25 Test-Records nur diagnostisch.

## 3. Testergebnisse

### 3.1 Harness-Suiten (heute erneut ausgeführt)
- Befehl: `PYTHONIOENCODING=utf-8 .venv/bin/python -m pytest research_agent/tests/test_harness_v4_*.py research_agent/tests/test_harness_v3_*.py -q`
- Ergebnis: **205 passed in 1,55 s**, 0 Fehler.
- Umfang: `test_harness_v4_candidates/document/evidence/resolution/retrieval/semantics` plus `test_harness_v3_arm_swap/baseline/endpoints/evaluation/extraction/parsing/percent_mean/pipeline/validation`.

### 3.2 Report-Patch-Prüfung (heute erneut ausgeführt)
- Befehl: `PYTHONIOENCODING=utf-8 .venv/bin/python scripts/pruefe_report_patch.py`
- Ergebnis: **Report-Patch wirksam.** Alle Markerdateien OK (`extraction.py` 3, `engine.py` 1, `pool_gates.py` 2, `pooling.py` 5, `rve_weights.py` 1, `report.py` 7); Hinweis: `local_patches/report_20261109.py` weicht von `report.py` ab (erwartete Sicherung, kein Fehler).
- Geschützte Dateien (`orchestrator.py`, `report.py`, `meta/pooling.py`): keine Änderung im Arbeitsverzeichnis, nichts committet.

### 3.3 Netz-/Modellauf-Disziplin
- Seit Arbeitsauftrag genau **1 Netz-/Modellauf** (der freigegebene 25er-Lauf). Limit: höchstens 2–3 pro Untersuchungsfrage — eingehalten. Kein Lauf ohne Freigabe, kein Abbruch.
- Telemetrie vorher (V3 dev40b) und nachher (25er-Lauf) dokumentiert, keine Rate-Limit-Auffälligkeit.

## 4. Dateiliste der neuen Artefakte
- `docs/harness_v4/PROJEKTSTAND.md` (aktualisiert)
- `docs/harness_v4/STUFE0_VORBEDINGUNGEN.md`, `stufe0_experiment_config_v1.json`
- `docs/harness_v4/STUFE1_DIAGNOSE_DEV40.md`, `stufe1_diagnose_25.json`
- `docs/harness_v4/ENTSCHEIDUNGSVORLAGE_MODELLVERSUCH.md`, `modellversuch_manifest_entwurf_v1.json`
- `data/harness_v4/modellversuch_records_25.jsonl`
- `data/harness_v3/model_run_25_20261123/answers.jsonl`, `run_meta.json`, `data/harness_v3/model_eval_25_20261123.json`, `docs/harness_v4/MODELLVERSUCH_AUSWERTUNG_25.md`
- `docs/harness_v4/NEGATIVBEFUND_25ER_MODELLVERSUCH.md`
- Diese Datei.

## 5. Empfehlung für den nächsten Schritt
Keinen weiteren Modellauf und keine Stufe-3-Architektur starten: Der Negativbefund ist mit einem Lauf belegt, die Abnahmeschwelle klar verfehlt und das Budget für diese Frage verbraucht. Größter Hebel bei null Zusatzkosten ist, diese Übersicht plus Negativbefund als geschlossenen Stand zu pushen und erst bei neuer Freigabe mit eigenem Budget die dokumentierte V2-Promptdifferenz als separaten Versuch zu prüfen.
