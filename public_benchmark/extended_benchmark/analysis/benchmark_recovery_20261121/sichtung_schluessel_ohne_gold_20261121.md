# Einzelpruefung der 38 Zellen mit Ursache `schluessel_ohne_gold`

Stand: 2026-11-22T17:26:08 · v2-Lauf glm_volltext699_v2_20261121 auf der zusammengefuehrten Zeilenmenge, Gruppe gemeinsam, Ursache schluessel_ohne_gold; Gold unveraendert, kein Netzaufruf

Quelle: `sichtung_schluessel_ohne_gold_20261121.json`; dieses Skript erzeugt beide Dateien. Die Zellbilanz und die Ursachen-Heuristik sind unveraendert aus `fp_zerlegung_20261121.py` importiert; das Gold wurde nicht angefasst.

Datengrundlage: 737 rohe Predictions-Zeilen -> 699 zusammengefuehrte Zeilen (je `record_id` die letzte Zeile mit Zellen, sonst die erste). Der alte Stand „erste Zeile gewinnt“ liest die Nachzug-Zeilen nicht; der Selbsttest bindet die Sensitivitaet an `gesamtbilanz_v2_20261121.json` (conditional TP 2027, FP 511, FN 630).

## 1. Umfang

38 Zellen auf 20 Records der Gruppe `gemeinsam`: die v2-Zelle hat kein Baseline-Gegenstueck, und ihr Schluessel existiert im Gold nicht als numerische Zelle.

| Feld | Zellen |
|---|---:|
| `comparator_group_size` | 10 |
| `intervention_group_size` | 9 |
| `comparator_mean` | 8 |
| `intervention_mean` | 7 |
| `intervention_events` | 1 |
| `comparator_events` | 1 |
| `intervention_standard_deviation` | 1 |
| `comparator_standard_deviation` | 1 |

| Arm | Zellen |
|---|---:|
| comparator | 20 |
| intervention | 18 |

## 2. Befund

**23 der 38 Zellen (60.5%) sind legitime Werte, die das Gold nicht annotiert. 15 sind es nicht.

Das Muster ist nicht zufaellig: In **38 der 38 Faelle fehlt das Feld im Gold vollstaendig**; in **38 der 38 Faelle steht die Zahl mit Wortgrenzen im Dokument**. Die 20 betroffenen Records haben gemeinsam, dass das Gold nur einen Teil der moeglichen Zellen traegt — bei kontinuierlichen Outcomes die Mittelwerte und SD ohne Gruppengroessen, bei binaeren Outcomes Gruppengroessen und Events ohne Mittelwerte. v2 fuellt diese Luecken, weil der Volltextprompt alle Zellen abfragt.

| Verdict | Zellen | Bedeutung |
|---|---:|---|
| `legitim_goldluecke` | 23 | Wert gehoert an diese Zelle, Gold annotiert sie nicht |
| `zahl_richtig_feld_falsch` | 10 | Zahl steht im Dokument, aber am falschen Feld (Prozent statt Anzahl, IQR statt SD) |
| `zahl_falsch_fremd` | 5 | Zahl gehoert zu einer anderen Kennzahl oder Gruppe |
| `offen` | 0 | noch nicht gesichtet, zaehlt weder als legitim noch als nicht legitim |

## 3. Zellen im Einzelnen

| # | Record | PMC | Feld | Arm | Wert | Gold gleiches Feld | Merkmale | Verdict |
|---:|---|---|---|---|---:|---|---|---|
| 1 | yun2024:153 | PMC5055753 | `intervention_mean` | intervention | 42.5 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold` | `zahl_richtig_feld_falsch` |
| 2 | yun2024:153 | PMC5055753 | `comparator_mean` | comparator | 17.5 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold` | `zahl_richtig_feld_falsch` |
| 3 | yun2024:370 | PMC1475568 | `intervention_mean` | intervention | 59 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold`, `wert_eines_anderen_feldes` | `zahl_richtig_feld_falsch` |
| 4 | yun2024:370 | PMC1475568 | `comparator_mean` | comparator | 52 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold` | `zahl_richtig_feld_falsch` |
| 5 | yun2024:377 | PMC1475568 | `intervention_mean` | intervention | 25 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold`, `wert_eines_anderen_feldes` | `zahl_richtig_feld_falsch` |
| 6 | yun2024:377 | PMC1475568 | `comparator_mean` | comparator | 19 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold`, `wert_eines_anderen_feldes` | `zahl_richtig_feld_falsch` |
| 7 | yun2024:378 | PMC1475568 | `intervention_events` | intervention | 78 | — | `feld_fehlt_im_gold` | `zahl_falsch_fremd` |
| 8 | yun2024:378 | PMC1475568 | `comparator_events` | comparator | 69 | — | `feld_fehlt_im_gold` | `zahl_falsch_fremd` |
| 9 | yun2024:389 | PMC2974815 | `intervention_mean` | intervention | 80 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold` | `zahl_richtig_feld_falsch` |
| 10 | yun2024:389 | PMC2974815 | `comparator_mean` | comparator | 71 | — | `feld_fehlt_im_gold`, `quantitaet_steht_schon_im_gold` | `zahl_richtig_feld_falsch` |
| 11 | yun2024:403 | PMC5781260 | `intervention_mean` | intervention | 11 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 12 | yun2024:403 | PMC5781260 | `comparator_mean` | comparator | 21 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 13 | yun2024:462 | PMC5726464 | `intervention_mean` | intervention | 13 | — | `feld_fehlt_im_gold` | `zahl_falsch_fremd` |
| 14 | yun2024:462 | PMC5726464 | `comparator_mean` | comparator | 14 | — | `feld_fehlt_im_gold` | `zahl_falsch_fremd` |
| 15 | yun2024:468 | PMC5515881 | `intervention_group_size` | intervention | 19 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 16 | yun2024:468 | PMC5515881 | `comparator_group_size` | comparator | 21 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 17 | yun2024:469 | PMC5515881 | `intervention_group_size` | intervention | 19 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 18 | yun2024:469 | PMC5515881 | `comparator_group_size` | comparator | 21 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 19 | yun2024:470 | PMC5515881 | `intervention_group_size` | intervention | 19 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 20 | yun2024:470 | PMC5515881 | `comparator_group_size` | comparator | 21 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 21 | yun2024:471 | PMC5515881 | `intervention_group_size` | intervention | 19 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 22 | yun2024:471 | PMC5515881 | `comparator_group_size` | comparator | 21 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 23 | yun2024:480 | PMC5515881 | `intervention_group_size` | intervention | 19 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 24 | yun2024:480 | PMC5515881 | `comparator_group_size` | comparator | 21 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 25 | yun2024:515 | PMC4033571 | `comparator_group_size` | comparator | 41 | — | `feld_fehlt_im_gold` | `zahl_falsch_fremd` |
| 26 | yun2024:530 | PMC4411165 | `intervention_mean` | intervention | -7.6 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 27 | yun2024:530 | PMC4411165 | `comparator_mean` | comparator | -1.5 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 28 | yun2024:560 | PMC3496170 | `comparator_mean` | comparator | 0.2 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 29 | yun2024:630 | PMC3510731 | `intervention_standard_deviation` | intervention | 5.4 | — | `feld_fehlt_im_gold` | `zahl_richtig_feld_falsch` |
| 30 | yun2024:630 | PMC3510731 | `comparator_standard_deviation` | comparator | 3.9 | — | `feld_fehlt_im_gold` | `zahl_richtig_feld_falsch` |
| 31 | yun2024:655 | PMC5773985 | `intervention_group_size` | intervention | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 32 | yun2024:655 | PMC5773985 | `comparator_group_size` | comparator | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 33 | yun2024:656 | PMC5773985 | `intervention_group_size` | intervention | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 34 | yun2024:656 | PMC5773985 | `comparator_group_size` | comparator | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 35 | yun2024:657 | PMC5773985 | `intervention_group_size` | intervention | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 36 | yun2024:657 | PMC5773985 | `comparator_group_size` | comparator | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 37 | yun2024:659 | PMC5773985 | `intervention_group_size` | intervention | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |
| 38 | yun2024:659 | PMC5773985 | `comparator_group_size` | comparator | 25 | — | `feld_fehlt_im_gold` | `legitim_goldluecke` |

## 4. Begruendungen

### 4.1 Legitime Goldluecken

* **yun2024:403** `intervention_mean`/intervention = 11 — 'MVC in the lemon verbena group was reduced by 11%' ist der Outcome (Muskelkraftverlust) als Prozentwert; das Gold annotiert nur die Gruppengroessen 20/20.
* **yun2024:403** `comparator_mean`/comparator = 21 — 'Muscle strength was reduced by 21% in placebo group' ist derselbe Outcome fuer den Placebo-Arm; das Gold annotiert nur die Gruppengroessen 20/20.
* **yun2024:468** `intervention_group_size`/intervention = 19 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:468** `comparator_group_size`/comparator = 21 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:469** `intervention_group_size`/intervention = 19 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:469** `comparator_group_size`/comparator = 21 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:470** `intervention_group_size`/intervention = 19 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:470** `comparator_group_size`/comparator = 21 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:471** `intervention_group_size`/intervention = 19 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:471** `comparator_group_size`/comparator = 21 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:480** `intervention_group_size`/intervention = 19 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:480** `comparator_group_size`/comparator = 21 — Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.
* **yun2024:530** `intervention_mean`/intervention = -7.6 — Der Outcome selbst: 'WBC (-7.6 C)' ist die Tskin-Aenderung der Ganzkoerper-Gruppe; das Gold annotiert nur die Gruppengroessen 10/10.
* **yun2024:530** `comparator_mean`/comparator = -1.5 — Der Outcome selbst: 'PBC (-1.5 C)' ist die Tskin-Aenderung der Teilkoerper-Gruppe; das Gold annotiert nur die Gruppengroessen 10/10.
* **yun2024:560** `comparator_mean`/comparator = 0.2 — 'The LIrr index in our experiment was 0.2 after placebo' ist der Outcome-Wert (Learned irrelevance index); das Gold annotiert nur die Gruppengroessen 15/15.
* **yun2024:655** `intervention_group_size`/intervention = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.
* **yun2024:655** `comparator_group_size`/comparator = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.
* **yun2024:656** `intervention_group_size`/intervention = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.
* **yun2024:656** `comparator_group_size`/comparator = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.
* **yun2024:657** `intervention_group_size`/intervention = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.
* **yun2024:657** `comparator_group_size`/comparator = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.
* **yun2024:659** `intervention_group_size`/intervention = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.
* **yun2024:659** `comparator_group_size`/comparator = 25 — Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.

### 4.2 Zahl richtig, Feld falsch

* **yun2024:153** `intervention_mean`/intervention = 42.5 — 42.5% ist 17/40 — also die Gold-Events als Prozent. Das Gold annotiert die Groesse bereits als events; die Zelle ist eine Feld-/Einheitenverwechslung, keine Goldluecke.
* **yun2024:153** `comparator_mean`/comparator = 17.5 — 17.5% ist 7/40 — die Gold-Events als Prozent. Feld-/Einheitenverwechslung, keine Goldluecke.
* **yun2024:370** `intervention_mean`/intervention = 59 — 59 ist 35/59, also die Gold-Events als Prozent (Tabelle 'Diabetes, % | 52 | 59'). Feld-/Einheitenverwechslung.
* **yun2024:370** `comparator_mean`/comparator = 52 — 52 ist 33/64 = 51,6% (gerundet) — die Gold-Events als Prozent. Feld-/Einheitenverwechslung.
* **yun2024:377** `intervention_mean`/intervention = 25 — 25 und 19 sind die Prozentwerte der Tabelle 'Medications, %' (Zeile Digoxin) und zugleich exakt die Gold-Events; das Gold selbst trennt Prozent und Anzahl hier nicht sauber. Feldverwechslung, keine Goldluecke.
* **yun2024:377** `comparator_mean`/comparator = 19 — 19 stammt aus derselben Prozentzeile 'Digoxin' und ist zugleich die Gold-Eventzahl. Feldverwechslung, keine Goldluecke.
* **yun2024:389** `intervention_mean`/intervention = 80 — 80 ist 86/108 — die Gold-Events als Prozent; der Outcome ist selbst ein Prozentwert (kontrollierter Blutdruck). Feld-/Einheitenverwechslung.
* **yun2024:389** `comparator_mean`/comparator = 71 — 71 ist 175/246 = 71,1% — die Gold-Events als Prozent. Feld-/Einheitenverwechslung.
* **yun2024:630** `intervention_standard_deviation`/intervention = 5.4 — 5.4 ist die Interquartilsbreite aus '3.5 (5.4)' — die Tabelle nennt Median (IQR), keine Standardabweichung.
* **yun2024:630** `comparator_standard_deviation`/comparator = 3.9 — 3.9 ist die Interquartilsbreite aus '3.6 (3.9)' — die Tabelle nennt Median (IQR), keine Standardabweichung.

### 4.3 Zahl falsch oder fremd

* **yun2024:378** `intervention_events`/intervention = 78 — 78 stammt aus der Baseline-Tabelle ('ACEI or ARB | 69 | 78', Prozent) und ist als Eventzahl groesser als die Gruppengroesse 59 — unmoeglich.
* **yun2024:378** `comparator_events`/comparator = 69 — 69 stammt aus derselben Prozentzeile und ist als Eventzahl groesser als die Gruppengroesse 64 — unmoeglich.
* **yun2024:462** `intervention_mean`/intervention = 13 — 13 ist die Zahl der Studienabbrueche im VitD/Cal-Arm ('13 in VitD/Cal and 12 in placebo'), nicht der Outcome (Gesamtcholesterin).
* **yun2024:462** `comparator_mean`/comparator = 14 — 14 ist der Anteil metabolisches Syndrom in Woche 48 ('20 participants (14%)'), nicht der Outcome (Gesamtcholesterin).
* **yun2024:515** `comparator_group_size`/comparator = 41 — 41 ist die regionale Placebo-Teilgruppe 'North America, n = 41'; die Placebo-Gruppe hat n = 117. Falscher Bezug.

## 5. Was das fuer die 0.7804 conditional bedeutet

Die 38 Zellen sind 7.4% der 511 FP des v2-Laufs und 1.5% seiner 2538 Vorhersagezellen. Die Sensitivitaet ist deshalb klein, aber nicht null. Drei Rechnungen auf denselben TP/FP/FN der Gesamtbilanz (keine Neubewertung, keine Goldaenderung):

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Status quo | 2027 | 511 | 630 | 0.7987 | 0.7629 | 0.7804 |
| 23 legitime Zellen nicht gewertet | 2027 | 488 | 630 | 0.8060 | 0.7629 | 0.7838 |
| 23 Zellen als Gold + TP | 2050 | 488 | 630 | 0.8077 | 0.7649 | 0.7857 |

Die grosszuegigste Variante hebt die conditional-Kennzahl um +0.0054 F1 und +0.0091 Precision. **Die 0.7804 ist damit eine leicht zu strenge, aber keine falsche Zahl.** Sie ist eine untere Grenze der Trennschaerfe gegen dieses Gold, weil das Gold auf einem Teil der Records nur eine halbe Zellmenge traegt und eine vollstaendige Antwort dort zwangslaeufig FP erzeugt.

Drei Einschraenkungen gehoeren dazu:

1. **Der Abstand zur Baseline (0.8152 conditional) erklaert sich daraus nicht.** Selbst mit allen 23 Zellen als TP bleibt v2 unter der Baseline. Die Baseline bewertet nur 545 Records, v2 dagegen 631 — sie hat den Vorteil der kleineren, leichteren Auswahl. Der Vergleich ist ein Abdeckungsvergleich, kein Qualitaetsvergleich.
2. **Die Metrik ist an der Record-Ebene bereits grosszuegig, an der Zellebene nicht.** Records ganz ohne Goldzellen zaehlen ihre Vorhersagezellen nicht als FP (`zellen_ohne_gold`, 43 Zellen). Derselbe Sachverhalt — Gold unvollstaendig — wird eine Ebene tiefer als FP gezaehlt. Das ist eine Definitionsentscheidung, keine Modellleistung.
3. **Die 15 nicht legitimen Zellen sind der eigentliche Befund.** Sie zeigen drei konkrete Fehlerklassen: Prozentwert als Anzahl oder Mittelwert (10 Zellen), IQR als Standardabweichung (2), fremde Kennzahl oder Teilgruppe (3). Das ist die Rechnung fuer eine vollstaendige Acht-Zellen-Antwort und ohne Goldaenderung adressierbar.

## 6. Grenzen der Pruefung

* Die Auswahl der 38 Zellen stammt aus der Heuristik, nicht aus einer Goldentscheidung; die Heuristik prueft `schluessel_ohne_gold` zuerst und ueberdeckt damit andere Merkmale (etwa Skalierung).
* Die Textsuche der Heuristik arbeitet mit Teilstrings und findet bei ganzen Zahlen auch `11` in `115 %`. Fuer alle Zellen wurde deshalb zusaetzlich mit Wortgrenzen geprueft: In 38 von 38 Faellen steht die Zahl als eigene Zahl im Text. Die Fundstelle allein sagt aber nichts ueber die Semantik — genau dafuer gibt es die manuelle Sichtung.
* Die Verdicts sind am Dokumenttext begruendet und im Skript hinterlegt. Wer sie aendert, muss die Begruendung mit aendern; der Bericht druckt sie.
