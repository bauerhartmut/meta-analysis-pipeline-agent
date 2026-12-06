# Stufe 2 — Dekomposition: Plan und Kosten (kein Lauf)

`56_dekomposition.py --pruefen`, 57 Kern-Records. Ein Aufruf je (Record x relevante Tabelle); die Auswahl ist dieselbe wie in `jats_eingabe.waehle_tabellen` (Stufe 1), nur verteilt.

| Kennzahl | Wert |
| --- | ---: |
| Records | 57 |
| **Aufrufe (API-Kosten)** | **203** |
| Records mit Textblock statt Tabelle | 57 |
| Prompt-Laenge min / max | 3109 / 8942 Zeichen |
| Ziel-Felder im Prompt | 203/203 |
| Regeln + Abstinenzpflicht | 203/203 |
| Belegpflicht | 203/203 |

| Tabellen je Record | Records |
| --- | ---: |
| 2 | 2 |
| 3 | 27 |
| 4 | 22 |
| 5 | 6 |

Zum Vergleich: der A/B-Lauf brauchte 114 Aufrufe (57 Records x 2 Arme) mit 13 733-15 254 Zeichen Prompt in Arm B. Die Dekomposition braucht mehr Aufrufe, aber je Aufruf weniger Kontext.

## Regeln, die im Prompt stehen

1. Nur Zielfelder; keine Mean/SD, wenn nur group_size verlangt ist.
2. Zeitpunkt nur aus der Spalte, deren Kopf den Ziel-Zeitpunkt traegt.
3. group_size = zugeteiltes/randomisiertes N je Arm; analysiertes N (nach `mean +/- SE (n)`) und MMRM-Population sind keine Gruppengroesse; Spaltenkopf-N nur, wenn die Zeile kein eigenes N druckt.
4. Vorzeichen aus dem gedruckten Zeichen, auch bei 'change from baseline'.
5. Vollstaendigkeit: jede Zeile mit Bezug zum Ziel-Outcome entweder belegen oder unter `abstain` verneinen.

## Offene Entscheidung vor dem Lauf

Die Regel 3 ist bewusst konservativ: sie nimmt das Spaltenkopf-N nur, wenn die Zeile kein eigenes N druckt. In drei Zellen (Table 2, PMC5433345) goldet der Standard 38 bzw. 37 Teilnehmer, der Spaltenkopf nennt 41 bzw. 42. Welche Zahl die richtige ist, entscheidet der Lauf nicht — das braucht eine Gold-Entscheidung.

## Was der Lauf nicht zeigt

- Je Record kommt ein Ergebnis-Fliesstext-Block dazu (Ziel: die 7 FN, die nur im Fliesstext standen). Die Tabellenblocke laufen zuerst.
- Ohne die Ziel-Felder-Regel im Nenner (Schritt 55: F1 0,9282 im Trockenlauf) misst Stufe 2 gegen 42 strukturell unerreichbare FP.
- Ein Aufruf je Tabelle erhoeht die Zahl der Zellen; die Precision kann sinken, wenn mehrere Tabellen dieselbe Zeile zeigen. Der Nachlauf (`filtere_antwort`) raeumt nur Felder auf, keine Dubletten.

