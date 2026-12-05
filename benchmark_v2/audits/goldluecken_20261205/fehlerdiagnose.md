# Fehlerdiagnose — wo der Agent scheitert

Snapshot `2026-12-05_2134`: 85 FP, 469 FN.
Klassifikation nach pruefbaren Merkmalen (Wertvergleich gegen Gold, gegen
andere Zeilen der Studie und gegen die Zahlen im Publikationstext).

## FP — vorhergesagt, aber falsch

| Klasse | Anzahl | Bedeutung |
| --- | ---: | --- |
| `wert_im_text` | 57 | Zahl steht im Text, aber nicht als dieser Goldwert |
| `vorzeichen_abweichend` | 17 | Betrag steht im Text, Vorzeichen nicht |
| `falsche_zeile` | 11 | Goldwert derselben Studie aus anderer Zeile |

## FN — Goldwert nicht geliefert

| Klasse | Anzahl | Bedeutung |
| --- | ---: | --- |
| `kein_aufruf` | 228 | Record wurde nie aufgerufen |
| `keine_zellen` | 218 | Antwort ohne Zelle (Abstention oder Fehler) |
| `nicht_extrahiert` | 22 | Zahl fehlt auch in der Rohantwort |
| `in_antwort_nicht_zelle` | 1 | Zahl steht in der Rohantwort, wurde nicht zur Zelle |

## Je Feld

| Feld | FP | davon im Text | davon Arm/Feld/Zeile | FN | davon in Rohantwort |
| --- | ---: | ---: | ---: | ---: | ---: |
| `comparator_events` | 1 | 0 | 1 | 65 | 0 |
| `comparator_group_size` | 5 | 4 | 1 | 119 | 0 |
| `comparator_mean` | 20 | 12 | 0 | 31 | 0 |
| `comparator_standard_deviation` | 13 | 13 | 0 | 16 | 0 |
| `intervention_events` | 4 | 0 | 4 | 68 | 0 |
| `intervention_group_size` | 9 | 4 | 5 | 123 | 1 |
| `intervention_mean` | 20 | 11 | 0 | 31 | 0 |
| `intervention_standard_deviation` | 13 | 13 | 0 | 16 | 0 |

## Was das heisst

- FP mit `wert_im_text` sind **keine Halluzinationen**: die Zahl steht in der
  Publikation, wird aber dem falschen Feld, Arm, Zeitpunkt oder Outcome
  zugeordnet. Das ist ein Verortungsproblem, kein Erfindungsproblem.
- `wert_nicht_im_text` ist der harte Kern: Zahlen, die so nicht gedruckt sind.
- FN mit `in_antwort_nicht_zelle` sind **Parseverluste**: das Modell hatte die
  Zahl, die Extraktion hat sie nicht als Zelle uebernommen.
- FN mit `kein_aufruf` und `keine_zellen` sind keine Modellfehler.

## Grenzen

- „Zahl im Text“ belegt nicht, dass die Extraktion semantisch richtig ist. Es
  trennt nur Erfindung von Verortung.
- Zahlenvergleich ist tokenbasiert und normalisiert: Tausendertrennzeichen
  (`1,172`), Komma-Dezimalen (`0,52`) und Unicode-Minus werden vereinheitlicht;
  mehrdeutige `1.234` bleiben wie gedruckt. Ein Treffer irgendwo im Dokument
  zaehlt — das macht `wert_im_text` grosszuegig, nicht streng.
- Die Klassifikation ist mechanisch, keine semantische Pruefung: eine Zahl im
  Text kann trotzdem aus der falschen Tabelle stammen.
- Keine Aussage ueber Goldfehler; dafuer braucht es die Adjudikation.

