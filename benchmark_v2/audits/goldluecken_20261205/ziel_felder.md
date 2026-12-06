# Ziel-Feldsatz (`target_fields`): Trockenlauf auf Arm B

57 Kern-Records, 244 Zellen in Arm B, kein Modellaufruf. Die Feldliste stammt aus dem Auftrag (`gold.cells[].field`, nur Namen) bzw. aus dem Outcome-Typ; Goldwerte gehen nicht ein.

| Variante | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| roh (wie gelaufen) | 194 | 50 | 22 | 0.7951 | 0.8981 | 0.8435 |
| + Ziel-Felder (Auftrag) | 194 | 8 | 22 | 0.9604 | 0.8981 | 0.9282 |
| + Felder nur aus Outcome-Typ | 194 | 48 | 22 | 0.8017 | 0.8981 | 0.8472 |
| Ziel-Felder + Zitat-Gatekeeper | 194 | 8 | 22 | 0.9604 | 0.8981 | 0.9282 |
| Outcome-Typ + Zitat-Gatekeeper | 194 | 48 | 22 | 0.8017 | 0.8981 | 0.8472 |

Der Filter entfernt **42 Zellen** in 14 Records. TP 194 -> 194, FP 50 -> 8, FN 22 -> 22: der Filter schneidet nur, was der Auftrag nicht verlangt, und trifft keinen Goldwert.

| Feld | entfernte Zellen |
| --- | ---: |
| `intervention_mean` | 13 |
| `comparator_mean` | 13 |
| `intervention_standard_deviation` | 7 |
| `comparator_standard_deviation` | 7 |
| `intervention_events` | 1 |
| `comparator_events` | 1 |

## Warum die Auftragsliste und nicht der Outcome-Typ

Die Variante aus dem Outcome-Typ allein laesst fuer `continuous` weiterhin `mean` und `standard_deviation` zu und liegt deshalb bei F1 0.8472 statt 0.9282. Der Unterschied ist der Kern des Befunds: nicht der Typ des Outcomes entscheidet, welche Felder zaehlen, sondern der Auftrag des Records. Genau das ist im Prompt jetzt explizit.

## Grenzen

- Der Filter ist eine Nachbearbeitung vorhandener Antworten. Er zeigt, was ein Prompt mit derselben Feldliste hoechstens halten kann, nicht was das Modell mit dieser Vorgabe liefert — dafuer braucht es einen Netzlauf.
- Die Feldliste steht im Benchmark am Gold. Sie enthaelt nur Namen; wer diese Ableitung im Betrieb nutzt, nimmt die Felder aus der Aufgabenspezifikation, nicht aus dem Gold.
- Der Gatekeeper ist nach Schritt 54 korrigiert (Spaltenkopf, Zahlenwort). Sein Beitrag ist hier 0, weil er keinen Treffer und keinen FP entfernt.

