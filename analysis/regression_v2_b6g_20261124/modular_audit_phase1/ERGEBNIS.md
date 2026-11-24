# Phase 1 – ERGEBNIS (Management + Startempfehlung)

HEAD `2cdb39b` (Nachfolger von `92d9816`). Offline, read-only, kein Modellauf. Nur `modular_audit_phase1/` neu.

## Antworten auf die 9 Fragen

1. Meiste nachweisbare Fehler: keine Ausgabe 206 FN + Other-FP 173 + Zeitpunkt 81 auf Dev379 (646 Fehler gesamt 385 FN + 261 FP).
2. Einfluss: `run_extended_extraction.py` (build_prompt/call/parse_cells) fuer fast alles; `validate_predictions.py` fuer 18/76 FP; Evaluation nur messend.
3. Ohne neuen Lauf: Outcome-Filter (-18/-26 FP, 0 TP-Verlust). Parser/Retry +0 gemessen.
4. Zwingend Lauf: Zeitpunkt, Kontextlimit, Modell/Temperatur, Other-FP-Ursache.
5. Bestes Verhaeltnis: Outcome-Filter (klein, sicher, offline, beidseitig belegt).
6. Erste Datei/Funktion: `validate_predictions.py` / `yun_full/validator.py` (Streichung regelwidriger Zellen).
7. Messung: Champion vs Challenger, identische Records, Scorer Feld+Arm TOL 1e-6, Dev + disjunkt, TP-Erhalt als Pflicht.
8. Regressionsschutz: alle 1086 Dev-TP + 941 disjunkt-TP, speziell `yun2024:455-460` (6 Ausnahmen), Mean/Group_size-TP.
9. Unsicherheiten: 261 vs 268 FP-Basis (7 goldlose Zellen), Musterueberlappung, V6-Temperatur fehlt, Zeitpunkt ohne Annotation, 77 Goldwerte ohne Textfund.

## Startempfehlung

CONDITIONAL GO nur fuer Outcome-Filter-Challenger (offline, isoliert, mit Run-ID). Kein Prompt-, kein Modell-, kein Temperatur-Schritt. Arm-Check nur als Warnung. Rest NO-GO.

## Luecken

- V6-Temperatur/max_tokens nicht gespeichert.
- 57er-Sperrliste nicht auffindbar (daher kein Tuning).
- Tests 20/20 nicht erneut offline ausgefuehrt (keine Codeaenderung, als Einschränkung dokumentiert).
