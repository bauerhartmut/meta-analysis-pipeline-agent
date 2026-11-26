# Experiment 12A: SE→SD-Audit (read-only)

Stand: 26.11.2026 · Dev379 · kein Modellaufruf, kein Netz, keine Änderung an V2, Pass 2B, Gold, Matching, Scoring oder Extraktionspfad

## Auftrag und Abgrenzung

Experiment 11 hat elf Zellen als `streuung_nur_als_se` eingeordnet und damit als einzigen konkreten Ansatzpunkt für einen neuen Extraktionsbaustein benannt. Dieses Audit prüft für jede dieser elf Zellen, ob `SD = SE · √n` fachlich zulässig ist. Die Klassifikation stützt sich ausschließlich auf die Originalquelle (JATS-XML: Tabellenkopf, Fußnote, Methoden, Fließtext). Goldwerte dienen weder der Auswahl noch der Ableitung noch der Validierung.

## Befund in einem Satz

Alle **11 Zellen** stammen aus **einem** Dokument (PMC4319071) und **einer** Studientabelle, deren Streuungsangabe der Standardfehler eines geschätzten marginalen Mittels aus einem linearen Mischmodell ist; die Umrechnung ist dort **nicht** zulässig — `valid` 0, `ambiguous` 0, `invalid` 11. Eindeutig und automatisierbar wären **0** Zellen.

Damit trägt der in Experiment 11 verbliebene Ansatzpunkt nicht. Der SE→SD-Zweig ist keine Extraktionslücke, sondern eine Konstruktionseigenschaft der Goldwerte.

## Was die Quelle tatsächlich druckt

Das Dokument ist eine RCT mit drei Gruppen (Control, Basic, Plus) und vier kontinuierlichen Endpunkten zu drei Zeitpunkten. Die betroffenen Werte stehen in Tabelle 2 (Gesamtstichprobe) bzw. Tabelle 4 (Risikogruppen), Spaltenkopf **`Mean (SE)`**.

- Tabellenunterschrift Tabelle 2: „Estimated marginal means at baseline and 1- and 4-month follow-ups … for the total sample (N=1349)“.
- Fußnote beider Tabellen: „a Based on linear mixed model including place of residence, age, education, study group, time, and group×time. b As compared to T0. c Significance tests based on natural logarithm of high-energy snacks.“
- Methoden: „General linear mixed models with time as a repeated statement and an unstructured covariance structure … Using a linear mixed model allowed for inclusion of cases with missing data; therefore, all randomized participants are included.“

Der gedruckte Wert ist damit der Standardfehler eines modellgeschätzten marginalen Mittels, nicht `s/√n` einer deskriptiven Armverteilung.

## Prüfung der fünf Bedingungen

| Bedingung | Ergebnis | Beleg |
|---|---|---|
| B1 ausdrücklich als SE gekennzeichnet | **belegt** | Spaltenkopf `Mean (SE)` in Tabelle 2 und 4 |
| B2 n gehört eindeutig zu Arm, Outcome, Zeitpunkt | **widerlegt** | kein Arm-n in Tabelle 2/4; Tabelle 1 widerspricht den Methoden (s. u.) |
| B3 `SD = SE · √n` ist die zutreffende Umrechnung | **widerlegt** | SE eines Mischmodell-Mittels, nicht `s/√n` |
| B4 kein adjustierter SE / Cluster / Messwiederholung | **widerlegt** | Mischmodell mit `unstructured covariance` und Kovariaten |
| B5 Rundung nachvollziehbar behandelt | **widerlegt** | SE mit zwei Nachkommastellen ⇒ ±0,11 auf der SD-Skala |

### B2 im Detail: die Fallzahl ist im Dokument selbst nicht eindeutig

Die Methoden nennen „basic … n=456, plus … n=459, control … n=434“, und die Dropout-Angaben passen dazu („basic (34.6%, 158/456)“, „plus group (37.3%, 171/459)“). Der Kopf von Tabelle 1 nennt dagegen „Control n=434 · Basic n=459 · Plus n=456“. Dieselbe Zahl 456 hängt also je nach Stelle an einem anderen Arm.

Der Goldwert folgt der Tabelle-1-Lesart. Wer `SD = SE · √n` rechnet, übernimmt damit eine Zuordnung, die das Dokument an anderer Stelle widerspricht — unabhängig davon, welche Lesart richtig ist.

### B3/B4 im Detail

Ein Mischmodell mit `unstructured covariance` über drei Zeitpunkte modelliert die Within-Person-Korrelation; die Kovariaten (Wohnort, laut Tabellenfußnote zusätzlich Alter und Bildung) verschieben die geschätzten Randmittel. Der Standardfehler eines solchen Randmittels ist keine Funktion der Armstreuung allein. Die Identität `SD = SE · √n` gilt für den Standardfehler eines arithmetischen Mittels unabhängiger Beobachtungen; beides ist hier nicht gegeben.

Hinzu kommt: wegen der Modellschätzung mit fehlenden Werten geht die *randomisierte* Gruppengröße ein, während die Streuung zum Zeitpunkt T2 nur die dort verbliebenen Teilnehmer beschreibt (Dropout bis T2: 36,6 % Control, 44,3 % Basic, 48,4 % Plus).

## Klassifikation

| Record | Feld | Arm (Papier) | Gold | Klasse |
|---|---|---|---:|---|
| `yun2024:110` | `intervention_sd` | Basic | 2.79 | `invalid` |
| `yun2024:110` | `comparator_sd` | Control | 2.71 | `invalid` |
| `yun2024:111` | `intervention_sd` | Plus | 2.76 | `invalid` |
| `yun2024:111` | `comparator_sd` | Control | 2.71 | `invalid` |
| `yun2024:112` | `intervention_sd` | Plus | 83.71 | `invalid` |
| `yun2024:112` | `comparator_sd` | Control | 78.33 | `invalid` |
| `yun2024:113` | `intervention_sd` | Plus | 83.71 | `invalid` |
| `yun2024:113` | `comparator_sd` | Basic | 81.63 | `invalid` |
| `yun2024:114` | `intervention_sd` | Plus | 1.71 | `invalid` |
| `yun2024:115` | `intervention_sd` | Plus | 1.71 | `invalid` |
| `yun2024:115` | `comparator_sd` | Basic | 1.71 | `invalid` |

**11 × `invalid` · 0 × `ambiguous` · 0 × `valid`.** Es gibt keine Zelle, bei der alle fünf Bedingungen aus der Quelle heraus erfüllt sind.

### Nebenbefund: der fehlende Zeitpunkt ist bestimmbar

Alle elf Fundstellen liegen in Tabelle 2 in der Zeile `4-month follow-up` (T2), also dem letzten Messzeitpunkt. Die Records selbst tragen `timepoint: null`. Wer ableiten wollte, müsste den Zeitpunkt also mitliefern — und die Tabelle enthält drei Zeilen mit `Mean (SE)`: Baseline, 1-Monats- und 4-Monats-Follow-up. Ohne Zeitpunktangabe im Record wäre die Auswahl der Zeile nur über den Mittelwert möglich, also über den Goldwert. Auch das spricht gegen einen automatischen Baustein.

## Warum die Arithmetik trotzdem fast aufgeht

`SE · √n` mit dem Tabellen-1-Arm-n trifft den Goldwert bei 10 von 11 Zellen nach Rundung auf zwei Nachkommastellen exakt; die übrige Zelle liegt innerhalb des Rundungsbands von ±0,11. Diese Nähe ist **kein** Beleg für die Zulässigkeit, sondern ein Hinweis auf die Herkunft der Goldwerte:

`public_benchmark/validation/yun_audit_410.md` führt unter „Nicht ausreichend belegte Records“ ausdrücklich „SD aus CI/SE zurückgerechnet, ohne dass die Rechnung im Einzelfall nachvollzogen werden konnte“ als Grund, ein Referenzfeld nicht als verifiziert zu zählen. Die Gold-SD dieser Zellen ist mit hoher Wahrscheinlichkeit genau so entstanden.

Daraus folgt die eigentliche Konsequenz: eine Harness-Regel, die `SE · √n` rechnet, würde hier nicht Informationen aus der Quelle gewinnen, sondern die Konstruktionsregel des Goldes reproduzieren. Das ist zirkulär und nach der Projektregel „keine Zahl gilt allein aufgrund ihres Vorkommens als wiederhergestellt“ nicht verwendbar.

## Unabhängige Bestätigung im Repository

`public_benchmark/evaluation/c1_pilot/holdout_fulltext_audit_20261112.md` hat dieselben sechs Records bereits geprüft und kommt zum selben Ergebnis:

> PMC4319071 | 6 | Tabelle 2 berichtet Mean (SE), nicht SD; keine fehlenden SDs belegbar

und führt alle elf SD-Felder als `not_recoverable` mit dem Befund „fehlende Werte nicht belegt“. Zwei unabhängige Prüfungen mit verschiedenen Mitteln (damals Markdown-Audit, heute XML-Struktur) stimmen überein.

## Was das für den Harness bedeutet

- Zellen mit echtem, belegbarem Extraktionsgewinn: **0**.
- Automatisierbar und eindeutig: **0** von 11.
- Der SE→SD-Baustein wäre eine Regel mit 0 legitimen Treffern auf Dev379 — und einem Fehlerrisiko auf jedem Dokument, das armweise Standardfehler aus einem adjustierten Modell druckt.

### Obergrenze, falls man die Regel trotzdem einbaut

Würde man alle elf Zellen ungeprüft als Treffer verbuchen, stiege die Baseline von F1 0.7851 auf höchstens 0.7867 (+0.0016). Das ist eine Rechnung, keine Messung, und sie beschreibt eine nicht gerechtfertigte Variante. Sie steht hier nur, damit die Größenordnung bekannt ist: der Hebel ist auch im besten Fall klein.

## Grenzen

- Das Audit betrifft elf Zellen aus einem Dokument. Es sagt nichts über andere Korpora, in denen armweise deskriptive SE berichtet werden; dort kann `SD = SE · √n` zulässig sein. Für dieses Korpus gibt es dafür keinen Belegfall.
- Die Zuordnung der Goldwerte zu einer Tabellenzeile erfolgt über den Mittelwert und ist damit eine Fundhilfe. Die Klassifikation hängt nicht an dieser Zeile: alle Zeilen beider Tabellen tragen denselben Spaltenkopf `Mean (SE)` aus demselben Mischmodell.
- Die Aussage „Gold ist aus SE zurückgerechnet“ ist eine Plausibilitätsfolgerung aus der Übereinstimmung plus dem dokumentierten Audit-Befund, kein Nachweis über den Annotationsprozess. Für die Entscheidung ist sie nicht tragend: bereits B2 bis B4 widerlegen die Ableitung aus der Quelle allein.

## Empfehlung

Den SE→SD-Zweig schließen, nicht als Prototyp bauen. Der nächste sinnvolle Schritt ist kein weiterer Quellenzugriff, sondern die Frage, wo die verbleibenden 344 FN überhaupt herkommen: 56 der 72 Quellverlust-Zellen haben keine Zahl in der Quelle, 12 waren immer im Prompt, 1 ist Exportverlust. Eine Verteilung der FN nach Fehlerursache auf Dev379 (Arm-Zuordnung, Zeitpunkt, Zahlenformat, fehlende Quelle) würde zeigen, ob der Hebel im Matching oder in der Quellenlage liegt — read-only, ohne Modellaufruf.
