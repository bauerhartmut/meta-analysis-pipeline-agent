# Experiment 11: Original Source Recovery (Phase 1 + 2)

Stand: 26.11.2026 · Dev379 · read-only, kein Modellaufruf, kein Netz · 72 Quellverlust-Zellen aus 15 Dokumenten

## Vorbemerkung: fuer dieses Korpus gibt es keine PDFs

Das Yun-Korpus besteht aus 120 JATS-XML und 120 daraus erzeugten Markdown-Volltexten. Im Repo liegen 36 PDFs, aber unter Hash-Namen aus einem anderen Korpus. Die Titelsuche gegen die ersten drei Seiten jedes PDFs findet 0 Uebereinstimmung(en) mit den betroffenen Dokumenten.

Die Frage "steht die Zahl im Original-PDF?" ist damit offline nicht beantwortbar; ein PDF-Download waere ein Netzlauf und braucht Freigabe. Die strukturierte Originalquelle dieses Korpus ist das JATS-XML, und sie ist fuer die Frage besser geeignet als PDF-Text: Tabellen, colspan/rowspan und Ueberschriften stehen darin explizit. Alle Fundstellen unten sind XML-Pfade mit Tabellen-ID, Zeilenlabel und Spaltenkopf, keine Seitenzahlen.

## Phase 1: Wo die 72 Werte stehen

| Klasse | Zellen | Bedeutung |
|---|---:|---|
| `messgrenze_markdown` | 12 | Wert steht im gelieferten Markdown, nur anders geschrieben |
| `ziffernfund_ohne_kontext` | 0 | Zahl steht im Markdown, aber ohne Arm-/Outcome-Bezug in der Umgebung |
| `exportverlust` | 1 | Wert steht in einer XML-Tabellenzelle, fehlt im Markdown |
| `xml_rohfund` | 1 | Wert nur im taggestrippten XML, nicht in Zelle oder Fliesstext |
| `nur_fliess_text` | 2 | Wert nur im XML-Fliesstext, in keiner Tabelle |
| `quelle_ohne_zahl` | 56 | Wert in keiner XML-Stelle |

Summe: 72 Zellen.

## Phase 1: Warum die 56 Zahlen fehlen (Dokumentspur)

Die Spur ist dokumentweit, nicht zellgenau: sie sagt, warum eine Zahl fehlen koennte, nicht wo sie steht. Zellgenaue Belege gibt es fuer diese Klasse nicht, sonst waere sie nicht in dieser Klasse.

| Unterklasse | Zellen |
|---|---:|
| `abbildungsspur_schwach` | 28 |
| `streuung_nur_als_se` | 11 |
| `quelle_nur_abstract` | 9 |
| `verweis_zusatzmaterial` | 6 |
| `ohne_spur` | 2 |

## Phase 1: Kontext und Zuordenbarkeit

Geprueft wird je Zelle: nennt der Spaltenkopf oder die Zeilenbeschriftung genau den Gold-Arm, passt die Zeile zum Outcome, und nennt der Kopf die richtige Groessenart (Mittelwert, SD, n, Ereignisse). Ein Aenderungswert ("Mean change") gilt nicht als Mittelwert; er wird als Grenzfall gezaehlt.

| Zuordnung | Zellen |
|---|---:|
| vollstaendig (Wert + Arm + Outcome + Groessenart) | 0 |
| teilweise | 8 |
| nicht zuordenbar | 64 |

| Arm-Beleg | Zellen |
|---|---:|
| Arm belegt und passend | 8 |
| Arm belegt, mehrdeutig | 0 |
| Arm belegt, falsch | 0 |
| Arm nicht belegt | 64 |

| Groessenart im Kopf | Zellen |
|---|---:|
| `unbestimmt` | 58 |
| `change` | 12 |
| `n` | 1 |
| `sd` | 1 |

Grenzfaelle mit Aenderungswert im Spaltenkopf: 8. Streuungen, die nur als Standardfehler gedruckt sind, stehen als eigene Unterklasse unten; sie sind ueber SE·√n ableitbar, aber nicht ablesbar.

## Phase 2: Potenzial

| Groesse | Wert |
|---|---:|
| Zellen mit Wert in der Originalquelle | 16 |
| davon mit vollstaendigem Kontext | 0 |
| erwarteter zusaetzlicher TP (Obergrenze, ohne neue FP) | 0 |
| aktueller FN-Stand der Baseline | 344 |
| Zell-Recall-Zuwachs bei 0 neuen FP | 0,0000 |
| F1-Obergrenze | 0,7851 |

Die Obergrenze unterstellt, dass jede vollstaendig zugeordnete Zelle im naechsten Lauf als TP ausgegeben wird und keine neue FP entsteht. Sie ist eine Decke des Verfahrens, kein Ergebnis: es gab keinen Modelllauf.

### Aufwand eines PDF-Pfads

Er waere nicht klein: 15 Dokumente muessten als PDF beschafft werden (Netz, Freigabe noetig), dazu Layout-/Tabellenextraktion und die Bindung an Arm und Groessenart. Bei 0 wiederherstellbaren Zellen ist der Aufwand nicht zu rechtfertigen. Zwei kleine Hebel bleiben ohne PDF: der numerische statt zeichenweise Vergleich (12 Zellen) und die SE-Ableitung (11 Zellen).

## Phase 1: Ursachen je Feld

| Feld | Zellen | Messgrenze | Ziffernfund | Exportverlust | XML-Rohfund | Fliesstext | keine Zahl | vollstaendig |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| intervention_group_size | 5 | 0 | 0 | 1 | 0 | 0 | 4 | 0 |
| intervention_events | 7 | 0 | 0 | 0 | 0 | 1 | 6 | 0 |
| intervention_mean | 9 | 7 | 0 | 0 | 0 | 0 | 2 | 0 |
| intervention_standard_deviation | 16 | 0 | 0 | 0 | 0 | 0 | 16 | 0 |
| comparator_group_size | 3 | 1 | 0 | 0 | 0 | 0 | 2 | 0 |
| comparator_events | 9 | 0 | 0 | 0 | 1 | 1 | 7 | 0 |
| comparator_mean | 7 | 4 | 0 | 0 | 0 | 0 | 3 | 0 |
| comparator_standard_deviation | 16 | 0 | 0 | 0 | 0 | 0 | 16 | 0 |

## Phase 1: betroffene Dokumente

| Dokument | Zellen | Exportverlust | vollstaendig | Beispiel |
|---|---:|---:|---:|---|
| PMC3136370 | 16 | 0 | 0 | intervention_mean=-17.1 Total FIQ scores / −19.57 / −65.40 to 26.26 |
| PMC4319071 | 11 | 0 | 0 | intervention_standard_deviation=2.79 |
| PMC5079604 | 10 | 0 | 0 | intervention_group_size=28 |
| PMC1863515 | 8 | 0 | 0 | intervention_mean=-0.4 |
| PMC3687098 | 6 | 0 | 0 | comparator_events=124 |
| PMC4357072 | 5 | 0 | 0 | intervention_standard_deviation=0.4 |
| PMC1574360 | 4 | 0 | 0 | intervention_standard_deviation=1.37 |
| PMC5971365 | 3 | 0 | 0 | intervention_events=188 |
| PMC3278655 | 2 | 0 | 0 | intervention_standard_deviation=3.91 |
| PMC4678179 | 2 | 0 | 0 | intervention_standard_deviation=4.09 |
| PMC115849 | 1 | 0 | 0 | intervention_events=44 |
| PMC3309311 | 1 | 0 | 0 | comparator_events=6 |
| PMC3580751 | 1 | 0 | 0 | comparator_group_size=1831 |
| PMC4709985 | 1 | 1 | 0 | intervention_group_size=121 University degree |
| PMC5686687 | 1 | 0 | 0 | comparator_standard_deviation=3.35 |

## Beispiele: Wert in der Originalquelle mit Kontext

| Record | Feld | Gold | Klasse | Tabelle | Zeile | Spaltenkopf | Zuordnung |
|---|---|---:|---|---|---|---|---|
| yun2024:137 | intervention_group_size | 121 | exportverlust | Table 1 Demographic characteristics of study parti | University degree | Survey population / n = 210 | nicht_zuordenbar |
| yun2024:174 | comparator_events | 11 | xml_rohfund |  |  |  | nicht_zuordenbar |
| yun2024:304 | intervention_events | 14 | nur_fliess_text |  |  |  | nicht_zuordenbar |
| yun2024:556 | intervention_mean | -17.1 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total FIQ scores / −19.57 / −65.40 to 26 | Treatment (soy) / Mean change in scores | teilweise |
| yun2024:556 | comparator_mean | -19.57 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total FIQ scores | Control (placebo) / Mean change in scores | teilweise |
| yun2024:557 | intervention_mean | -17.1 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total FIQ scores / −19.57 / −65.40 to 26 | Treatment (soy) / Mean change in scores | teilweise |
| yun2024:557 | comparator_mean | -19.57 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total FIQ scores | Control (placebo) / Mean change in scores | teilweise |
| yun2024:558 | intervention_mean | -4 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total CES-D scores / −8.00 / −40.05 to 2 | Treatment (soy) / Mean change in scores | teilweise |
| yun2024:558 | comparator_mean | -8 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total CES-D scores | Control (placebo) / Mean change in scores | teilweise |
| yun2024:559 | intervention_mean | -4 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total CES-D scores / −8.00 / −40.05 to 2 | Treatment (soy) / Mean change in scores | teilweise |
| yun2024:559 | comparator_mean | -8 | messgrenze_markdown | Table 1 Summary of data analysis with a separation | Total CES-D scores | Control (placebo) / Mean change in scores | teilweise |
| yun2024:61 | comparator_events | 6 | nur_fliess_text |  |  |  | nicht_zuordenbar |

## Befund

1. **Echter Tabellen-Exportverlust ist die kleinste Klasse: 1 Zelle, und sie ist nicht zuordenbar.** Sie steht in einer XML-Tabelle, die im Markdown fehlt, ist aber ein Subgruppen-n (Bildungsgrad) und keine Arm-Gruppengroesse. 1 Zelle steht nur im taggestrippten Roh-XML.
2. **12 Zellen standen die ganze Zeit im Prompt.** Sie sind mit Unicode-Minus oder zwei Nachkommastellen geschrieben (`−17.10` statt `-17.1`); der strenge Zeichenvergleich aus Experiment 9 hat sie verfehlt. Acht davon sind Aenderungswerte aus derselben Tabelle, die im Markdown steht. 2 weitere sind Ziffernfunde im Fliesstext ohne Armbezug.
3. **56 Zellen haben in der strukturierten Quelle gar keine Zahl.** Davon 9 in einem Dokument, von dem lokal nur das Abstract vorliegt (kein `<body>`), 11 Streuungen, die nur als Standardfehler gedruckt sind (SE-Spalte fuer genau diesen Arm belegt), 28 mit schwacher Abbildungsspur, 6 mit Verweis auf Zusatzmaterial, 2 ohne jede Spur.
4. **Potenzial: 0 Zellen mit vollstaendigem Kontext.** Die F1-Obergrenze bleibt damit unveraendert bei 0,7851 (Baseline 0,7851). Ein PDF- oder Layout-Pfad wuerde an keiner der 72 Zellen etwas messbar verbessern; der Engpass ist die Quelle, nicht ihre Verarbeitung.

## Grenzen

1. **Kein PDF, sondern XML.** Die Phase-1-Frage lautete PDF; im Repo existiert fuer dieses Korpus keines. XML ist fuer Tabellen die bessere Quelle, aber nicht dasselbe Artefakt: Layoutfehler eines PDF-Exports (Zweispalten, Seitenumbrueche, abgeschnittene Zellen) sind hier nicht sichtbar. Sie sind aber auch nicht die Ursache des Verlusts, weil das Markdown aus demselben XML erzeugt wurde.
2. **Zuordnung ist regelbasiert, nicht inhaltlich geprueft.** Vollstaendiger Kontext heisst: Armname, Outcome-Stichwoerter und Groessenart sind belegt. Das ist notwendig, nicht hinreichend.
3. **Zahlvergleich ist numerisch.** `-17.1` und `−17.10` gelten als derselbe Wert. Fuer ganze Zahlen bleibt die Ziffernsuche anfaellig; deshalb die getrennte Klasse ohne Kontext.
4. **Keine Modellmessung.** Alle Zahlen sind Zellpotenzial, keine Modellleistung. Dev379, Test-Split unberuehrt.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v25_source_recovery/v25_recovery.py
```
