# Regression Teil 2 – V2 gegen B6g auf Dev 379 (offline, Seed 20261124)

Skript: `analysis/regression_v2_b6g_20261124/teil2/teil2_auswertung.py`.
Quellen wie Teil 1 plus `fehlermatrix.jsonl`, Volltext-Markdown und Code-Stellen.
Keine Modellaufrufe, kein Netz, keine Änderung an bestehenden Dateien.

## 1. Je Feld auf Dev 379 (TP/FP/FN, B6-Ausgaben)

Datei: `feldtabelle_dev379.csv`. Scorer-Regel wie Teil 1.

| Feld | Gold | V2 TP/FP/FN | B6 TP/FP/FN | B6-Ausgaben |
|---|---:|---|---|---:|
| intervention_group_size | 364 | 281/47/83 | 58/20/306 | 78 |
| comparator_group_size | 364 | 284/41/80 | 74/21/290 | 95 |
| intervention_events | 71 | 47/14/24 | 1/6/70 | 7 |
| comparator_events | 71 | 47/16/24 | 1/2/70 | 3 |
| intervention_mean | 163 | 119/54/44 | 3/23/160 | 26 |
| comparator_mean | 164 | 110/56/54 | 4/25/160 | 29 |
| intervention_standard_deviation | 137 | 102/18/35 | 3/13/134 | 16 |
| comparator_standard_deviation | 137 | 96/22/41 | 3/16/134 | 19 |

Der Recall-Unterschied liegt in allen Feldern vor, am größten absolut bei
`group_size` (V2 565 von 728, B6 132 von 728) und relativ bei Mean/SD/Events
(B6 je 1–4 TP). Hinweis: V2-FP summieren sich je Feld auf 268, der Scorer
weist 261 aus; die Differenz 7 entspricht `zellen_ohne_gold` aus `metriken.json`.

## 2. group_size-Trace (15 Zellen, Seed 20261124, 14 Dokumente)

Datei: `groupsize_trace_15.csv`. Auswahl per `random.Random(20261124).sample`,
erster Wurf gültig (14 Dokumente, Minimum 5 erfüllt).
Je Zeile: Goldwert, V2-Wert (leer wenn kein Treffer), B6-Status und -Wert,
Kandidatenliste aus `fehlermatrix.jsonl` (Wert und Fundstelle, bis 8),
Textauszug aus dem Volltext-Markdown (erste Fundstelle des Goldwerts,
300 Zeichen Fenster, Leerzeichen normiert).

Goldwert unter den Kandidaten: 15 von 15 ja.
Das heißt: In dieser Stichprobe scheitert B6 bei group_size nicht am Fehlen
des Wertes, sondern an Bindung und Entscheidung (Status z. B. `conflicting`
oder `not_found`, Beispiel `yun2024:254` B6 398,0 gegen Gold 394,0).
Methode der Auszüge ist grob (erste Fundstelle), daher nur als Fundstellenhinweis.

## 3. Outcome-Typ

54 von 273 B6-resolved-Zellen liegen in Feldern, für die der Record keine
Goldzelle hat; alle 54 sind FP, also 54 von 126 FP.
Nach Feld: `intervention_mean` 14, `comparator_mean` 14,
`comparator_standard_deviation` 11, `intervention_standard_deviation` 9,
`comparator_group_size` 4, `intervention_group_size` 2.
Steuerung in harness_v4: `outcome_type` wird in
`research_agent/harness_v4/semantics/binder.py:100` gelesen.
Belegt sind nur zwei Ereignisse-Regeln: `n (%)` als Ereignis nur bei
`binary` (Zeile 314), Zaehler nur bei binaerem Endpunkt (Zeile 462–464).
Eine Steuerung, die Mean/SD für Records mit binärem Endpunkt unterdrückt,
wurde nicht gefunden (gesucht nach `outcome_type` in harness_v4, 3 Treffer).

## 4. Nur-B6 auf Dev 379

Goldzellen, die B6 trifft und V2 nicht: 9 (Datei `nur_b6_dev379.csv`).
Umgekehrt (V2 trifft, B6 nicht): 948. Beide: 138. Keine: 376.
Auf dem 40er-Slice war nur-B6 0; auf Dev 379 ist es 9.

## 5. Gold-Struktur

Records je Dokument (67 Dokumente, 379 Records): Minimum 1, Maximum 29,
Median 5, Mittel 5,66.
Top-11 nach Gold (Dokument, Records, Gold): PMC3475525 24/144,
PMC5459456 16/92, PMC115849 29/62, PMC3654355 10/60, PMC3169777 15/58,
PMC2972614 10/54, PMC4215531 9/46, PMC5777419 8/40, PMC4319071 6/36,
PMC5874317 6/36, PMC5154016 6/36.
Identische group_size-Goldwerte im selben Dokument (Definition: Records, die
mindestens einen group_size-Goldwert mit einem anderen Record desselben
Dokuments teilen): 57 Dokumente, 349 Records.

## 6. FN-Rest (502 gemessen, 505 erwartet)

Erwartung 1324 minus 819 gleich 505; gemessen 502, weil die Ursachen-Datei
822 statt 819 Zellen mit Ursache enthält (Differenz 3, siehe
`teil2_metriken.json`-Quellen; `goldstatistik_nicht_erkannt` 160 statt 158,
`semantik_ohne_hypothese` 364 statt 363).
Datei: `fn_rest_klassifikation.csv` (502 Zeilen).
Verteilung nach `fehlermatrix.jsonl`: `konflikt` 340, `fehlender_kandidat`
136, `falscher_zeitpunkt` 18, `falscher_wert` 7, `falscher_endpunkt` 1.
Davon trifft V2 366 Zellen.

## 7. V2-Fehler

FN nach Feld (Summe 385): `intervention_group_size` 83,
`comparator_group_size` 80, `comparator_mean` 54, `intervention_mean` 44,
`comparator_standard_deviation` 41, `intervention_standard_deviation` 35,
`intervention_events` und `comparator_events` je 24.
FP nach Feld (Summe je Feld 268, Scorer-FP 261, Differenz siehe Abschnitt 1):
`comparator_mean` 56, `intervention_mean` 54, `intervention_group_size` 47,
`comparator_group_size` 41, `comparator_standard_deviation` 22,
`intervention_standard_deviation` 18, `comparator_events` 16,
`intervention_events` 14.
Evidenzbeleg im V4-Dokumentmodell je V2-FP: nicht ableitbar
(kein vollständiger Belegabgleich in gespeicherten Artefakten;
`phase1/dokumentmodell.json` ist nur ein Struktur-Audit mit 120 Dokumenten
ohne Kandidatenwerte).

## Nicht prüfbar

- Kandidatenlisten über die gespeicherten Stichproben und `fehlermatrix`-Einträge hinaus.
- Textauszüge über die erste Fundstelle hinaus (Kontext kann falsch sein).
- V2-FP-Belege im V4-Dokumentmodell.
- 3-Zellen-Differenz zwischen dokumentierten 819 und gezählten 822 Ursachen.
