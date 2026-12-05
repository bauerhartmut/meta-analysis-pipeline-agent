# Goldkorrekturen: Protokoll und Bogen

Status: Bogen angelegt, **leer**. Der kanonische Snapshot `2026-12-05_2134`
bleibt unveraendert; Korrekturen werden protokolliert, nicht rueckwirkend
eingerechnet.

## Regel

1. Eine Korrektur braucht **zwei unabhaengige Bewertungen** (`bogen_a.csv`,
   `bogen_b.csv`). Weichen sie ab, entscheidet eine dritte Person
   (`adjudikation_noetig.csv`).
2. Jede Korrektur wird in `goldkorrekturen.csv` eingetragen, mit alter und neuer
   Fassung, Publikationsstelle, Begruendung und Kennung der pruefenden Person.
3. **Kein Eintrag aendert `records.jsonl` oder den Snapshot.** Ein korrigierter
   Goldstandard ist eine neue Version mit eigenem Hash und eigenem Snapshot.
4. Bis dahin gilt: Kennzahlen gegen den unkorrigierten Goldstandard, mit dem
   Hinweis, dass X Faelle zur Korrektur anstehen.

## Spalten

| Spalte | Inhalt |
| --- | --- |
| `nr` | laufende Nummer, fortlaufend |
| `record_id` | Fall |
| `feld` | betroffene Goldzelle (`intervention_mean` usw.) |
| `arm` | `intervention` oder `comparator` |
| `gold_wert_alt` | Wert im kanonischen Snapshot |
| `gold_wert_neu` | adjudizierter Wert, leer wenn nur „unvollstaendig" |
| `korrekturart` | `wert`, `arm`, `zeitpunkt`, `statistiktyp`, `population`, `streichung` |
| `publikation` | Studie, Tabelle, Zeile, Zelltext wie gedruckt |
| `begruendung` | ein bis drei Saetze, warum |
| `pruefer_a`, `pruefer_b` | Kennungen der beiden Bewertungen |
| `adjudiziert_von` | nur bei Konflikt |
| `datum` | ISO-Datum |
| `status` | `offen`, `bestaetigt`, `verworfen` |

## Auswertung

`35_goldkorrekturen.py` liest den Bogen und berichtet je Korrekturart die Zahl
der bestaetigten Faelle sowie den Anteil an den 209 Records und an den 810
Goldzellen. Solange der Bogen leer ist, meldet es das ausdruecklich statt Nullen
als Ergebnis auszugeben.

Keine dieser Zahlen erlaubt eine Hochrechnung: die 38 Auditfaelle sind gezielte
Typkonflikte, keine Zufallsstichprobe des Goldstandards.
