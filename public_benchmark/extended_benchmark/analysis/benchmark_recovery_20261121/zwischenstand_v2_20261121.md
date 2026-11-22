# Zwischenstand v2-Volltextlauf

> **Endstand: 699/699, abgeschlossen am 22.11.2026.** Die belastbaren Zahlen
> stehen in `gesamtbilanz_v2_20261121.md`: v2 erreicht End-to-End **0,7574**
> gegen 0,7389 der Baseline (+0,0185), conditional **0,7862** gegen 0,8152
> (−0,0290). Auf den 20 Referenz-Records steht v2 in der alten Logik bei
> 0,8714 (Baseline 0,7907, historischer Lauf 0,8369). Die Datei unten bleibt
> als Verlaufsprotokoll der Zwischenstände stehen.

> **Nachtrag bei 656 von 699 Records (93,8 %) — die Lage hat sich gedreht.**
> End-to-End liegt v2 nur noch mit +0,0188 vorn (0,7704 gegen 0,7516),
> **conditional liegt v2 jetzt zurück** (0,7988 gegen 0,8265, −0,0277).
> Auf gemeinsam beantworteten Records ist es ein Gleichstand (+5 TP bei
> 2.122 Goldzellen), aber v2 setzt 96 FP mehr. Der gesamte Vorsprung stammt
> aus 81 Records, die die Baseline nicht beantwortet hat (+171 TP), dem stehen
> 20 neue v2-Ausfälle mit 44 verlorenen Baseline-TP gegenüber.
> Die Zahlen unten (156 Records) sind damit überholt und nur noch als Verlauf
> zu lesen. Fortsetzungsbefehl: `v2_pause_20261121.md`.

> **Nachtrag bei 194 Records:** conditional ist der Vorsprung verschwunden
> (0,8060 gegen 0,8056), end_to_end bleibt +0,064 (0,7634 gegen 0,6996). Der
> Gewinn liegt also in der Abdeckung, nicht in der Genauigkeit pro Record.
> Aktuelle Zahlen und Fortsetzungsbefehl: `v2_pause_20261121.md`.

Stand 21.11.2026, 156 von 699 Records abgeschlossen (22,3 %) zum Zeitpunkt der
Messung. Alle Zahlen sind vorläufig: gemessen wird nur auf den fertigen
Records, und Baseline wie Vorlauf werden auf **genau derselben Teilmenge** neu
bewertet. Reproduktion: `zwischenstand_v2_20261121.py` → `zwischenstand_v2_20261121.json`.

## 1. Laufstatus

| Größe | Wert |
|---|---|
| fertig | 156 / 699 (22,3 %) |
| `ok` | 142 |
| `length_ohne_ergebnis` | 14 (9,0 %) |
| Zellen | 508 |
| Ausgabe-Tokens | 807.038 |
| Rate | 7,18 Records/min |
| ETA | ~76 Minuten |

## 2. Kernergebnis: v2 liegt erstmals über der Baseline

| Umfang | Lauf | TP | FP | FN | P | R | F1 |
|---|---|---:|---:|---:|---|---|---|
| end_to_end | **v2** | 439 | 63 | 161 | 0,8745 | 0,7317 | **0,7967** |
| end_to_end | Baseline, gleiche Records | 391 | 65 | 209 | 0,8575 | 0,6517 | 0,7405 |
| end_to_end | v1-Vorlauf | 369 | 61 | 231 | 0,8581 | 0,6150 | 0,7165 |
| conditional | **v2** | 439 | 63 | 99 | 0,8745 | 0,8160 | **0,8442** |
| conditional | Baseline, gleiche Records | 391 | 65 | 92 | 0,8575 | 0,8095 | 0,8328 |
| conditional | v1-Vorlauf | 369 | 61 | 154 | 0,8581 | 0,7055 | 0,7744 |

Der Gewinn ist fast vollständig Recall (+0,080 gegen die Baseline), die
Precision steigt leicht mit (+0,017) und die FP sinken von 65 auf 63. Das ist
der Unterschied zu v1: dort war der Recall schlechter und die Precision
unverändert.

## 3. Woher der Gewinn kommt

Zerlegung gegen die Baseline auf denselben 156 Records (TP-Differenz +48):

| Topf | Records | Goldzellen | TP v2 | TP Baseline | Beitrag |
|---|---:|---:|---:|---:|---:|
| Beide antworten | 116 | 457 | 390 | 379 | +11 |
| Baseline ohne Antwort | 22 | 81 | 49 | 0 | +49 |
| Neue Ausfälle v2 | 8 | 26 | 0 | 12 | −12 |
| Beide ohne Antwort | 10 | 36 | 0 | 0 | 0 |

Zwei Aussagen:

1. **Der größte Teil des Gewinns entsteht dort, wo die Baseline nichts
   lieferte** (+49 TP auf 22 Records). Der vollständige Text mit Tabellen macht
   Records lösbar, die mit Abstract allein nicht bearbeitbar waren.
2. **Auf gemeinsam beantworteten Records ist der Zugewinn klein** (+11 TP auf
   116 Records, 457 Goldzellen). Der Volltext hilft also vor allem bei der
   Abdeckung, weniger bei der Genauigkeit pro Record.

Einzelzellen gegen die Baseline: **62 gewonnen, 14 verloren.** Nach Feld:

| Feld | gewonnen | verloren |
|---|---:|---:|
| `comparator_group_size` | 24 | 7 |
| `intervention_group_size` | 22 | 6 |
| `intervention_mean` | 5 | 0 |
| `comparator_mean` | 5 | 1 |
| `intervention_events` | 2 | 0 |
| `comparator_events` | 2 | 0 |
| `intervention_standard_deviation` | 1 | 0 |
| `comparator_standard_deviation` | 1 | 0 |

46 der 62 Gewinne sind Gruppengrößen. Das ist plausibel: Gruppengrößen stehen im
Volltext an mehreren Stellen (Methods, Tabellenkopf, Flussdiagramm-Text) und
fehlen im Abstract häufig ganz. Die 14 Verluste konzentrieren sich auf
dieselben Felder — bei Gruppengrößen ist also noch Bindung, nicht Abdeckung das
Problem.

## 4. Kosten und Zellprofil

| Lauf | Zellen/Record | Anteil mit `timepoint` | Tokens/Record | Zeichen/Record |
|---|---:|---:|---:|---:|
| v2 | 3,26 | 0,0 % | 5.173 | 244 |
| v1-Vorlauf | 2,81 | 0,0 % | 4.401 | 210 |
| Baseline | 2,96 | 60,2 % | 2.648 | 278 |

Der Lauf kostet knapp **das Doppelte an Ausgabe-Tokens** je Record wie die
Baseline (5.173 gegen 2.648). Ein Teil davon ist Reasoning über den längeren
Text, ein Teil das höhere Budget.

## 5. Zeitpunktfeld: Ursache geklärt

Der Anteil der Zellen mit gefülltem `timepoint` ist in v1 und v2 exakt 0 %, in
der Baseline 60,2 %. Geprüft am gerenderten Prompt:

- Der Basis-Prompt dieser Konfiguration (`v2_timepoint_cb`) enthält das Wort
  `timepoint` **nicht**: `'timepoint' in prompt → False`. Er verlangt
  inhaltlich „values measured at the end of the intervention (post-test)“,
  aber kein Feld in der Antwort.
- Die Baseline hat das Feld freiwillig gefüllt: 1.649 von 2.254 Zellen. Im
  Volltextlauf: 0 von 508.
- Ein Zeitpunkt ist damit **keine Voraussetzung** für eine spätere Bindung. Die
  Varianten, die ihn abfragen und berichten, existieren getrennt:
  `--last-timepoint` (v4), `--target-timepoint` (v5), `--target-fallback` (v6),
  `--cell-timepoint` (v7/v8). Keine davon war in v1 oder v2 aktiv.

Konsequenz: v2 sammelt keine Zeitpunktbelege. Wer eine Zeitpunktbindung will,
muss einen Lauf mit einer dieser Varianten fahren — der Korpus ist dafür jetzt
in Ordnung, weil die Tabellen samt Zeitpunktzeilen („Posttreatment“,
„Week 24“ …) im Prompt stehen.

## 6. Grenzen dieser Zwischenzahlen

- **Stichprobe nach Record-ID, nicht zufällig.** Die 156 Records sind
  `yun2024:1` bis etwa `yun2024:160` und decken rund 27 der 120 Artikel ab.
  Wenn diese Artikel systematisch anders sind (mehr Tabellen, klarere Arme),
  verschiebt sich das Endergebnis. Der Abstand von +0,056 F1 ist groß genug,
  um nicht reines Rauschen zu sein, aber die Endzahl ist offen.
- **14 Length-Ausfälle kosten 12 TP.** Sie sind im `end_to_end`-Bild als
  fehlende Zellen enthalten; mehr Budget würde sie teilweise retten.
- **Drei Änderungen gleichzeitig** (Korpus, Prompt-Grenze, Budget). Die
  Zerlegung zeigt, dass der Gewinn nicht aus dem Budget allein kommen kann
  (v1 hatte dasselbe Modell und denselben Prompt, nur ohne Tabellen).
- Die Baseline-Zahlen auf derselben Teilmenge weichen von ihren
  Gesamtzahlen ab (0,7405 gegen 0,7389 über 699), die Teilmenge ist also
  leicht günstiger für die Baseline — der Vergleich ist trotzdem fair, weil
  beide auf denselben Records gemessen werden.

## 7. Nächster Schritt

Lauf zu Ende laufen lassen (rund 76 Minuten), dann `bewerte` über alle 699
sowie die 20 Referenz- und 103 P5-Records. Wenn der Abstand hält, ist der
nächste Hebel die Bindung der 14 verlorenen und 46 gewonnenen Gruppengrößen —
dieselbe Tabellenzeile, nur Arm und Population müssen sauber zugeordnet werden.
