# Zusammenfassung: V2-Modular-Audit Phase 1 + Teil 10

Stand: 24.11.2026. Offline, read-only, kein Modellauf. Commits `665f573` (Teil 10), `9b1e7da` (Phase 1).

## Was untersucht wurde

- V2-Pipeline (`public_benchmark/extended_benchmark/`): Extraktion, Prompt, Lauf, Parsing, Bewertung, Diagnose.
- Regression V2 vs B6g (Dev379, 1471 Goldzellen, Scorer Feld+Arm TOL 1e-6).
- Teile 1–10 und Modular-Audit Phase 1 (Architektur, Fehlerzuordnung, Potenzial, Offline-Test, Baselines, Priorisierung).

## Kernzahlen

- V2 Dev379: 1086 TP / 261 FP / 385 FN, F1 0,770759.
- B6g Dev379: 147 TP / 126 FP / 1324 FN, F1 0,168578.
- Disjunkt V2: 0,72–0,76 F1 (320/58/94/36 Records).
- Teil6-Basis abweichend 268 FP (inkl. 7 goldlose Zellen), daher F1 0,7688. Für Vergleiche Hauptteil-Basis 261 nennen.

## Fehlerbild

- FN 385: keine Ausgabe 206, Zeitpunkt 81, Änderungswert 40, sonst 41, Arm 11, andere N 6.
- FP 261: Other 173, Feld-nicht-gefragt 76, Arm 12.
- Leer Klasse B: 32 Records (`cells []`), 36 Goldzellen. Toleranter Parser +0.
- Fehlend: 389 still (0 explizit), Max 6 je Record.
- Retry T=0,3: 38 Versuche, 0 Zellen, Delta 0.

## Teil 10 Upper Bounds (hybrid V2/B6g)

- Kategorien: A 141, B 1051, C 5, D 73, E 201.
- A1 deterministisch: +3 TP / +48 FP, F1 -0,0116.
- B1 deterministisch: -51 TP / +51 FP, F1 -0,0362.
- Oracle A2: +3 TP, F1 +0,0013. Oracle B2: +6 TP, F1 +0,0043.
- Kombi-Oracle: +9 TP, F1 +0,0056 auf 6/379 Records. Schaden auf 35 Records.
- Ergebnis A: Hybrid nicht sinnvoll. V2 bleibt, B6g bleibt Diagnose.

## Erste Verbesserung (Champion-Challenger)

1. Outcome-Filter (Platz 1, CONDITIONAL GO): -18 FP Dev / -26 disjunkt, 0 TP-Verlust, offline testbar. Datei `validate_predictions.py` / `validator.py`.
2. Arm-Warnung (Platz 2, CONDITIONAL GO nur Warnung): 23 Zellen, kleiner Effekt.
3. Prompt/Zeitpunkt/Retry (NO-GO): V6 +3 TP bei +83 FP, Retry +0.

## Messregel

- Identische Records, Scorer unverändert, Dev + disjunkt getrennt, TP-Erhalt Pflicht (1086 Dev, 941 disjunkt), keine 261/268-Vermischung.

## Offen

- V6-Temperatur/max_tokens fehlt, 57er-Sperrliste nicht auffindbar (daher kein Tuning), 77 Goldwerte ohne Textfund, pytest-Timeout als Einschränkung, Push durch Altdatei-Hook blockiert.
