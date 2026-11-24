# Phase 1 – 08 Champion-Challenger-Plan

## Rollen

- Champion: unveraenderte V2 (`v2_timepoint_cb` Nachzug, 1086/261/385 F1 0,7708 Dev).
- Challenger: genau eine Aenderung, eigene Run-ID bzw. Simulations-ID, sonst identisch.

## Ablauf je Aenderung

1. Hypothese + Modul/Funktion + Fall-IDs festhalten (vor Messung).
2. Offline-Challenger: nur gespeicherte Predictions + deterministische Regel, Scorer unveraendert (Feld+Arm, TOL 1e-6, identische Records).
3. Messung Dev379 + disjunkt320 getrennt, TP/FP/FN/F1 + Differenzen, kein Vermischen von 261/268-Basen ohne Nennung.
4. Regressionstest: alle Champion-TP muessen erhalten bleiben (1086 Dev, 941 disjunkt), Ausnahmen dokumentieren.
5. Entscheidung: GO nur bei F1-Plus ohne TP-Verlust auf beiden Mengen; CONDITIONAL bei Plus nur Dev; NO-GO bei TP-Verlust oder FP-Explosion.
6. Kein neuer Modellauf ohne Freigabe, keine Promptaenderung im Offline-Schritt.

## Messvorschrift

- Scorer: `harness_v3/evaluation.py::score_cells`, keine neue Kennzahl.
- Records: identische IDs, kein 40/379/320-Mix.
- Reports: Simulations-CSV + Metriken-JSON mit Hashes, Record-IDs als Belege.
- Verschlechterung wird verworfen, auch bei plausibler Idee.

## Erster Test (bereit)

- Challenger: Outcome-Filter-Streichung (Platz 1).
- Erwartung: Dev -18 FP, disjunkt -26 FP, 0 TP-Verlust.
- Schutz: 6 Ausnahme-Records `yun2024:455-460`, alle Mean/Group_size-TP.
