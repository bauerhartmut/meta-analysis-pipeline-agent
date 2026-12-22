# Testsatz aus Rohdaten: Regeln

Festgelegt am 2026-12-22 **nach dem Pilot und bevor eine Hauptarbeit geladen wurde**. Kein Modellaufruf. Version 2, 3 und v3s bleiben unverändert und ausgeschaltet.

## Ergebnis des Pilots (120 Arbeiten, verbraucht)

74 ohne erkannte Matrix, 15 ohne Datendatei, 7 mit nicht abrufbarem Zusatzmaterial, 24 mit Matrix und Daten. Nach der ersten Fassung waren 8 bestätigt, aber **10 von 576 Gegenproben schlugen an**:
Bei Dateien mit vielen Spalten passen wenige Zellen zufällig. Deshalb kam die **Beweiskraft** dazu: Seltenheit der getroffenen Zellen minus Suchaufwand, mindestens 20 Bit. Zufallstreffer lagen bei
höchstens 3 Bit. Danach: **5 bestätigt (4 %), 0 von 576 Gegenproben**. Neue Arbeiten im Vorrat: 9.592.

## Referenz

Der gedruckte Wert, wenn Code ihn aus den Rohdaten derselben Arbeit auf die gedruckte Stelle nachrechnet (Pearson oder Spearman, mit Vorzeichen) und mindestens 4 Variablen, 6 Werte, 90 % Gleichheit und
20 Bit die Zuordnung der Tabelle belegen. Keine KI liest den Wert. Kein Code der Version 1, 2, 3 oder v3s ist beteiligt; deren Ableser läuft vor dem Test nicht über diese Arbeiten.
Arbeiten, deren Matrix nicht zu den Daten passt, sind Diskordanzen: gezählt, nicht repariert.

## Umfang

- **K1: 75** Arbeiten mit gedrucktem Wert, mindestens 60. Damit sollen trotz Enthaltungen mindestens 59 Werte ausgegeben werden. Sind 59 von 59 richtig, liegt die Fehlerrate mit 95 % Sicherheit unter 5 %.
- **O und F: 25** Arbeiten ohne gedruckten Wert, mindestens 20. Jede Arbeit liefert genau eine Frage.
- **O (schwer):** Das Alter wurde erhoben, steht aber in keiner Tabelle mit Koeffizienten, und kein Satz verbindet es mit einem Zusammenhang. Gefragt wird Alter und eine Variable der Matrix. **Höchstens 13.**
- **F:** Gefragt wird eine Variable der Matrix und ein Maß, das im ganzen Text nicht vorkommt (Liste und Regel wie im früheren Satz). Der Rest bis 25.
- Höchstens 60 % aus derselben Zeitschrift, getrennt für K1 und für O und F.

## Reihenfolge

Hauptarbeiten sind die Plätze 121 bis 3120 der festen Reihenfolge in `suche.json`. Reicht das nicht für 75, folgen die nächsten 3000 nach denselben Regeln. Ausgewählt wird nach der kleinsten SHA-256 von
`haupt:` + PMCID.

## Welches Paar gefragt wird

Unter den durch Daten bestätigten Zellen der Matrix entscheidet die kleinste SHA-256 von PMCID und Zellposition. Ausgeschlossen, bevor die Wahl fällt:

- Matrizen mit unterschiedlichen Werten über und unter der Diagonale (zwei Gruppen in einer Tabelle),
- Arbeiten, die dasselbe Paar in einer zweiten Matrix drucken,
- Paare mit Messzeitpunkt oder Gruppe im Namen, mit gleichlautenden Namen, ohne lesbaren Namen und Paare aus zwei demografischen Angaben,
- Paare, bei denen eine Variable auf keine eindeutige Datenspalte fällt.

## Wortlaut der Frage

Die gedruckte Beschriftung wörtlich zu fragen wäre zu leicht. Deshalb schreibt eine KI (Claude) den Namen so, wie ein Mensch fragen würde: das gemessene Merkmal ausgeschrieben, nach Methodenteil und Beschriftung,
ohne Nummer und ohne Abkürzung. **Der Wert ist dabei nicht zu sehen.** Ist eine Variable ein Teilmaß oder Einzelitem ohne eigenen Namen, wird die Arbeit mit Grund verworfen, nicht umgedeutet. Bei benannten Teilmaßen
nennt die Frage das Teilmaß ausdrücklich. Die KI legt damit nur die Frage fest, nie die Antwort.

## Gegenprobe und Stopp

Dieselben vier Verschiebungen wie im Pilot über alle Hauptarbeiten. Bestätigt sich mehr als eine von 1000, wird gestoppt. Werden 60 K1 oder 20 O und F nicht erreicht, wird nichts gelockert.

## Grenzen

- Bestätigt werden kann nur eine Matrix, die mein eigener Leser versteht. Tabellen in ungewöhnlicher Form fehlen; der Satz ist dadurch eher leichter als die Wirklichkeit.
- Arbeiten mit beiliegenden Rohdaten sind womöglich sorgfältiger als andere.
- Werte, die nur im Fließtext stehen, kommen in K1 nicht vor.
- Geprüft wird das Finden einer Korrelation, nicht Studienauswahl, Mittelwerte oder die Metaanalyse.
- Kein Vergleich mit Menschen.

## Schutz

Rohdaten sind Angaben über Teilnehmende: nur lokal, nie im Repo. Nach dem Einfrieren ändern sich Auswahl, Fragen und Zählweise nicht mehr. Wird v3s nach Einsicht in Ergebnisse geändert, ist der Satz verbraucht.

## Berichtigung vom 2026-12-22, vor Auswahl und Fragen

Bekannt war zu diesem Zeitpunkt nur eine Zwischenzählung: 13 bestätigte Arbeiten unter den ersten 179, 0 von 1.968 Gegenproben. Kein gedruckter Wert war angesehen, kein Paar gewählt, kein Modell gefragt.

- **Grenze „höchstens 60 % aus derselben Zeitschrift“ entfällt.** Sie war festgelegt, ohne die Verteilung zu kennen: 8.042 der 9.592 Arbeiten stammen aus PLOS ONE, die Grenze hätte den Satz fast sicher verhindert.
  PLOS ONE veröffentlicht aus allen Fächern; der Anteil wird im Ergebnis genannt und bleibt eine Einschränkung.
- **Abruf direkt beim Verlag** für PLOS-Zeitschriften, weil Europe PMC etwa ein Drittel der Zusatzdateien wegen Zeitüberschreitung nicht lieferte. Es sind dieselben Dateien. Schon Geladenes bleibt.
