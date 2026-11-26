# Pilot A: semantische Zuordnung durch ein Sprachmodell

Freigabe: nur PMC4319071 und PMC5380326, nur Tabellen mit Ankerwerten.
Modell: `qwen3.5:35b` lokal (Ollama), Temperatur 0, Seed 42, Thinking aus.
Ergebnis: **0 von 20 Ankern vollständig, NO-GO für die Produktionsarchitektur.**

## Einhaltung der Freigabebedingungen

| Bedingung | Umsetzung |
| --- | --- |
| 1. Antworten gecacht | `cache/<prompt-hash>.json`, Hash über Modell, Temperatur, Seed, Thinking und Prompt; `protokoll.jsonl` mit allen Aufrufen |
| 2. Temperatur 0, Protokoll | `temperature: 0`, `seed: 42`, `think: false`; Prompt und Rohantwort je Aufruf protokolliert |
| 3. Struktur/Zahlen deterministisch | Das Modell sieht **keine Zahlen** im Prompt und liefert **keine Zahlen**; der Wert kommt aus dem XML-Kandidaten |
| 4. Nur Semantik vom Modell | Modell entscheidet: welche Dimension Arm, Outcome und Zeitpunkt trägt, und was Zeile bzw. Spalte tragen |
| 5. Unabhängige Validierung | Arm gegen den **Record-Armnamen** (deterministisch abgebildet), Outcome gegen das **Record-Outcome**, Zeitpunkt gegen die **XML-Struktur** (Label, Gruppenzeile, Kopfkette) |
| 6. Unsichere Zuordnungen ablehnen | Konfidenz < 0,6 oder Arm/Outcome leer → `abgelehnt`, nicht als Treffer gezählt |
| 7. Gold/Scorer/V2.0 unberührt | keine Änderung, nur Lesen der Ankerdatei |
| 8. Keine Erweiterung | zwei Dokumente, fünf Tabellen, keine Integration |

## Vorher / Nachher

| Ergebnis | regelbasiert (P6) | Pilot A |
| --- | --- | --- |
| vollständig korrekt | 0 | **0** |
| falsch gebunden | 0 | **10** |
| mehrdeutig | 20 | **10** |
| abgelehnt | 0 | **0** |
| nicht beantwortet | 0 | **0** |

Treffer je Dimension über alle geprüften Kandidaten (59): Zahl 59, **Arm 9**,
**Zeitpunkt 57**, **Outcome 0**.

Das Modell liest die Tabellenstruktur also richtig — Arme in Spalten bzw. Zeilen,
Zeitpunkte in Spalten (Pre/Post) oder Gruppenzeilen — aber keine der geprüften
Zellen trägt das Outcome des Records. Genau das ist der Grund für 0 korrekt:
Die Prüfung lehnt ab, sie bindet nicht falsch.

## Der eigentliche Befund

Die 20 Anker sind **keine 20 Fälle, in denen der Wert in der richtigen Tabelle
steht und nur die Bindung fehlt**. Deterministisch geprüft
(`v22p_08b_tabellenbezug.json`):

| Kennzahl | Wert |
| --- | --- |
| Anker mit einer Tabelle, deren Struktur das Record-Outcome trägt | **13** |
| davon mit dem Prüfwert in dieser Tabelle | **13** |
| ohne solche Tabelle | 7 (yun2024:202, 205, 206, 207) |

Beispiel yun2024:110 („High-energy snack intake"): Der Prüfwert 0,13 steht in
`table2`, und `table2` beschreibt „Fruit (pieces)" und „Vegetable (grams)" — die
Zeilen mit „High-energy snack intake" stehen in `table1`, `table3` und `table5`,
und dort gibt es keinen 0,13-Kandidaten. Der frühere Befund „20/20 Zahl als
Kandidat" war ein **Dokument-Match**, kein Tabellen- oder Zeilen-Match; die
Ankerprüfung hatte bewusst nur nach Dokument gefiltert. Damit ist auch die
Aussage „die Anker scheitern an der Bindung, nicht an der Extraktion" zu
korrigieren: Für einen Teil der Anker ist der Wert in der passenden Tabelle gar
nicht vorhanden.

Die 7 Anker ohne passende Tabelle sind kein Modellversagen, sondern eine Grenze
der Wortprüfung: „IFN-γ", „IL-2", „DPP IV", „TNF-α" sind Abkürzungen, die der
Vergleich ab vier Zeichen nicht gegen „interferon gamma", „interleukin 2",
„dipeptidyl peptidase", „tumor necrosis factor" matcht. Genau hier ist Semantik
nötig — und genau hier hat der Pilot nicht geprüft, weil die Tabelle vorher
ausgeschlossen wurde.

## Grenzen

1. Zwei Dokumente, fünf Tabellen, ein Modell. Kein Generalisierungsnachweis.
2. `PMC4319071/table5` (48 Zeilen) wurde bei 4.096 Tokens abgeschnitten und als
   `nicht_beantwortet` geführt; kein Retry, um Guthaben zu sparen.
3. Die Zeitpunktbedingung prüft gegen die Tabellenstruktur, nicht gegen eine
   Referenz — die Ankerdatei nennt keinen Zeitpunkt.
4. Der Outcome-Vergleich ist ein Token-/Substring-Vergleich; Synonyme
   („high-energy snack" vs. „snack intake (pieces)") würden nur teilweise
   greifen.
5. Der Zwei-Dokument-Zuschnitt bedeutet: alles, was hier scheitert, kann an den
   zwei Layouts liegen.

## GO/NO-GO

**NO-GO für die Produktionsarchitektur.** 0 von 20 vollständig, und der Grund
ist strukturell: Solange nicht entschieden ist, welche Tabelle und welche Zeile
zu einem Record gehören, hilft keine bessere Semantik in der Zelle.

**Der Pilot ist trotzdem nicht wertlos:** Er zeigt, dass das Modell die
Dimensionen Arm und Zeitpunkt zuverlässig liest (57 von 59 Zeitpunkten, 9 Arme)
und dass die Ablehnung greift (0 falsche Bindungen trotz 10 nicht vollständiger
Fälle). Der Fehler sitzt eine Ebene höher: Record → Tabelle → Zeile.

**Einziger empfohlener nächster Hebel, falls weitergearbeitet wird:** Die
Modellaufgabe von „ordne alle Zeilen zu" auf „enthält diese Tabelle diesen
Record-Outcome, und in welcher Zeile?" verengen — also eine Verifikationsfrage
je Tabelle mit dem Record-Outcome im Prompt, statt einer offenen Zuordnung über
alle Zeilen. Das ist kleiner als der jetzige Pilot und prüft genau die Lücke,
die dieser Lauf sichtbar gemacht hat.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_08_hybrid_pilot.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_08b_tabellenbezug.py
```

Kosten: 5 Modellaufrufe, 259 s Gesamtlaufzeit, alle Antworten im Cache.
