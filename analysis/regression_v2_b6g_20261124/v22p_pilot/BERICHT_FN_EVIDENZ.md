# V2-FN-Tabellenevidenz-Diagnose auf Dev379 (Experiment 4)

Read-only bis auf das JSON-Artefakt; keine Modellaufrufe, keine Annotationen,
keine Änderung an Gold, Scorer, Schema, Predictions oder Regeln. Bewertung mit
`metriken_20261121.bewerte` (Import), modus feld_arm, end_to_end, TOLERANZ
1e-6. Selbsttest mit 10 Fällen.

## Basis und Reproduktion

Dev379-IDs aus `data/harness_v4/phaseB_b6g_dev379/resolution.json` („runs"),
Records aus `yun699_volltext_v2.jsonl`, V2 aus
`predictions_nachzug_20261122.jsonl`. Die FN-Menge wurde nach bewerte-Logik
(Greedy, 1:1, feld_arm) rekonstruiert: **TP 1086, FP 261, FN 385 — exakt die
erwartete Bilanz.** Die untersuchte FN-Menge ist damit identisch mit der
offiziellen.

Die timepoint-Regel in den Records („primärer/letzter Zeitpunkt") wurde
bewusst ignoriert — sie hängt vom Tabelleninhalt ab. Als unabhängige Targets
zählen nur die manuelle Dev-Annotation (43 Records, 4 Test-Records
ausgeschlossen) und ein Zeitpunkt aus dem Outcome-Titel.

## Ergebnis: 385 FN

| Klasse | FN | Anteil | Größte Feldtypen |
| --- | --- | --- | --- |
| `not_comparable` (keine Tabelle) | 106 | 27,5 % | group_size 55, events 22, mean 21 |
| `table_wrong_arm` | 85 | 22,1 % | group_size 27, mean 25, sd 24 |
| `table_multiple` | 70 | 18,2 % | group_size 35, mean 18, sd 12 |
| `not_found` | 50 | 13,0 % | sd 25, mean 16, events 8 |
| `text_only` | 48 | 12,5 % | group_size 38 |
| `table_wrong_outcome` | 26 | 6,8 % | mean 12 |
| `table_wrong_timepoint` | 0 | 0 % | — |
| `table_exact_unique` | **0** | **0 %** | — |

Intervention (186) und Comparator (199) symmetrisch. Nach Targetquelle:
364 ohne Target, 18 mit Outcome-Titel, 3 mit manuellem Target.

## Die Kontrollgruppe bestätigt die Messlatte

V2-TP (1086) durch denselben Baum: 443 `table_multiple`, 238 `wrong_arm`,
172 `wrong_outcome`, 113 `not_comparable`, 91 `text_only`, 29 `not_found`,
0 `exact_unique`. Selbst korrekt extrahierte Zellen sind ohne unabhängiges
Target nie eindeutig — die Messung ist für FN und TP gleich streng. Der
Unterschied liegt nicht in der Tabellenverteilung, sondern darin, dass V2
Fließtext, Kontext und Modellwissen nutzt, wo die Tabelle allein nicht reicht.

## Beispiele

**Arm-Mapping als harte Grenze.** yun2024:110, group_size 459: Die Tabelle
sagt „Basic n=459", der Record-Arm heißt „Individual cognition and
self-regulation processes intervention". Kein wörtlicher Bezug — ein
deterministischer Hybrid kann das nicht auflösen. yun2024:110, mean 2.5:
Der Wert steht unter „Basic 4-month" **und** „Plus 4-month" — selbst nach
gelöstem Arm-Mapping bliebe ein Mehrfachtreffer.

**Defekte Outcomes.** yun2024:149 (`a" vowel improvement`): Der Outcome-String
selbst ist ein Parsing-Artefakt; die Tabelle („Preop F0", „Postop 3rd month")
trägt ihn nicht wörtlich. Hier scheitert die Messung an der Datenqualität,
nicht an der Tabelle — ausgewiesen, nicht weggemessen.

**Test-Targets bleiben ausgeschlossen.** yun2024:150 (Test-Record) hätte mit
seinem manuellen Target („Postoperative 3rd month") gepasst — gerade deshalb
bleibt er ausgeschlossen: Testdaten dürfen die Entwicklungsmessung nicht
schönen.

**Manuelle Targets helfen nicht weiter.** Die einzigen 3 FN mit manuellem
Target (yun2024:3, 83): Werte nicht in Tabellen bzw. nur im Fließtext.

## Entscheidungsvorlage

1. **Wie viele der 385 FN besitzen eine unabhängig belegbare, eindeutige
   Tabellenzelle? 0.** Kein einziger Fall erfüllt Outcome-, Arm- und
   Zeitpunktbeleg gleichzeitig mit unabhängigem Target.
2. **Wie viele sind mit dem bestehenden Hybridmechanismus erreichbar?
   0.** Der Mechanismus verlangt Eindeutigkeit, und kein Fall liefert sie.

Nach den Schwellen des Auftrags (unter 15) heißt das: **geringes Potenzial —
den Hybrid als Diagnose- und Evidenzkomponente behalten, nicht als
eigenständiges Optimierungsziel.**

Die ehrliche Einschränkung: 364 von 385 haben kein unabhängiges Target.
Die Messung zeigt nicht „nichts ist rekonstruierbar", sondern: Mit den
vorhandenen unabhängigen Informationen ist nichts eindeutig rekonstruierbar.
Die aufgeschlüsselte Ursachenlage zeigt, wo jeweils genau eine Dimension
fehlt: 66 multiple Fälle ohne Target, 85 Fälle ohne Armbezug, 106 ohne
Tabelle, 48 nur im Fließtext.

## Fünf Dimensionen (Zusammenfassung)

1. **Feldtyp:** group_size dominiert (163), davon 55 ohne Tabelle und 38 nur
   im Fließtext — keine Tabellenaufgabe.
2. **Arm:** symmetrisch, kein Armvorteil.
3. **Tabelle gegen Fließtext:** 106 ohne Tabelle, 48 nur Fließtext —
   40 % der FN sind für jedes Tabellenverfahren unerreichbar.
4. **Zeitpunkt:** 364 ohne unabhängiges Target; 0 `wrong_timepoint` heißt
   nicht „Zeitpunkte passen", sondern „niemand hat einen, gegen den man
   prüfen könnte".
5. **Armzuordnung:** 85 Fälle mit Wert, aber ohne Armbezug — das
   Arm-Mapping-Problem in Reinform.

## Grenzen

1. Die Goldwertsuche ist Diagnose, kein Korrektheitsbeweis; ein Fund belegt
   keine semantische Richtigkeit.
2. Outcome- und Arm-Beleg sind dokumentierte Messentscheidungen (Wortprüfung
   ab vier Zeichen mit Strenge-Regel; Armname oder passende Rolle), keine
   Pipeline-Regeln.
3. Ohne unabhängiges Target keine `exact_unique`-Einstufung — das drückt die
   Zahl per Design, nicht per Zufall.
4. Fließtextsuche nur im Markdown-Volltext; Werte in Abbildungen oder
   gescannten Tabellen zählen als `not_found` bzw. `text_only`.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_17_fn_evidenz.py
```

Artefakt: `v22p_17_fn_evidenz.json` (FN mit Fundstellen, TP-Kontrolle ohne
Funddetails), SHA-256 in der Ausgabe.
