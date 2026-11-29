# Phase 2D: drei getrennte Kennzahlen

Basis: der Lauf mit Armgraessen- und Rohwert-Schema (`pipeline_extraktion.json`,
`schema_diagnose.json`). Zahlen kommen aus den Artefakten, nicht aus
einer Zuordnungstabelle.

## Nenner

| Gruppe | Anzahl | Effekte |
|---|---:|---|
| Gold-Effekte gesamt | 12 | - |
| davon Goldfehler (Datensatz) | 1 | S001/R001 (g = 0.0055) |
| davon ohne Quelle | 2 | S006/R001, S006/R002 |
| **reproduzierbar (Nenner R)** | **9** | - |

## Kennzahlen

| Kennzahl | Wert |
|---|---|
| Extraktionsrate (Zeile mit passendem Rohwert gefunden) | 2 / 9 = 22 % |
| Rekonstruktionsrate (Effekt daraus gerechnet) | 2 / 9 = 22 % |
| davon unter den extrahierten | 2 / 2 = 100 % |
| **Reproduktionsrate R** (Treffer in Toleranz) | **2 / 9 = 22 %** |

## Zeilenebene (was der Lauf tatsaechlich lieferte)

| Kennzahl | Wert |
|---|---:|
| Zeilen insgesamt | 41 |
| mit Armgraessen (`n_treatment` und `n_control`) | 0 |
| mit Roheinheit (`raw_unit`) | 39 |
| mit Zitat | 41 |

Das Artefakt traegt den Zitattext, nicht das Ergebnis der
Zitatpruefung - 'mit Zitat' heisst also nicht 'verifiziert'.

## Je Gold-Effekt

| Studie | Rep | g Gold | g gerechnet | extrahiert | gerechnet | Treffer | Befund |
|---|---|---:|---:|:--:|:--:|:--:|---|
| S001 | R001 | 0.0055 | 0.3796 | ja | ja | nein | Lesefehler (Zeile weicht vom Rohwert ab) |
| S002 | R001 | 0.0176 | - | nein | nein | nein | keine Zeile mit passendem Rohwert |
| S002 | R002 | -0.0703 | - | nein | nein | nein | keine Zeile mit passendem Rohwert |
| S003 | R001 | 0.3269 | 0.3277 | ja | ja | ja | rekonstruiert |
| S003 | R002 | 0.1089 | 0.1092 | ja | ja | ja | rekonstruiert |
| S004 | R001 | -0.0703 | - | nein | nein | nein | keine Zeile (0 Zeilen trotz Text) |
| S004 | R002 | -0.0356 | - | nein | nein | nein | keine Zeile (0 Zeilen trotz Text) |
| S005 | R001 | -0.1314 | - | nein | nein | nein | keine Zeile (0 Zeilen trotz Text) |
| S006 | R001 | 0.1485 | - | nein | nein | nein | Studie nicht im Lauf (keine freie Kopie) |
| S006 | R002 | 0.1954 | - | nein | nein | nein | Studie nicht im Lauf (keine freie Kopie) |
| S007 | R001 | 0.0223 | - | nein | nein | nein | keine Zeile (JSON-Fehlschlag: json_parse_fai |
| S007 | R002 | -0.0528 | - | nein | nein | nein | keine Zeile (JSON-Fehlschlag: json_parse_fai |

## Goldfehler: was daraus folgt

- S001/R001: g gerechnet 0.3796, Goldwert im Datensatz 0.0055 (falsch).
  Gegen den in der Arbeit berichteten Wert 0.3834 betraegt die
  Abweichung 1.0 % - innerhalb der 1-%-Toleranz.

## Grenze der Kennzahlen

Extraktion heisst hier: eine Zeile traegt den Rohwert des Effekts
(mit dokumentierten Lesarten und 0,5 % Lesetoleranz). Die Zuordnung
ist damit noch **wertbasiert** - Phase 2D, Schritt 3 (eindeutige
Zuordnung ueber Studien-ID, Outcome, Messzeitpunkt, Arme und
Effektmass) ist nicht gebaut. Ein Zufallstreffer wie S002/R001 waere
in dieser Kennzahl als Extraktion gezaehlt.

