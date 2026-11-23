# Modellversuch: Auswertung des einen Laufs auf der 25er-Menge

Stand: 23.11.2026 · Freigabe: ein Lauf auf `data/harness_v4/modellversuch_records_25.jsonl` · kein weiterer Lauf erfolgt.

## 1. Durchführung

- Modell: `gwdg/glm-5.3`, Temperatur 0,0, `max_tokens` 2000, `reasoning_effort` low, Prompt unverändert (`SYSTEM_PROMPT` plus `build_messages`, `prompt_sha` je Record gespeichert).
- Antworten: `data/harness_v3/model_run_25_20261123/answers.jsonl` (25/25 `ok`, 0 Fehler), Meta in `run_meta.json` (drei Beispiel-`prompt_sha` abgelegt).
- Kosten: 65.610 Tokens, 36,3 s. Telemetrie unauffällig (Vorlauf V3 dev40b: 40/40 ok, 96.891 Tokens, 33,2 s).
- Auswertung offline mit identischer Zellregel (Feld inklusive Arm plus Wert, Toleranz 1e-6) und allen vier Prüfungen an.

## 2. Ergebnis

| System (25 Records, 76 Goldzellen) | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| V2 (Nachzug) | 55 | 15 | 21 | 0,7857 | 0,7237 | 0,7534 |
| V3 (dev40b-Antworten, Replay) | 49 | 2 | 27 | 0,9608 | 0,6447 | 0,7717 |
| Neu (dieser Lauf) | 49 | 4 | 27 | 0,9245 | 0,6447 | 0,7597 |

Gepaarte Bilanz neu vs. V2: 2 Gewinne, 8 Verluste, Netto -6. Verlorene V2-Treffer: yun2024:100 Gruppengrößen 40/37 plus alle 6 V2-exklusiven (yun2024:123 Events 83/75, yun2024:124 alle vier 19/10/12/6).
Gepaarte Bilanz neu vs. V3: 0 Gewinne, 0 Verluste, Netto 0 (identische Treffermenge, 2 zusätzliche FP).

## 3. Einordnung

- Der Lauf reproduziert den V3-Pfad, nicht den V2-Pfad: Die 6 V2-exklusiven stammen aus dem älteren V2-Prompt (`v2_timepoint_cb`, 32k Tokens, Per-Cell-Schema), der hier nicht lief. Der eingefrorene V3-Prompt löst keinen einzigen der 6 Fälle.
- Abnahmeschwelle (mindestens +8 Netto, +0,05 F1, Precision-Halt, KI über 0, p < 0,05) klar verfehlt: Netto -6 vs. V2, 0 vs. V3, F1 -0,012 vs. V3.
- Das bestätigt Stufe 1: Die 6 Fälle brauchen Endpunkt-/Populationssemantik, die der V3-Pfad mit Prüfungen nicht liefert. Kein Beleg für eine strukturelle Komponente.
- Statistische Tests (Bootstrap, Permutation) entfallen: ohne positive Netto-Bilanz gibt es nichts abzusichern.

## 4. Artefakte und Reproduktion

- `data/harness_v4/modellversuch_records_25.jsonl` (Eingabe, SHA dokumentiert)
- `data/harness_v3/model_run_25_20261123/answers.jsonl` und `run_meta.json`
- `data/harness_v3/model_eval_25_20261123.json`
- Diese Datei. Commit-ID im Log.
- Reproduktion der Auswertung ohne Netz: Auswertungsskript aus dem Lauf (Replay-Pipeline plus `score_cells`); kein Gold, kein Split, keine Metrik geändert.

## 5. Grenzen

- Genau ein Lauf; keine Wiederholung, kein Prompt-Tuning, keine Abnahme auf Dev-40/Dev-379.
- Die 25er-Menge enthält 24 Test-Records: diagnostisch, nicht als Freigabe verwendbar.
- Gateway-Modellversionskennung weiterhin nur `gwdg/glm-5.3` belegt.
