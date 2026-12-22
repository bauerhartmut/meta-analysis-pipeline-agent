# Zweite Fassung von Version 3 mit Skill: Korrekturen im Code

Festgelegt am 2026-12-22 vor der ersten Codezeile. Anlass: 11 der 15 fehlenden Werte im [Testlauf](../validierung_rohdaten_20261222/ERGEBNIS.md) sind Grenzen im Code. Version 3 selbst, die Anweisung und der
Skilltext bleiben unverändert, alles bleibt ausgeschaltet. Kein Modellaufruf in der Entwicklung.

## Änderungen

1. **Spalten über den Aufbau der Matrix benennen** (7 Fälle). Findet Version 3 zu zwei Beschriftungen keine gefüllte Zelle, darf der Code Spalten den Namen ihrer Zeile geben, wenn der Aufbau es beweist:
   - lückenlose Diagonale aus 1 oder Strich, oder
   - Spaltennummern und je genau eine gleich nummerierte Zeile (reine Sternchenspalten zählen nicht mit), oder
   - Treppenform ohne Diagonale bei fortlaufend nummerierten Spalten, deren leere erste oder letzte Spalte die Lage eindeutig macht.

   Neben der Diagonale dürfen nur Koeffizienten oder leere Zellen stehen. Widerspricht ein gedruckter Spaltenname der Zuordnung, gilt sie nicht. Es bleibt bei: genau eine Zelle oder zwei gleiche Hälften, sonst offen.
   Ein Wert, den Version 3 schon liest, ändert sich dadurch nie.
2. **Zuordnungsprüfung verfeinern** (4 Fälle):
   - Zeile und Spalte derselben Variable sind keine Alternative zueinander.
   - Eine Abkürzung in der Frage ergänzt deren Wörter, sie ersetzt nicht die ganze Frage. Langformen dürfen selbst Abkürzungen enthalten.
   - Eine andere Beschriftung gilt nur als besser, wenn sie mindestens die Hälfte der tragenden Wörter der Variable trägt.

## Prüfung und Abbruchregel

- **Alle gespeicherten Antworten** (Entwicklungssatz, Probelauf, offene Metaanalysen, Testlauf mit beiden Fassungen): alt gegen neu. **Kein neuer falscher Wert** und kein verlorener richtiger, sonst wird die Regel verworfen oder enger gefasst.
- **PMC8516302** muss weiter gestoppt werden.
- **Alle Zellen der Matrizen, die Rohdaten bestätigt haben:** Der neue Weg liest jedes Paar von Zeilennamen; verglichen wird mit dem unabhängigen Matrixleser. Jede Abweichung wird einzeln angesehen.
- Tests nur mit erfundenen Tabellen, auch für Fälle, in denen der Code schweigen muss.

Diese Studien sind damit Entwicklungsmaterial. Ob die Fassung besser ist, zeigt nur ein neuer Satz aus den noch nicht durchgesehenen Arbeiten. Er wird erst gebaut, wenn der Code wieder eingefroren ist.
