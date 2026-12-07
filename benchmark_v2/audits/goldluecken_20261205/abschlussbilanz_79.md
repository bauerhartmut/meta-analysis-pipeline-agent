# Abschlussbilanz — 79 Kern-Records (57 XML + 22 PDF)

Erzeugt von `64_abschlussbilanz.py` aus den vorhandenen Antworten; kein Netz,
keine neuen Modellaufrufe. Alle Staende laufen durch denselben Scorer
(`40_v8_auswertung.analysiere`), die Staende mit Nachbearbeitung zusaetzlich
durch `jats_eingabe.nur_ziel_felder` und `evidenz.filtere`.

## Der Lauf hinter den 22 PDF-Records

- Records / Aufrufe: **22** / 22 (`--workers 1`, `reasoning_effort: low`)
- Versuche insgesamt: 25, Dauer 122.328 s, Exit 0
- Zustaende: {'ok': 22}
- Fehlende Antworten: XML 0, PDF 0, PDF-Baseline 0

## Die 22 PDF-Records: zwei Staende

| Stand | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v8-Volltext roh (bisheriger Stand) | 22 | 88 | 4 | 6 | 0.9565 | 0.9362 | 0.9462 |
| PDF-Eingabe + Ziel-Felder + Gatekeeper | 22 | 89 | 3 | 5 | 0.9674 | 0.9468 | 0.9570 |

Differenz: **+0.0108** F1 (Zellmatrix {'beide': 85, 'nur_neu': 4, 'nur_alt': 3, 'keiner': 2}, exakter McNemar p = 1.0000).

Der Saldo verdeckt zwei Bewegungen in Gegenrichtung:

- gewonnen: `22296cde` (PMC10752368) 0 -> 4 TP
- verloren: `5d27b60d` (PMC12622771) 6 -> 3 TP

Bei 22 Records und p = 1.00 ist der Unterschied nicht signifikant; er ist eine Richtungsangabe, kein Nachweis.

Der v8-Stand laesst sich **nicht** nachtraeglich filtern: seine 92 Zellen tragen **0** Belege, weil sein Prompt keine Belegpflicht hatte. Ein Gatekeeper darauf wuerde jede Zelle verwerfen (0 TP), deshalb steht dieser Stand nicht in der Bilanz; er ist ein Vorher/Nachher-Vergleich der ganzen Kette (Eingabe, Ziel-Felder,
Belegpflicht), kein Ein-Faktor-Experiment.

## Gesamtbilanz

| Stand | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 57 XML-Records (Kontrolle) | 57 | 200 | 8 | 16 | 0.9615 | 0.9259 | 0.9434 |
| 22 PDF-Records | 22 | 89 | 3 | 5 | 0.9674 | 0.9468 | 0.9570 |
| **79 Kern-Records roh** | 79 | 289 | 11 | 21 | 0.9633 | 0.9323 | 0.9475 |
| **73 Kern-Records adjudiziert** | 73 | 279 | 5 | 7 | 0.9824 | 0.9755 | 0.9789 |

Adjudiziert heisst: ohne die 6 Records mit nachgewiesenem Paper-Mismatch aus
Stufe 4 (`bmv2:7904803d6f0bff0a`, `bmv2:8ed5e4bc61bfffb0`, `bmv2:af343be1284ddecb`, `bmv2:e37c812f841e8089`, `bmv2:e7112d51af549414`, `bmv2:f236cfd3081df6a7`), Gold unveraendert.
Die 57 XML-Records reproduzieren dabei exakt den veroeffentlichten Stand
(TP 200, FP 8, FN 16) — die Kontrollzahl stimmt.

## Was zu F1 > 0,95 fehlt

- alle79: bei 11 FP und 21 FN fehlen **2 zusaetzliche Treffer** (dann 291 TP, 11 FP, 19 FN, F1 0.9510).
- adv73: bereits ueber 0,95 (F1 0.9789 bei 279 TP, 5 FP, 7 FN) — kein Zusatztreffer noetig.

## Die 22 PDF-Records einzeln

| Record | PMCID | Gold | TP | FP | FN | TP v8 | FP v8 | FN v8 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `b2d41a43` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `96aa3baf` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `22296cde` | PMC10752368 | 4 | 4 | 0 | 0 | 0 | 0 | 4 |
| `815f988d` | PMC10752368 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `5d27b60d` | PMC12622771 | 6 | 3 | 1 | 3 | 6 | 0 | 0 |
| `ac433191` | PMC3606881 | 4 | 2 | 2 | 2 | 2 | 4 | 2 |
| `5fd6607d` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `7403cc20` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `baa29093` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `bb5de6ba` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `4c7acc69` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `dd61dce5` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `cd6a8927` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `2e0f9dfe` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `a20d1c59` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `40be938c` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `abc23135` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `91fa597c` | PMC4300953 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `55fa776a` | PMC3543828 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `2b5fb0e3` | PMC3543828 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| `868c3023` | PMC8186294 | 6 | 6 | 0 | 0 | 6 | 0 | 0 |
| `eb7a6610` | PMC8186294 | 6 | 6 | 0 | 0 | 6 | 0 | 0 |

Zellen des Laufs: 94 zugesendet, 94 mit vollstaendiger Herkunft, 94 nach dem Ziel-Filter, 92 vom Gatekeeper behalten ({'behalten': 92, 'Zahl steht nicht im Zitat': 2}).

### Vom Gatekeeper verworfene Zellen

| Record | Feld | Arm | Wert | Grund | Quelle | Zitat |
| --- | --- | --- | ---: | --- | --- | --- |
| `5d27b60d` | intervention_group_size | intervention | 20 | Zahl steht nicht im Zitat | `text` | `9.7±7.3` |
| `5d27b60d` | comparator_group_size | comparator | 20 | Zahl steht nicht im Zitat | `text` | `8.7±4.4` |

### Verbleibende FP (PDF-Eingabe)

| Record | Feld | Arm | Wert | Klasse |
| --- | --- | --- | ---: | --- |
| `5d27b60d` | comparator_standard_deviation | comparator | 4.4 | `wert_im_text` |
| `ac433191` | intervention_group_size | intervention | 20 | `wert_im_text` |
| `ac433191` | comparator_group_size | comparator | 23 | `wert_im_text` |

### Verbleibende FN (PDF-Eingabe)

| Record | Feld | Arm | Gold | Klasse |
| --- | --- | --- | ---: | --- |
| `5d27b60d` | intervention_group_size | intervention | 20 | `nicht_zelle` |
| `5d27b60d` | comparator_group_size | comparator | 20 | `nicht_zelle` |
| `5d27b60d` | comparator_standard_deviation | comparator | 4.3 | `wert_im_text` |
| `ac433191` | intervention_group_size | intervention | 23 | `wert_im_text` |
| `ac433191` | comparator_group_size | comparator | 25 | `wert_im_text` |

FN-Klassen: {'nicht_zelle': 2, 'wert_im_text': 3}. FP-Klassen: {'wert_im_text': 3}.

### Verbleibende FN der Gesamtbilanz (79)

| Record | Feld | Arm | Gold | Klasse |
| --- | --- | --- | ---: | --- |
| `61bfffb0` | intervention_group_size | intervention | 75 | `keine_zellen` |
| `61bfffb0` | intervention_events | intervention | 59 | `keine_zellen` |
| `61bfffb0` | comparator_group_size | comparator | 39 | `keine_zellen` |
| `61bfffb0` | comparator_events | comparator | 33 | `keine_zellen` |
| `081df6a7` | intervention_group_size | intervention | 38 | `wert_im_text` |
| `081df6a7` | intervention_events | intervention | 3 | `wert_im_text` |
| `841e8089` | intervention_group_size | intervention | 37 | `wert_im_text` |
| `6f0bff0a` | intervention_group_size | intervention | 38 | `wert_im_text` |
| `6f0bff0a` | intervention_events | intervention | 4 | `wert_im_text` |
| `284ddecb` | intervention_group_size | intervention | 42 | `keine_zellen` |
| `284ddecb` | intervention_events | intervention | 5 | `keine_zellen` |
| `284ddecb` | comparator_group_size | comparator | 40 | `keine_zellen` |
| `284ddecb` | comparator_events | comparator | 4 | `keine_zellen` |
| `af549414` | intervention_group_size | intervention | 37 | `wert_im_text` |
| `de9c5218` | intervention_group_size | intervention | 230 | `wert_im_text` |
| `de9c5218` | comparator_group_size | comparator | 226 | `wert_im_text` |
| `5d27b60d` | intervention_group_size | intervention | 20 | `nicht_zelle` |
| `5d27b60d` | comparator_group_size | comparator | 20 | `nicht_zelle` |
| `5d27b60d` | comparator_standard_deviation | comparator | 4.3 | `wert_im_text` |
| `ac433191` | intervention_group_size | intervention | 23 | `wert_im_text` |
| `ac433191` | comparator_group_size | comparator | 25 | `wert_im_text` |

### Verbleibende FP der Gesamtbilanz (79)

| Record | Feld | Arm | Wert | Klasse |
| --- | --- | --- | ---: | --- |
| `081df6a7` | intervention_group_size | intervention | 41 | `wert_im_text` |
| `081df6a7` | intervention_events | intervention | 5 | `wert_im_text` |
| `841e8089` | intervention_group_size | intervention | 42 | `wert_im_text` |
| `6f0bff0a` | intervention_group_size | intervention | 41 | `wert_im_text` |
| `6f0bff0a` | intervention_events | intervention | 7 | `wert_im_text` |
| `af549414` | intervention_group_size | intervention | 42 | `wert_im_text` |
| `de9c5218` | intervention_group_size | intervention | 209 | `wert_im_text` |
| `de9c5218` | comparator_group_size | comparator | 200 | `wert_im_text` |
| `5d27b60d` | comparator_standard_deviation | comparator | 4.4 | `wert_im_text` |
| `ac433191` | intervention_group_size | intervention | 20 | `wert_im_text` |
| `ac433191` | comparator_group_size | comparator | 23 | `wert_im_text` |

## Grenzen

- Die 22 PDF-Records sind mit `run_190` verglichen, dem einzigen Lauf, der
  sie vorher beantwortet hat; ein A/B-Lauf auf denselben Records existiert
  nicht, deshalb ist der Vergleich ein Vorher/Nachher, kein Experiment.
- Der Ziel-Feldsatz stammt aus den Feldnamen des Auftrags, nie aus Werten.
- Der Gatekeeper prueft die Herkunft, nicht die fachliche Richtigkeit.
- Die Adjudikation entfernt 6 Records aus dem Nenner; sie ist eine
  ausgewiesene Referenzliste, kein neuer Split und keine Gold-Aenderung.

