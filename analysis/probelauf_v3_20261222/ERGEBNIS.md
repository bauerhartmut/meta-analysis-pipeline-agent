# Ergebnis: Probelauf der Version 3 auf den 22 Entwicklungsstudien

Lauf am 2026-12-22, vom Nutzer freigegeben, nach [PLAN.md](PLAN.md) (Stand `0f46e07`). 22 Aufrufe, alle beantwortet, keiner wiederholt, nichts abgeschnitten,
298.284 Eingabe- und 17.397 Ausgabe-Token. Die Vergleichswerte hat eine KI gelesen, kein Mensch geprüft. Version 2 und 3 bleiben ausgeschaltet.

## Zahlen nach der vorab festgelegten Zählweise

| | richtig | nicht richtig | falsch |
|---|---|---|---|
| 18 Studien mit gedrucktem Wert | **14** | 4 (alle `offen`) | **0** |
| 4 Studien ohne passenden Wert | 2 (`enthalten`) | 2 (`offen`) | **0** |
| **zusammen** | **16 von 22** | 6 | **0** |

`fraglich` kam nicht vor. Die mildere Nebenrechnung (`offen` ohne gedruckten Wert gilt als richtig, weil kein falscher Wert herauskommt) ergibt 18 von 22.

## Die drei gefragten Kennzahlen

| | Anzahl |
|---|---|
| Antworten mit Tabelle als Fundstelle | 19 (dazu 1 Textstelle, 2 Enthaltungen) |
| davon Beschriftungen, die der Code in dieser Tabelle wiederfindet | 18 von 19 |
| davon vom Code abgelesen (`gelesen`) | 13 von 19 |
| davon Wert gleich der Vergleichsliste | **13 von 13** |
| `offen` | 6 |
| `fraglich` | 0 |

Die Textstelle (PMC12070766) wurde über das Zitat gelesen und war richtig.

## Die sechs Fälle ohne Ergebnis

| Studie | Wert gedruckt? | was passierte | Ursache |
|---|---|---|---|
| PMC10914330 | ja, nur im Text | Modell nennt eine Tabelle, in der beide Variablen Zeilen sind; Code: keine gemeinsame Zelle | Modell wählt eine falsche Tabelle |
| PMC11431134 | ja, Spalte „Total“ | Modell nennt dazu die Überschrift der Teilwert-Spalten als weitere Beschriftung; keine Zelle trägt beides | überflüssige weitere Beschriftung |
| PMC12622686 | ja, nur im Text | Modell nennt eine Tabelle mit Gruppenmittelwerten; Code: keine Korrelationstabelle | Modell wählt eine falsche Tabelle |
| PMC13570035 | ja | Modell nennt als Beschriftung von A den Wortlaut der Überschrift, nicht einer Zeile | Regel „Überschrift nennt die Variable, dann null“ nicht befolgt |
| PMC8817630 | nein, nur Teilwerte | Modell nennt Teilwert-Spalten; Code: keine Zelle | **Schutz hat gegriffen**: im Skill-Benchmark lieferte die Vorgängeranweisung hier einen falschen Wert |
| PMC12920586 | nein, nur Bildschirmnutzung | Modell nennt eine fremde Spalte als Schlaf; Code: keine Zelle | **Schutz hat gegriffen** |

## Einordnung

- **Kein einziger falscher Wert.** Jeder Fehler des Modells endete als `offen`, nie als Zahl.
- **Wo der Code abliest, stimmt der Wert immer** (13 von 13). Die Schwäche liegt im Finden: 4 von 18 gedruckten Werten blieben offen. Zwei davon sind Formfehler der Antwort
  (PMC11431134, PMC13570035), zwei die Wahl einer falschen Tabelle, obwohl der Wert im Text steht.
- **Vergleich, kein Test:** Der Arm `skill` des Skill-Benchmarks war auf denselben Studien 21 von 22 richtig, mit 1 falschen Wert (PMC8817630) und milderer Zählweise.
  Version 3 findet also weniger, macht aber keine Fehler.
- Die 22 Studien gelten jetzt für Version 3 als gesehen. Änderungen aus diesen Fällen sind erlaubt, aber nur ungesehene Studien können sie belegen.

## Mögliche Änderungen (nicht umgesetzt, brauchen Freigabe)

1. Code: Eine Beschriftung, die nicht in der Tabelle, aber in deren Überschrift steht, wie `null` behandeln (PMC13570035).
2. Code: Passt mit allen weiteren Beschriftungen keine Zelle, aber ohne eine von ihnen genau eine, bleibt es `offen`, wird aber als Kandidat gezeigt; kein Ablesen (PMC11431134).
3. Anweisung: Steht der Wert nur im Text, ist eine Tabelle ohne Zelle für beide Variablen keine Fundstelle (PMC10914330, PMC12622686).

## Umgesetzt nach dem Lauf (2026-12-22, vom Nutzer freigegeben)

Getestet nur mit erfundenen Tabellen in `research_agent/tests/test_extraktion_v3.py`. Kein Modellaufruf, Version 3 bleibt ausgeschaltet.

1. **Überschrift:** Steht eine Beschriftung nicht in der Tabelle, aber als Ganzes in deren Überschrift, gilt sie wie `null`. Dann muss eine weitere Beschriftung die zweite Achse
   festlegen, sonst bleibt es `offen`. Ein bloßer Wortteil der Überschrift zählt nicht.
2. **Überflüssige weitere Beschriftung:** Passt keine Zelle, ohne genau eine der weiteren Beschriftungen aber genau eine gefüllte, bleibt es `offen`. Die Zelle wird nur als
   Kandidat für einen Menschen gezeigt, nie gelesen. Ein älterer Test erwartete hier „keiner Zelle“; er erwartet jetzt diesen Hinweis, das Ergebnis bleibt `offen`.
3. **Anweisung:** Eine Tabelle ist nur dann die Fundstelle, wenn eine ihrer Zellen zu beiden Variablen gehört. Weitere Beschriftungen nur, wenn sie direkt an Zeile oder Spalte
   dieser Zelle stehen.

**Rundlauf** über die 23 Korrelationstabellen: unverändert 458 von 904 Zellen gelesen, 0 falsch.

**Die gespeicherten 22 Antworten neu ausgewertet**, nur beschreibend: Das sind gesehene Fälle, und Änderung 3 wirkt erst bei neuen Antworten.

| | vor den Änderungen | danach |
|---|---|---|
| richtig, gedruckter Wert (18) | 14 | **15** (PMC13570035 über die Überschrift) |
| richtig, ohne passenden Wert (4) | 2 | 2 |
| falsch | 0 | 0 |
| Kandidat für einen Menschen | 0 | 1 (PMC11431134, der Kandidat ist der richtige Wert) |

Die beiden Studien ohne passenden Wert, in denen das Modell falsche Zellen nannte, bleiben `offen`, ohne Kandidaten. Ob Änderung 3 die zwei falschen Tabellen verhindert,
zeigt erst ein Lauf auf ungesehenen Studien.
