# Warum der Volltextlauf schlechter abschneidet als die Baseline

Stand 21.11.2026, laufender Lauf `glm_volltext699_20261121`; bei der Messung
waren 217 von 699 Records fertig, 192 davon in beiden Läufen beantwortet.
Grundlage: `zwischenstand_20261121.py`,
`volltext_verlust_20261121.py`, `tabellen_verlust_20261121.py`.

## Kurzfassung

Der Volltextlauf ist nicht deshalb schlechter, weil Volltext schlechter wäre,
sondern weil **mein Konverter die Tabellen weggeworfen hat**. In den
Yun-Artikeln stehen Mittelwerte, Standardabweichungen und
Ereignisanzahlen fast ausschließlich in Tabellen. Diese Tabellen hängen im
JATS-XML nicht im `<body>`, sondern in `<floats-group>` oder `<back>/<sec>`.
Die erste Konverterfassung lief nur durch den `<body>` und gab deshalb bei
**68 von 114** Dokumenten mit Tabellen **keine einzige Tabellenzeile** aus.

Der laufende Lauf prüft damit einen Volltext ohne Tabellen — also genau den
Teil, den die Baseline in ihren Abstract-Dokumenten hatte (111 von 120
Baseline-Dokumenten enthalten einen `table-wrap`-Block). Das Ergebnis
unterschätzt den Volltext systematisch.

## 1. Was überhaupt verloren geht

Auf den 192 Records, die **beide** Läufe beantworten, hat die Baseline 108
Goldzellen richtig, der Volltextlauf nicht. Verteilung nach Feld:

| Feld | verlorene Zellen |
|---|---:|
| `intervention_standard_deviation` | 28 |
| `intervention_mean` | 24 |
| `comparator_standard_deviation` | 23 |
| `comparator_mean` | 19 |
| `intervention_group_size` | 6 |
| `comparator_group_size` | 4 |
| `intervention_events` | 2 |
| `comparator_events` | 2 |

94 der 108 Verluste sind Mittelwerte und Streuungen. Das ist die Signatur
fehlender Tabellen, nicht die eines Modellfehlers.

## 2. Wo die 108 Goldwerte tatsächlich stehen

Gesucht wurde der jeweilige Goldwert als Zeichenkette in vier Quellen. Die
Suche ist eine Untergrenze: anders formatierte Werte (Bereiche, Prozentzeichen,
getrennte Zellen) gelten als nicht gefunden.

| Quelle | Wert gefunden |
|---|---:|
| v1-Markdown (Korpus des laufenden Laufs, nur `body`) | 27 von 108 |
| v2-Markdown (korrigiert, mit `floats-group` und `back`) | 98 von 108 |
| rohes JATS-XML | 98 von 108 |
| Baseline-Dokument (das, was die Baseline gelesen hat) | 97 von 108 |

Kombinationen:

| v1 | v2 | XML | Baseline-Dokument | Zellen | Deutung |
|---|---|---|---|---|---|
| nein | ja | ja | ja | 71 | **reiner Korpusverlust** — der Wert war da, mein Markdown hatte ihn nicht |
| ja | ja | ja | ja | 26 | Wert stand im Prompt, wurde nicht ausgegeben → Modellverhalten |
| nein | nein | nein | nein | 10 | Wert steht in keiner Quelle → Annotation oder Formatproblem |
| ja | ja | ja | nein | 1 | Sonderfall |

71 der 108 Verluste sind also mit einer Konverterkorrektur erklärt, ohne das
Modell anzufassen. 26 bleiben als echte Verhaltensdifferenz, 10 als
Annotationsthema.

Beispiel `yun2024:21` (PMC2972614): Gold `3.76` (Mittelwert Intervention) und
`4.63` (Mittelwert Vergleich). Im XML steht `Posttreatment (mean±SD) |
3.76±1.45 | 4.63±2.1` in einer Tabelle vom Typ `floats-group`. Der v1-Korpus
enthält den Abschnitt „RESULTS", aber keine Tabelle und damit keine der beiden
Zahlen. Der Lauf gab für diesen Record nur die Gruppengrößen 30 und 22 aus —
korrekt gelesen, aber die Zielwerte waren nicht im Prompt.

## 3. Zweiter Faktor: das Budget reicht für Volltexte nicht

17 Records endeten mit `length_ohne_ergebnis` bei 24.000 Tokens. Auf den
betroffenen 14 Records mit Baseline-Antwort kostet das 35 TP. Die Antwort
braucht bei Volltext mehr Reasoning, das Budget ist derselbe Engpass wie in der
Baseline (dort 103 Length-Ausfälle bei 8.000 Tokens).

Dazu: 10 der 98 in v2 gefundenen Werte liegen **hinter** der
45.000-Zeichen-Kappung des Harness. Auch mit korrigiertem Korpus wären sie im
Prompt nicht sichtbar. Zehn Dokumente sind länger als 45.000 Zeichen (maximal
68.372).

## 4. Dritter Faktor: der Zeitpunkt verschwindet aus der Ausgabe

Der Anteil der Vorhersagezellen mit gefülltem `timepoint` liegt in der Baseline
bei 70,5 %, im Volltextlauf bei **0 %**. Präzisierung nach Prüfung des
gerenderten Prompts: der Basis-Prompt dieser Konfiguration **fordert kein
Zeitpunktfeld an** — er verlangt nur inhaltlich „values measured at the end of
the intervention (post-test)“ und enthält das Wort `timepoint` nicht. Die
Baseline hat das Feld also freiwillig gefüllt (1.649 von 2.254 Zellen), der
Volltextlauf nie (0 von 508). Es ist damit kein Hinweis auf undisziplinierte
Ausgabe, sondern ein Verhaltensunterschied zwischen kurzem Abstract und langem
Volltext. Der Zeitpunkt ist nicht Teil des Bewertungsschlüssels, kostet also
keine Punkte. Eine spätere Zeitpunktbindung braucht ohnehin eine der
Varianten, die den Zeitpunkt abfragen (`--last-timepoint`, `--cell-timepoint`,
`--target-fallback`), nicht diesen Basis-Prompt.

## 5. Was das für die Interpretation heißt

- Die Zahl 0,6786 (end_to_end, 208 Records) ist **kein Urteil über Volltext**,
  sondern über einen Volltext ohne Tabellen. Sie ist eine Untergrenze.
- Der einzige belastbare positive Befund bleibt: auf 31 Records, bei denen die
  Baseline gar nichts lieferte, holt der Volltextlauf 61 TP. Auch dieser Wert
  ist mit dem tabellenlosen Korpus erzielt und damit eher zu niedrig.
- Die frühere Aussage „130 der 164 nicht gedruckten Goldwerte stehen auch im
  Volltext nicht" stützt sich auf denselben defekten Korpus und ist damit
  hinfällig. Der neue Abgleich gegen XML und v2 zeigt für die verlorenen Zellen
  eine Abdeckung von 98 von 108.

## 6. Was korrigiert wurde

`baue_volltext_korpus_20261121.py` liest jetzt zusätzlich `<back>` und
`<floats-group>` und schreibt nach `markdown_v2/` sowie
`records/yun699_volltext_v2.jsonl`. Der laufende Lauf und sein Korpus
(`markdown/`, `records/yun699_volltext.jsonl`) bleiben unangetastet, damit die
Messung in sich konsistent bleibt.

Korpus v2: 120 Dokumente, Median 28.761 Zeichen (v1: 27.634), gesamt 3,45 Mio.
Zeichen, 10 über der Kappung.

Verifikation: `PMC2972614.md` enthält in v2 die Zeile
`| Posttreatment (mean±SD) | 3.76±1.45 | ...`, in v1 nicht.

## 7. Grenzen

- Die Suche nach Goldwerten ist eine Zeichenkettenprüfung. Werte in Bereichen
  (`2,6–2,9`), in Abbildungen oder über zwei Zellen verteilt werden nicht
  gefunden; die 10 „nirgends gefunden" sind deshalb nicht automatisch
  Annotationsfehler.
- Der laufende Lauf ist noch nicht fertig; die Zahlen verschieben sich mit
  jedem weiteren Record. Die Verhältnisse (71 Korpusverlust gegenüber 26
  Modellverlust) sind über 45 Dokumente stabil, nicht über alle 120 bewiesen.
- Kein neuer Modelllauf gestartet: das braucht Freigabe und Guthaben.

## 8. Nächster Schritt

Korpus v2 ist gebaut und geprüft, aber noch nicht durch ein Modell gelaufen.
Sinnvoll ist ein Lauf auf **den 192 Records mit Baseline-Antwort** (oder allen
699, falls ohnehin geplant) mit v2, 45.000-Zeichen-Kappung angehoben und
Budget 32.000. Erst dieser Lauf beantwortet die Ausgangsfrage; der laufende
beantwortet sie nicht.
