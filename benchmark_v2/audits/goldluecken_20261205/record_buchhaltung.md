# Record-Buchhaltung der 209 Goldzeilen

Snapshot `2026-12-05_2134` (Stand `metrics.json`), Vergleich mit dem aktuellen
Rohdatenbestand (`199 Zeilen, 164 Records).

## Snapshot 21:34

| Status | Records |
| --- | ---: |
| `predicted` | 95 |
| `explicit_abstention` | 9 |
| `processing_error` | 49 |
| `not_started` | 56 |
| **Summe** | **209** |

Untergruppen der Fehler:

| Subtyp | Records |
| --- | ---: |
| `antwort_ohne_zellen` | 9 |
| `gateway_0` | 30 |
| `gateway_429` | 3 |
| `gateway_503` | 1 |
| `keine_zeile` | 56 |
| `nicht_parsebar` | 15 |

## Aktueller Rohdatenbestand

| Status | Records |
| --- | ---: |
| `predicted` | 125 |
| `explicit_abstention` | 9 |
| `processing_error` | 30 |
| `not_started` | 45 |
| **Summe** | **209** |

## Integritaet

| Invariante | Status | Detail |
| --- | --- | --- |
| Summe Snapshot-Status = 209 | PASS | 209 vs 209 |
| Summe aktueller Status = 209 | PASS | 209 vs 209 |
| Genau ein Status je Record | PASS | 209 unique bei 209 Zeilen |
| Record-IDs deckungsgleich mit Gold | PASS | 209 vs 209 |
| Nur erlaubte Statuswerte | PASS | ['explicit_abstention', 'not_started', 'predicted', 'processing_error'] |
| Snapshot: predicted = metrics.rows_with_prediction | PASS | 95 vs 95 |
| Snapshot: not_started = metrics.records_ohne_vorhersage | PASS | 56 vs 56 |
| Snapshot: predicted + not_started + Rest = 209 | PASS | 95 + 56 = 151 |
| Snapshot: Gateway-Ausfaelle 34, nicht parsebar 15 | PASS | gateway 34, nicht_parsebar 15 |
| filtered = 0 belegt | PASS | filtered 0; selection {'split': 'all', 'records': 209, 'per_split': {'train': 90, 'dev': 63, 'test': 56}, 'limit': None} |
| unknown ausgewiesen statt verteilt | PASS | snapshot 0, aktuell 0 |

Ergebnis: **11/11 bestanden**. Je Record Beleg in
`record_buchhaltung.csv` (Zeilenzahl, http_status, fehlerklasse, Zellzahl).

## Was `not_started` bedeutet

`not_started` heisst: keine Zeile in `predictions.jsonl`. Das ist ein Beleg
fuer Abwesenheit, kein Beweis fuer einen Zustand — der Lauf war zum
Snapshot-Zeitpunkt aktiv und durch das Stundenkontingent blockiert
(`status.md`). Wer den Status strenger lesen will, liest diese 56 Zeilen als
`unknown` mit dem Zusatz „keine Zeile“. `filtered` ist mit 0 belegt: die
Auswahl war `split=all`, `limit=null`, 209 von 209 Zeilen im Lauf.

