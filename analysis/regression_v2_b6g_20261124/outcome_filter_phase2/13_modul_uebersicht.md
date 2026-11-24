# Modulübersicht: Outcome-Filter in `yun_full/validator.py`

Stand: 24.11.2026. Commits: `f2b4da3` (Minimalvariante), `50a5164` (Flag + Test).

## 1. Bearbeitetes Modul

Datei: `public_benchmark/extended_benchmark/yun_full/validator.py` (produktionsnah, nicht gitignored).

Neu hinzugefügt, `pruefe()` unverändert:

- `outcome_kind(feld)`: Feldart nach erstem Unterstrich (group_size, events, mean, standard_deviation).
- `outcome_filter_minimal(record, zellen)`: streicht nur mean-bei-binary, behält events immer, Fail-closed bei unbekanntem outcome_type. Rückgabe (behalten, entfernt).
- `wende_outcome_filter_an(record, zellen, aktiv=False)`: explizites Opt-in. Default False = keine Änderung.
- CLI `--filter-outcome-minimal`: wendet den Filter vor `pruefe()` und `--gegen-gold` an, meldet die Entfernt-Zahl.

## 2. Verbesserung (gemessen, kein Modellauf)

Minimalvariante, identischer Scorer Feld+Arm TOL 1e-6:

| Basis | Champion | Challenger minimal | Delta |
|---|---|---|---|
| Dev379 | 1086/261/385, F1 0,770759 | 1086/253/385, F1 0,772954 | -8 FP, 0 TP |
| Disjunkt 320 | 941/250/361, F1 0,754914 | 941/224/361, F1 0,76287 | -26 FP, 0 TP |
| Entfernt | — | 36 (10 Dev, 26 disjunkt), alle mean-bei-binary | — |

Volle Phase-2-Variante zum Vergleich: Dev -18 FP, disjunkt -26 FP, 0 TP (10 events-bei-continuous zusätzlich, alle Dev). Die Minimalvariante sichert den kompletten disjunkten Gewinn bei null Gold-Ausnahme-Risiko (`yun2024:455-460`).

## 3. Absicherung

- Regressionstest `public_benchmark/tests/test_outcome_filter_flag.py` (5 Tests): Default entfernt nichts, Flag entfernt nur mean-bei-binary, events-bei-continuous bleiben, unknown fail-closed, `pruefe()` warnt weiter.
- Checks: 11 passed (5 neu + 6 `test_yun_metriken.py`), `pruefe_report_patch.py` wirksam.
- Erlaubte Call-Site: nur der V2-Nachlauf-Postprocessing-Schritt darf `aktiv=True` setzen; CLI-Default bleibt aus.
