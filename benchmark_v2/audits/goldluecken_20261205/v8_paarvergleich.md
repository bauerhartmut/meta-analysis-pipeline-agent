# v7 gegen v8: paarweiser Vergleich

Quelle `run_190/antworten.jsonl`. Schritt 40 vergleicht alle Record-IDs;
eine leere Antwort zaehlt dort als `keine_zellen`. Hier wird zusaetzlich
nur auf Records gerechnet, in denen **beide** Arme geantwortet haben.

## Verfuegbarkeit je Record

| Antworten | Records |
| --- | ---: |
| beide | 79 |
| nur_v7 | 8 |
| nur_v8 | 4 |
| keiner | 4 |
| **Summe** | **95** |

Records ohne Antwort:
- `bmv2:199b4a50d1c5b4ad`: hat v7, fehlt v8
- `bmv2:2a7880cca65eb681`: hat v8, fehlt v7
- `bmv2:3f7ea88798422fe8`: hat -, fehlt v7+v8
- `bmv2:45f838d6ea5821ab`: hat v7, fehlt v8
- `bmv2:4b4997cbab0f3dda`: hat v7, fehlt v8
- `bmv2:5770c34bd8c3e745`: hat -, fehlt v7+v8
- `bmv2:63f14014d19bcf22`: hat v7, fehlt v8
- `bmv2:6f90871230869353`: hat v8, fehlt v7
- `bmv2:73803a738957e797`: hat -, fehlt v7+v8
- `bmv2:83e6365d06a5575e`: hat v7, fehlt v8
- `bmv2:9b87d2014d10b142`: hat v7, fehlt v8
- `bmv2:a7fa54f63c9cc436`: hat v8, fehlt v7
- `bmv2:b1c9a7fe776bab55`: hat v7, fehlt v8
- `bmv2:c2bd8570b0383380`: hat v7, fehlt v8
- `bmv2:d17a8150e81a4a56`: hat v8, fehlt v7
- `bmv2:d5a2e615c1d91f50`: hat -, fehlt v7+v8

## Kennzahlen

| Kennzahl | v7 | v8 | Delta |
| --- | ---: | ---: | ---: |
| tp (alle 95) | 316 | 298 | -18 |
| fp (alle 95) | 64 | 64 | 0 |
| fn (alle 95) | 48 | 66 | 18 |
| precision (alle 95) | 0.8316 | 0.8232 | -0.0084 |
| recall (alle 95) | 0.8681 | 0.8187 | -0.0494 |
| f1 (alle 95) | 0.8495 | 0.8209 | -0.0286 |
| tp (paarweise 79) | 290 | 288 | -2 |
| fp (paarweise 79) | 54 | 54 | 0 |
| fn (paarweise 79) | 20 | 22 | 2 |
| precision (paarweise 79) | 0.843 | 0.8421 | -0.0009 |
| recall (paarweise 79) | 0.9355 | 0.929 | -0.0065 |
| f1 (paarweise 79) | 0.8869 | 0.8834 | -0.0035 |

## Fehleruebergang (paarweise)

| Ergebnis | Zellen |
| --- | ---: |
| gewinn | 0 |
| regression | 2 |
| verlagerung | 0 |
| gleich_falsch | 20 |
| stabil_richtig | 288 |

Zellen der Matrix `richtig -> keine_zellen`, die aus einem verlorenen
Auftrag stammen: **26**.

| v7 \ v8 | richtig | keine_zellen | nicht_zelle | falsche_zeile | wert_im_text |
| --- | ---: | ---: | ---: | ---: | ---: |
| richtig | 288 | 0 | 2 | 0 | 0 |
| keine_zellen | 0 | 8 | 0 | 0 | 0 |
| wert_im_text | 0 | 0 | 0 | 0 | 6 |
| falsche_zeile | 0 | 0 | 0 | 6 | 0 |

## FP-Klassen (paarweise)

| Klasse | v7 | v8 |
| --- | ---: | ---: |
| falsche_zeile | 8 | 8 |
| vorzeichen_abweichend | 15 | 15 |
| wert_im_text | 31 | 31 |

## Je Feld (paarweise)

| Feld | Gold | v7 P | v8 P | v7 R | v8 R |
| --- | ---: | ---: | ---: | ---: | ---: |
| `comparator_events` | 53 | 0.9808 | 0.9808 | 0.9623 | 0.9623 |
| `comparator_group_size` | 79 | 0.961 | 0.9605 | 0.9367 | 0.9241 |
| `comparator_mean` | 12 | 0.48 | 0.48 | 1.0 | 1.0 |
| `comparator_standard_deviation` | 11 | 0.6111 | 0.6111 | 1.0 | 1.0 |
| `intervention_events` | 53 | 0.9423 | 0.9423 | 0.9245 | 0.9245 |
| `intervention_group_size` | 79 | 0.9091 | 0.9079 | 0.8861 | 0.8734 |
| `intervention_mean` | 12 | 0.48 | 0.48 | 1.0 | 1.0 |
| `intervention_standard_deviation` | 11 | 0.6111 | 0.6111 | 1.0 | 1.0 |

## Regressionen im paarweisen Kern

- `bmv2:0e0be4ea9cabdb79` intervention_group_size Gold 258.0: v7 richtig, v8 nicht_zelle
- `bmv2:0e0be4ea9cabdb79` comparator_group_size Gold 253.0: v7 richtig, v8 nicht_zelle

## Statistik (paarweise)

- Bootstrap (10000 Ziehungen, Seed 42, 79 Records):
  Delta F1 Mittel -0.0034, 95 %-Intervall [-0.0139, 0.0056], Anteil positiver Ziehungen 0.1806.
- McNemar: nur v8 richtig 0, nur v7 richtig 2, 2 diskordante Paare, exakter p-Wert 0.5.
- Records mit mindestens einem Gewinn: 0; mit mindestens einer Regression: 1.

## Grenzen

- Der paarweise Kern ist keine Zufallsstichprobe: ausgefallen sind lange
  oder langsame Dokumente. Die Quote gewinnt dadurch an Sauberkeit, aber die
  Ausfaelle selbst sind ein Befund (siehe Bericht).
- Fehlende Antwort heisst nicht zwingend Modellversagen: die Journaleintraege
  zeigen `TimeoutError` (300 s) und HTTP 200 mit leerem Inhalt.
- Keine Aussage ueber Goldqualitaet; dafuer braucht es die Adjudikation.
