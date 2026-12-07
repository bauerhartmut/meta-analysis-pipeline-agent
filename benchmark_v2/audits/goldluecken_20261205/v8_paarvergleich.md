# v7 gegen v8: paarweiser Vergleich

Quelle `run_190/antworten.jsonl`. Schritt 40 vergleicht alle Record-IDs;
eine leere Antwort zaehlt dort als `keine_zellen`. Hier wird zusaetzlich
nur auf Records gerechnet, in denen **beide** Arme geantwortet haben.

## Verfuegbarkeit je Record

| Antworten | Records |
| --- | ---: |
| beide | 95 |
| nur_v7 | 0 |
| nur_v8 | 0 |
| keiner | 0 |
| **Summe** | **95** |

## Kennzahlen

| Kennzahl | v7 | v8 | Delta |
| --- | ---: | ---: | ---: |
| tp (alle 95) | 332 | 334 | 2 |
| fp (alle 95) | 82 | 84 | 2 |
| fn (alle 95) | 32 | 30 | -2 |
| precision (alle 95) | 0.8019 | 0.799 | -0.0029 |
| recall (alle 95) | 0.9121 | 0.9176 | 0.0055 |
| f1 (alle 95) | 0.8535 | 0.8542 | 0.0007 |
| tp (paarweise 95) | 332 | 334 | 2 |
| fp (paarweise 95) | 82 | 84 | 2 |
| fn (paarweise 95) | 32 | 30 | -2 |
| precision (paarweise 95) | 0.8019 | 0.799 | -0.0029 |
| recall (paarweise 95) | 0.9121 | 0.9176 | 0.0055 |
| f1 (paarweise 95) | 0.8535 | 0.8542 | 0.0007 |

## Fehleruebergang (paarweise)

| Ergebnis | Zellen |
| --- | ---: |
| gewinn | 4 |
| regression | 2 |
| verlagerung | 0 |
| gleich_falsch | 28 |
| stabil_richtig | 330 |

Zellen der Matrix `richtig -> keine_zellen`, die aus einem verlorenen
Auftrag stammen: **0**.

| v7 \ v8 | richtig | keine_zellen | nicht_zelle | falsche_zeile | wert_im_text |
| --- | ---: | ---: | ---: | ---: | ---: |
| richtig | 330 | 0 | 2 | 0 | 0 |
| keine_zellen | 4 | 8 | 0 | 0 | 0 |
| wert_im_text | 0 | 0 | 0 | 0 | 12 |
| falsche_zeile | 0 | 0 | 0 | 8 | 0 |

## FP-Klassen (paarweise)

| Klasse | v7 | v8 |
| --- | ---: | ---: |
| falsche_zeile | 10 | 10 |
| wert_im_text | 72 | 74 |

## Je Feld (paarweise)

| Feld | Gold | v7 P | v8 P | v7 R | v8 R |
| --- | ---: | ---: | ---: | ---: | ---: |
| `comparator_events` | 62 | 0.9833 | 0.9836 | 0.9516 | 0.9677 |
| `comparator_group_size` | 95 | 0.9565 | 0.9565 | 0.9263 | 0.9263 |
| `comparator_mean` | 13 | 0.375 | 0.375 | 0.9231 | 0.9231 |
| `comparator_standard_deviation` | 12 | 0.4783 | 0.4583 | 0.9167 | 0.9167 |
| `intervention_events` | 62 | 0.9333 | 0.9344 | 0.9032 | 0.9194 |
| `intervention_group_size` | 95 | 0.9022 | 0.9022 | 0.8737 | 0.8737 |
| `intervention_mean` | 13 | 0.375 | 0.375 | 0.9231 | 0.9231 |
| `intervention_standard_deviation` | 12 | 0.4783 | 0.4583 | 0.9167 | 0.9167 |

## Regressionen im paarweisen Kern

- `bmv2:0e0be4ea9cabdb79` intervention_group_size Gold 258.0: v7 richtig, v8 nicht_zelle
- `bmv2:0e0be4ea9cabdb79` comparator_group_size Gold 253.0: v7 richtig, v8 nicht_zelle

## Statistik (paarweise)

- Bootstrap (10000 Ziehungen, Seed 42, 95 Records):
  Delta F1 Mittel 0.0009, 95 %-Intervall [-0.0139, 0.0182], Anteil positiver Ziehungen 0.5036.
- McNemar: nur v8 richtig 4, nur v7 richtig 2, 6 diskordante Paare, exakter p-Wert 0.6875.
- Records mit mindestens einem Gewinn: 1; mit mindestens einer Regression: 1.

## Grenzen

- Der paarweise Kern ist keine Zufallsstichprobe: ausgefallen sind lange
  oder langsame Dokumente. Die Quote gewinnt dadurch an Sauberkeit, aber die
  Ausfaelle selbst sind ein Befund (siehe Bericht).
- Fehlende Antwort heisst nicht zwingend Modellversagen: die Journaleintraege
  zeigen `TimeoutError` (300 s) und HTTP 200 mit leerem Inhalt.
- Keine Aussage ueber Goldqualitaet; dafuer braucht es die Adjudikation.
