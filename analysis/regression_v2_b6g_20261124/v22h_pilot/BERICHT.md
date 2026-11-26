# V2.2-H: Pilot-Listen und Kostenschätzung

Stand: 2026-11-26. Nur lesend, kein Modellaufruf. Skript `v22h_pilot.py`,
Rohdaten `v22h_pilot.json`. Basis: `v22g_explizit.json` (Klassen A/B),
`predictions_nachzug_20261122.jsonl` (V2), Records `yun699_volltext_v2.jsonl`,
Dev-Set aus `phaseB_b6g_dev379/resolution.json`.

**Auswahlregel (a, b, c):** Pool nach `record_id` sortiert; ein Record wird nur
genommen, wenn sein Dokument noch weniger als 2 Einträge hat; die Liste füllt
sich in Sortierreihenfolge (bei b und c mit Schrittweite `pool // 12`, danach
ein Nachlauf mit Schrittweite 1). Dokumentlimit gilt immer.

## a) Kandidaten Dev (group_size-FN Klasse A oder B)

Pool: 24 Records; 12 ausgewählt, 8 Dokumente.

| Record | Dokument | Klasse(n) | Arme | Gold-Zellen | Text-Chars | V2 finish | V2 chars |
|---|---|---|---|---|---|---|---|
| yun2024:63 | PMC3309311 | A,B | beide | 4 | 15807 | length | 0 |
| yun2024:130 | PMC4493951 | A | beide | 4 | 21830 | length | 0 |
| yun2024:304 | PMC4357072 | B | beide | 4 | 18592 | length | 0 |
| yun2024:325 | PMC5559992 | B | comparator | 2 | 10963 | stop | 84 |
| yun2024:326 | PMC5559992 | B | comparator | 2 | 10963 | stop | 84 |
| yun2024:402 | PMC5781260 | A | beide | 2 | 33506 | stop | 13 |
| yun2024:404 | PMC5781260 | A | beide | 2 | 33506 | stop | 13 |
| yun2024:487 | PMC3786549 | A | beide | 6 | 31597 | stop | 313 |
| yun2024:489 | PMC3786549 | A | beide | 6 | 31597 | stop | 313 |
| yun2024:525 | PMC5325897 | B | beide | 6 | 17928 | length | 0 |
| yun2024:556 | PMC3136370 | B | beide | 6 | 21688 | length | 0 |
| yun2024:557 | PMC3136370 | B | beide | 6 | 21688 | length | 0 |

## b) K1 Dev (group_size-TP in V2)

Pool: 293 Records mit group_size-TP, davon 291 nach Ausschluss der Kandidaten und
der 14 Fallback-Records; Schrittweite 24, 12 ausgewählt, 12 verschiedene
Dokumente.

| Record | Dokument | Gold-Zellen | Text-Chars | V2 finish | V2 chars |
|---|---|---|---|---|---|
| yun2024:61 | PMC3309311 | 4 | 15807 | length | 310 |
| yun2024:100 | PMC4183415 | 6 | 37528 | stop | 455 |
| yun2024:145 | PMC4880652 | 2 | 14688 | stop | 155 |
| yun2024:260 | PMC5771543 | 4 | 45483 | stop | 292 |
| yun2024:287 | PMC4215531 | 2 | 47716 | stop | 155 |
| yun2024:337 | PMC5655920 | 2 | 32709 | stop | 158 |
| yun2024:384 | PMC2974815 | 2 | 30359 | stop | 289 |
| yun2024:417 | PMC3475525 | 6 | 28506 | stop | 451 |
| yun2024:463 | PMC5726464 | 2 | 18911 | stop | 155 |
| yun2024:545 | PMC3263860 | 6 | 22987 | stop | 453 |
| yun2024:589 | PMC115849 | 2 | 29181 | stop | 157 |
| yun2024:682 | PMC5777419 | 6 | 30720 | stop | 451 |

## c) K2 Dev (Gold ohne group_size)

Pool: **15 Records** in **6 Dokumenten**; davon haben **10 Records** in V2 eine
group_size-FP („Feld nicht gefragt"). Auswahl: 11 Records (Dokumentlimit 2
greift, 15 Records auf 6 Dokumente ergeben maximal 12, hier 11 durch die
Verteilung 2/2/2/2/2/1).

| Record | Dokument | Gold-Zellen | Text-Chars | V2 finish | V2 chars |
|---|---|---|---|---|---|
| yun2024:1 | PMC57750 | 0 | 28464 | stop | 13 |
| yun2024:2 | PMC57750 | 0 | 28464 | stop | 147 |
| yun2024:17 | PMC2681019 | 0 | 8504 | stop | 155 |
| yun2024:18 | PMC2681019 | 0 | 8504 | stop | 81 |
| yun2024:71 | PMC3321528 | 4 | 24893 | stop | 308 |
| yun2024:468 | PMC5515881 | 4 | 36508 | stop | 455 |
| yun2024:469 | PMC5515881 | 4 | 36508 | stop | 455 |
| yun2024:514 | PMC4033571 | 2 | 41885 | stop | 149 |
| yun2024:515 | PMC4033571 | 2 | 41885 | stop | 219 |
| yun2024:635 | PMC5777645 | 4 | 32804 | stop | 454 |
| yun2024:636 | PMC5777645 | 4 | 32804 | stop | 455 |

## d) Kostenschätzung (Schätzung, keine Messung)

Aus den gespeicherten V2-Zeilen: `completion_tokens` je Record. **Prompt-Zeichen
sind in den V2-Zeilen nicht gespeichert**; die Spalte `text_chars` kommt aus den
Records (Dokumentlänge, nicht der tatsächliche Prompt) und ist nur eine
Obergrenzen-Näherung.

| Gruppe | Records | completion_tokens Summe | Ø je Record | text_chars Summe | Ø |
|---|---|---|---|---|---|
| Kandidaten | 12 | 197.255 | 16.437,9 | 269.665 | 22.472 |
| K1 | 12 | 27.616 | 2.301,3 | 354.595 | 29.550 |
| K2 | 11 | 64.376 | 5.852,4 | 321.223 | 29.202 |
| Summe der Listen | 35 | 289.247 | 8.264,2 | 945.483 | 27.014 |

Hochrechnung für 72 Aufrufe, Annahme **3 Listen à 12 Records, zweimal gelaufen**
(72 = 2 × 36): 2 × 289.247 ≈ **578.500 completion_tokens**, 2 × 945.483 ≈
**1,89 Mio Zeichen** Dokumenttext.

Alternative Annahme (24 Aufrufe je Gruppe, also Dev + ein disjunkter Zwilling):
24 × 16.437,9 + 24 × 2.301,3 + 24 × 5.852,4 ≈ **590.200 completion_tokens**.

Warnung zur Schätzung: die Kandidaten-Summe ist von sechs V2-Length-Abbrüchen
dominiert (je 32.000 completion_tokens, 192.000 der 197.255). Ohne diese sechs
liegt der Schnitt bei (197.255 − 192.000) / 6 ≈ **876 Tokens** je Record. Die
Hochrechnung mit 16.438 je Record überschätzt einen Lauf ohne Length-Abbrüche
deutlich.

## e) Length-/Leer-Treffer in den Listen

| Liste | finish_reason length | leere Antwort (content_chars 0) | betroffen |
|---|---|---|---|
| Kandidaten | 6 (63, 130, 304, 525, 556, 557) | 6 (dieselben) | 6 von 12 |
| K1 | 1 (yun2024:61) | 0 | 1 von 12 |
| K2 | 0 | 0 | 0 von 11 |

`yun2024:61` ist ein Sonderfall: `finish_reason length`, aber 310 Zeichen
Content, also ein teilweise ausgeliefertes JSON.

**Vorschlag (nicht umgesetzt):** die sechs Kandidaten mit Length-Abbruch aus der
Kandidatenliste nehmen — sie sind mit dem V2.2-C-Fallback bereits gemessen, und
ein erneuter Aufruf ohne `reasoning_effort` würde voraussichtlich wieder
abbrechen. Damit blieben 6 Kandidaten (325, 326, 402, 404, 487, 489). Für K1
gilt dasselbe für `yun2024:61`; für K2 ist kein Ausschluss nötig.

## Nicht geprüft / Grenzen

- Prompt-Zeichen und Prompt-Tokens sind in den V2-Zeilen nicht gespeichert; die
  Kostenschätzung nutzt Dokumentlänge als Näherung, nicht den echten Prompt.
- Die 72er-Hochrechnung ist eine Annahme (siehe oben), keine gemessene Größe.
- Ob die Kandidaten unter `reasoning_effort low` (V2.2-C) statt V2-Parametern
  laufen sollen, ist nicht festgelegt.
- K2-Records mit Gold-Zellen 0 (`yun2024:1`, `2`, `17`, `18`) haben kein
  numerisches Gold; eine group_size-FP ist dort nicht messbar, nur zählbar.
- Die Dokumentverteilung der Pools (z. B. 16 von 46 A/B-Records aus PMC5459456)
  ist in (a) durch das 2er-Limit entschärft, in (b)/(c) nicht gewichtet.
