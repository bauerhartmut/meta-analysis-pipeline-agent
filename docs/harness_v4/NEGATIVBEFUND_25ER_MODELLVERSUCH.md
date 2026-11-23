# Negativbefund: 25er-Modellversuch nach Stufe-1-No-Go

Stand: 23.11.2026 · HEAD-Basis: `dc24b09` (ein Lauf + Auswertung), davor `4d5ea34`, `fd03fcf`, `3644578`, `86d1ab8`, `c87bab3`
Modellaufrufe nach diesem Dokument: keine. Budget für diese Frage ist verbraucht.

## 1. Was geprüft wurde

- Stufe 0 (`stufe0-v1`): bereinigte 25er-Menge, 76 Goldzellen; Divergenz- und Überlappungsbefund eingefroren.
- Stufe 1: 15 untersuchbare Fälle auf den 25 (6 V2-exklusiv, 7 V2&B6, 2 V3-exklusiv). Ergebnis No-Go: 0/6 V2-exklusiven primär strukturell, alle 6 in 1 Dokument (PMC4486927, ETVR bzw. BMI > 30). Schwelle für Stufe-3-Architektur verfehlt.
- Genau ein kontrollierter Modellauf auf `data/harness_v4/modellversuch_records_25.jsonl` mit eingefrorenem V3-Prompt (`SYSTEM_PROMPT` + `build_messages`, Temperatur 0,0, `max_tokens` 2000, `reasoning_effort` low, Modell `gwdg/glm-5.3`).

## 2. Ergebnis des einen Laufs

- Durchführung: 25/25 `ok`, 0 Fehler, 65.610 Tokens, 36,3 s. Artefakte: `data/harness_v3/model_run_25_20261123/answers.jsonl`, `run_meta.json`, `data/harness_v3/model_eval_25_20261123.json`, Auswertung `docs/harness_v4/MODELLVERSUCH_AUSWERTUNG_25.md`.
- Kennzahlen (25 Records, 76 Goldzellen):

| System | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| V2 (Nachzug) | 55 | 15 | 21 | 0,7857 | 0,7237 | 0,7534 |
| V3 (dev40b-Replay) | 49 | 2 | 27 | 0,9608 | 0,6447 | 0,7717 |
| Neu (dieser Lauf) | 49 | 4 | 27 | 0,9245 | 0,6447 | 0,7597 |

- Gepaart neu vs. V2: 2 Gewinne, 8 Verluste, Netto −6. Verloren: yun2024:100 Gruppengrößen 40/37 plus alle 6 V2-exklusiven (yun2024:123 Events 83/75, yun2024:124 alle vier 19/10/12/6).
- Gepaart neu vs. V3: 0 Gewinne, 0 Verluste, Netto 0 (identische Treffermenge, 2 zusätzliche FP).
- Abnahmeschwelle aus der Entscheidungsvorlage (≥ +8 Netto, ≥ +0,05 F1, Precision-Halt, KI > 0, p < 0,05) klar verfehlt. Statistische Tests entfallen mangels positiver Bilanz.

## 3. Einordnung

Der Lauf reproduziert den V3-Pfad, nicht den V2-Pfad. Er bestätigt Stufe 1: Der eingefrorene V3-Prompt mit nachgelagerten Prüfungen löst keinen der 6 V2-exklusiven Fälle; die 6 brauchen Endpunkt-/Populationssemantik (ETVR vs. SVR/EVR, Gesamt vs. BMI > 30), die dieser Pfad nicht liefert. Es gibt damit keinen Beleg für eine strukturelle V4-Komponente. Stufen 2–4 bleiben gesperrt.

## 4. Offene Spur (nicht verfolgt, nur dokumentiert)

V2 nutzte einen anderen Promptpfad als V3/neu: `prompt_version v2_timepoint_cb`, `schema_version v6_percell_timepoint`, Gateway `max_tokens` 32000 (Beleg: erste Zeile `predictions_nachzug_20261122.jsonl`, yun2024:1); V3/neu nutzte `SYSTEM_PROMPT` + `build_messages`, `max_tokens` 2000. Ob die 6 V2-Treffer aus diesem Pfadunterschied stammen, ist mit dem einen Lauf weder bestätigt noch widerlegt. Diese Spur wird bewusst nicht verfolgt, weil (a) das Lauf-Budget verbraucht ist, (b) die 25er-Menge 24 Test-Records enthält und daher nur diagnostisch taugt, und (c) ein V2-Prompt-Replay eine neue freigegebene Versuchsversion mit eigenem Manifest, eigenem Budget und Kontaminationsvorbehalt bräuchte.

## 5. Grenzen und Reproduktion

- Genau ein Lauf; keine Wiederholung, kein Prompt-Tuning, keine Abnahme auf Dev-40/Dev-379.
- Kontamination: 24/25 Records sind Test-Records — diagnostisch, nie als Freigabe verwendbar.
- Gateway-Modellkennung weiterhin nur `gwdg/glm-5.3` belegt.
- Reproduktion der Auswertung ohne Netz: Replay-Pipeline plus `score_cells` aus dem Lauf; kein Gold, kein Split, keine Metrik geändert.

## 6. Empfehlung

Keinen weiteren Lauf starten, keine Stufe-3-Architektur ableiten, keine Regel-Umbauten für PMC4486927 einbauen. Falls die V2-Promptdifferenz je geprüft werden soll, dann nur als neuer, ausdrücklich freigegebener Versuch mit eigenem Budget — nicht als Fortsetzung dieses geschlossenen Negativbefunds.
