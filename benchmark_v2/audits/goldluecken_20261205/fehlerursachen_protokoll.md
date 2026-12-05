# Fehlerursachen nach Feld und Fehlertyp — Protokoll und Bogen

Status: Bogen angelegt, **nicht ausgefuellt**. Alle Kennzahlen beziehen sich auf den
Snapshot `metrics.json` (95/209 Records), nicht auf den laufenden Rohdatenbestand. Die Zahlen entstehen erst in der
unabhaengigen Zweitpruefung; hier stehen nur Definitionen, Auswahl und
Auswertungsregel.

## Warum getrennt nach Feld

Die feldweise Auswertung zeigt zwei Fehlermodi (`kennzahlen_verbindlich.md`):

- `group_size`, `events`: Precision 0.905–0.984, aber nur 45–49 % der Goldzellen
  vorhergesagt. Fehlermodus **Unterextraktion**.
- `mean`, `standard_deviation`: 74–89 % der Goldzellen vorhergesagt, aber
  Precision 0.375 bzw. 0.458. Fehlermodus **Fehlzuordnung**: 40 von 64
  Mittelwert-Vorhersagen und 26 von 48 SD-Vorhersagen treffen nicht.

Mehr Extraktion hilft bei der zweiten Gruppe nicht; dort braucht es Zuordnung
und Verifikation. Getrennt auszuweisen ist deshalb noetig, nicht kosmetisch.

## Fehlertypen

| ID | Fehlertyp | Definition |
| --- | --- | --- |
| F1 | `falsche_zeile` | Zahl steht in der Publikation, aber in einer anderen Tabellenzeile (anderes Outcome) |
| F2 | `falsche_spalte` | richtige Zeile, falscher Arm oder falsche Zeitpunkt-Spalte |
| F3 | `falscher_zeitpunkt` | Wert gehoert zu einem anderen Zeitpunkt als dem gefragten |
| F4 | `falscher_statistiktyp` | Zahl richtig, aber mean/LS-Mean/Median verwechselt |
| F5 | `falsche_population` | Zahl aus anderer Population (FAS, Safety, Per-Protocol) |
| F6 | `wert_nicht_vorhanden` | der gefragte Wert steht nicht in der Publikation |
| F7 | `kein_fehler_goldproblem` | Vorhersage richtig, Gold unvollstaendig oder falsch |

`F7` ist der Grund, warum diese Tabelle nicht ohne die Zweitpruefung entsteht:
sonst werden Goldprobleme als Modellfehler gezaehlt.

## Auswahl

- alle Zellen mit FP oder FN aus `kennzahlen_verbindlich.md`,
- Schwerpunkt `mean` und `standard_deviation` (dort 40 bzw. 26 FP),
- zusaetzlich eine Zufallsstichprobe aus `group_size`- und `events`-FN,
  Seed 20261205, damit auch die Unterextraktion belegt ist und nicht nur die
  auffaelligen Felder.

Die Ziehung wird in `fehlerursachen_auswahl.csv` festgehalten, bevor eine Zelle
angesehen wird.

## Bogen

`fehlerursachen_bogen.csv`, Spalten:

| Spalte | Inhalt |
| --- | --- |
| `nr` | laufende Nummer |
| `record_id` | Fall |
| `feld` | betroffene Goldzelle |
| `gold_wert` | Goldwert |
| `vorhersage` | was das System geliefert hat (leer bei FN) |
| `fehlertyp` | F1–F7 |
| `beleg` | Tabelle, Zeile, Spalte, Zitat |
| `kommentar` | freie Notiz |

## Auswertung

Kreuztabelle `Feld × Fehlertyp` als Fallzahlen, dazu die Verteilung der Typen je
Feld. Keine Prozentwerte ohne Nenner; keine Hochrechnung auf den Gesamtbestand,
weil die Auswahl ueber FP/FN geschichtet ist und damit keine Zufallsstichprobe.

Ergebnis ist eine Prioritaetenliste fuer spaetere Arbeiten, keine neue
Benchmarkmessung. Bis dahin bleibt der Code eingefroren.
