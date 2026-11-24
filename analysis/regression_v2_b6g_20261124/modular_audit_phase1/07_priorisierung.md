# Phase 1 – 07 Rangliste der drei besten ersten Aenderungen

Bewertung nach Nachweisbarkeit, F1-Potenzial, Risiko, Offline-Test, Aufwand.

## Platz 1: Outcome-Filter als Challenger (GO, bedingt)

1. Modul: `validate_predictions.py` / `yun_full/validator.py` (Warnung zu Streichung heben, kein Prompt).
2. Ursache: 76 FP Feld-nicht-gefragt, davon 18 regelwidrig (Mean/SD/Events in falschem Outcome-Typ).
3. Belege: `teil6/simulation_outcome_filter.csv`, `fp_feldfrage_regel.csv`, `gold_regelverletzungen.csv`.
4. Ausgang: Dev 1086/261/385 F1 0,7708 (Hauptteil) bzw. 1086/268/385 F1 0,7688 (Teil6 mit goldlosen).
5. Aenderung: Streichung regelwidriger Zellen nach Aufgabendefinition, Neu-Matching, kein Ersatz.
6. Offline-Test: ja, mit gespeicherten Predictions.
7. Erfolg: 0 TP-Verlust, -18 FP Dev / -26 disjunkt, F1 +0,005. Regressionstest: alle 1086 Dev-TP + 941 disjunkt-TP plus 6 Ausnahme-Records `455-460`.
8. Risiko: 58/76 bleiben, Regel ohne Inhaltsvergleich.
9. Entscheidung: CONDITIONAL GO als erster Challenger (isoliert, mit Run-ID, ohne Promptwechsel).

## Platz 2: Arm-Bindungs-Check nur als Warnung (CONDITIONAL GO)

1. Modul: `yun_full/validator.py`.
2. Ursache: 12 FP + 11 FN Arm vertauscht.
3. Belege: `teil5/v2_fp_261.csv`, `v2_fn_385.csv`, `beispiele_muster.csv`.
4. Ausgang: klein (23 Zellen von 646 Fehlern).
5. Aenderung: Warnung bei Tabellenkopf-Mismatch, keine Auto-Korrektur.
6. Offline-Test: ja gegen gespeicherte Texte/Koepfe.
7. Erfolg: Praezisionsgewinn ohne TP-Verlust, F1-Effekt klein.
8. Regressionstest: alle korrekt zugeordneten Paare.
9. Entscheidung: CONDITIONAL GO nur Warnung, kein Ersatz.

## Platz 3: Kein dritter GO (NO-GO fuer Prompt/Zeitpunkt/Retry)

- Zeitpunkt-Prompt, Limit-Erhoehung, Temperatur-Retry: kein belastbarer E3-Gewinn, V6 zeigt +3 TP bei +83 FP, Retry +0. Module `build_prompt`, `call`.
- Entscheidung: NO-GO in Phase 1. Erst nach Platz 1 testen, mit neuem Lauf und eigener Hypothese.

## Warum diese Reihenfolge

Bester Nutzen/Risiko: Platz 1 ist einziger mit beidseitig 0 TP-Verlust und Offline-Beleg. Platz 2 klein aber sicher. Platz 3 wuerde korrekte Zellen riskieren ohne Beleg.
