# Yun-662: Offline-Fehlerdiagnose der 662 Antworten

Grundlage: `run_yun662_volltext_variante/antworten.jsonl`, 662 Zeilen, kein Modellaufruf. Scorer und Klassen aus `79`/`71`/`67`; die veroeffentlichten Zaehler (815 FN, 355 FP) werden vor der Diagnose geprueft.

## Kurzbilanz der 815 FN

| Lage des Goldwerts | Zellen | Anteil |
| --- | ---: | ---: |
| steht nirgends im Material (`gold_nicht_belegt`) | 159 | 19.5% |
| steht im 32k-Material, aber nicht im 13.744-Zeichen-Input | 82 | 10.1% |
| stand im Input und wurde trotzdem nicht getroffen | 574 | 70.4% |
| **Summe** | **815** | **100,0%** |

Der 14k-Input wurde fuer 274 Records neu gebaut und stimmt bei allen zeichengenau mit `eingabe_zeichen` aus dem Manifest ueberein.

## 1. Die `keine_zellen`-Zellen

154 Goldzellen in **42 Records** haben keine einzige Vorhersage. Wo die Zellen verloren gingen:

| Lage | Records | Bedeutung |
| --- | ---: | --- |
| `leer_json` | 42 | Modell antwortete gueltig mit leerer Zellenliste |
| `zellen_ungueltig` | 0 | Zellen geliefert, aber keine besteht die Parserpruefung |
| `json_kaputt` | 0 | JSON nicht parsebar (Formatfehler oder Abschnitt) |
| `ziel_felder_filter` | 0 | Zellen geliefert, aber alle ausserhalb der Zielfelder |
| `sonstiges` | 0 | keiner der Faelle |

Antwortlaenge im Median: 13 Zeichen. Zellen in den JSON-Antworten dieser Records: 0. Jede dieser Antworten ist woertlich die leere Zellenliste.

Gemeinsame Merkmale der 42 Records gegen die uebrigen 620:

| Merkmal | 42 ohne Zelle | 620 uebrige |
| --- | ---: | ---: |
| Goldzellen | 172 | 2587 |
| Anteil `*_group_size` am Gold | 43.0% | 46.6% |
| Median Input-Zeichen | 13985 | 13981 |
| Records ohne ausgewaehlte Tabelle | 15 | 113 |
| Records mit binaerem Endpunkt | 15 | 157 |

Kein Merkmal trennt die Gruppen: Feldmix, Inputlaenge und Tabellenauswahl liegen im Bereich der uebrigen Records. Die Abstention ist damit modellseitig und nicht aus der Eingabe ableitbar.

Je Record (vollstaendig):

| Record | Lage | Zellen im JSON | `finish_reason` | Zeichen | Zielfelder-Zeitpunkt | Goldzellen |
| --- | --- | ---: | --- | ---: | --- | ---: |
| `yun2024:11` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:135` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:137` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:149` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:175` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:176` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:177` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:179` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:180` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:216` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:252` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:260` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:261` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:273` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:333` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:38` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:380` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:427` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:43` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:451` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:457` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:458` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:459` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:460` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:475` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:478` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:479` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:547` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:548` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:615` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:616` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:617` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:618` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:619` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:620` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:626` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:676` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:682` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:688` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 2 |
| `yun2024:690` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 4 |
| `yun2024:77` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |
| `yun2024:82` | leer_json | 0 | stop | 13 | primary time point of the trial (if not stated:  | 6 |

**Gatekeeper-Befund:** Weder `78_yun662_netzlauf.py` noch `79_yun662_auswertung.py` rufen `evidenz.filtere` auf. Der Prompt traegt nur die Belegpflicht als Text (`BELEG` aus `52`); gefiltert wurde ausschliesslich ueber `nur_ziel_felder`. Keine Zelle ging durch einen Evidenz-Check verloren.

## 2. FN gegen den gebauten 14k-Input

| Klasse | Zellen | im Input | nicht im Input | in Tabellen | in Prosa | Feld ist Zielfeld | Modellwert vorhanden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `wert_im_text` | 291 | 273 | 18 | 232 | 186 | 291 | 291 |
| `nicht_zelle` | 184 | 166 | 18 | 89 | 142 | 184 | 0 |
| `gold_nicht_belegt` | 159 | 0 | 159 | 0 | 0 | 159 | 30 |
| `keine_zellen` | 154 | 110 | 44 | 66 | 93 | 154 | 0 |
| `rundung_oder_format` | 20 | 20 | 0 | 18 | 14 | 20 | 20 |
| `feld_vertauscht` | 4 | 3 | 1 | 0 | 3 | 4 | 4 |
| `wert_nicht_im_text` | 2 | 2 | 0 | 2 | 2 | 2 | 2 |
| `vorzeichen_abweichend` | 1 | 0 | 1 | 0 | 0 | 1 | 1 |

## 3. `wert_im_text`-FP: Verortung statt Erfindung

Die 324 FP dieser Klasse mechanisch geprueft:

| Befund | Zellen |
| --- | ---: |
| Wert ist eine andere Goldzelle desselben Records | 34 |
| davon anderer Arm | 34 |
| davon andere Basis (z. B. Mittelwert als Streuung) | 1 |
| davon gleiche Basis, anderer Arm (Armvertauschung) | 33 |
| Wert trifft keine Goldzelle des Records (anderer Endpunkt/Zeitpunkt) | 290 |
| Wert steht im Tabellenblock des Inputs | 260 |
| Wert steht weder in Tabellen noch Prosa (nur Kopf/abgeleitet) | 14 |
| Modellwert und naechster Goldwert stehen in derselben Tabellenzeile | 68 |

Stichprobe (20 Faelle, Seed 20261207, sortierte Liste):

| Record | Feld | Arm | Modellwert | naechster Goldwert | andere Goldzelle | anderer Arm | Goldzellen |
| --- | --- | --- | ---: | ---: | --- | --- | ---: |
| `yun2024:111` | intervention_mean | intervention | 2.66 | 2.5 | nein | nein | 6 |
| `yun2024:113` | intervention_mean | intervention | 170.63 | 167.61 | nein | nein | 6 |
| `yun2024:158` | intervention_standard_deviation | intervention | 12.51 | 15.64 | nein | nein | 6 |
| `yun2024:159` | comparator_group_size | comparator | 440.0 | 459.0 | nein | nein | 6 |
| `yun2024:160` | intervention_mean | intervention | 0.55 | 0.61 | nein | nein | 6 |
| `yun2024:193` | comparator_group_size | comparator | 136.0 | 131.0 | nein | nein | 6 |
| `yun2024:193` | comparator_mean | comparator | -0.38 | -0.63 | nein | nein | 6 |
| `yun2024:193` | intervention_group_size | intervention | 140.0 | 138.0 | nein | nein | 6 |
| `yun2024:22` | comparator_mean | comparator | 36.39 | 40.99 | nein | nein | 6 |
| `yun2024:290` | comparator_mean | comparator | 33.6 | 41.3 | nein | nein | 6 |
| `yun2024:336` | intervention_group_size | intervention | 47.0 | 45.0 | ja | ja | 6 |
| `yun2024:346` | comparator_group_size | comparator | 5.0 | 22.0 | nein | nein | 6 |
| `yun2024:355` | comparator_mean | comparator | 6.35 | 5.7 | nein | nein | 6 |
| `yun2024:356` | intervention_group_size | intervention | 16.0 | 13.0 | nein | nein | 2 |
| `yun2024:663` | intervention_group_size | intervention | 21.0 | 37.0 | nein | nein | 2 |
| `yun2024:675` | comparator_mean | comparator | 61.9 | 64.2 | nein | nein | 6 |
| `yun2024:675` | intervention_standard_deviation | intervention | 36.0 | 31.0 | nein | nein | 6 |
| `yun2024:684` | intervention_standard_deviation | intervention | 17.5 | 14.8 | nein | nein | 6 |
| `yun2024:686` | comparator_group_size | comparator | 34.0 | 17.0 | nein | nein | 2 |
| `yun2024:686` | intervention_group_size | intervention | 34.0 | 17.0 | nein | nein | 2 |

## 4. Armvertauschungen: Modell oder Record?

128 der 662 Inputs enthalten keine ausgewaehlte Tabelle; dort stehen die Zahlen nur als flacher Prosatext ohne Spaltenbezug. 2 der Vertauschungsfaelle im Detail:

### `yun2024:75`

| Feld | Arm | Gold | Modell |
| --- | --- | ---: | ---: |
| intervention_group_size | intervention | 29 | 29.0 |
| intervention_mean | intervention | 11.97 | 13.72 |
| intervention_standard_deviation | intervention | 4 | 4.53 |
| comparator_group_size | comparator | 29 | 29.0 |
| comparator_mean | comparator | 13.72 | 11.97 |
| comparator_standard_deviation | comparator | 4.53 | 4.0 |

Tabellen im Input: 5 (T1, T2, T3, T5, T6)

Wo die vertauschten Werte im Input stehen: `4` tabelle, `4.53` tabelle, `11.97` tabelle, `13.72` tabelle

Tabellenzeilen des Inputs mit diesen Werten:

```
| 0 | 8.32 ± 1.55 | 40.52 ± 6.17 | 3.36 ± 0.70 | 62.07 ± 8.02 | 2.09 ± 0.52 | 11.97 ± 4.00 | 0.40 ± 0.13+ |
| 24 | 8.02 ± 1.50 | 38.05 ± 5.80+ | 3.05 ± 0.77 | 61.66 ± 14.23 | 1.96 ± 0.55 | 13.72 ± 4.53+ | 0.41 ± 0.15+ |
```

### `yun2024:76`

| Feld | Arm | Gold | Modell |
| --- | --- | ---: | ---: |
| intervention_group_size | intervention | 30 | 30.0 |
| intervention_mean | intervention | 14.06 | 14.4 |
| intervention_standard_deviation | intervention | 3.81 | 4.03 |
| comparator_group_size | comparator | 30 | 30.0 |
| comparator_mean | comparator | 14.4 | 14.06 |
| comparator_standard_deviation | comparator | 4.03 | 3.81 |

Tabellen im Input: 5 (T1, T2, T3, T5, T6)

Wo die vertauschten Werte im Input stehen: `3.81` tabelle, `4.03` tabelle, `14.06` tabelle, `14.4` tabelle

Tabellenzeilen des Inputs mit diesen Werten:

```
| 0 | 8.43 ± 1.86 | 39.27 ± 6.20 | 3.27 ± 0.75 | 65.77 ± 7.75 | 2.16 ± 0.69 | 14.06 ± 3.81 | 0.45 ± 0.15 |
| 24 | 8.06 ± 2.10 | 37.68 ± 7.29 | 3.01 ± 0.88 | 66.83 ± 7.28 | 2.02 ± 0.69 | 14.40 ± 4.03 | 0.43 ± 0.16 |
```

**Befund:** In beiden gezeigten Records stehen die vier Goldwerte in derselben Tabellenspalte, aber in zwei verschiedenen Zeitpunktzeilen (0 und 24); jeweils passt die Streuung zum eigenen Mittelwert. Damit sind dort nicht zwei Arme, sondern zwei Zeitpunkte einer Spalte als Arme gelabelt. Die als Armvertauschung gezaehlten Zellen sind in diesen beiden Records kein eindeutiger Modellfehler.

## 5. Folgerung

- Von 815 FN stehen 159 gar nicht im Material; sie sind mit dieser Quelle nicht loesbar (Bildtabellen, Supplements, abweichende Druckform).
- 82 FN (10.1%) waeren mit groesserem Budget erreichbar: der Wert steht im 32k-Material, aber nicht im 14k-Input.
- 574 FN (70.4%) standen im Input; das sind echte Modell- oder Zuordnungsfehler, nicht Kompressionsverluste.
- 42 Records antworteten mit leerer Zellenliste; das ist eine Abstention des Modells, kein Parser- und kein Gatekeeper-Effekt.
- Von 324 `wert_im_text`-FP treffen 290 keine Goldzelle des Records; 34 treffen eine andere Goldzelle, davon 33 dieselbe Basis im anderen Arm.
- 68 FP stehen mit dem naechsten Goldwert in derselben Tabellenzeile: Spaltenverwechslung in der richtigen Zeile, nicht Erfindung.

## Grenzen

- Die Aufteilung `im Input` / `nicht im Input` prueft, ob der Zahlstring im Prompt steht, nicht ob er dort am richtigen Endpunkt haengt.
- Die FP-Stichprobe ist eine Zufallsauswahl ohne Ergebnisbezug, aber klein; die mechanischen Zahlen gelten fuer alle Zellen.
- Keine Aussage ueber Goldfehler: dafuer braucht es die Adjudikation.

