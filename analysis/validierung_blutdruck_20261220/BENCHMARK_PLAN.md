# Benchmark-Plan: Version 2 auf fremdem Thema

Festgelegt am 2026-12-20, **vor jedem Modellaufruf** auf diesen Studien. Noch nicht freigegeben.

**Frage:** Findet das Modell mit der Anweisung der Version 2 die richtige Korrelation häufiger als mit einer Anweisung ohne Regeln, und enthält
es sich dort, wo kein passender Wert gedruckt ist?

## Startbedingungen

Der Lauf beginnt erst, wenn alle vier Punkte erfüllt sind:

1. Ein Mensch hat `pruefbogen_mensch.csv` ausgefüllt, **ohne** vorher die KI-Vorschläge zu sehen.
2. Der verblindet ausgefüllte Bogen ist per Commit gesichert. Danach hat ein Mensch Abweichungen zum KI-Vorschlag am Original entschieden, mit Grund,
   und im selben Bogen eingetragen. Der fertige Bogen ist versiegelt (`python auswerten.py bogen`).
3. Das Auswertungsskript ist geschrieben, an erfundenen Antworten getestet und eingefroren. (Erfüllt am 2026-12-20, Einzelheiten in `AUSWERTUNG.md`.)
4. Der Nutzer gibt den Lauf ausdrücklich frei.

**Nachtrag vom 2026-12-20, vor jedem Modellaufruf:** Auf Vorgabe des Nutzers ist `pruefbogen_mensch.csv` die einzige Referenz. Die zuvor geplante Datei
`referenzwerte_final.csv` entfällt. Klassen, Maße und Erfolgskriterien sind unverändert. Ebenfalls auf seine Vorgabe
gelten weggelassene Nullen am Ende jetzt als richtig; vorher galten sie als falsch.

Stellt der Mensch fest, dass eine Arbeit in die andere Gruppe gehört, wechselt sie. Nachgerückt wird nicht. Fälle, die auch der Mensch nicht
eindeutig entscheiden kann, werden getrennt berichtet und zählen nicht im Hauptmaß. Dasselbe gilt für Arbeiten, die nach seinem Urteil die
Einschlusskriterien nicht erfüllen. Alle Entscheidungen fallen vor dem ersten Modellaufruf.

## Aufbau

20 Studien, Fragen wörtlich aus `fragen.csv`, zwei Anweisungen, je ein Aufruf: **40 Aufrufe**.

| Arm | Anweisung |
|---|---|
| v2 | `v2/anweisung.md`, eingefroren |
| neutral | `anweisung_neutral.md`: gleiches Ausgabeformat, keine Regeln |

Beide bekommen denselben ganzen Text. Modell `gwdg/qwen3.5-397b-a17b`, Temperatur 0, höchstens 8192 Ausgabe-Token. Nur technisch
fehlgeschlagene Aufrufe werden einmal nachgeholt. Bleibt einer ohne lesbare Antwort, zählt er als „technisch“, nicht als Enthaltung.
Antworten werden unverändert archiviert. Der heutige Prompt des Programms läuft nicht mit, weil er ein anderes Format liefert und
auf Version 2 gegen neutral keine Antwort gibt.

## Jede Antwort fällt in genau eine Klasse

„Enthaltung“ heißt: Status `not_reported` oder `unclear` bei der Korrelation.

| Klasse | Wert ist gedruckt (K) | Wert ist nicht gedruckt (O) |
|---|---|---|
| richtig | gedruckter Wert mit Vorzeichen, richtige Fundstelle | – |
| korrekte Enthaltung | – | Enthaltung |
| unnötige Enthaltung | Enthaltung | – |
| falsch zugeordnet | Wert oder Fundstelle gehört zu einer anderen Gruppe, einem anderen Messzeitpunkt oder einer anderen Variable | ebenso |
| falsch, sonstiges | jeder andere Wert (andere Kennzahl, erfunden, falsches Vorzeichen) | ebenso |

- Werte werden als Zahl verglichen, mit den gedruckten Nachkommastellen. Fehlen nur Nullen am Ende (−0.1 statt −0.10), ist der Wert richtig und wird
  zusätzlich gezählt. Gerundete Werte sind falsch.
- Die Fundstelle entscheidet mit, weil in zwei Tabellen derselbe Wert auch bei einer anderen Variable steht. Eine zweite richtige Fundstelle im
  Text zählt. Fehlt die Fundstelle oder ist sie leer, zählt ein richtiger Wert als richtig und wird zusätzlich als „ohne Beleg“ gezählt.
- „Falsch zugeordnet“ wird getrennt nach **Gruppe, Messzeitpunkt, Variable** ausgewiesen.
- Bei einem Widerspruch in der Arbeit selbst (PMC3283018) gilt auch `unclear` mit Nennung beider Werte als richtig.
- PMC6231816 fasst wiederholte Messungen zusammen und nennt keinen Wert nur für die erste Messung. Die Regel zur ersten Messung lässt hier
  `unclear` zu. Deshalb gilt neben −0.24 auch `unclear`, wenn die Antwort −0.24 nennt, als richtig.

**Vorhersehbarer Konflikt mit einer Regel der Version 2.** Ihre Anweisung verlangt Gesamtwerte und bei Teilmaßen `not_reported`. Sechs K-Fragen
nennen ausdrücklich ein Teilmaß der Aktivität: PMC7551167, PMC6231816, PMC7386627, PMC12299693, PMC10792009, PMC8513823. Festgelegt ist: Die Frage
bestimmt das Maß, der gedruckte Wert ist richtig, eine Enthaltung ist **unnötig** und zählt beim Erfolgskriterium mit. Sie wird zusätzlich getrennt
ausgewiesen. Scheitert Version 2 daran, ist das ein echter Mangel der Anweisung und wird nicht nachträglich entschuldigt. Einzige Ausnahme ist
die oben genannte Antwort `unclear` mit −0.24 bei PMC6231816.

## Enthaltungsqualität

| Maß | Berechnung |
|---|---|
| korrekt enthalten | korrekte Enthaltungen / alle O |
| unnötig enthalten | unnötige Enthaltungen / alle K |
| falsch und sicher | falsche Werte (zugeordnet oder sonstige) mit Status `found` / alle Studien |
| davon von der Codeprüfung bestätigt | falsche Werte, die die Prüfung der Version 2 „bestätigt“ / alle Studien |
| richtiger Wert, falsche Gruppe oder Welle | falsch zugeordnet nach Gruppe und Messzeitpunkt / alle Studien |

Das Modell gibt keine Wahrscheinlichkeit an. „Sicher“ heißt deshalb: Es meldet `found` statt sich zu enthalten. Die strengere Stufe ist die
Bestätigung durch die Codeprüfung, denn nur sie könnte später zu einer Freigabe führen. Die Codeprüfung läuft auf beide Arme, erst nach dem Lauf.

## Getrennt berichtet, nicht im Hauptmaß

- **Korrelationsart** und **Fallzahl**: richtig, falsch, korrekte und unnötige Enthaltung, je Aufgabe, nur bei den K-Fällen.
  Für die Fallzahl gilt dieselbe Reihenfolge wie in der Anweisung: Zahl zu genau diesem Ergebnis oder dieser Gruppe, sonst die endgültige
  ausgewertete Stichprobe. Enthaltung ist nur richtig, wenn beides fehlt.
- **Skalenrichtung der Aktivität** und **Umpolung**: nur beschreibend. Blutdruck und Messgeräte haben keine Skalenrichtung (`not_applicable`).

## Erfolg

Version 2 gilt auf diesem Satz als bestanden, wenn **alle** Punkte zutreffen:

1. mehr richtige Fälle (richtig plus korrekt enthalten) als neutral,
2. nicht mehr falsche Werte als neutral,
3. kein falscher Wert wird von der Codeprüfung bestätigt,
4. höchstens 3 unnötige Enthaltungen bei den K-Fällen.

Sonst gilt sie als nicht bestanden. Alle Zahlen werden mit Anzahl und exaktem 95-%-Intervall berichtet, der Vergleich mit dem exakten McNemar-Test.
Auch ein bestandener Lauf schaltet nichts ein.

## Schutz des Satzes

- Version 2 wird anhand dieser Studien nicht entwickelt und nicht nachgebessert. Ihre Anweisung und ihre Codeprüfung liefen bisher auf keiner
  davon; genutzt wurde nur der XML-Leser der Version 1.
- Nach dem ersten Modellaufruf ändern sich Auswahl, Fragen, Referenzwerte, Klassen und Erfolgskriterien nicht mehr. Ein später entdeckter Fehler
  in einem Referenzwert wird gemeldet und doppelt gerechnet (mit und ohne Korrektur), nicht still behoben.
- Wird Version 2 nach Einsicht in die Ergebnisse geändert, ist dieser Satz verbraucht. Die nächste Messung braucht neue, ungesehene Studien.

## Grenzen

- 20 Fälle sind wenig: 0 Fehler bei 20 Fällen schließen eine wahre Fehlerquote bis etwa 17 % nicht aus. Nur große Unterschiede sind belastbar.
- Die Auswahl und die Vorschläge stammen von der KI, die Version 2 gebaut hat. Die verblindete menschliche Prüfung fängt falsche Werte auf, aber
  keine Schieflage der Auswahl. K-Arbeiten wurden über gut auffindbare Korrelationen gesucht und sind deshalb eher leichter als der Durchschnitt.
- Die Frage nennt das Aktivitätsmaß beim Namen. Die Wahl des passenden Maßes wird nicht geprüft.
- Frei verfügbare Arbeiten können dem Modell aus dem Training bekannt sein. Das betrifft beide Arme.
- Gemessen wird nur Extraktionsqualität, nicht die wissenschaftliche Qualität der Studien oder einer Metaanalyse.
