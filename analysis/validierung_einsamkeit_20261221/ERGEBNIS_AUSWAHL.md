# Ergebnis der Auswahl: vorab gesetzte Mindestzahl nicht erreicht

Ein Lauf von `auswahl.py` am 2026-12-21, Regeln und Skript vorher committet (`ebf5a1a`, `c9b2e29`). Kein Modellaufruf. Danach wurde nichts geändert.

| | Ergebnis | Schranke |
|---|---|---|
| K (Wert gedruckt) | **6** | mindestens 8, **verfehlt** |
| O (keine Korrelation im Text) | 8 | mindestens 5, erfüllt |
| Gegenprobe mit verschobenen Beträgen | 0 von 264 bestanden | höchstens 2 %, erfüllt |

Nach den Regeln wird deshalb gestoppt. Benchmark-Plan und Auswertungsskript sind noch nicht geschrieben.

## Warum Studien herausfielen (41 von 55)

| Grund | Studien |
|---|---|
| nicht frei lizenziert | 20 |
| Korrelation nur im Text oder in einer Tabelle, die nicht zählt | 7 |
| keine verwendbare CSV-Zeile (5-mal Zusätze in Klammern oder zu langer Wortlaut des Maßes, 1-mal Löschvermerk) | 6 |
| kein Feld mit passender Beschriftung | 5 |
| Feld mit mehreren Werten, mehrere passende Felder, kein Volltext | je 1 |

Nach dem Lauf wurden Beschriftungen und Ausschlussgründe durchgesehen, mit verdeckten Zahlen. Dabei fiel auf: Bei mindestens einer Arbeit steht der Name der
Variable in der zweiten Spalte hinter einer Nummer, was der XML-Leser nicht als Zeilennamen erkennt. Das wurde **nicht** nachgebessert, weil eine Änderung nach
Einsicht in das Ergebnis genau auf die fehlende Mindestzahl zielen würde.
