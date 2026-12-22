# Ergebnis: Entwicklungslauf Version 3 gegen Version 3 mit Skill

Lauf vom 2026-12-22, ausgewertet nach [PLAN.md](PLAN.md) mit unverändertem Code (`c9bc934`). 43 **gesehene** Studien, ein Durchgang, ein Modell. **Kein Beleg.**

| | Version 3 | mit Skill, vor der Rückfrage | mit Skill, nach der Rückfrage |
|---|---|---|---|
| richtig, gedruckter Wert (29) | 24 | 26 | 26 |
| richtig, kein Wert gedruckt (14) | 12 | 13 | 13 |
| **richtig zusammen (43)** | **36** | **39** | **39** |
| **falscher Wert** | **0** | **0** | **0** |
| ohne Ergebnis oder unnötig gemeldet | 7 | 4 | 4 |

Alle drei Bedingungen des Plans sind erfüllt: mehr richtige Fälle, nicht mehr falsche Werte, kein O-Fall durch eine Rückfrage falsch. Der Unterschied ist nicht gesichert:
bei gedrucktem Wert 3 Studien besser, 1 schlechter, McNemar p = 0,625.

## Was wirkte und was nicht

- **Der Skill-Text wirkte.** Gewonnen: PMC10914330 und PMC12622686 (Wert im Text statt in der falschen Tabelle), PMC7455172 (keine unnötige Enthaltung mehr), PMC11884112
  (Regression nicht mehr als Korrelation gemeldet). Verloren: PMC12835080.
- **Die Rückfrage brachte nichts:** 4 gestellt, 0 geholfen, 0 geschadet. Das Modell wiederholte jedes Mal seine Antwort.
- **Die Zuordnungsprüfung** schlug einmal an, und das war ein **Fehlalarm** (PMC11431134). Einen falschen Wert musste sie in diesem Lauf nicht abfangen.
- **Die vier Fehler von Version 2:** mit Skill alle vier richtig, Version 3 ohne Skill drei von vier.
- **Einigkeit:** In 23 Fällen nannten beide Arme denselben Wert, alle 23 richtig. 12-mal enthielten sich beide, alle 12 richtig. Dasselbe Modell, also keine unabhängigen Leser.

## Die vier restlichen Fälle

| Studie | was passierte | Ursache |
|---|---|---|
| PMC11431134 | richtige Zelle genannt, Prüfung hält „PSQI Components Quality“ für passender als „Total“ | Fehlalarm der neuen Prüfung: Gesamtwert unter Teilwerten nicht erkannt |
| PMC12835080 | richtige Zelle genannt, dazu die Spaltennummer „1“ als weitere Beschriftung | Formfehler |
| PMC8490824 | richtige Zelle genannt, dazu „Pearson's r“ als weitere Beschriftung | Formfehler |
| PMC8817630 | richtig enthalten, der Code meldet Teilwerte als mögliche Stelle | Code meldet zu viel |

In allen vier Fällen hatte das Modell inhaltlich recht. Die Grenze liegt hier im Code, nicht im Modell.
