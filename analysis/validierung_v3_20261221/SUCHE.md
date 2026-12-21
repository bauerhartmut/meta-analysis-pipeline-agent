# Suche: Verlauf und Auswahl der Datensätze

Festgehalten **vor dem Abruf der Volltexte** der Teststudien. Kein Modellaufruf. Regeln und Schranken aus [REGELN.md](REGELN.md) sind unverändert.

| Schritt | Ergebnis |
|---|---|
| gefundene Metaanalysen | 354 |
| Volltext geladen | 236; bei 118 antwortete der Server dreimal nicht (überwiegend HTTP 500 und 503) |
| davon mit Datendateien | 115 mit 630 Dateien, 592 verschiedene; 87 weitere Abrufe scheiterten (meist gelöschte oder nicht öffentliche Ablagen) |
| Datei mit Korrelationsspalte und Angabe der Arbeit | 22 Metaanalysen |
| aufgenommen | 11 Metaanalysen, Spalten und Suchwörter in `datensaetze.py` |
| abgelehnt | 11 Metaanalysen, je ein Grund in `datensaetze.py` (`ABGELEHNT`) |

**Die 118 Ausfälle galten nach den Regeln zunächst als „nicht gelaufen“.** Das ist ein Drittel der Suche. Sie werden einmal nachgeholt, siehe letzter Abschnitt.

## Festlegungen vor dem Abruf

- **Zuordnung:** Titel, wo die Datei einen nennt. Sonst Erstautor und Jahr, wenn sie in der Literaturliste der Metaanalyse genau eine Arbeit treffen; dann PMID, DOI oder gleicher Titel in Europe PMC.
- **Mehrere Variablen A je Metaanalyse** (etwa Sport und Empathie) zählen für die Höchstzahlen als ein Datensatz. Je Arbeit bleibt eine Frage: K1 vor K2 vor O vor F, dann die kleinste SHA-256.
- **Weggelassene Zeilen:** umgerechnete Werte, Werte auf Anfrage bei den Autoren, spätere Messzeitpunkte, Teilmaße und Empathie-Zeilen mit genau 0 (oft Platzhalter für „nicht signifikant“).
- **Schon benutzt** ist jede Arbeit, deren PMCID irgendwo im Repo steht: in Dateinamen überall, in Inhalten ohne die Volltexte selbst (deren Literaturlisten zählen nicht). Das sind 15.412
  Kennungen, auch bloße Suchtreffer; das ist strenger als nötig. Die Liste bleibt lokal, ihre Prüfsumme steht in `volltexte.json`.
- **Schwächen, die bleiben:** Ob eine Metaanalyse einen Wert umgerechnet hat, verraten nicht alle Dateien. Bei K bestätigt die gedruckte Zelle den Wert. „identity“ und „sport performance“ sind weite
  Bezeichnungen; passt die Beschriftung nicht eindeutig, entsteht kein K-Fall.

## Änderungen nach dem Festlegen, vor dem Auswahllauf

Bis hierhin wurde in keiner Teststudie eine Zelle gesucht.

- **Reihenfolge der Schranken:** Besteht K2 die Gegenprobe nicht, fällt es jetzt vor Vorrang und Höchstzahlen weg. Vorher hätte ein später gestrichener K2-Fall einen K1-Fall verdrängen können.
- **Zuordnung:** PMID und DOI aus den Verlagslinks der Literaturliste werden gelesen, Sternchen und besondere Bindestriche im Namen stören nicht mehr. Die Regel selbst ist gleich geblieben.
- **Bekannte Grenze:** `gruppen.py` prüft F erst nach K2. Entfällt K2 ganz, wird eine solche Arbeit nicht mehr auf F geprüft. Das kann F verkleinern, nie vergrößern.

## Nachholen der 118 Ausfälle

Festgehalten **vor der ersten neuen Abfrage**. Der Nutzer hat das Nachholen ausdrücklich freigegeben.

- **Anlass:** Die 118 fielen durch Serverfehler aus, nicht durch eine inhaltliche Prüfung. Liste und Fehler stehen in `nachholen.json`.
- **Vorwissen, offen gesagt:** Die Entscheidung fiel, nachdem feststand, dass die ersten 236 nicht reichen. Sie liefern 28 neue, frei lizenzierte Arbeiten, davon 20 aus einer Metaanalyse (Sport).
  Mit höchstens 8 K-Fällen je Metaanalyse sind das höchstens 8 + 8 = 16 statt der nötigen 20. Das folgt allein aus der Zahl der Arbeiten. Kein Volltext einer Teststudie war geladen, keine Zelle gesucht.
- **Umfang:** genau diese 118, ein Durchgang mit derselben `suche.py` (höchstens drei Versuche je Abruf). Was dann noch ausfällt, bleibt ausgefallen. Die übrigen 236 werden nicht neu abgefragt.
- **Unverändert:** Suchabfragen, Regeln, Höchst- und Mindestzahlen, die 11 aufgenommenen und die 11 abgelehnten Metaanalysen. Neue Datensätze werden nach denselben Gründen aufgenommen oder abgelehnt
  und festgeschrieben, bevor ein Volltext einer Teststudie geladen wird.
- **Danach** folgt genau ein Auswahllauf. Reicht er nicht, ist Stopp.
