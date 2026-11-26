# Validierbarkeit der Dev-Zielzeitpunkte gegen die Goldwerte (Experiment 1B)

Read-only, keine Modellaufrufe, keine Annotationen, keine Änderung an Gold,
Scorer, Schema oder Regeln. Basis: 43 Dev-Records aus `yun_dev.jsonl`
(38 mit Goldzellen, 170 Zellen). Die vier Test-Records mit manueller
Annotation (yun2024:150/168/325/328) bleiben ausgeschlossen; sie stehen nicht
in der Dev-Datei.

Wertvergleich exakt nach Scorer-Logik: `zahl()` und `TOLERANZ = 1e-6`,
importiert aus `metriken_20261121`, nicht nachgebaut. Target-Abgleich bewusst
streng (Gleichheit oder Teilstring nach Normalisierung, keine Synonyme,
keine Gruppen): „Pre-test" passt nicht zu „baseline". Jede Fundstelle trägt
Tabellen-ID, Zeile, Spalte, Bereich (header/daten), Zelltext, Spalten- und
Zeilenlabel. `exact_unique` heißt „eindeutig auffindbar", nicht
„semantisch korrekt".

Selbsttest: 19 Fälle laufen bei jedem Aufruf mit.

## Ergebnis auf Zellebene (148 vergleichbare Zellen)

| Klasse | Zellen | Anteil |
| --- | --- | --- |
| `exact_unique` | 45 | 30,4 % |
| `not_found` | 76 | 51,4 % |
| `other_timepoint` | 20 | 13,5 % |
| `multiple_timepoints` | 5 | 3,4 % |
| `exact_multiple` | 2 | 1,4 % |
| `not_comparable` | 22 von 170 | 12 keine Tabelle, 10 ohne Zielzeitpunkt |

## Die vier Kennzahlen

1. **Anteil `exact_unique` an vergleichbaren Fällen: 30,4 %** (45 von 148).
2. **Fälle mit mehreren passenden Zellen: 4,7 %** (7 von 148:
   2 `exact_multiple`, 5 `multiple_timepoints`).
3. **Goldwert ausschließlich an anderem Zeitpunkt: 13,5 %** (20 von 148).
4. **Ohne ausreichende Evidenz nicht bewertbar: 12,9 %** (22 von 170:
   12 ohne Tabelle, 10 mit „not stated"-Target).

## Intervention gegen Comparator

| Arm | Zellen | `exact_unique` | `not_found` | `other_timepoint` | mehrfach |
| --- | --- | --- | --- | --- | --- |
| Intervention | 76 | 23 | 38 | 11 | 3 |
| Comparator | 76 | 22 | 38 | 10 | 4 |

Keine Asymmetrie. Der Engpass liegt nicht auf einer Armseite.

## Ergebnis nach Feldtyp

| Feldtyp | vergleichbar | `exact_unique` | `not_found` | Bemerkung |
| --- | --- | --- | --- | --- |
| `group_size` | 60 | 1 | 58 | Gruppengrößen stehen fast nie in Tabellen |
| `mean` | 38 | 22 | 6 | trägt die Eindeutigkeit |
| `standard_deviation` | 36 | 18 | 4 | trägt die Eindeutigkeit |
| `events` | 14 | 4 | 8 | Ereigniszahlen oft nur im Fließtext |

Die `exact_unique`-Funde konzentrieren sich auf drei Dokumente: PMC5498715
(36, Post-test), PMC3751573 (5, T1), PMC5244530 (4, 12-months/Total).
Dort funktioniert die Annotation. Überall sonst scheitert sie an fehlenden
Tabellenwerten, nicht an der Zeitpunktwahl.

## Beispiele

**Mehrfachtreffer trotz korrektem Zeitpunkt (Szenario B).**
yun2024:226, `comparator_standard_deviation` 3.53, Target Post-test: Der Wert
steht unter „Mean±SD of Post-test" (26.53±3.53) **und** unter „Follow up after
4 months" (26.59±3.53). Selbst mit perfektem Zeitpunkt bleibt die Zuordnung
mehrdeutig — genau der yun2024:110-Fall.

**Gleiche SD in beiden Armen.** yun2024:227, SD 2.34: „5.28±2.34 (5.75±2.34)"
enthält Interventions- und Kontroll-SD in einer Zelle. Zwei verschiedene
Goldzellen matchen dieselbe Zelle (`exact_multiple`). Kein Goldfehler, sondern
eine Auflösungsgrenze der reinen Wertsuche.

**Gleicher Wert zu mehreren Zeitpunkten.** yun2024:190, `comparator_events`
51, Target 12 months: 51 steht unter „3 months follow-up" und unter
„12 months follow-up". yun2024:191, `comparator_events` 64, Target
„Total 0-12 months": 64 steht ohne Zeitbezug, unter 3 months und unter Total.

**Goldwert steht woanders.** yun2024:228/230 (Target Post-test): Die Werte
13.21 und 35.53 stehen ausschließlich unter „Follow up after 4 months", nicht
unter Post-test. Entweder ist die Annotation falsch oder der Goldwert stammt
aus der falschen Spalte — beides lässt sich aus der Tabelle allein nicht
entscheiden.

**Gruppengrößen sind zeitlos.** yun2024:88, `intervention_group_size` 19:
n=19 steht in drei Headern ohne Zeitbezug und einmal unter T1
(`multiple_timepoints`). Gruppengrößen lassen sich grundsätzlich nicht über
den Zeitpunkt binden.

## Der Caption-Befund

Von 42 Zellen mit Funden ohne jeden Zeitbezug tragen 30 Tabellen eine Caption
mit Zeitangabe. Dort steht die Zeitinformation im Tabellentitel, nicht in der
Struktur — die Zelle ist aus Kopf, Zeile und Gruppe nicht datierbar. Das ist
ein strukturelles Defizit der Tabellen, kein Annotationsproblem.

## Ergebnis auf Recordebene

| Klasse | Records |
| --- | --- |
| vollständig eindeutig (alle Zellen `exact_unique`) | **0 von 38** |
| Ergebniszellen eindeutig (mean/sd/events `exact_unique`, group_size fehlt) | **9 von 38** |
| nicht eindeutig | 38 von 38 |
| ohne Goldzellen | 5 |

Kein einziger Record ist vollständig rekonstruierbar. Die 9 Records mit
eindeutigen Ergebniszellen (yun2024:88, 192, 224, 225, 229, 234, 236–238)
sind die belastbare Teilmenge: Dort stehen alle Mittelwerte und
Streuungen eindeutig am annotierten Zeitpunkt; was fehlt, sind fast
ausschließlich die Gruppengrößen.

## Entscheidungsvorlage

Der Befund liegt zwischen B und C, mit dem Schwerpunkt auf B:

- **Szenario A scheidet aus.** 30 % eindeutige Zellen und 0 vollständig
  eindeutige Records tragen keine Ausweitung der Annotation auf 189 Records.
- **Szenario B ist belegt.** Selbst bei korrektem Zeitpunkt bleiben Werte
  mehrdeutig (gleicher Wert zu mehreren Zeitpunkten, gleiche SD in beiden
  Armen, zeitlose Gruppengrößen). Der Zeitpunkt allein reicht nicht; es braucht
  zusätzlich die konkrete Zellposition als Evidenz.
- **Szenario C gilt für eine Teilmenge.** 58 Gruppengrößen stehen in keiner
  Tabelle, 12 Zellen haben keine Tabelle, Ereigniszahlen stehen oft nur im
  Fließtext. Für diese Felder gibt es nichts zu binden.

**Empfehlung:** Keine Annotation ausweiten. Stattdessen die 9 Records mit
eindeutigen Ergebniszellen als feste Pilotmenge für den selektiven Hybrid
(Experiment 3) verwenden — dort ist die Frage „welche Zelle" beantwortbar,
und die Architekturidee „V2 plus validierte Lücken" lässt sich erstmals
mit messbarem F1-Gewinn bei kontrollierter Precision prüfen. Für alles
andere gilt Enthaltung, bis die Goldreferenz Zellpositionen trägt.

## Grenzen

1. Nur XML-Tabellen werden durchsucht; Werte im Fließtext oder in
   Markdown-Tabellen ohne XML-Volltext zählen als `not_found` bzw.
   `keine_tabelle`. Das ist eine Obergrenze für „nicht auffindbar".
2. Der Target-Abgleich ist bewusst streng; weiche Treffer („Pre-test" gegen
   „baseline") werden als Nicht-Match dokumentiert statt weggemessen.
3. Prozentzeichen werden als Flag mitgeführt, nicht als Ausschluss.
4. `exact_unique` belegt Auffindbarkeit, keine semantische Korrektheit.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_15_gold_validierung.py
```

Artefakt: `v22p_15_gold_validierung.json`, SHA-256 in der Ausgabe.
