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
