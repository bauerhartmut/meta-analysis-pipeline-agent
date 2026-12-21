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

### Ergebnis des Nachholens

Festgehalten vor der Zuordnung der neuen Datensätze. Noch immer war kein Volltext einer Teststudie geladen und keine Zelle gesucht.

| | erster Durchgang | nachgeholt | zusammen |
|---|---|---|---|
| Volltexte der Metaanalysen | 236 | 117 von 118 (einmal HTTP 500, bleibt ausgefallen) | 353 von 354 |
| davon mit Datendateien | 115 | 64 | 179 |
| Metaanalysen mit passender Tabelle | 22 | 13 | 35 |
| aufgenommen / abgelehnt | 11 / 11 | 9 / 4 | 20 / 15 |

- **Korrektur, Regel „mindestens 3 Arbeiten“:** REGELN.md nimmt nur Metaanalysen auf, zu denen mindestens 3 frei lizenzierte Arbeiten in PMC liegen. Das war im Code nicht umgesetzt. Es gilt jetzt
  für alte und neue gleich (`holen.zugelassen`). Gezählt werden verschiedene PMCIDs je Metaanalyse; früher benutzte zählen für diese Schwelle mit, werden aber danach ausgeschlossen.
- **Damit war die Zahl 16 oben zu hoch.** Von den ersten 11 erfüllt nur Sport die Regel. Der erste Durchgang konnte also höchstens 8 K-Fälle liefern. Am sicheren Stopp ohne Nachholen ändert das nichts.
- **Umgerechnete Werte, für alle gleich:** Kennzeichnet die Datei umgerechnete, erfragte oder neu berechnete Werte, fallen diese Zeilen weg. Sind sie überwiegend und nicht gekennzeichnet, wird
  abgelehnt. Ist es der kleinere Teil, wird aufgenommen; bei K muss der Wert ohnehin gedruckt in der Zelle stehen. Das betrifft vor allem Alkohol und Laufen.
- **Weggelassen** sind außerdem Partialkorrelationen, Längsschnittzeilen (Eltern), einzelne Emotionen (Gesichter), einzelne Kreativitätsmaße (Manie) und auf Körpergröße bezogene Laufmaße.
  Bei Laufen zählen nur Einzelgrößen, zu denen die Datei mindestens 7 Arbeiten nennt.
- **Gleiches Thema:** `iip` und `interpersonal` stammen aus zwei Metaanalysen über interpersonale Probleme. Die Höchstzahlen gelten je Metaanalyse; jede Arbeit zählt trotzdem nur einmal.
- **Zuordnung:** Die 397 alten Zeilen in `zuordnung_pmc.csv` bleiben unverändert, gefragt wird nur nach den neuen Datensätzen.
- **Blatt:** Bei mehrblättrigen Dateien wird das Blatt jetzt mit Namen genannt; vorher wurde immer das erste gelesen. Für die alten Datensätze sind die Zeilenzahlen gleich geblieben.

## Ergebnis: Stopp

Die Mindestzahlen sind nicht erreichbar. Das folgt allein aus der Zuordnung. **Es wurde kein Volltext einer Teststudie geladen, keine Zelle gesucht und der Auswahllauf nicht gestartet.**

| Metaanalyse mit mindestens 3 frei lizenzierten Arbeiten | neue Arbeiten | höchstens K | höchstens Fälle (K und O + F) |
|---|---|---|---|
| Sport (PMC12380335) | 20 | 8 | 13 |
| Laufen (PMC11127892) | 7 | 7 | 7 |
| Mütter (PMC12766785) | 3 | 3 | 3 |
| **zusammen** | **30** | **18** | **23** |
| **nötig** | | **20** | **32** |

- Die übrigen 17 aufgenommenen Metaanalysen haben 0 bis 2 frei lizenzierte Arbeiten in PMC. Kein Abruf ist bei der Zuordnung gescheitert.
- **Bekannter Fehler, ohne Einfluss auf den Stopp:** Namen wie „McEvoy“ werden am Großbuchstaben getrennt, und bei „van …“ gilt nur das erste Wort. Das betrifft wenige Arbeiten. Selbst wenn jede davon
  frei lizenziert wäre, käme nur Empathie mit höchstens 4 Arbeiten über die Schwelle: höchstens 27 Fälle statt 32. Bei `iip` und `interpersonal` bliebe es bei höchstens 2 und 1 Arbeiten.
- **Warum kein Auswahllauf, obwohl er vorgesehen war:** Er kann den Stopp nicht mehr ändern. Er würde aber 30 Arbeiten für jeden späteren Satz verbrauchen, denn nach REGELN.md scheidet aus, was in
  einem Auswahllauf lag. So bleiben sie ungesehen.
- Nichts wird gelockert und nichts nachgeschoben. Version 2 und 3 bleiben unverändert und ausgeschaltet. Ein neuer Satz braucht eigene, vorher festgelegte Regeln.
