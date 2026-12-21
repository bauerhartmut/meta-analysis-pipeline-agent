# Neuer Testsatz für Version 3 gegen Version 2: Suche und Auswahl

Festgelegt am 2026-12-21, **vor der Suche**. Kein Modellaufruf. Version 2 und 3 bleiben ausgeschaltet und unverändert.

## Vier Gruppen

| Gruppe | Bedeutung | Woher die Referenz kommt |
|---|---|---|
| **K1** | Wert steht in einer Korrelationstabelle, Zeile und Spalte passen nachweislich zur Frage | Betrag und Paar aus der Datendatei (von Forschenden erfasst), Zelle vom Code bestätigt |
| **K2** | Wert steht in einer Korrelationstabelle, aber unser Code kann nur **eine** der beiden Beschriftungen zuordnen | wie K1, Zuordnung schwächer belegt |
| **O** | im ganzen Text steht keine Korrelation | Regel der früheren Auswahl |
| **F** | Korrelationstabelle mit Variable A vorhanden, gefragt ist ein B, das im ganzen Text nicht vorkommt | Wortsuche im ganzen Dokument |

**Warum K2:** K1 enthält nur Tabellen, die unser Code versteht. Version 3 liest mit verwandtem Code und wäre auf einem reinen K1-Satz bevorzugt. K2 zeigt, was außerhalb passiert.

**Warum F:** In O gibt es gar keine Korrelation, das ist leicht. F prüft die schwierige Enthaltung: Eine Matrix ist da, das gefragte Paar nicht. Dort könnte die Anweisung der Version 3
(„nenne die Beschriftungen“) zum Raten verleiten.

## Mindestzahlen, sonst wird gestoppt

- **K1 + K2 mindestens 20, davon K1 mindestens 15.** Begründung: Version 2 lag zuletzt bei 4 von 11 gedruckten Werten daneben. Bei 20 Fällen wären etwa 7 Fehler zu erwarten; behebt
  Version 3 davon 6, ohne neue zu machen, ist der Unterschied gerade noch nachweisbar (exakter McNemar-Test, p = 0,03).
- **O + F mindestens 12, davon O mindestens 5 und F mindestens 5.**
- **Gegenproben** mit verschobenen Beträgen (+0,07, +0,11, +0,13, −0,07): K1 höchstens 2 % Zufallstreffer. K2 höchstens 5 %, sonst entfällt K2 ganz und K1 muss allein 20 erreichen.
- **Höchstens** 24 K1, 10 K2, 10 O, 10 F, und höchstens 8 K und 5 O + F je Datensatz, damit kein Thema überwiegt. Bei mehr geeigneten Studien entscheidet die kleinste SHA-256 von
  `v3:` + PMCID.

**Ein Stopp ist gut möglich:** Zuletzt brachten alle Datensätze außer der Einsamkeit zusammen nur 5 K. Die Schranken werden trotzdem nicht nachträglich gelockert.

## Suche: ein Durchgang, Suchwörter fest

`suche.py` fragt Europe PMC nach frei zugänglichen Metaanalysen über Zusammenhänge. Die Abfragen stehen wörtlich im Skript. Es liest Links zu OSF, Zenodo, Figshare, GitHub und Mendeley Data
aus dem Volltext der Metaanalyse und lädt Tabellendateien (csv, tsv, xlsx, höchstens 10 MB je Datei, höchstens 25 je Ablage). Dazu kommen Tabellendateien aus dem Zusatzmaterial derselben
Metaanalyse; dessen Archiv wird nur im Arbeitsspeicher gelesen. Jeder Abruf hat höchstens 3 Versuche; was dann scheitert, gilt als nicht gelaufen und wird gezählt genannt.
Ein abgebrochener Durchgang darf mit denselben Abfragen fortgesetzt werden. Danach wird nichts nachgeschoben. Downloads sind ungeprüfte Daten und werden nur gelesen, nie ausgeführt.

**Ein Datensatz wird aufgenommen, wenn**

1. eine Zeile eine einzelne Korrelation einer Arbeit ist und eine Spalte diese als Zahl zwischen −1 und 1 enthält,
2. Arbeiten sicher zuordenbar sind: DOI, PMID oder PMCID, sonst Titel, sonst Erstautor und Jahr, wenn sie in der Literaturliste der Metaanalyse genau eine Arbeit treffen,
3. beide Variablen aus Spalten oder dem Thema der Metaanalyse als kurze Bezeichnung hervorgehen,
4. mindestens 3 Arbeiten frei lizenziert mit Volltext in PMC liegen.

Welche Datensätze passen und welche Suchwörter für Variable A gelten, wird nach Ansicht der **Datendateien**, aber **vor dem Abruf der Volltexte** in `datensaetze.py` festgelegt und committet.
Jeder abgelehnte Datensatz bekommt einen Grund.

## Ausgeschlossen

- jede Arbeit, die in einem früheren Schritt vorkam: Entwicklungsstudien, der verbrauchte Satz, Blutdruck, Einsamkeit, laufende Projekte, und alle Arbeiten, deren Volltext in einem früheren Auswahllauf lag. Dafür wird das ganze Repo neu nach den PMCIDs durchsucht,
- die neun schon benutzten Datensätze: Einsamkeit und Gesundheit sowie flow, metakognition, rueckenmark, arbeit, lesen, fuehrung, kreativ und aufschieben (Metaanalysen in `suche.py`, `BENUTZT`),
- Arbeiten ohne freie Lizenz (Abruf über die offene Schnittstelle von Europe PMC nicht möglich).

## Zuordnung zu den Gruppen (nur Code, je Arbeit eine Frage)

- **K1:** `pruefe_studie` der eingefrorenen Einsamkeits-Auswahl, unverändert: genau ein passendes Feld, kein Teilmaß, keine Welle, Betrag gleich.
- **K2:** nur wenn K1 an „kein Feld“ oder „mehrere Felder“ scheitert. Der Betrag hat mindestens zwei Nachkommastellen und steht in allen Korrelationstabellen in genau einer Zelle (oder in zwei
  gespiegelten). Zeile oder Spalte dieser Zelle nennt A oder B. Kein Teilmaß- oder Wellenwort in Zeile und Spalte.
- **O:** wie bisher.
- **F:** Arbeit ist weder K noch O. A steht als Zeilen- oder Spaltenname in einer Korrelationstabelle. B ist das erste Maß der festen Liste (Reihenfolge je Arbeit nach SHA-256), von dem **kein**
  Inhaltswort im Dokument steht: gratitude, body mass index, hand grip strength, perfectionism, religiosity, blood pressure, impulsivity, chronotype, empathy, working memory, humor, creativity.
- Die Referenz nutzt keinen Code der Version 2 oder 3. **Der Ableser der Version 3 läuft vor dem Test nicht über diese Arbeiten.**

Bei K stammt das Vorzeichen aus der gedruckten Zelle, nie aus der Datei.
