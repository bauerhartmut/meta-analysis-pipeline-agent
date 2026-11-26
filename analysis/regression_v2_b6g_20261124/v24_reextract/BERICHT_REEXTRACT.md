# Selektive Neu-Extraktion plausibler V2-Werte (Experiment 10)

Stichprobe: 160 Zellen, 20 je Feld, ueber Dokumente gestreut · Modell `gwdg/glm-5.3` · Temperatur 0.0 · Baseline `analysis/regression_v2_b6g_20261124/v23_twopass/predictions_v23b_dev379.jsonl`

Der V2-Wert war **nicht** Teil des Prompts; die zweite Extraktion ist unabhaengig. Gold dient nur der Bewertung.

## Ergebnis der Stichprobe

| Ausgang | Zellen |
|---|---:|
| Stichprobe gesamt | 160 |
| zweiter Lauf liefert denselben Wert (einig) | 93 |
| zweiter Lauf weicht ab | 21 |
| ... davon korrigiert (V2 falsch, neu richtig) | 6 |
| ... davon geschaedigt (V2 richtig, neu falsch) | 14 |
| ... davon beide falsch | 1 |
| zweiter Lauf ohne Wert | 25 |
| kein Goldwert fuer das Feld | 21 |

Blindes Ersetzen (Variante D) ergaebe **6 Korrekturen gegen 14 Schaeden**, netto -8 Zellen. Die Neu-Extraktion ist ohne V2-Anker schlechter als V2.

## Deckungsregel (Variante E)

Zweiter Lauf mit Temperatur 0.7; ersetzt wird nur, wenn beide Laeufe denselben abweichenden Wert liefern.

| Ausgang | Zellen |
|---|---:|
| beide Laeufe einig auf einem abweichenden Wert | 17 |
| davon korrigiert | 4 |
| davon geschaedigt | 12 |
| davon beide falsch | 1 |

Netto der Deckungsregel: -8 Zellen. Auch die Uebereinstimmung zweier Laeufe rettet die Ersetzung nicht, weil beide denselben falschen Wert lesen.

## Nach Feld

| Feld | einig | abweichend | korrigiert | geschaedigt | ohne Wert | kein Gold |
|---|---:|---:|---:|---:|---:|---:|
| intervention_group_size | 16 | 2 | 0 | 2 | 1 | 1 |
| intervention_events | 12 | 1 | 1 | 0 | 5 | 2 |
| intervention_mean | 5 | 5 | 1 | 4 | 3 | 7 |
| intervention_standard_deviation | 14 | 4 | 1 | 3 | 1 | 1 |
| comparator_group_size | 14 | 3 | 0 | 3 | 2 | 1 |
| comparator_events | 9 | 2 | 1 | 1 | 6 | 3 |
| comparator_mean | 8 | 1 | 1 | 0 | 6 | 5 |
| comparator_standard_deviation | 15 | 3 | 1 | 1 | 1 | 1 |

## Hochrechnung auf den V2-Bestand (Schaetzung)

| Feld | plausible Zellen | Korrekturquote | Schaedenquote | erwartetes Netto |
|---|---:|---:|---:|---:|---:|
| intervention_group_size | 326 | 0,0000 | 0,1111 | -36 |
| intervention_events | 56 | 0,0769 | 0,0000 | +4 |
| intervention_mean | 171 | 0,1000 | 0,4000 | -51 |
| intervention_standard_deviation | 118 | 0,0556 | 0,1667 | -13 |
| comparator_group_size | 325 | 0,0000 | 0,1765 | -57 |
| comparator_events | 56 | 0,0909 | 0,0909 | +0 |
| comparator_mean | 166 | 0,1111 | 0,0000 | +18 |
| comparator_standard_deviation | 118 | 0,0556 | 0,0556 | +0 |

Die Quoten stammen aus der Stichprobe, die Bestaende aus den V2-Zellen mit Goldwert. Die Hochrechnung ist eine Schaetzung, kein Messwert.

## Fehlerklassen der falschen V2-Werte

| Klasse (deterministisch aus Gold) | Zellen |
|---|---:|
| unbekannt | 7 |

In der Stichprobe liess sich kein falscher Wert als reiner Arm- oder Statistikfehler zuordnen: der Wert stimmt mit keinem Gegenstueck im Gold ueberein. Zeitpunktfehler sind aus dem Gold nicht trennbar, weil `timepoint` dort fast immer leer ist. Die Abweichungen betreffen vermutlich andere Zeilen oder Zeitpunkte im Dokument, was der Feldkontext nicht sichtbar macht.

## Kosten

- Aufrufe: 160 (ein Aufruf je Zelle)
- Prompt-Tokens: 356924, Completion: 11338, Reasoning: 4991
- Kontext je Zelle: 6795.5 Zeichen
- Dauer: 197.05 s

## Befund

1. **V2 ist bei plausiblen Werten besser als eine unabhaengige Neu-Extraktion.** Von 21 Abweichungen waren 6 Korrekturen und 14 Schaeden.
2. **Die meisten Werte sind stabil:** 93 von 114 auswertbaren Zellen lieferten denselben Wert.
3. **Fehlende Werte sind der bessere Angriffspunkt.** Genau dort hat Pass 2 in Experiment 9 funktioniert, weil V2 keinen Anker hatte, den es zu bestaetigen galt.

## Empfehlung

Die Ersetzungsstrategie nicht weiterverfolgen. Stattdessen die Baseline mit Pass-2B als Produktionsstand sichern und den naechsten Aufwand in die Quellseite stecken (Experiment 11): 72 Goldwerte fehlen im Markdown, und ohne sie ist jede Extraktionsverbesserung gedeckelt. Falls Korrekturen spaeter doch gebraucht werden, dann nur mit einem Kriterium, das nicht auf einer zweiten freien Extraktion beruht.

Grenzen: Stichprobe von 160 Zellen aus Dev379, kein Test-Split, Modell nur als `gwdg/glm-5.3` belegt.

Reproduktion: `python analysis/regression_v2_b6g_20261124/v24_reextract/v24_reextract.py --je-feld 20 --ausgabe f20` und mit `--lauf 2` fuer den zweiten Durchlauf.
