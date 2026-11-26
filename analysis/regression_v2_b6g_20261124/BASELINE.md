# Entwicklungsbaseline: V2 + Pass 2 (Variante B)

Stand: 26.11.2026 · Dev379 · unveraendertes Scoring (feld_arm, end_to_end,
Toleranz 1e-6)

## Definition

Die Baseline ist die V2-Prediction, ergaenzt um einen gezielten zweiten
Extraktionsdurchlauf:

- **Pass 1** bleibt `predictions_nachzug_20261122.jsonl` (V2, unveraendert).
- **Pass 2** laeuft nur fuer Felder, die V2 offen liess oder deterministisch
  unplausibel belegte (Zaehler ungueltig, Ereignisse groesser als
  Gruppengroesse, negative Streuung). Er bekommt Dokumentabschnitte und
  Tabellenzeilen mit Spaltenpfad, keine Kandidatenliste.
- **Variante B** uebernimmt neue Werte fuer offene Felder und ersetzt
  unplausible V2-Werte, wenn der zweite Durchlauf einen gueltigen Wert
  liefert. Es gibt keine Evidence-Vetos.

Datei: `v23_twopass/predictions_v23b_dev379.jsonl`
Bericht: `v23_twopass/BERICHT_TWOPASS.md`

## Kennzahlen

| System | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| V2 roh (Referenz des Pruefskripts) | 1086 | 261 | 385 | 0,8062 | 0,7383 | 0,7708 |
| V2 feld-dedupliziert | 1084 | 257 | 387 | 0,8084 | 0,7369 | 0,7710 |
| **Baseline V2 + Pass 2B** | **1127** | **273** | **344** | **0,8050** | **0,7661** | **0,7851** |

Differenz gegen V2 roh: +41 TP, +12 FP, F1 +0,0143. Gegen die deduplizierte
Zaehlung: +43 TP, +16 FP, +0,0141.
Kosten des Nachlaufs: 229 Modellaufrufe, 1,04 Mio. Prompt-Tokens, 414 s.

Hinweis zur Zaehlung: V2 enthaelt in wenigen Records zwei Zellen pro Feld.
Bewertet man die Datei roh, zaehlen beide mit (1086/261/385); der
Pass-2-Nachlauf fuehrt je Feld eine Zelle (dedupliziert 1084/257/387). Die
Differenz zwischen den beiden V2-Zeilen ist Zaehlweise, nicht
Modellqualitaet. Das Pruefskript fixiert die rohen Werte, weil sie direkt
aus der V2-Datei reproduzierbar sind.

## Reproduktion und Pruefung

```
python analysis/regression_v2_b6g_20261124/v23_twopass/v23_two_pass.py --alle --ausgabe dev379
python analysis/regression_v2_b6g_20261124/pruefe_baseline.py
```

`pruefe_baseline.py` bewertet beide Predictions neu und bricht ab, wenn eine
Kennzahl von den hier dokumentierten Werten abweicht. Damit ist die Baseline
gegen Aenderungen an Recordliste, Predictions oder Scorer abgesichert.

## Grenzen

- Nur Dev379. Der Test-Split ist unberuehrt; die Verbesserung ist dort nicht
  bestaetigt.
- Modellversion nur als `gwdg/glm-5.3` belegt, kein Gateway-Pin, keine
  Seed-Garantie.
- Der Nachlauf ist gegenueber dem Prompt-Stand vom 26.11.2026 gemessen; eine
  Aenderung an Prompt, Kontextbudget oder Modell verlangt eine neue Messung.
