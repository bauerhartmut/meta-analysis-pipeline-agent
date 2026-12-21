# Version 3: Das Modell benennt, der Code liest

Festgelegt am 2026-12-21 vor dem ersten Code. Kein Modellaufruf, Standard aus, Version 1 und 2 bleiben unverändert.

## Aufteilung

| | Modell | Code |
|---|---|---|
| Tabelle | nennt Tabelle und gedruckte Beschriftungen von A und B, bei Bedarf weitere (Gruppe, Welle, Statistikspalte) | sucht Zeile und Spalte, liest den Wert |
| Fließtext | Wert mit wörtlichem Zitat wie in Version 2 | prüft wie in Version 2 |
| Messzeitpunkt, Fallzahl, Skalen | Wortlaut wie Version 2 | Prüfung wie Version 2 |

Damit ist nur das Ablesen neu. Ein späterer Vergleich mit Version 2 misst genau das.

## Leseregeln

1. Eine Beschriftung passt nur, wenn sie gedruckt ist. Verziehen werden Nummer davor, einheitliche Fußnotenmarke, Satzzeichen, Groß- und Kleinschreibung. Ähnlichkeit zählt nicht.
2. Je Ausrichtung (A als Zeile, B als Spalte und umgekehrt) muss genau eine Zeile und eine Spalte passen. Sonst Enthaltung.
3. Steht in beiden Ausrichtungen ein Wert, müssen beide gleich sein. Steht nur in einer ein Wert, gilt dieser.
4. Nummern im Spaltenkopf gelten nur über gleich nummerierte Zeilen oder eine lückenlose Diagonale (Variable mit sich selbst), nie über die Reihenfolge. Widersprechen sich Nummer und Diagonale: Enthaltung.
5. p-Werte, Fallzahlen, Mittelwerte, Regressionsgewichte und Ähnliches werden nie gelesen. Ohne Hinweis, dass die Tabelle Korrelationen enthält: Enthaltung.
6. Der Wert ist die gedruckte Ziffernfolge mit Vorzeichen, Endnullen bleiben.

## „Fehlt“ trotz gedrucktem Wert

- Das Modell urteilt nicht darüber, ob eine Zelle gefüllt ist. Es nennt nur Beschriftungen.
- Meldet es trotzdem „nicht berichtet“ und nennt Beschriftungen, an denen ein Wert steht, ist das ein Widerspruch: Zustand `fraglich`, Wert nur als Kandidat für den Menschen.
- Enthält es sich ganz, sucht der Code selbst nach Stellen, deren Beschriftungen zu beiden Variablen passen. Funde sind nur ein Hinweis.
- In keinem dieser Fälle wird aus der Enthaltung ein Ergebnis.

## Prüfung, vor der Messung festgelegt

**Erlaubte Daten:** erfundene Tabellen und die 22 Entwicklungsstudien des Skill-Benchmarks. **Gesperrt:** die 21 Studien aus `validierung_offene_meta_20261221` (verbraucht),
der Blutdruck-Satz und die Einsamkeits-Auswahl. Kein Test bildet deren Tabellen nach.

- **Rundlauf:** Für jede Korrelationszelle der Entwicklungsstudien werden die gedruckten Beschriftungen genommen und dem Ableser zurückgegeben, auch vertauscht. Erlaubt sind dieselbe
  Zelle (oder ihre wertgleiche Spiegelzelle) und Enthaltung. **Kriterium: null andere Zellen.** Die Enthaltungsquote ist nur beschreibend. Zellen und Tabellen getrennt.
- **Gespeicherte Antworten:** Aus den alten Antworten (Benchmark, Arm „skill“) werden nur Tabelle und Beschriftungen übernommen, Wert und Koordinaten verworfen. **Kriterium: kein falscher
  Wert** gegen die KI-gelesene Vergleichsliste. Diese ist kein Goldstandard und Entwicklungsmaterial, das Ergebnis also keine Leistungsmessung.
- **Erfundene Tabellen:** alle Leseregeln einzeln, dazu eingebaute Fehler im Code, die die Tests finden müssen.
- Werden nach der ersten Messung Regeln geändert, steht das mit Grund im Bericht.
