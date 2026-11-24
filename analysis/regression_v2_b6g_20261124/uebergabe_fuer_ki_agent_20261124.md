# Übergabe aktueller Stand — Regression V2 vs B6g (HEAD `92d9816`)

Stand: 24.11.2026. Deutsch, ohne Secrets, ohne `.env`-Inhalte.

## 1. Auftrag

- Architektur in Performance-Modus überführen.
- Regression V2 gegen B6g offline und deterministisch analysieren, Teile 1–9.
- Offene Kernfrage: Muss V4 zwingend vollständig ohne Modellpfad funktionieren? Vorgabe nicht ungeprüft übernehmen. Hybrid nur bei belastbaren Upper Bounds.

## 2. Geltende Regeln

- Nur lesen. Keine Änderungen an Code, Gold, Records, Vorhersagen. Ausnahme Teil 9 nur mit Freigabe.
- Keine Modellaufrufe, kein Netz, außer freigegebenem Pilot.
- Ausgabe nur in `analysis/regression_v2_b6g_20261124/`.
- Keine erfundenen Zahlen. Nicht Geprüftes als „nicht geprüft" schreiben.
- Regeln vorab festlegen, danach nicht ändern.
- Dev-379-Simulation ist kein Generalisierungsnachweis.
- Kleine Commits mit Codebuff-Footer, kein Force-Push, keine Rewrites.
- Geschützte Kerndateien nie committen (`research_agent/orchestrator.py`, `report.py`, `meta/pooling.py` u. a.).
- Patches nur in `research_agent/patches/` dokumentieren, `pruefe_report_patch.py` muss bestehen.
- Max. 2–3 Netzläufe je Frage, nur mit Freigabe. Telemetrie vorher auswerten.
- Jeder Schritt hinterlässt Artefakt und Commit. Tests 20/20 grün halten.

## 3. Fixe Entscheidungen

- Stufe-1-No-Go (0/6 primär strukturell) bleibt. Stufen 2–4 gesperrt.
- Forensik: NO-GO V4-Architektur in untersuchter Form.
- R1 als Ergebnis B geschlossen: negativer Befund, ABBRUCH bei L4=15 < Bedarf 22. Keine Implementierung.
- Scorer fix: identischer Scorer `evaluation.py`, Feld+Arm, TOL=1e-6, für V2 und B6 auf denselben Records.

## 4. Erledigt

- R1 Phase 0+1+Abschluss: `874c339`, `aed412d`, `6a2ecf4`. B6 Dev379 TP147/FP126/FN1324 reproduziert.
- R1-Ausarbeitung: `e694dd4`. Claude-Übersicht: `32c122b`.
- Hauptteil: `5b8ab59`. 40er V2 75/33/57 F1 0,6250 vs B6 10/6/122 F1 0,1351. Dev379 V2 1086/261/385 F1 0,7708. nur-V2 65/948, nur-B6 0/9.
- Teil 2: `61e898`. Feldtabelle, group_size-Trace 15/15, Outcome-Anomalie 54 FP, FN-Rest 502.
- Teil 3: `b617898`. Top-1-Regeln R-a/R-b/R-c senken F1. Übertragung +14 TP/+9 FP, F1 0,1822.
- Teil 4: `277c546`. 1.354 V2-Zellen (a 145, b 77, c 1.132). S1/S2/S3 verschlechtern. Obergrenze F1 0,7782.
- Teil 5: `b617906`. Disjunkt F1 0,72–0,76. FN keine Ausgabe 206, Zeitpunkt 81. FP sonst 173, Feld-nicht-gefragt 76.
- Teil 6: `ad63ff7`. Outcome-Filter entfernt 18/26 FP ohne TP-Verlust (Dev F1 0,7757, disjunkt 0,7519). 206 klassifiziert. Tolerant +19/96.
- Teil 7: `c9043a7`. 389 fehlende Felder alle still (0 explizit). group_size/SD-Schwerpunkt. 7+1 Records mit je 6. 51 leere Zeilen, 0 doppelte V2-Zeilen. v2-Standard ohne Zeitfeld vs v6_target_fallback.
- Teil 8: `bda5fb8`. 32 stop-Leerzeilen alle `{"cells": []}` (Klasse B, 36 Goldzellen). Parser 0 Effekt. V2 vs V6 auf 125 Records: V2 F1 0,8396 vs V6 F1 0,7646 (V6 +3 TP, +83 FP). 10 Zeit-FN, V6 trifft 0. Modell identisch, V6-Temperatur nicht gespeichert.
- Teil 9: `92d9816`. Retry-Pilot T=0,3 auf 19 Records (38 Versuche, 15.321 Tokens, 45,5 s, 2x HTTP 429 bei yun2024:159/582 Versuch 1). 0 verwertbare Zellen, Delta 0. Rohdaten lokal gitignored, keine Keys.

## 5. Pfade

- `analysis/regression_v2_b6g_20261124/teil9/` — Pilot-Auswertung, committet.
- `public_benchmark/extended_benchmark/runs/v2_retry_pilot_20261124/` — Rohdaten lokal, gitignored, nicht committen.
- `analysis/regression_v2_b6g_20261124/teil8/` — Leerzeilen, V2-gegen-V6.
- `analysis/regression_v2_b6g_20261124/teil7/` — fehlende Felder, Zeitpunkt.
- `public_benchmark/extended_benchmark/run_extended_extraction.py` — Prompt-Code, nur gelesen.
- `public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl` — V2-Nachzug 699 Zeilen.
- `public_benchmark/extended_benchmark/runs/yun_test186_v6_20261115/predictions.jsonl` — V6-Lauf 186 Zeilen.
- Diese Datei: `analysis/regression_v2_b6g_20261124/uebergabe_fuer_ki_agent_20261124.md`.

## 6. Kennzahlen zur Einordnung

- Dev379 = 379 Runs aus resolution.json nach Dokument-Hash-Split.
- Nachzug: finish stop 672 / length 22 / leer 5. V2-Zeitpunkte 0/699 befüllt.
- Disjunkt V2-F1: yun699 ohne dev 0,7442, test186 0,7542, kandidaten 0,7341, test76 0,7160, yun450 0,6755.
- prompt_limit 45000 als dokumentierte Annahme in Teil 9.
- HEAD `92d9816`, Report-Patch wirksam, Tests 20/20.

## 7. Nächster Auftrag fehlt

Kein offener Folgeschritt. Auf Nutzerauftrag warten. Sinnvoll wäre: Hybrid nur über deterministische Upper Bounds mit identischem Scorer rechtfertigen, kein neues Tuning. Temperatur-Retry ist nach Teil 9 kein Hebel. Hebel aus Teil 6 weiterverfolgen.
