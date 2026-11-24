# Stand v2.1: Outcome-Filter abgeschlossen

Stand: 24.11.2026. Modul `public_benchmark/extended_benchmark/yun_full/validator.py` ist als **v2.1 abgeschlossen**.

## 1. Aktueller Stand

- v2.1 = V2-Champion plus explizit opt-in Minimalfilter: nur mean-bei-binary wird gestrichen, events bleiben immer, unknown fail-closed.
- Default-Verhalten unverändert (`aktiv=False`): ohne Flag ändert sich keine Pipeline, `pruefe()` nur Warnungen wie bisher.
- Erlaubte Call-Site: nur der V2-Nachlauf-Postprocessing-Schritt darf `aktiv=True` setzen.
- Gemessen (identischer Scorer Feld+Arm TOL 1e-6): Dev 1086/253/385 F1 0,772954 (-8 FP, 0 TP), disjunkt 941/224/361 F1 0,76287 (-26 FP, 0 TP). Basis Champion Dev F1 0,770759, disjunkt F1 0,754914.
- Gold-Ausnahmen `yun2024:455-460` (events-bei-continuous) bewusst nicht angerührt; volle Phase-2-Variante (-18/-26 FP) bleibt Challenger, kein Produktionscode.
- Absicherung: 11 Tests grün (5 neu + 6 `test_yun_metriken.py`), `pruefe_report_patch.py` wirksam, deterministisch, 36 Streichungen protokolliert.

## 2. Vorgehen (wie wir hierher kamen)

1. Phase 1 Modular-Audit: V2-Architektur, Fehlerzuordnung, Potenzial, Baselines, Priorisierung — Ergebnis Outcome-Filter als Hebel 1.
2. Phase 2 Challenger: exakte Teil-6-Regel isoliert nachgebaut, zweimal deterministisch evaluiert (Dev -18 FP, disjunkt -26 FP, 0 TP) — Beschluss CONDITIONAL GO wegen 6 Gold-Ausnahmen.
3. Implementierungsauftrag: Ausnahmeregel (events nur mit Zweitbedingung) plus harter TP-Stopp (ein TP-Verlust = Abbruch).
4. Minimalvariante umgesetzt: nur mean-bei-binary, damit Gold-Risiko entfällt, disjunkter Gewinn (-26) voll erhalten.
5. Flag-Verdrahtung: `wende_outcome_filter_an(..., aktiv=False)` plus CLI `--filter-outcome-minimal`, Regressionstest dazu, Call-Site auf V2-Nachlauf begrenzt.
6. Dokumentation: Modulübersicht (13) und dieser Stand (14) als Abnahmebasis.

## 3. Commits und Artefakte

- `28613a4` Phase-2 Challenger CONDITIONAL GO, `3d64397` Implementierungsauftrag, `f2b4da3` Minimalvariante (Tor PASS), `50a5164` Flag + Regressionstest, `63f0cf1` Modulübersicht.
- Artefakte: `01_filter_rekonstruktion.md`, `03_challenger_predictions.jsonl`, `ERGEBNIS.md`, `11_implementierungsauftrag.md`, `minimal_eval.py` + `12_minimal_*`, `13_modul_uebersicht.md`, diese Datei.
