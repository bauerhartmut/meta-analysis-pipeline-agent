# Stufe 3 — Gatekeeper: Belegpflicht und Baseline-Blocker

Schritt 50, ohne Netz und ohne Modellaufrufe. Zwei Teile: der Gatekeeper
fuer das neue Schema (Herkunft, Zitat, Vorzeichen, Baseline) und ein
Trockenlauf des **Baseline-Blockers** auf den vorhandenen Antworten.

## Gatekeeper (Code, geprueft in den Tests)

| Pruefung | Folge |
| --- | --- |
| Tabelle nicht im Dokument | verwerfen |
| `verbatim_quote` fehlt oder steht nicht in der Tabelle | verwerfen |
| Zahl steht nicht im Zitat | verwerfen |
| Caption/Zeilenlabel ist Baseline oder Demografie | verwerfen |
| Vorzeichen der Quelle weicht ab | Vorzeichen der Quelle setzen |

## Trockenlauf Baseline-Blocker (79 paarweise Records)

| Arm | TP | FP | FN | Precision | F1 | TP-Verlust | FP entfernt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v7 vorher | 290 | 54 | 20 | 0.8430 | 0.8869 | - | - |
| v7 nachher | 277 | 41 | 33 | 0.8711 | 0.8822 | 13 | 13 |
| v8 vorher | 288 | 54 | 22 | 0.8421 | 0.8834 | - | - |
| v8 nachher | 275 | 41 | 35 | 0.8703 | 0.8786 | 13 | 13 |

Verworfen je Feld:

- v7: `comparator_events` 1, `comparator_group_size` 6, `comparator_mean` 4, `comparator_standard_deviation` 1, `intervention_events` 1, `intervention_group_size` 9, `intervention_mean` 3, `intervention_standard_deviation` 1
- v8: `comparator_events` 1, `comparator_group_size` 6, `comparator_mean` 4, `comparator_standard_deviation` 1, `intervention_events` 1, `intervention_group_size` 9, `intervention_mean` 3, `intervention_standard_deviation` 1

### Urteil nach der Mess-Regel

Der wertbasierte Blocker entfernt 13 FP und kostet 13 TP (F1 -0.0047 im v7-Arm). Er wird **nicht aktiviert**: er raet die Herkunft aus dem Zahlenwert, und ein Gruppen-N steht legitim auch in einer Baseline-Tabelle. Die Belegpflicht im Schema ist die belastbare Variante — sie greift erst mit dem neuen Prompt, nicht mit den alten Antworten.


## Grenzen

- Der Trockenlauf liest den Wert nur aus dem Text; er weiss nicht, welche
  Zelle das Modell gemeint hat. Liegt der Wert sowohl in einer
  Baseline- als auch in einer Outcome-Zeile, bleibt die Zelle stehen.
- Die Belegpflicht (Zitat) ist erst mit dem neuen Schema messbar; sie
  braucht einen Netzlauf mit dem erweiterten Prompt.
- Die Vorzeichen-Korrektur aendert nur das Vorzeichen, nie den Wert; sie
  kann keine Zelle in einen Treffer verwandeln, die keinen Goldwert hat.

