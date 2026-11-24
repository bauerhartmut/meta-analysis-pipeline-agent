# R1 Abschluss – Ergebnis B (negativer Entwicklungsbefund, Abbruch nach Upper Bound)

Stand: 24.11.2026 · HEAD `aed412b` · Seed `20261124` · Offline, deterministisch, read-only.
Auftrag: Mean/SD-Bindungsverluste (Block+Arm+Zeit), erst Upper Bound, bei zu kleiner Bound abbrechen, keine Oracle in Produktion.

## 1. Befund

- Baseline eingefroren und reproduziert: B6 Dev379 TP147/FP126/FN1324, Precision 0,5385, Recall 0,0999, F1 0,1686. Benoetigt fuer +0,02 F1: 22 zusaetzliche TP.
- Upper Bound strikt: 433 relevante Mean/SD-Verluste, davon L4 realistisch erreichbar 15 in 8 Dokumenten.
- Stop-Regel: L4=15 < Bedarf 22. Daher ABBRUCH, keine Variant-C-Implementierung.
- Berichte: `docs/harness_v4/R1_PHASE0_BASELINE.md`, `docs/harness_v4/R1_PHASE1_UPPER_BOUND.md`.
- Skript: `scripts/r1_phase0_phase1_upperbound.py`. Daten: `data/harness_v4/r1_phase0/baseline_*.json`, `data/harness_v4/r1_phase1/upper_bound*.json`.

## 2. Entscheidung

R1 wird als Ergebnis B geschlossen: negativer Entwicklungsbefund, kein Produktionscode geaendert, keine Gold-/Matching-/Metrikveraenderung, kein Modellaufruf, kein Netz.
Keine neue Runde ohne neue Hypothesenquelle mit Vorregistrierung.

## 3. Reproduktion

```bash
PYTHONIOENCODING=utf-8 python scripts/r1_phase0_phase1_upperbound.py
PYTHONIOENCODING=utf-8 python scripts/pruefe_report_patch.py
PYTHONIOENCODING=utf-8 python -m pytest tests/test_harness_v4_semantics.py -q
```
