# Arm B — Fehlersektion (offline, 0 Modellaufrufe)

Grundlage: `run_ab/antworten.jsonl`, 57 Kern-Records, 244 Zellen. Reproduktion von Schritt 53: TP 194, FP 50, FN 22 (ja).

Jede Ursache ist mechanisch belegt (Fundstelle, gedruckter Wert, Vorhandensein in der Eingabe). Wo der Beleg nicht reicht, steht `zuordnung_unklar`.

## Ergebnis in einem Absatz

Zwei der drei vermuteten Fehlerbloecke sind anders, als sie aussehen. Die 15 Vorzeichen-Faelle sind **kein Modellfehler**: das Modell hat in allen 15 das gedruckte Minus uebernommen, die Klasse entstand aus einem Tokenizer-Artefakt (U+2212, inzwischen in `40_v8_auswertung.ZAHL` korrigiert). Die 40 Mean/SD-FP liegen **alle** in `continuous`-Records, deren Gold nur `group_size` fuehrt — ein Feldsatz-Konflikt mit dem Gold, kein Lesefehler. Der Gatekeeper verliert seine 15 Treffer, weil die Zahl im **Spaltenkopf** `(n = 41)` steht und nicht im Zeilenzitat; ein korrigierter Check holt alle 15 zurueck und stellt F1 exakt auf den Stand ohne Gatekeeper.

Nur beim dritten Verdacht bleibt ein Rest: falsche Population und falscher Zeitpunkt existieren, aber klein — 2 Zellen nehmen das analysierte n einer MMRM-Analyse statt des randomisierten n (der ITT/PP-Fall), und das Modell deklariert bei **keinem** der 50 FP einen Zeitpunkt, weshalb eine Zeitpunkt-Abweichung hier nicht belegbar ist. Was bleibt, ist nicht Zuordnung, sondern Vollstaendigkeit: 14 der 22 FN sind Felder, die das Modell gar nicht ausgegeben hat.

## 1. Gatekeeper: die 18 verworfenen Zellen

Verworfen 18, davon **15 Treffer** und 3 bereits falsch.

| Befund | Zellen |
| --- | ---: |
| `zahl_im_spaltenkopf` | 16 |
| `zahlwort_oder_negation` | 2 |

| Record | Feld | Wert | Treffer | Befund | Zahl im Spaltenkopf | Zitat |
| --- | --- | ---: | --- | --- | --- | --- |
| `663094b6` | `intervention_group_size` | 41 | ja | `zahl_im_spaltenkopf` | Teriflunomide 14 mg + GA > 48 week (n = 41) | 2 (4.9) |
| `663094b6` | `comparator_group_size` | 40 | ja | `zahl_im_spaltenkopf` | Placebo + GA > 48 week (n = 40) | 6 (15.0) |
| `c636daab` | `intervention_group_size` | 41 | ja | `zahl_im_spaltenkopf` | Teriflunomide 14 mg + GA > 48 week (n = 41) | 5 (12.2) |
| `c636daab` | `comparator_group_size` | 40 | ja | `zahl_im_spaltenkopf` | Placebo + GA > 48 week (n = 40) | 2 (5.0) |
| `081df6a7` | `intervention_group_size` | 41 | nein | `zahl_im_spaltenkopf` | Teriflunomide 14 mg + GA > 48 week (n = 41) | Any adverse event leading to discontinuation of st |
| `081df6a7` | `comparator_group_size` | 40 | ja | `zahl_im_spaltenkopf` | Placebo + GA > 48 week (n = 40) | Any adverse event leading to discontinuation of st |
| `75f87c26` | `intervention_group_size` | 42 | ja | `zahl_im_spaltenkopf` | Teriflunomide 7 mg + GA > 48 week (n = 42) | 3 (7.1) |
| `75f87c26` | `comparator_group_size` | 40 | ja | `zahl_im_spaltenkopf` | Placebo + GA > 48 week (n = 40) | 2 (5.0) |
| `841e8089` | `intervention_group_size` | 42 | nein | `zahl_im_spaltenkopf` | Teriflunomide 7 mg + GA > 48 week (n = 42) | 3 (7.1) |
| `841e8089` | `comparator_group_size` | 40 | ja | `zahl_im_spaltenkopf` | Placebo + GA > 48 week (n = 40) | 2 (5.0) |
| `6e28119d` | `intervention_group_size` | 41 | ja | `zahl_im_spaltenkopf` | Teriflunomide 14 mg + GA > 48 week (n = 41) | Hair lossb 7 (17.5) 7 (17.1) 5 (11.9) 5 (11.9) 1 ( |
| `6e28119d` | `comparator_group_size` | 40 | ja | `zahl_im_spaltenkopf` | Placebo + GA > 48 week (n = 40) | Hair lossb 7 (17.5) 7 (17.1) 5 (11.9) 5 (11.9) 1 ( |
| `6f0bff0a` | `intervention_group_size` | 41 | nein | `zahl_im_spaltenkopf` | Teriflunomide 14 mg + GA > 48 week (n = 41) | Hair lossb 7 (17.5) 7 (17.1) 5 (11.9) 5 (11.9) 1 ( |
| `6f0bff0a` | `comparator_group_size` | 40 | ja | `zahl_im_spaltenkopf` | Placebo + GA > 48 week (n = 40) | Hair lossb 7 (17.5) 7 (17.1) 5 (11.9) 5 (11.9) 1 ( |
| `ea0bbd42` | `intervention_events` | 0 | ja | `zahlwort_oder_negation` | - | there were no mirabegron-related SAEs |
| `ea0bbd42` | `comparator_events` | 2 | ja | `zahlwort_oder_negation` | - | only two (both in the placebo group) were consider |
| `634ec31e` | `intervention_group_size` | 186 | ja | `zahl_im_spaltenkopf` | GP2015(n=186)n (%) | Injection-site reaction / 13 (7.0) / 35 (18.4) |
| `634ec31e` | `comparator_group_size` | 190 | ja | `zahl_im_spaltenkopf` | ETN(n=190)n (%) | Injection-site reaction / 13 (7.0) / 35 (18.4) |

Referenz fuer diese Liste ist die strikte Fassung (Stufe 0), also der Check, der im A/B-Lauf lief. `evidenz.pruefe` ist inzwischen die erweiterte Fassung (Stufe 2).

### Korrigierte Varianten, gemessen auf allen 244 B-Zellen

| Variante | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 strikt (wie im Lauf) | 179 | 47 | 37 | 0.7920 | 0.8287 | 0.8100 |
| 1 + Zahl im Spaltenkopf/Zeilentext | 192 | 50 | 24 | 0.7934 | 0.8889 | 0.8384 |
| 2 + Zahlenwort/Negation/Rundung | 194 | 50 | 22 | 0.7951 | 0.8981 | 0.8435 |

Variante 1 holt 13 TP zurueck, kostet aber noch 2 TP (F1 0.8384). Variante 2 holt auch diese zurueck: 194 TP, 50 FP, F1 0.8435 — **identisch mit dem Stand ohne Gatekeeper**. Der Check verliert dann keinen einzigen Treffer und entfernt auch keinen False Positive; er wird damit zur reinen Belegkontrolle. Ein Rueckkanal ist fuer diese 18 Faelle nicht noetig.

**Korrektur, konkret:** `verbatim_quote` bleibt Pflicht, aber die Pruefung akzeptiert zusaetzlich den Kopf der zitierten Spalte (`col_label` gegen `spaltenpfade` gematcht, Zahl im Kopftext). Ohne diese Erweiterung bestraft der Check genau die Zellen, die eine Gruppengroesse korrekt aus `(n = 41)` holen.

## 2. Die 50 False Positives

| Klasse | Fälle |
| --- | ---: |
| `feld_nicht_im_gold_anderes_outcome` | 22 |
| `feld_nicht_im_gold_gleiches_outcome` | 20 |
| `n_aus_spaltenkopf` | 3 |
| `zuordnung_unklar` | 3 |
| `analysiertes_n` | 2 |

Der groesste Block (42 Zellen: 42 davon Mean/SD) hat ein Feld, das im Gold dieses Records gar nicht vorkommt. Das ist kein Lesefehler, sondern ein Feldsatz-Konflikt. Die restlichen 8 sind Zuordnungsfehler im engeren Sinn.

### Warum der Feldsatz nicht passt

| Outcome-Typ | Gold-Felder | Records |
| --- | --- | ---: |
| `binary` | `events+group_size` | 35 |
| `continuous` | `group_size` | 14 |
| `continuous` | `group_size+mean+standard_deviation` | 8 |

| Outcome-Typ | FP-Art | Zellen |
| --- | --- | ---: |
| `continuous` | mean/sd | 40 |
| `binary` | zaehlung | 6 |
| `continuous` | zaehlung | 4 |

Alle 40 Mean/SD-FP sitzen in `continuous`-Records und stammen aus 13 Records, deren Gold **nur** `group_size` fuehrt — die Studie berichtet sehr wohl Mittelwerte, das Gold dieser Zeile aber nicht. Das Modell liefert also Werte, die im Paper stehen und trotzdem als FP zaehlen. Diese Zellen sind mit Prompt-Arbeit nicht zu gewinnen; sie brauchen eine **Gold-Entscheidung** (Feld aufnehmen oder Record als reine n-Zeile kennzeichnen).

### Die 8 uebrigen FP einzeln

| Record | Feld | Wert | Klasse | Zeilenlabel | Spaltenlabel | Fundstelle |
| --- | --- | ---: | --- | --- | --- | --- |
| `081df6a7` | `intervention_group_size` | 41 | `n_aus_spaltenkopf` | Any adverse event leading  | Teriflunomide 14 mg + GA | Kopf: Teriflunomide 14 mg + GA > 48 week |
| `081df6a7` | `intervention_events` | 5 | `zuordnung_unklar` | Any adverse event leading  | Teriflunomide 14 mg + GA | Table 1. / 2 (5.0) |
| `841e8089` | `intervention_group_size` | 42 | `n_aus_spaltenkopf` | Any adverse event leading  | Teriflunomide 7 mg + GA  | Kopf: Teriflunomide 7 mg + GA > 48 week  |
| `6f0bff0a` | `intervention_group_size` | 41 | `n_aus_spaltenkopf` | Hair lossb | Teriflunomide 14 mg + GA | Kopf: Teriflunomide 14 mg + GA > 48 week |
| `6f0bff0a` | `intervention_events` | 7 | `zuordnung_unklar` | Hair lossb | Teriflunomide 14 mg + GA | Table 1. / 7 (5.7) |
| `af549414` | `intervention_group_size` | 42 | `zuordnung_unklar` | ALT > 5 × ULN | Teriflunomide 7 mg + GA  | - |
| `de9c5218` | `intervention_group_size` | 209 | `analysiertes_n` | PGI improvement, MMRM | Duloxetine N = 230 > Wee | TABLE 2 / −2.43 ± 0.11 (20 |
| `de9c5218` | `comparator_group_size` | 200 | `analysiertes_n` | PGI improvement, MMRM | Placebo N = 226 > Week 1 | TABLE 2 / −1.96 ± 0.11 (20 |

## 3. Die 15 Vorzeichen-Faelle

| Art | Fälle |
| --- | ---: |
| `scorer_artefakt` | 15 |

| Record | Feld | Modell | gedruckt in der Quelle | Zeile |
| --- | --- | ---: | --- | --- |
| `63ddf4b6` | `intervention_mean` | -0.063 | −0.063 (0.039) | - |
| `2cbd14ff` | `intervention_mean` | -0.01 | −0.010 (0.037) | - |
| `5c199243` | `comparator_mean` | -0.07 | −0.07 | Week 52 |
| `891f1a2d` | `intervention_mean` | -0.55 | −0.55 | Week 68 |
| `891f1a2d` | `comparator_mean` | -0.32 | −0.32 | Week 68 |
| `99593322` | `intervention_mean` | -5.53 | −5.53 (12.037) | - |
| `99593322` | `comparator_mean` | -2.22 | −2.22 (12.743) | - |
| `c0099cf3` | `intervention_mean` | -0.92 | −0.92 (7.898) | - |
| `c0099cf3` | `comparator_mean` | -1.61 | −1.61 (8.417) | - |
| `9cabdb79` | `intervention_mean` | -2.18 | −2.18 (11.134) | - |
| `9cabdb79` | `comparator_mean` | -0.25 | −0.25 (11.717) | - |
| `ac7d1136` | `intervention_mean` | -0.19 | −0.19 (7.542) | - |
| `ac7d1136` | `comparator_mean` | -1.13 | −1.13 (8.810) | - |
| `dc628902` | `intervention_mean` | -0.14 | −0.14 ± 0.01 (230) | Work activity impairment |
| `dc628902` | `comparator_mean` | -0.12 | −0.12 ± 0.01 (226) | Work activity impairment |

In 15 von 15 Faellen traegt der gedruckte Wert das Vorzeichen, das das Modell geliefert hat. Die Klasse `vorzeichen_abweichend` entstand, weil `40_v8_auswertung.ZAHL` nur den ASCII-Bindestrich als Minus kannte: `−0.063` wurde als `0.063` gelesen, der signierte Wert war im Text also "nicht vorhanden", sein Betrag schon. Das Muster ist inzwischen korrigiert; das alte bleibt hier als `zahlen_alt` erhalten, damit der Befund nachpruefbar ist. Mit dem neuen Muster wandern alle 15 Zellen nach `wert_im_text`, die Klasse faellt auf 0. **Kein Vorzeichen-Problem im Modell, sondern im Scorer** — F1 aendert sich dadurch nicht, nur das Klassenlabel.

## 4. Die 22 False Negatives

| Herkunft des Goldwertes | Zellen |
| --- | ---: |
| `tabelle_eingeschlossen` | 13 |
| `nur_fliessabsatz` | 7 |
| `tabelle_ausgelassen` | 2 |

| Ausgabe zum Feld | Zellen |
| --- | ---: |
| `feld_nicht_ausgegeben` | 14 |
| `feld_ausgegeben` | 8 |

| Record | Feld | Gold | Herkunft | Feld ausgegeben | naechste Vorhersage |
| --- | --- | ---: | --- | --- | --- |
| `61bfffb0` | `intervention_group_size` | 75 | `tabelle_ausgelassen` | nein | - |
| `61bfffb0` | `intervention_events` | 59 | `tabelle_ausgelassen` | nein | - |
| `61bfffb0` | `comparator_group_size` | 39 | `tabelle_eingeschlossen` | nein | - |
| `61bfffb0` | `comparator_events` | 33 | `tabelle_eingeschlossen` | nein | - |
| `081df6a7` | `intervention_group_size` | 38 | `tabelle_eingeschlossen` | ja | 41 (-) |
| `081df6a7` | `intervention_events` | 3 | `tabelle_eingeschlossen` | ja | 5 (-) |
| `841e8089` | `intervention_group_size` | 37 | `tabelle_eingeschlossen` | ja | 42 (-) |
| `6f0bff0a` | `intervention_group_size` | 38 | `tabelle_eingeschlossen` | ja | 41 (-) |
| `6f0bff0a` | `intervention_events` | 4 | `tabelle_eingeschlossen` | ja | 7 (-) |
| `284ddecb` | `intervention_group_size` | 42 | `nur_fliessabsatz` | nein | - |
| `284ddecb` | `intervention_events` | 5 | `tabelle_eingeschlossen` | nein | - |
| `284ddecb` | `comparator_group_size` | 40 | `tabelle_eingeschlossen` | nein | - |
| `284ddecb` | `comparator_events` | 4 | `tabelle_eingeschlossen` | nein | - |
| `af549414` | `intervention_group_size` | 37 | `tabelle_eingeschlossen` | ja | 42 (-) |
| `99593322` | `intervention_group_size` | 258 | `nur_fliessabsatz` | nein | - |
| `99593322` | `comparator_group_size` | 253 | `nur_fliessabsatz` | nein | - |
| `ac7d1136` | `intervention_group_size` | 258 | `nur_fliessabsatz` | nein | - |
| `ac7d1136` | `comparator_group_size` | 253 | `nur_fliessabsatz` | nein | - |
| `de9c5218` | `intervention_group_size` | 230 | `tabelle_eingeschlossen` | ja | 209 (-) |
| `de9c5218` | `comparator_group_size` | 226 | `tabelle_eingeschlossen` | ja | 200 (-) |
| `ea0bbd42` | `intervention_group_size` | 445 | `nur_fliessabsatz` | nein | - |
| `ea0bbd42` | `comparator_group_size` | 442 | `nur_fliessabsatz` | nein | - |

In der Eingabe standen 22 von 22 Goldwerten, davon 2 in einer Tabelle, die das Budget nicht aufnahm. 14 FN sind Felder, die das Modell gar nicht ausgegeben hat — das ist Auslassung, nicht Fehllesung. Genau dort setzt Dekomposition an.

## 5. Fehlerarithmetik bis >0,95

F1 = 2TP/(2TP+FP+FN); die Zeilen sind Rechnungen mit den heutigen Zellzahlen, **keine Messungen**:

| Szenario | TP | FP | FN | F1 |
| --- | ---: | ---: | ---: | ---: |
| Ist (Arm B) | 194 | 50 | 22 | 0.8435 |
| nur die 42 Feld-Schema-FP weg | 194 | 8 | 22 | 0.9282 |
| alle 50 FP weg, FN bleiben | 194 | 0 | 22 | 0.9463 |
| alle 50 FP weg, die Haelfte der 22 FN geholt | 205 | 0 | 11 | 0.9739 |
| alle 50 FP weg, alle 22 FN geholt | 216 | 0 | 0 | 1.0000 |
| alle FN geholt, FP bleiben | 216 | 50 | 0 | 0.8963 |

Selbst mit **null** FP bleibt F1 bei 0.9463, solange die 22 FN stehen. Precision allein traegt die 0,95 nicht; der Sprung braucht Recall. Und die 40 Feldsatz-FP verschwinden nicht durch Prompting, sondern nur durch eine Gold-Entscheidung oder durch ein Schema, das sich am Outcome-Typ des Records orientiert.

## 6. Bauplan Stufe 2

Die Sektion stuetzt vier Eingriffe, keinen mehr. Reihenfolge nach Hebel:

1. **Gold-Entscheidung zu den 42 Feldsatz-FP (groesster Hebel, 0 API-Kosten).** In 14 `continuous`-Records fuehrt das Gold nur `group_size`, waehrend die Tabelle Mittelwerte druckt. Zwei Wege: (a) die Mean/SD-Zellen dieser Zeilen ins Gold aufnehmen (Adjudikation, dann steigen TP und FP gemeinsam), oder (b) die Records als reine n-Zeilen kennzeichnen und das Schema anweisen, fuer sie **keine** Mean/SD-Zellen zu liefern. (b) ist billiger, (a) ist ehrlicher am Paper. Ohne Entscheidung bleibt der Block eine Konstante im Nenner.

2. **Schema am Outcome-Typ ausrichten (Prompt, kein Gold).** `binary` -> `group_size` + `events`, `continuous` -> `group_size` + `mean` + `standard_deviation`, je Zeitpunkt genau eine Zelle pro Arm. Die heutigen 8 Zuordnungs-FP sind fast alle Randfaelle dieses Schemas: n aus dem Spaltenkopf, analysiertes n aus `± SE (n)`, Wert aus der Nachbarspalte.

3. **Zitat-Check um den Spaltenkopf erweitern (Code, sofort).** Messung oben: Variante 1 holt 13 TP zurueck, F1 0.8100 -> 0.8384, und sie behaelt nur Zellen, deren Zahl in der zitierten Tabelle gedruckt steht. Ein Rueckkanal ('Zelle verworfen, bitte neu belegen') ist damit unnoetig — er waere erst sinnvoll, wenn ein Zitat fehlt, nicht wenn es nur die falsche Zeile nennt.

4. **Dekomposition je Tabelle und Ziel-Outcome (der eigentliche Netzlauf).** Die 14 FN ohne jede Ausgabe zum Feld sind der Beleg, dass ein Prompt fuer den ganzen Artikel Zeilen uebersieht. Fokus pro (Record x Tabelle) mit Pflicht, jede Zeile mit Outcome-Bezug entweder zu belegen oder ausdruecklich zu verneinen, macht Recall pruefbar.

**Reihenfolge mit Kosten:** 1 und 2 sind offline entscheidbar, 3 ist eine Code-Aenderung mit Trockenlauf, 4 kostet einen Netzlauf von grob 120-170 Aufrufen (Record x Tabelle). Solange 1 offen ist, kann 4 die 0,95 nicht zeigen: 42 von 50 FP sind dann rechnerisch nicht erreichbar.

**Was das realistisch bedeutet:** die 0,95 ist nicht durch Modellarbeit allein zu holen. Mit 194 TP, 50 FP und 22 FN liegt die Obergrenze bei sauberer Precision bei 0,9463. Erst Gold-Entscheidung plus Recall-Gewinn machen daraus >0,95.

## Grenzen

- Die Sektion liest dieselben Antworten wie Schritt 53; sie aendert weder Gold noch Scorer. Der U+2212-Befund ist eine Aussage ueber die Klassifikation, nicht ueber F1: TP/FP/FN bleiben gleich.
- `feld_nicht_im_gold_*` heisst: das Feld fehlt im Gold **dieses Records**. Ob der Wert fachlich richtig ist, sagt die Klasse nicht — sie sagt nur, dass er hier nicht zaehlen kann.
- `zuordnung_unklar` bleibt stehen, wo Fundstelle und Label keine Entscheidung tragen. Diese Faelle sind einzeln zu lesen.
- Die Szenarien unterstellen, dass eine Fehlerbehebung keine neuen Fehler erzeugt.

