# v8 gegen v7 — Auswertung

Quelle `antworten.jsonl`, 95 Records mit Zeile in beiden Armen, 364 Goldzellen.

| Kennzahl | v7 | v8 | Delta |
| --- | ---: | ---: | ---: |
| TP | 332 | 334 | +2 |
| FP | 82 | 84 | +2 |
| FN | 32 | 30 | -2 |
| Precision | 0.8019 | 0.7990 | -0.0029 |
| Recall | 0.9121 | 0.9176 | +0.0055 |
| F1 | 0.8535 | 0.8542 | +0.0007 |

## Statistische Unsicherheit

- Record-Bootstrap (10000 Ziehungen, Seed 42, 95 Records): Delta F1 Mittel +0.0009, 95 %-Intervall [-0.0139, +0.0182], Anteil positiver Ziehungen 0.504.
- Null im Intervall enthalten: ja.
- McNemar auf Zellebene: nur v8 richtig 4, nur v7 richtig 2, exakter p-Wert 0.6875.
- Je Record F1: v8 besser 3, schlechter 2, gleich 90.

## Fehleruebergangsmatrix (je Goldzelle)

| Ergebnis | Zellen |
| --- | ---: |
| v7 falsch → v8 richtig (Gewinn) | 4 |
| v7 richtig → v8 falsch (Regression) | 2 |
| beide falsch, andere Fehlerklasse (Verlagerung) | 0 |
| beide falsch, gleiche Fehlerklasse | 28 |
| beide richtig (Stabilitaet) | 330 |

| v7 \ v8 | richtig | keine_zellen | nicht_zelle | falsche_zeile | wert_im_text |
| --- | ---: | ---: | ---: | ---: | ---: |
| richtig | 330 | 0 | 2 | 0 | 0 |
| keine_zellen | 4 | 8 | 0 | 0 | 0 |
| falsche_zeile | 0 | 0 | 0 | 8 | 0 |
| wert_im_text | 0 | 0 | 0 | 0 | 12 |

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
| `bmv2:83e6365d06a5575e` | `intervention_group_size` | 38 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:83e6365d06a5575e` | `intervention_events` | 1 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:af343be1284ddecb` | `comparator_group_size` | 40 | falsche_zeile | keine_zellen | keine_zellen |
| `bmv2:e37c812f841e8089` | `intervention_group_size` | 37 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:e7112d51af549414` | `intervention_group_size` | 37 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:f236cfd3081df6a7` | `intervention_group_size` | 38 | falsche_zeile | falsche_zeile | falsche_zeile |
| `bmv2:f236cfd3081df6a7` | `intervention_events` | 3 | falsche_zeile | falsche_zeile | falsche_zeile |


## Label-Verifikation (Variante)

| Status | Records |
| --- | ---: |
| leer | 1 |
| nicht_belegt | 2 |
| woertlich | 92 |

Neu vorhergesagte Zellen gegenueber v7 (Mengendifferenz, keine Korrektheit): 18; entfallen: 14.

## Je Feld

| Feld | Gold | v7 P | v8 P | v7 R | v8 R |
| --- | ---: | ---: | ---: | ---: | ---: |
| `comparator_events` | 62 | 0.983 | 0.984 | 0.952 | 0.968 |
| `comparator_group_size` | 95 | 0.957 | 0.957 | 0.926 | 0.926 |
| `comparator_mean` | 13 | 0.375 | 0.375 | 0.923 | 0.923 |
| `comparator_standard_deviation` | 12 | 0.478 | 0.458 | 0.917 | 0.917 |
| `intervention_events` | 62 | 0.933 | 0.934 | 0.903 | 0.919 |
| `intervention_group_size` | 95 | 0.902 | 0.902 | 0.874 | 0.874 |
| `intervention_mean` | 13 | 0.375 | 0.375 | 0.923 | 0.923 |
| `intervention_standard_deviation` | 12 | 0.478 | 0.458 | 0.917 | 0.917 |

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

