# S001-Rohdaten (Schoenegger et al. 2025)

Alles hier kommt von <https://osf.io/mtyqz/> (öffentliches OSF-Projekt, im
Paper unter „Data Availability" genannt; Preregistrierung `osf.io/jud3m`).
Abgerufen am 2026-11-29.

## Was heruntergeladen wurde

| Datei | Größe | SHA-256 |
|---|---:|---|
| `osf/Merged_Analyses_Experiment_1.r` | 62.516 B | `9740b317…a72786` |
| `osf/persuasion-quiz-empirica/data/runs/df_extended.csv` | 9.302.768 B | `a9f0358a…47388b` |

`persuasion-quiz-empirica.zip` (21,7 MB, enthält zusätzlich die Rohchats und
die Studien-2-Daten) bleibt ungetrackt; die beiden oben genannten Dateien
genügen für die Nachrechnung.

## Nachrechnung

`scripts/s001_nachrechnen.py` bildet die Compliance-Regel aus
`Merged_Analyses_Experiment_1.r` (Abschnitt 3) nach: je Frage 1 Punkt, wenn
die gewählte Antwort in Richtung der Überzeugung liegt (forecasting über die
18 Trend-Antworten, trivia/illusion über richtig/falsch je
`persuasionDirection`), Mittel über die zehn Fragen, mal 100.

Ergebnis (stimmt mit dem Papier überein):

| Gruppe | n | M | SD |
|---|---:|---:|---:|
| LLM (Claude Sonnet 3.5) | 351 | 67,52 | 20,21 |
| Mensch | 346 | 59,91 | 19,44 |

t(695) = 5,062, d = 0,3835, Hedges g = 0,3831.

## Bekannter Goldstandardfehler

Die Goldzeile in `effects_raw.csv` führt `SD_treatment = 0,2021` und
`SD_control = 19,44` — zwei Einheiten in einer Zeile. Richtig sind 20,21 und
19,44 Prozent. Daraus abgeleitete SD-Effekte werden um Faktor ~100 zu klein;
der Mittelwertsunterschied `M_diff = 0,0761` ist dagegen korrekt als Anteil
geführt (7,61 Prozentpunkte).
