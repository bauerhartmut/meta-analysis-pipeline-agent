# Coverage und Selective Accuracy

Lauf `bm_v2_20261205_glm`. Strukturgroessen und vorhandene Zaehler; keine
Neumessung, keine Modellaufrufe.

## Zeilen

| Groesse | Wert | Quelle |
| --- | ---: | --- |
| Goldzeilen gesamt | 209 | `records.jsonl` |
| Konfliktzeilen (38 Audit + 2 `audit_exposed`) | 40 | Auditliste |
| bewertbar | 169 | Differenz |
| **Coverage** (bewertbar / gesamt) | **0.809** | berechnet |

## Record- und Zellabdeckung

| Begriff | Definition | Wert |
| --- | --- | ---: |
| Record Coverage | Zeilen mit Vorhersage / Goldzeilen | 95/209 = 0.455 |
| Cell Prediction Coverage | vorhergesagte Zellen / Goldzellen | 426/810 = 0.526 |
| Cell Match Coverage | Treffer / Goldzellen | 341/810 = 0.447 |

Die drei Zahlen sind nicht austauschbar: knapp die Haelfte der Zeilen hat eine
Vorhersage, gut die Haelfte der Goldzellen wird vorhergesagt, und weniger als
die Haelfte trifft.

## Abdeckung je Feld

`Feldabdeckung` ist der Anteil der Goldzellen eines Feldes, fuer den ueberhaupt
eine Vorhersage existiert; `Recall` der Anteil, der inhaltlich trifft. `TP` ist
`matched`, nicht `covered`: eine Goldzelle kann eine Vorhersage haben und trotzdem
falsch sein. Exakte Zaehler in `kennzahlen_verbindlich.md`.

| Feld | Gold | Vorhersage | Goldzellen mit Vorhersage | davon TP | Feldabdeckung | Recall | Precision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `comparator_events` | 126 | 62 | 61 | 61 | 0.492 | 0.484 | 0.984 |
| `comparator_group_size` | 209 | 95 | 95 | 90 | 0.455 | 0.431 | 0.947 |
| `comparator_mean` | 43 | 32 | 13 | 12 | 0.744 | 0.279 | 0.375 |
| `comparator_standard_deviation` | 27 | 24 | 12 | 11 | 0.889 | 0.407 | 0.458 |
| `intervention_events` | 126 | 62 | 61 | 58 | 0.492 | 0.460 | 0.935 |
| `intervention_group_size` | 209 | 95 | 95 | 86 | 0.455 | 0.411 | 0.905 |
| `intervention_mean` | 43 | 32 | 13 | 12 | 0.744 | 0.279 | 0.375 |
| `intervention_standard_deviation` | 27 | 24 | 12 | 11 | 0.889 | 0.407 | 0.458 |

Bemerkenswert: bei `mean` und `standard_deviation` ist die Feldabdeckung hoch
(32 von 43 bzw. 24 von 27), aber Precision und Recall liegen unter 0.5. Dort
fehlt also nicht die Vorhersage, sondern sie trifft die falsche Zahl oder die
falsche Spalte. Bei `events` und `group_size` ist es umgekehrt: niedrige
Abdeckung, hohe Precision.

## Antwortabdeckung (vorhandene Zaehler, unveraendert)

| Groesse | Wert | Quelle |
| --- | ---: | --- |
| Zeilen mit Vorhersage | 95 | `metrics.json` |
| `row_coverage` | 0.455 | `metrics.json` |
| verwertbare Antworten | 95 | `metrics.json` |
| ohne Aufruf | 56 | `metrics.json` |
| Gateway-Fehler | 34 | `metrics.json` |

## Definitionen

```
Coverage           = bewertbare Zeilen / alle Goldzeilen
Record Coverage    = Zeilen mit Vorhersage / alle Goldzeilen
Cell Coverage      = vorhergesagte (oder treffende) Zellen / alle Goldzellen
Selective Accuracy = Genauigkeit auf den bewertbaren Zeilen
```

Eine hohe Selective Accuracy bei niedriger Coverage ist kein Erfolg. Deshalb
werden alle Zahlen immer zusammen genannt.

## Zur frueher berichteten 0.942

Die Zahl ist **kein** Accuracy-Wert auf 169 Zeilen und keine Aussage ueber den
Goldbestand. Sie stammt aus einer Teilauswertung auf Zellebene ueber die
beantworteten Zeilen ohne die 40 Konfliktzeilen (85 Zeilen, 376 Goldzellen);
dort sind Zell-Precision, Zell-Recall und Zell-F1 je 0.942 (`bericht.md`).

Zwei Einschraenkungen:

1. Die zugehoerigen TP, FP und FN sind nicht gespeichert. Aus gerundeten
   P/R/F1-Werten lassen sie sich nicht zurueckrechnen (0.942 * 376 ist keine
   ganze Zahl); die Zahl wird hier deshalb nicht als Accuracy ausgegeben.
2. Ihr Nenner ist die Teilmenge der 85 beantworteten Zeilen, nicht die 169
   bewertbaren und nicht die 209 Goldzeilen.

Bei der Auswertung werden TP, FP, FN, Coverage (0.809) und die
Antwortabdeckung im selben Bericht mitgeliefert.

## Was hier bewusst nicht steht

Keine neue F1, keine neu gerechnete Genauigkeit: der Lauf ist nicht
abgeschlossen, und eine Teilauswertung waere eine neue Messung.

