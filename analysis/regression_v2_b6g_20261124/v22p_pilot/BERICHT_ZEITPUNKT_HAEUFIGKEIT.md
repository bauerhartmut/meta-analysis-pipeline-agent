# Zeitpunkthäufigkeit im Yun-Testkorpus (Experiment 1)

Read-only, keine Modellaufrufe, keine Änderung an Schema, Gold, Scorer oder
Regeln. Alle 450 Records aus `records/yun.jsonl`, 103 Dokumente, 326 mit
mindestens einer XML-Tabelle.

Selbsttest der Klassifikation: 10 Fälle laufen bei jedem Aufruf mit
(`selbsttest_faelle: 10`).

## Ergebnis

| Klasse | Records | Anteil | davon mit Tabelle | davon ohne Tabelle |
| --- | --- | --- | --- | --- |
| `no_timepoint_detected` | 211 | 46,9 % | 87 | **124** |
| `multiple_candidates` | 91 | 20,2 % | 91 | 0 |
| `ambiguous` | 58 | 12,9 % | 58 | 0 |
| `single_candidate` | 50 | 11,1 % | 50 | 0 |
| `baseline_only` | 40 | 8,9 % | 40 | 0 |
| **Summe** | **450** | 100 % | **326** | **124** |

**Die 211 sind keine homogene Gruppe.** 124 Records haben überhaupt keine
Tabelle (keine Tabellenstruktur im Dokument, meist Abstract-only-Quellen) — dort
gibt es für den Hybridpfad nichts zu binden, unabhängig vom Zeitpunkt. Bleiben
87 Records **mit** Tabellen, in denen kein Zeitlabel in Kopf, Gruppe, Zeile oder
kurzer Caption steht; dort könnte der Zeitpunkt im Fließtext genannt sein, was
diese Auswertung nicht erfasst.

Damit ist die belastbare Basis 326 Records mit Tabellenstruktur:

| Klasse (nur Records mit Tabelle) | Records | Anteil an 326 |
| --- | --- | --- |
| `multiple_candidates` | 91 | 27,9 % |
| `no_timepoint_detected` | 87 | 26,7 % |
| `ambiguous` | 58 | 17,8 % |
| `single_candidate` | 50 | 15,3 % |
| `baseline_only` | 40 | 12,3 % |

**129 Records (28,7 %) haben mindestens eine einzelne Tabelle, die selbst nur
einen Post-Zeitpunkt trägt** — auch wenn der Record über alle Tabellen mehrere
Zeitpunkte zeigt. Für eine Bindung an genau diese Tabelle wäre der Zeitpunkt
dann eindeutig; für den Record als Ganzes nicht.

## Herkunft der Zeitlabels

| Fundstelle | Records |
| --- | --- |
| kurze Caption | 166 |
| Zeilenlabel | 124 |
| Kopfkette | 120 |
| Gruppenlabel | 38 |

Mehrfachnennung, weil ein Record Labels an mehreren Stellen tragen kann. Die
Caption ist die häufigste Fundstelle — ein Zeichen dafür, dass Zeitangaben oft
nur im Tabellentitel stehen und nicht in der Tabellenstruktur.

## Die 20 Pilot-B-Anker

| Klasse | Anker | Befund |
| --- | --- | --- |
| `multiple_candidates` | 11 | table2 (Baseline, 1-month, 4-month), table5 (T1, T2) |
| `single_candidate` | 8 | t002 mit genau einem Post-Wert (pre, post) |
| `baseline_only` | 1 | yun2024:203/comparator auf `t001` (Baseline-Charakteristika) |
| `no_timepoint_detected` | 0 | — |
| `ambiguous` | 0 | — |

Die 20 Anker sind damit **nicht** repräsentativ für den Korpus: Sie enthalten
keinen einzigen `no_timepoint_detected`-Fall und überproportional viele
`multiple_candidates` (55 % gegen 20 % im Korpus). Der Pilot B wurde auf
Dokumenten mit reichhaltiger Tabellenstruktur gefahren.

## Entscheidungsvorlage

**Zwingend externe Zielzeitpunktinformation: 189 von 326 Records mit Tabelle
(58,0 %)** — 91 `multiple_candidates` + 58 `ambiguous` + 40 `baseline_only`.
Ohne Annotation ist in diesen Fällen nicht entscheidbar, welcher Wert gemeint
ist, und jede Auswahl aus der Tabelle wäre zirkulär.

**Grundsätzlich ohne Annotation denkbar: 50 Records (15,3 %)** —
`single_candidate` mit genau einem Post-Zeitpunkt. Auch hier gilt die
Einschränkung aus dem Auftrag: Ein einziger Tabellenzeitpunkt ist nur dann der
richtige, wenn die Extraktionsdefinition ihn deckt. Ohne vorher festgelegte
Definition ist das eine **Möglichkeit**, kein Beleg.

**Enthaltung: 87 Records (26,7 %)** — Tabelle vorhanden, aber kein Zeitlabel in
der Struktur. Diese Fälle dürfen nicht automatisch gebunden werden.

**Nicht erreichbar: 124 Records (27,6 %)** — keine Tabelle, damit kein
Hybridpfad.

Damit ist die Antwort auf die Entscheidungsfrage: **Für 58 % der Records mit
Tabellenstruktur ist eine externe Zielzeitpunktinformation zwingend; für 15 %
wäre eine automatische Zuordnung unter einer vorher festgelegten Definition
denkbar, und für 27 % ist die Zeitpunkterkennung selbst der Engpass.**

## Zwei Definitionen, zwei verschiedene Antworten

Die Zahl 58 % gilt für die Frage „welcher Zeitpunkt ist der gesuchte?". Wird
stattdessen definiert „der **letzte** berichtete Post-Zeitpunkt", werden die 91
`multiple_candidates` deterministisch — der Rest bleibt. Diese Definition ist
ohne Annotation durchsetzbar, weil sie nur die Tabelle liest, nicht den Record.
Sie ist aber eine **inhaltliche Festlegung** und muss vor der Auswertung
getroffen werden, nicht nach dem Zahlenwert.

„Endpunkt der Intervention" ist dagegen **nicht** ohne Annotation durchsetzbar:
Wann die Intervention endete, steht nicht in der Tabelle, und die Regel
`v2_timepoint` leitet es aus der Studienbeschreibung ab — genau die Stelle, an
der der Zirkelschluss entsteht.

## Grenzen

1. Zeitlabels werden nur in Kopfketten, Gruppenlabels, Zeilenlabels und kurzen
   Captions (max. 12 Wörter) erkannt. Lange Captions wurden bewusst
   ausgeschlossen, weil sie Sätze mit mehreren Zeitangaben sind; der Zeitpunkt
   kann dort trotzdem stehen.
2. Ein Zeitpunkt im Fließtext wird nicht erfasst; die 87 `no_timepoint_detected`
   mit Tabelle sind deshalb eine Obergrenze für „kein Zeitlabel", nicht ein
   Beweis.
3. Die Klassifikation arbeitet auf der Vereinigung aller Tabellen eines
   Dokuments. Für die Bindung an eine bestimmte Tabelle ist die
   Tabellenklasse im JSON je Tabelle mitgeführt.
4. `single_candidate` belegt nicht den gesuchten Zeitpunkt — die
   Extraktionsdefinition fehlt und wurde hier nicht erfunden.
5. Read-only, keine Predictions, keine gesperrten Records berührt.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_14_zeitpunkt_haeufigkeit.py
```

Artefakt: `v22p_14_zeitpunkt_haeufigkeit.json`, SHA-256 in der Ausgabe.
