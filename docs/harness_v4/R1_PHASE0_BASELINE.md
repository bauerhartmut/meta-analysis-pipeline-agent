# R1 Phase 0 – Baseline einfrieren und reproduzieren (offline, read-only)

Stand: 24.11.2026 · Seed `20261124` · HEAD `54fddfd` (Pruefung: `git rev-parse HEAD` im Manifest) · Kein Modellaufruf, kein Netz, keine Gold-/Matching-/Metrikveraenderung, kein Produktionscode geaendert.

## 1. Aufgaben und Ergebnis

- Git-Status dokumentiert: Arbeitsbaum nicht sauber (fremde uncommittete Aenderungen ausserhalb R1, siehe Manifest `git_status_kurz`). R1 legt nur neue Dateien unter `data/harness_v4/r1_*`, `docs/harness_v4/R1_*`, `scripts/r1_*` an; bestehende Dateien unveraendert.
- HEAD festgehalten: siehe `data/harness_v4/r1_phase0/baseline_manifest.json`.
- B6-Referenz im selben Lauf neu berechnet (nicht kopiert): `scripts/r1_phase0_phase1_upperbound.py` wertet `yun699_volltext_v2.jsonl` (Dev, 379 Records) gegen `data/harness_v4/phaseB_b6g_dev379/resolution.json` mit derselben Zellregel (Feld inklusive Arm plus Wert, Toleranz 1e-6) aus.
- Vergleich gegen gespeicherte Referenz `data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json`: keine Abweichung.

## 2. Neuberechnung (global)

| Groesse | Neuberechnung | Gespeichert | Status |
|---|---|---|---|
| TP | 147 | 147 | identisch |
| FP | 126 | 126 | identisch |
| FN | 1324 | 1324 | identisch |
| Precision | 0,538462 | 0,538462 | identisch |
| Recall | 0,099932 | 0,099932 | identisch |
| F1 | 0,168578 | 0,168578 | identisch |

Abnahmekriterium erfuellt: reproduzierbar, keine ungeklarten Abweichungen. Ergebnis-Hash siehe `baseline_reproducibility.json`.

## 3. F1-Ziel exakt

Bei konstantem FP=126 und FN=1324 (Gold fix 1471) erfordert +0,02 absolute F1-Punkte exakt **22 zusaetzliche TP** (nicht ~19; die Schaetzung im Auftrag ist durch Nichtlinearitaet von F1 zu niedrig). Ziel-F1: 0,188578.

## 4. Herkunft 0,4613

0,4613 ist die historische B1/Phase-A-Zell-Precision (137/297). Sie gilt als absolute Untergrenze, nicht als primaeres Ziel. Primaeres Kriterium bleibt marginale Precision >= Referenz-Precision 0,5385.

## 5. Artefakte

- `data/harness_v4/r1_phase0/baseline_manifest.json` (HEAD, Seed, Hashes der Eingaben)
- `data/harness_v4/r1_phase0/baseline_metrics.json` (Neuberechnung vs. gespeichert, F1-Ziel)
- `data/harness_v4/r1_phase0/baseline_reproducibility.json` (Ergebnis-Hash)
- Skript: `scripts/r1_phase0_phase1_upperbound.py` (Phase 0 + 1, deterministisch, Seed 20261124)

## 6. Reproduktion

```bash
PYTHONIOENCODING=utf-8 python scripts/r1_phase0_phase1_upperbound.py
```

Zwei identische Laeufe erzeugen identische TP/FP/FN und identische Upper-Bound-Zaehlung (zweimal ausgefuehrt, L4 beide Male 15).
