# Coverage und Selective Accuracy

Lauf `bm_v2_20261205_glm`. Nur Strukturgroessen und vorhandene Zaehler; keine
Neumessung.

## Zeilen

| Groesse | Wert | Quelle |
| --- | ---: | --- |
| Goldzeilen gesamt | 209 | `records.jsonl` |
| davon Konfliktzeilen (38 Audit + 2 `audit_exposed`) | 40 | `adjudikation_belege.json` |
| bewertbar | 169 | Differenz |
| **Coverage** (bewertbar / gesamt) | **0.809** | berechnet |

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
Coverage            = bewertbare Zeilen / alle Goldzeilen
Selective Accuracy  = Genauigkeit auf den bewertbaren Zeilen
Antwortabdeckung    = Zeilen mit verwertbarer Vorhersage / bewertbare Zeilen
```

Eine hohe Selective Accuracy bei niedriger Coverage ist kein Erfolg. Deshalb
werden beide Zahlen immer zusammen genannt. Die frueher berichtete 0.942
stammt aus einer Teilauswertung auf beantworteten Zeilen ohne die 40
Konfliktzeilen; ihre Coverage ist nicht 1, sondern hoechstens 169/209 = 0.809 und zusaetzlich durch die
Antwortabdeckung begrenzt.

## Was hier bewusst nicht steht

Keine neue F1, keine neu gerechnete Genauigkeit: der Lauf ist nicht
abgeschlossen, und eine Teilauswertung waere eine neue Messung. Die
Selektive Genauigkeit wird bei der Auswertung aus derselben Matrix gezogen
wie die bisherige Kennzahl.

