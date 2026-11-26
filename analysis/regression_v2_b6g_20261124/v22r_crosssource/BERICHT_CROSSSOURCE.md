# Quellenuebergreifende Extraktion mit Modellzuordnung (Experiment 8)

Dev-Auszug: 40 Records / 40 Dokumente · Modell `gwdg/glm-5.3` · Temperatur 0,0 · reasoning low · 40 Aufrufe

## Ergebnis gegen V2 (gleiche Records)

| System | Prompt-Kandidaten/Record | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V2 (Referenz) | — | 114 | 25 | 41 | 0,8201 | 0,7355 | 0,7755 |
| v22r Lauf 1 (gefiltert) | 42 | 22 | 16 | 133 | 0,5789 | 0,1419 | 0,2280 |
| v22r Lauf 2 (breit) | 164 | 56 | 28 | 99 | 0,6667 | 0,3613 | 0,4686 |

## Verluststufen Lauf 2

| Stufe | Umfang | Anteil |
|---|---:|---:|
| Candidate Recall (Pool, alle Zahlen) | 130/155 | 0,8387 |
| Candidate Recall (im Prompt) | 95/155 | 0,6129 |
| Key Recall (Modellzuordnung, validiert) | 56/155 | 0,3613 |

Konversion Prompt -> richtige Zelle: 0,5895 (56 von 95 im Prompt vorhandenen Goldwerten).
Zuordnungen gesamt: 84; Ablehnungen durch die Validierung: 0.

## Je Feld (Lauf 2)

| Feld | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| intervention_group_size | 19 | 4 | 20 | 0,8261 | 0,4872 | 0,6129 |
| intervention_events | 2 | 1 | 6 | 0,6667 | 0,2500 | 0,3636 |
| intervention_mean | 4 | 9 | 14 | 0,3077 | 0,2222 | 0,2581 |
| intervention_standard_deviation | 4 | 3 | 8 | 0,5714 | 0,3333 | 0,4211 |
| comparator_group_size | 18 | 4 | 21 | 0,8182 | 0,4615 | 0,5902 |
| comparator_events | 2 | 1 | 6 | 0,6667 | 0,2500 | 0,3636 |
| comparator_mean | 3 | 6 | 16 | 0,3333 | 0,1579 | 0,2143 |
| comparator_standard_deviation | 4 | 0 | 8 | 1,0000 | 0,3333 | 0,5000 |

## Kosten

| Groesse | Lauf 1 | Lauf 2 |
|---|---:|---:|
| Modellaufrufe | 40 | 40 |
| Prompt-Tokens | 156407 | 522245 |
| Completion-Tokens | 3598 | 5420 |
| Reasoning-Tokens | 2762 | 3955 |
| Tokens je Record | 3910.2 | 13056.1 |
| Sekunden je Record | 2.69 | 4.76 |

Hochrechnung fuer Dev379 (379 Records, gleiche Konfiguration): rund 4948 Tausend Prompt-Tokens und rund 30 Minuten. Das ist eine Schaetzung aus Lauf 2, kein gemessener Wert.

## Befund

1. **Die Kandidatenliste ist der Deckel.** Der Pool enthaelt 0,8387 der Goldwerte, im Prompt stehen 0,6129. Selbst wenn das Modell jeden angebotenen Treffer richtig auswaehlt, bleibt der Recall unter V2.
2. **Die Auswahl konvertiert nur 0,5895.** Bei 84 Zuordnungen liegt die Precision bei 0,6667. Das Modell waehlt vorsichtig und teils falsch, obwohl alle Zuordnungen belegte Kandidaten-IDs tragen (0 Validierungsablehnungen).
3. **Obergrenze dieser Architektur.** Pool-Recall mal beobachteter Konversion ergaebe Recall 0,4944 und bei gleicher Precision F1 0,5678 - unter V2 (0,7755). Eine Verbesserung ist mit dieser Kandidatenliste nicht erreichbar.

## Empfehlung

Die Kandidatenliste nicht weiter optimieren. Naechster Versuch: das Modell liest den **vollstaendigen Dokumenttext** (wie V2), muss aber jede Zelle mit einer woertlichen Fundstelle belegen; Python prueft die Fundstelle als exakten Teilstring und die Plausibilitaet. Damit faellt der Prompt-Deckel weg, und die Zuordnung bleibt pruefbar. Fallback, falls das nicht traegt: feldweise Einzelabfragen mit kurzer Shortlist.

Grenzen: Dev-Auszug von 40 Records, kein Test-Split, Modellversion nur als `gwdg/glm-5.3` belegt (kein Gateway-Pin), Gold/Matching/Scorer unveraendert.

Reproduktion: `python analysis/regression_v2_b6g_20261124/v22r_crosssource/v22r_crosssource.py --limit 40 --breit --prompt-max 300 --ausgabe n40breit`.
