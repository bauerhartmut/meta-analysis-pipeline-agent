# V2.2-D: Hybrid-Auswertung length-Fallback

Stand: 2026-11-26. Offline, kein Modellaufruf, kein Netz. Scorer
`research_agent/harness_v3/evaluation.py::score_cells` (Feld + Arm, TOL 1e-6),
unveraendert importiert. Artefakte: `merge_hybrid.py`, `eval_v22d.py`,
`merge_check.json`, `eval_v22d.json`, `predictions_hybrid_v22d.jsonl`.

## a) Merge

Basis `predictions_nachzug_20261122.jsonl` (699 Zeilen). Ersetzt wurden genau die
14 Zeilen mit `fehlerklasse = length_ohne_ergebnis` durch die Pilotzeilen
(`runs/v22c_pilot/` 13, `runs/v22c_canary2/` fuer `yun2024:130`).

| Pruefung | Ergebnis |
|---|---|
| Basiszeilen / Ausgabezeilen | 699 / 699 |
| doppelte IDs | 0 |
| Zielzeilen (`length_ohne_ergebnis`) | 14 |
| ersetzt | 14 |
| Ziel-IDs ohne Pilotzeile | keine |
| Pilot-IDs ohne Basiszeile | keine |
| nicht ersetzte Zeilen unveraendert | 685 von 685 |
| Provenienz | 685 `v2_nachzug_20261122`, 1 `v22c_canary2`, 13 `v22c_pilot` |

Jede Zeile traegt `provenienz` mit `quelle` und `reasoning_effort`
(Pilotzeilen `low`, Basiszeilen `null`); die ersetzten Zeilen zusaetzlich
`basis_zeile_ersetzt` und `basis_fehlerklasse`. Die uebrigen 5 `json_kaputt`-Zeilen
der Basis bleiben unveraendert.

## b) Vier Varianten

| Variante | Split | TP | FP | FN | Precision | Recall | F1 | Delta F1 vs V2.0 |
|---|---|---|---|---|---|---|---|---|
| V2.0 | Dev379 | 1086 | 261 | 385 | 0.806236 | 0.738273 | 0.770759 | - |
| V2.0 | disjunkt320 | 941 | 250 | 361 | 0.790092 | 0.722734 | 0.754914 | - |
| V2.1 | Dev379 | 1086 | 253 | 385 | 0.811053 | 0.738273 | 0.772954 | +0.002195 |
| V2.1 | disjunkt320 | 941 | 224 | 361 | 0.807725 | 0.722734 | 0.762870 | +0.007956 |
| V2.0 + Fallback | Dev379 | 1120 | 269 | 351 | 0.806335 | 0.761387 | 0.783217 | +0.012458 |
| V2.0 + Fallback | disjunkt320 | 945 | 254 | 357 | 0.788157 | 0.725806 | 0.755698 | +0.000784 |
| V2.1 + Fallback | Dev379 | 1120 | 261 | 351 | 0.811007 | 0.761387 | 0.785414 | +0.014655 |
| V2.1 + Fallback | disjunkt320 | 945 | 226 | 357 | 0.807003 | 0.725806 | 0.764254 | +0.009340 |

Kontrolle der bekannten Zahlen: V2.0 (Dev 1086/261/385 F1 0,770759; disjunkt
941/250/361 F1 0,754914) und V2.1 (Dev 1086/253/385 F1 0,772954; disjunkt
941/224/361 F1 0,762870) sind **identisch** zu
`outcome_filter_phase2/12_minimal_evaluation.json`. Keine Abweichung zu melden.
Der Minimalfilter entfernt 10 Zellen in Dev379 und 26 in disjunkt320 (bekannt: 10/26).

V2.1+Fallback gegenueber V2.0+Fallback: Dev -8 FP, disjunkt -28 FP, TP unveraendert.

## c) Die 12 FP der Fallback-Zeilen

| Record | Feld | Arm | Wert | Klasse | V2.1 streicht | Gold |
|---|---|---|---|---|---|---|
| 213 | intervention_mean | intervention | 9.8 | anderer_wert | nein | 5.8 |
| 213 | intervention_standard_deviation | intervention | 1.2 | anderer_wert | nein | 0.5 |
| 213 | comparator_mean | comparator | 10.1 | anderer_wert | nein | 5.9 |
| 213 | comparator_standard_deviation | comparator | 1.2 | anderer_wert | nein | 0.7 |
| 304 | intervention_events | intervention | 0.0 | anderer_wert | nein | 14.0 |
| 304 | comparator_events | comparator | 0.0 | anderer_wert | nein | 10.0 |
| 558 | intervention_mean | intervention | -1.92 | anderer_wert | nein | -4.0 |
| 558 | comparator_mean | comparator | -5.12 | anderer_wert | nein | -8.0 |
| 624 | intervention_group_size | intervention | 85.0 | feld_nicht_gefragt | nein | - |
| 624 | comparator_group_size | comparator | 84.0 | feld_nicht_gefragt | nein | - |
| 624 | intervention_mean | intervention | 91.4 | feld_nicht_gefragt | **ja** | - |
| 624 | comparator_mean | comparator | 91.4 | feld_nicht_gefragt | **ja** | - |

Summe: `anderer_wert` 8, `feld_nicht_gefragt` 4, `arm_vertauscht` 0.
Der V2.1-Minimalfilter streicht **2 von 12** (die beiden `mean`-Zellen in
`yun2024:624`, Record ist `binary`, Gold hat dort nur `events`).

Belege: `yun2024:624` Gold = `intervention_events 74.0`, `comparator_events 74.0`,
`outcome_type binary`; `yun2024:213` Gold = mean 5.8/5.9, SD 0.5/0.7;
`yun2024:558` Gold = mean -4.0/-8.0; `yun2024:304` Gold = events 14/10.

## d) Die 14 Records einzeln

| Record | Split | TP | FP | FN | Gold | finish_reason | content_chars | ctok | rtok | parse_error | Quelle |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 63 | Dev | 4 | 0 | 0 | 4 | stop | 406 | 273 | 145 | - | pilot |
| 65 | Dev | 2 | 0 | 2 | 4 | stop | 189 | 154 | 92 | - | pilot |
| 66 | Dev | 2 | 0 | 2 | 4 | stop | 155 | 183 | 133 | - | pilot |
| 130 | Dev | 2 | 0 | 2 | 4 | stop | 197 | 144 | 78 | - | canary2 |
| 209 | Dev | 6 | 0 | 0 | 6 | stop | 659 | 332 | 130 | - | pilot |
| 213 | Dev | 2 | 4 | 4 | 6 | stop | 600 | 241 | 47 | - | pilot |
| 304 | Dev | 2 | 2 | 2 | 4 | stop | 437 | 173 | 29 | - | pilot |
| 525 | Dev | 6 | 0 | 0 | 6 | stop | 589 | 320 | 132 | - | pilot |
| 556 | Dev | 2 | 0 | 4 | 6 | stop | 203 | 109 | 43 | - | pilot |
| 557 | Dev | 4 | 0 | 2 | 6 | stop | 449 | 346 | 204 | - | pilot |
| 558 | Dev | 2 | 2 | 4 | 6 | stop | 541 | 304 | 140 | - | pilot |
| 159 | disjunkt | 4 | 0 | 2 | 6 | stop | 379 | 157 | 27 | - | pilot |
| 582 | disjunkt | 0 | 0 | 2 | 2 | stop | 13 | 120 | 113 | `keine_verwertbaren_zellen` | pilot |
| 624 | disjunkt | 0 | 4 | 2 | 2 | stop | 423 | 174 | 42 | - | pilot |

Summe der 14: TP 38, FP 12, FN 28; Goldzellen 66 (38 + 28 = 66).
Dev-Anteil 34 TP / 8 FP, disjunkt-Anteil 4 TP / 4 FP.

`yun2024:582` Rohantwort: `content = {"cells": []}`, `content_chars = 13`,
`content_len = 13`, `finish_reason = stop`, `completion_tokens 120`,
`reasoning_tokens 113`, `reasoning_chars 482`. Der Record ist `continuous` mit
Gold `intervention_group_size 16.0` / `comparator_group_size 16.0`; das Modell
beendet regulaer mit leerer Zellenliste, also kein Length-Abbruch, sondern eine
bewusste Leerantwort.

## e) Streuung

Alle 14 Records haben unter `reasoning_effort = low` genau **eine** Antwort
(Pilot bzw. Canary2; geprueft ueber alle `runs/*/predictions.jsonl` mit
`gateway_params.reasoning_effort == "low"` und `http_status == 200`). Es gibt
keine zweite Antwort desselben Records unter gleichen Parametern, damit ist die
Streuung **nicht geprueft**. Die V2-Zeilen derselben Records entstanden ohne
`reasoning_effort` und endeten im Length-Abbruch; sie sind kein
Wiederholungsmass.

## Grenzen

- Der Hybrid ist eine Substitution von 14 von 699 Zeilen; die restlichen 685
  Zeilen stammen unveraendert aus V2. Kein Gesamtlauf, keine Aussage ueber andere
  Records unter `low`.
- Nicht geprueft: Streuung (e), Verhalten mit `reasoning_effort medium/high`,
  Wirkung auf die 5 `json_kaputt`-Zeilen der Basis, Kosten eines Volllaufs.
- Die Klassenzuordnung in (c) ist eine Auswertungsheuristik auf Goldbasis
  (Schluessel im Gold / anderer Arm mit gleichem Wert / Wert im Goldfeld
  abweichend); sie ist kein Pipeline-Bestandteil.
