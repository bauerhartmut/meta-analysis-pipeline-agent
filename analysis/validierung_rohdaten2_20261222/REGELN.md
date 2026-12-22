# Zweiter Testsatz aus Rohdaten: Regeln

Festgelegt am 2026-12-22, **nachdem Version 3 mit Skill in der zweiten Fassung eingefroren war (Commit `d973047`) und bevor eine Arbeit dieses Satzes geladen wurde**. Es gelten die
[Regeln des ersten Satzes](../validierung_rohdaten_20261222/REGELN.md) (Referenz, Wahl des Paares, Wortlaut, Gegenprobe, Schutz), mit diesen Änderungen:

## Vorrat

Die 3.472 noch nicht durchgesehenen Arbeiten der alten Suche ergeben bei gleicher Ausbeute nur etwa 50 Fälle. Damit wäre das Fehlerziel selbst ohne Fehler nicht belegbar. Deshalb kommen zwei Suchen dazu:
dieselben Datenhinweise ohne die Bedingung Fragebogen, und weitere Hinweise auf beiliegende Daten (vor allem andere Verlage).

- **Ausgeschlossen:** alles, was vor dem ersten Satz im Repo bekannt war, und die ersten 6.120 Plätze der alten Reihenfolge, auch die dort übrig gebliebenen brauchbaren Arbeiten. Über sie lief der Entwicklungscode.
- Eigener Ordner und eigener Zwischenspeicher. Kein Code der Version 1, 2, 3 oder v3s läuft vor dem Test über diese Arbeiten.
- Reihenfolge: zuerst alle Zeitschriften außer PLOS ONE, dann PLOS ONE, jeweils nach SHA-256 von `satz2:` + PMCID.

## Umfang

- **K1: 110**, mindestens 75. Bei 59 ausgegebenen Werten ohne Fehler oder 93 mit einem Fehler liegt die Fehlerrate mit 95 % Sicherheit unter 5 %.
- **PLOS ONE höchstens 66 der 110**, solange andere Zeitschriften reichen. Reichen sie nicht, füllt PLOS ONE auf; der Anteil wird genannt.
- **O und F: 25**, O höchstens 15. Jede Arbeit liefert genau eine Frage.
- Geladen wird in Blöcken, bis 125 brauchbare K1-Kandidaten vorliegen oder der Vorrat erschöpft ist. Weniger als 75: nichts wird gelockert, der Satz wird als zu klein gemeldet.

## Aus dem ersten Satz gelernt, vor der Auswahl

1. **Leser berichtigt** (`matrix.py`): Kopfzeilen aus der Tabelle selbst, Unterzeilen wie „p-value“ zählen nicht, letzte Kopfebene zuerst, Diagonale als Gegenprobe. Erprobt nur an verbrauchten Arbeiten.
2. **Doppelt gedruckte Paare:** Vor der Auswahl werden beide Namen tippfehlertolerant in allen Tabellen gesucht. Druckt eine zweite Tabelle mit Korrelationen das Paar, entfällt die Arbeit.
3. **Namen gegen Datenspalten:** Für jeden Fall werden alle zugeordneten Namen mit den Datenspalten verglichen. Widerspruch oder unklare Zuordnung: Die Arbeit entfällt.
4. **Titel und Anmerkung der Tabelle** werden beim Formulieren mitgelesen, Zahlen verdeckt. Bedeutet der Wert dort etwas anderes als der Name, folgt die Frage der Anmerkung oder die Arbeit entfällt.
5. **Teilmaß** wird beim Formulieren gekennzeichnet, nicht nachträglich.

Verworfen wird nur wegen falscher Referenz oder mehrdeutiger Frage, nie wegen Schwierigkeit, und nie mit Blick auf eine Lesung von v3s. Jeder Grund steht in `fragen_wortlaut.py`.

## Grenzen

Wie im ersten Satz: nur Matrizen, die mein Leser versteht und deren Rohdaten beiliegen; keine Werte nur im Fließtext; Fragen von einer KI formuliert; kein Vergleich mit Menschen. Ältere Excel-Dateien (`.xls`) kann der Leser nicht öffnen.

## Nachtrag vom 2026-12-22, vor dem ersten Modellaufruf und vor dem Formulieren der Fragen

Beim Zählen des ersten Blocks fiel auf, dass der Leser untere Dreiecke mit leerer erster Zeile fälschlich als „zwei Dreiecke mit verschiedenen Werten“ aussortiert. Er überging die erste Variable. Berichtigt in `matrix.py`:
Die leere Zeile zählt mit, wenn ihre Nummer oder ihr Name auch eine Spalte benennt. Eine benannte Spalte ohne eigene Zeile wird eine eigene Variable statt nach der Reihenfolge zugeordnet.

- Anlass war der Aussortierungsgrund, nicht eine Lesung von v3s. Keine Regel der Auswahl ist geändert.
- Probe an 1.073 verbrauchten Arbeiten: 168 statt 162 bestätigt, 6 verloren, 9 von 22.168 Gegenproben schlagen an.
- Geänderte Namenszuordnungen (`probe_namen.py`): Der neue Leser passt in den durchgesehenen Fällen besser zu den Namen der Datenspalten.
- 74 von 75 Referenzen des ersten Satzes bestätigt er ebenfalls; die Tabelle der letzten (PMC5880346) liest er nicht.

## Zweiter Nachtrag vom 2026-12-22, vor dem ersten Modellaufruf: mehr Vorrat

Der Vorrat wird knapp. PLOS ONE ergab 77 brauchbare Kandidaten, davon 73 nach der Durchsicht. Von 254 geladenen Arbeiten anderer Zeitschriften sind nur 7 brauchbar. Hochgerechnet ergibt das etwa 87 Fälle.
Das reicht für das Minimum, aber schon ein falscher Wert würde das Fehlerziel unerreichbar machen (nötig: 93 ausgegebene Werte bei einem Fehler).

- **Dazu kommt eine dritte Suche:** dieselben Datenhinweise, andere Wörter für Korrelationen (`ABFRAGEN2` in `quelle.py`), Reihenfolge nach demselben Hash.
- **Alles Übrige bleibt gleich:** Leser, Auswahl, Bestätigung durch Rohdaten, Ziel 110, Mindestzahl 75. Der dritte Vorrat wird in Blöcken geladen, bis 125 brauchbare Kandidaten vorliegen oder er erschöpft ist.
- **Folge:** Der Anteil von PLOS ONE steigt voraussichtlich deutlich über die angestrebten 60 %. Das wird im Ergebnis genannt; über andere Verlage sagt der Satz entsprechend wenig.
- Reihenfolge der Auswahl: andere Zeitschriften zuerst, dann PLOS ONE nach Hash über alle Vorräte.
