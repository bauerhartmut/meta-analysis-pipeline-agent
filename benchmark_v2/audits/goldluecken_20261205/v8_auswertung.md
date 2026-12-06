# v8 gegen v7 — Auswertung

Quelle `antworten.jsonl`, 95 Records mit Zeile in beiden Armen, 364 Goldzellen.

| Kennzahl | v7 | v8 | Delta |
| --- | ---: | ---: | ---: |
| TP | 316 | 298 | -18 |
| FP | 64 | 64 | +0 |
| FN | 48 | 66 | +18 |
| Precision | 0.8316 | 0.8232 | -0.0084 |
| Recall | 0.8681 | 0.8187 | -0.0494 |
| F1 | 0.8495 | 0.8209 | -0.0286 |

## Statistische Unsicherheit

- Record-Bootstrap (10000 Ziehungen, Seed 42, 95 Records): Delta F1 Mittel -0.0288, 95 %-Intervall [-0.0630, +0.0020], Anteil positiver Ziehungen 0.032.
- Null im Intervall enthalten: ja.
- McNemar auf Zellebene: nur v8 richtig 10, nur v7 richtig 28, exakter p-Wert 0.0051.
- Je Record F1: v8 besser 5, schlechter 9, gleich 81.

## Fehleruebergangsmatrix (je Goldzelle)

| Ergebnis | Zellen |
| --- | ---: |
| v7 falsch → v8 richtig (Gewinn) | 10 |
| v7 richtig → v8 falsch (Regression) | 28 |
| beide falsch, andere Fehlerklasse (Verlagerung) | 6 |
| beide falsch, gleiche Fehlerklasse | 32 |
| beide richtig (Stabilitaet) | 288 |

| v7 \ v8 | richtig | keine_zellen | nicht_zelle | falsche_zeile | wert_im_text |
| --- | ---: | ---: | ---: | ---: | ---: |
| richtig | 288 | 26 | 2 | 0 | 0 |
| keine_zellen | 10 | 20 | 0 | 0 | 4 |
| falsche_zeile | 0 | 2 | 0 | 6 | 0 |
| wert_im_text | 0 | 0 | 0 | 0 | 6 |

## Signalzellen — Vorzeichen und Zeile

Referenz ist `v6` aus dem Snapshot (`predictions.jsonl`), nur fuer die Herkunft der Fehler, nicht fuer F1.

### Vorzeichen abweichend

Zellen mit dieser Klasse in mindestens einem Arm: 0.

| Record | Feld | Gold | Referenz | v7 | v8 |
| --- | --- | ---: | --- | --- | --- |

### Falsche Zeile

Zellen mit dieser Klasse in mindestens einem Arm: 9.

| Record | Feld | Gold | Referenz | v7 | v8 |
| --- | --- | ---: | --- | --- | --- |
| `bmv2:7904803d6f0bff0a` | `intervention_group_size` | 38 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:7904803d6f0bff0a` | `intervention_events` | 4 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:83e6365d06a5575e` | `intervention_group_size` | 38 | falsche_zeile | falsche_zeile | keine_zellen |
| `bmv2:83e6365d06a5575e` | `intervention_events` | 1 | falsche_zeile | falsche_zeile | keine_zellen |
| `bmv2:af343be1284ddecb` | `comparator_group_size` | 40 | falsche_zeile | keine_zellen | keine_zellen |
| `bmv2:e37c812f841e8089` | `intervention_group_size` | 37 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:e7112d51af549414` | `intervention_group_size` | 37 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:f236cfd3081df6a7` | `intervention_group_size` | 38 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:f236cfd3081df6a7` | `intervention_events` | 3 | falsche_zeile | falsche_zeile | falsche_zeile |


## Label-Verifikation (Variante)

| Status | Records |
| --- | ---: |
| leer | 13 |
| nicht_belegt | 2 |
| woertlich | 80 |

Zellen gegenueber v7 gewonnen: 22, verloren: 40.

## Je Feld

| Feld | Gold | v7 P | v8 P | v7 R | v8 R |
| --- | ---: | ---: | ---: | ---: | ---: |
| `comparator_events` | 62 | 0.983 | 0.981 | 0.919 | 0.839 |
| `comparator_group_size` | 95 | 0.965 | 0.963 | 0.863 | 0.810 |
| `comparator_mean` | 13 | 0.444 | 0.429 | 0.923 | 0.923 |
| `comparator_standard_deviation` | 12 | 0.550 | 0.550 | 0.917 | 0.917 |
| `intervention_events` | 62 | 0.931 | 0.943 | 0.871 | 0.806 |
| `intervention_group_size` | 95 | 0.906 | 0.912 | 0.810 | 0.768 |
| `intervention_mean` | 13 | 0.444 | 0.429 | 0.923 | 0.923 |
| `intervention_standard_deviation` | 12 | 0.550 | 0.550 | 0.917 | 0.917 |

## Grenzen

- Label „woertlich“ heisst: der Text steht so im Dokument. Es heisst nicht, dass es
  die richtige Zeile fuer diesen Record ist.
- Die Fehlerklassen sind mechanisch und ueberschneiden sich in der Bedeutung:
  `wert_im_text` sagt nur, dass die Zahl irgendwo im Dokument steht.
- Die Klassen der Matrix sind **zellbezogen**: sie zeigen, welche falsche
  Vorhersage an der Stelle der Goldzelle steht. `fehlerdiagnose.md` klassiert
  FN dagegen ueber den Rohtext; deshalb sind die Einzelklassen nicht
  deckungsgleich, die Summen (TP + FP + FN) aber schon.
- Ueberzaehlige Vorhersagen ohne zugehoerige offene Goldzelle gehen nicht in
  die Matrix ein; sie erscheinen im FP-Delta.
- Der Bootstrap zieht Records, nicht Studien. Mehrere Records derselben Studie sind
  nicht unabhaengig; das Intervall ist dadurch eher zu schmal als zu breit.
- McNemar prueft nur Richtung und Groesse der Uebereinstimmung, nicht semantische
  Korrektheit. Dafuer braucht es die unabhaengige Adjudikation.

