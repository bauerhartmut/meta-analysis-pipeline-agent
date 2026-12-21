# Bericht: Version 3 gebaut und geprüft

Stand 2026-12-21. Kein Modellaufruf. Version 3 ist aus und nirgends angeschlossen, Version 1 und 2 sind unverändert. Entwurf und Kriterien vorher: `ENTWURF.md` (`34806b6`).

## Bausteine (`research_agent/meta/extraktion_skills/v3/`)

| Datei | Inhalt |
|---|---|
| `anweisung.md` | wie Version 2, geändert nur Aufgabe A und ihr Antwortfeld sowie die davon betroffenen Halbsätze (Einleitung, Regel 3 und 4). B, C und D sind wortgleich, ein Test sichert das |
| `ablesen.py` | sucht Zeile und Spalte über gedruckte Beschriftungen und liest die Zelle |
| `auswertung.py` | Zustand gelesen, offen, fraglich, enthalten oder technisch; danach die Codeprüfung der Version 2 |
| `lader.py` | Schalter, Standard aus |

## Ergebnis der festgelegten Prüfungen

| Prüfung | Kriterium | erste Messung | Endstand |
|---|---|---|---|
| Rundlauf, 23 Korrelationstabellen aus den Entwicklungsstudien | null andere Zellen | 0 falsch, 458 von 904 Zellen gelesen | 0 falsch, 458 von 904 |
| dasselbe mit vertauschten und mit verkürzten Beschriftungen | null andere Zellen | 0 falsch | 0 falsch |
| 70 andere Tabellen (Regression, Merkmale), 1.129 Zellen | nichts lesen | 0 gelesen | 0 gelesen |
| gespeicherte alte Antworten, 22 Studien | kein falscher Wert | **1 falscher, nicht erfüllt** | 0 falsche, 17 richtig, 4 enthalten, 1 offen |
| eingebaute Fehler im Code | werden gefunden | 27 von 31 | 38 von 38 nach Ergänzung von Code und Tests |

Die 904 Zellen enthalten absichtlich auch p-Werte, Mittelwerte und Regressionsgewichte aus Tabellen mit Korrelationen. Eine Enthaltung ist dort richtig. Gelesen wurden nur Korrelationszellen,
das wurde über die Spaltennamen nachgesehen. In der einen vollständig gedruckten Matrix stimmten bei allen 45 Paaren beide Hälften überein.

Bei den alten Antworten wurden nackte Spaltennummern durch den Namen neben der Nummer ersetzt, weil die neue Anweisung den Namen verlangt. In einer Studie (PMC11059092) lieferte
ihn die neue Diagonalregel selbst; dieser Treffer ist also mit Hilfe entstanden und war in der ersten Messung noch offen.

## Änderungen nach der ersten Messung

1. **Teilwerte.** Der falsche Wert war richtig abgelesen, aber die alte Antwort nannte eine Teilskala. Steht die gefragte Variable nur in der Überschrift über der Zeile oder Spalte und nennt
   deren Name keinen Gesamtwert, bleibt der Fall jetzt offen. Die Regel entstand an dieser Studie. Dass sie dort greift, ist deshalb kein Beleg für andere Studien.
2. **Endnullen.** Eine längere Zahl mit Endnull gilt nicht mehr als angeklebte Fußnotenziffer.
3. **Nummern in Klammern** vor dem Namen werden wie andere Nummern behandelt.
4. **Begründung des Modells.** Enthält sich das Modell und zeigt seine Begründung auf eine Zelle (Koordinate oder zwei gedruckte Beschriftungen), an deren Kreuzung ein Wert steht, wird der Fall
   `fraglich`. Vorher blieb das unbemerkt. Beide Beschriftungen müssen zu je einer gefragten Variable passen. Zuerst genügte bei einer Koordinate eine; das hätte richtige
   Enthaltungen, die eine Zelle in der Zeile von A zitieren, zum Fehlalarm gemacht (nachgebessert vor jedem Modellaufruf). Gebaut und geprüft nur an erfundenen Tabellen; ob es den bekannten Fall aus dem verbrauchten Satz erkannt hätte, wurde absichtlich nicht geprüft.

## „Fehlt“, obwohl gedruckt

Das Modell wird nicht mehr gefragt, ob eine Zelle gefüllt ist. Enthält es sich trotzdem, obwohl an den genannten Beschriftungen, an der Stelle aus seiner Begründung oder an anderen passenden Beschriftungen ein Wert steht, lautet der Zustand `fraglich`.
Der Wert erscheint nur als Kandidat, im Ergebnis steht keiner. Die Suche ohne genannte Beschriftung findet nur Namen, die wörtlich oder über ein erklärtes Kürzel passen; sie fand
bei der Studie mit drei Wellen (PMC12835080) nichts, obwohl ein Wert gedruckt ist.

## Grenzen

- **Unbekannt ist, wie gut das Modell Beschriftungen nennt.** Die neue Anweisung hat noch kein Modell gesehen. Die alten Antworten stammen aus einer anderen Anweisung.
- **Der Rundlauf prüft die Zeilennamen nicht.** Er bezieht sie aus derselben Funktion der Version 2, die auch der Ableser nutzt. Belegt sind damit nur Spaltenauflösung, Kreuzung und Enthaltung.
- Vergleiche mit Version 2 dürfen nicht über „von der Codeprüfung bestätigt“ laufen, sondern nur über `variablenpaar`. Vorab festzulegen ist auch, wie `offen` und `fraglich` zählen.
- Ein falsch benanntes Variablenpaar liest der Code richtig und damit falsch ab. Davor schützt nur die Prüfung `variablenpaar`, die oft offen bleibt.
- Die Befunde „Zelle enthält diesen Wert“ und „Zeile und Spalte heißen so“ sind bei Version 3 keine unabhängigen Belege mehr, weil der Code den Wert selbst gelesen hat.
- Die neue Anweisung könnte die Enthaltung schwächen, die Stärke der Version 2. Das muss der nächste Test eigens messen.
- Tabellen ohne erkennbaren Hinweis auf Korrelationen, mit partiellen Korrelationen oder HTMT-Werten werden nicht gelesen. Werte im Fließtext liest weiterhin das Modell.
- Die 22 Studien sind Entwicklungsmaterial, die Vergleichswerte KI-gelesen. Nichts hier misst die Leistung auf neuen Studien.

## Für den nächsten Test gesperrte Studien

Verbraucht durch den Lauf der Version 2: PMC10079464, PMC10286390, PMC10500194, PMC10709517, PMC12014641, PMC12110641, PMC7455172, PMC8008141, PMC8042595, PMC8092765, PMC8284859, PMC8490824, PMC8530321, PMC8563875, PMC8677673, PMC8961269, PMC9212438, PMC9243527, PMC9252439, PMC9420631, PMC9906901.

Dazu gesperrt: die 22 Entwicklungsstudien aus `skill_benchmark_20261220/gold.py`, alle Studien der laufenden Projekte sowie der Blutdruck-Satz, solange er für Version 2 reserviert ist.
Vier Tabellen des verbrauchten Satzes waren der KI vor dem Bau bekannt. Von dort stammt die Fehlerart, aber kein Testfall, und der Ableser lief nicht über sie.
