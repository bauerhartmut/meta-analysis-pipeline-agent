# Umgebung und Abhängigkeiten (Phase 6)

Aufgenommen am 2026-11-29 auf dem Arbeitsrechner (Windows, Git Bash).

## Python

| Paket | Version |
|---|---|
| Python | 3.12 (MSYS2/UCRT64) |
| numpy | 2.2.3 |
| scipy | 1.15.2 |
| pandas | 2.2.3 |
| pytest | im venv vorhanden (Tests: `9 passed`) |

`statsmodels` ließ sich in dieser Umgebung nicht installieren (kein passendes
Wheel, Build schlug fehl). Deshalb eigener Likelihood-Fit in
`scripts/s003_clm.py` statt `OrderedModel`.

## R

**Nicht installiert.** `analysis/s003_clm.R` ist die Vorlage für den
Originalaufruf (`ordinal::clm`), wurde aber nicht ausgeführt. Das ist die
wichtigste offene Lücke des Berichts.

## Reproduzierbarkeit

* Alle Skripte sind deterministisch; kein Zufallsgenerator, kein Seed nötig.
  Das einzige iterative Verfahren ist der Optimierer, dessen Ergebnis über den
  Gradientennorm (7,5·10⁻⁵) und den Vergleich mit den publizierten Werten
  geprüft wird.
* Eingabedaten sind über SHA-256 festgelegt (`ergebnisse.json`, Feld
  `quellen_sha256`):

| Datei | SHA-256 |
|---|---|
| `debategpt.csv` | `523c39704053142d1682b21cc34775b2e0cab2fe84d234e4a162cab315bc2152` |
| `df_extended.csv` | `a9f0358a0a724b9f6ce4200d3f006e60b7bf790669d26357e7c9aa971547388b` |
| `Merged_Analyses_Experiment_1.r` | `9740b3173a3f2c48034fb94e9c182e1906a96b9c26759047287ebfe5a7a72786` |
| `regressionAnalysisR.ipynb` | `91442901f131bf7d593f599fafbe1341f2e52a94b12e3cf0edd1feab45aacb49` |
| `process_data.py` | `974d7a2e6c5607a97cdecd8c432e8676688641819ab26e5d3e9b00192c0608b7` |

## Reihenfolge zum Nachrechnen

```bash
python scripts/s003_clm.py                 # Ordinalmodell, ORs und CIs
python scripts/s001_nachrechnen.py         # Compliance aus den Rohdaten
python scripts/phase6_dedup_diagnose.py    # Dreifachlesung
python scripts/phase6_zusammenfassung.py   # ergebnisse.json
python -m pytest research_agent/tests/test_meta_externe_validierung.py -q
```
