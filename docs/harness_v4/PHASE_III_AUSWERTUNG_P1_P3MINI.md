# Phase III – Auswertung Experiment P1/P3-mini (negativ, verworfen)

Stand: 23.11.2026 · Basis B6 unveraendert (Revert erfolgt) · Keine Netzlaeufe, keine Gold-/Matching-/Metrikveraenderung.

## 1. Untersuchte Fehlerursache

Prosa-Bindungsverluste mit fehlender Statistik (`goldstatistik_nicht_erkannt`, 158) und fehlendem Arm (`goldarm_nicht_erkannt`, 111), Leitbeispiel `yun2024:138` (binaer, „live births (32 in the 3 h group …“, Arme nur als Kurzcodes `3h`/`20h`).

## 2. Hypothese (aus `PHASE_III_HYPOTHESEN_P1_P3MINI.md`)

- Fernwort `patients` stiehlt `group_size` (Satzebene statt Naehe).
- Binaere Prosa-Zaehldaten ohne Statistikwort sind `events`.
- Distinctive Kurzcodes loesen den Arm im Satz (mit Naehedisambiguierung).

## 3. Geaenderter Codebereich (versuchsweise, danach revertiert)

Nur `research_agent/harness_v4/semantics/binder.py`: Kurzcode-Aliasse, Satz-Naehe fuer Kurzcodes, Prosa-Naehepruefung fuer `group_size`, binaerer Prosa-Fallback. Aufloesung, Evidenz, Kandidaten, Retrieval unveraendert. Unit-Tests (6) waren gruene, wurden mit dem Revert entfernt; Verhalten ist in §5 an Beispielen belegt.

## 4. Tests

- Neu (temporär): 6 Unit-Tests fuer Naehe, Fallback, Kurzcode-Arme, Prozent-/Nicht-binaer-Grenzen – alle bestanden.
- Bestand: `test_harness_v4_semantics.py` 20/20 bestanden (vor und nach Revert).
- Volle Harness-Suite und `pruefe_report_patch.py` bleiben vor Release zu bestaetigen; diese Auswertung veraendert keinen Code.

## 5. Wirkung auf die Fehlerklasse (Dev 379, CLI `evidence`/`resolve`, Messung vor Revert)

| Ebene | Referenz B6 | Experiment | Differenz |
|---|---|---|---|
| Semantik Key-Recall | 0,3487 (513/1.471) | 0,3549 (522/1.471) | +9 Zellen |
| Kandidaten-Precision | 0,4409 (1.059/2.402) | 0,4362 (1.064/2.439) | −0,0047 |
| Assignments resolved / ambig / ungeloest | 61.810 / 34.794 / 109.227 | 62.261 / 31.105 / 112.465 | +451 / −3.689 / +3.238 |
| Zell-Recall (final) | 0,0999 (147/1.471) | 0,0999 (147/1.471) | 0 |
| Zell-Precision (final) | 0,5385 (147/273) | 0,5424 (147/271) | +0,0039 bei −2 Entscheidungen |
| Zell-F1 (final) | 0,1686 | 0,1688 | +0,0002 (Ziel: +0,02) |

Beispiel `yun2024:138`: `intervention_events` von `not_found` nach `conflicting` (Semantik loest, Resolution haelt offen). Kein einziger zusaetzlicher finaler Treffer.

## 6. Regressionen

- Kandidaten-Precision leicht gesunken, Zell-Precision minimal gestiegen, Zell-Recall unveraendert. Keine schwere Regression, aber auch kein Gewinn.
- Leitplanken (Key-Recall ≥ 0,3460, Zell-Precision ≥ 0,4613) eingehalten.

## 7. Entscheidung

Hypothese end-zu-end widerlegt: Semantik-Bindung verbessert (+9 Key), finale Extraktionsqualitaet unveraendert (F1 +0,0002, weit unter Ziel +0,02). Keine Rettung durch zusaetzliche Aufloesungslogik. Aenderung revertiert; Pipeline steht wieder auf B6. Naivechste Massnahme: P2 (Tabellen-Kopfpfad als Hypothesen-Fallback) nur dann angehen, wenn ein Beispiel belegt, dass Kopfpfad-Information final durch die Resolution kommt – sonst ebenfalls verwerfen.
