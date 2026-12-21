# Bestandsaufnahme: veröffentlichte CSV-Daten als Referenz

Stand 2026-12-21. Kein Modellaufruf, Version 2 aus, der Blutdruck-Satz ist unverändert. Es wurden nur Zählungen ausgegeben, keine Korrelationswerte.

## Gesucht

`metadat` (Hilfeseiten aller Datensätze), `psymetadata`, Zenodo, OSF, dazu 40 Metaanalysen über Europe PMC, maschinell auf offene Daten durchsucht.
Die Suche ist nicht erschöpfend. Zu Aktivität und Blutdruck fand sich kein Datensatz mit einer Korrelation je Studie.

## Datensätze

| Datensatz | Zeilen | Studien | in PMC | Bemerkung |
|---|---|---|---|---|
| Einsamkeit und Gesundheit, PMC12683082, osf.io/8ab56 | 354 | 172 | 55 | Autor, Jahr, Gesundheitsmaß, r, n; **beste Wahl** |
| Persönlichkeit und Flow, PMC12988346, osf.io/ed725 | 352 | 24 | 4 | Titel, Skalen, r, N |
| Metakognition und Gesundheitsangst, PMC12266414, osf.io/yt9ds | 48 | 22 | 2 | ausführliches Codebuch |
| Schmerz bei Rückenmarksverletzung, PMC13316355, osf.io/mqx7z | 49 | 48 | 4 | nur 11 Studien eindeutig zugeordnet |
| Einsamkeit am Arbeitsplatz, PMC10824263, GitHub | 27 | 21 | 2 | |
| Teller leeren und BMI, PMC12817134, osf.io/d4zh3 | 22 | 15 | offen | Zuordnung zur Literaturliste gelang nicht |

Studien sind nach Erstautor und Jahr gezählt. „In PMC“ ist eine Untergrenze: Nicht jede Studie ließ sich eindeutig zuordnen (Einsamkeit: 148 von 172).
`dat.molloy2014` (16 Studien), `dat.bakdash2021` (79 Studien, mit DOI) und `maccann2020` (158 Studien) enthalten Korrelationen; ihre freie Verfügbarkeit
wurde nicht geprüft.

## Einsamkeit: Steht der CSV-Wert im Original?

Von 55 Studien haben 46 einen Volltext, 9 nur eine Zusammenfassung.

| Gruppe | Studien | frei lizenziert |
|---|---|---|
| K1: Betrag genau einmal in einer Korrelationstabelle, gleiches Vorzeichen | 6 | 6 |
| K2: ebenso, Vorzeichen umgekehrt | 7 | 5 |
| K3: Betrag mehrfach in Korrelationstabellen | 8 | 3 |
| KX: Korrelationstabelle, Wert nicht darin | 1 | 1 |
| O1: keine Korrelation erkennbar | 14 | 10 |
| O2: keine Korrelationstabelle, Korrelation aber im Text erwähnt | 10 | 9 |

- In Studien mit Korrelationstabelle stehen 38 von 43 CSV-Werten dem Betrag nach in einer Tabelle. Absichtlich verschobene Werte fanden sich über alle
  Studien in 88 von 303 Fällen (29 %). Ein Treffer allein beweist also nicht die richtige Zelle.
- Laut Artikel haben die Autoren Richtungen angeglichen und Odds Ratios und andere Kennzahlen in r umgerechnet. Umgekehrte Vorzeichen und nicht
  gedruckte Werte sind deshalb zu erwarten. Die CSV ist **nicht ungeprüft** als Referenz brauchbar.

## Was die CSV nicht liefert

- keine Fundstelle und keine Korrelationsart
- keinen Vermerk „nicht gedruckt“; Gruppe O folgt nur aus der Codesuche und muss belegt werden
- `auswerten.py` akzeptiert nur den menschlichen Bogen; ein CSV-Satz braucht einen eigenen Plan und eine eigene Auswertung

`kandidaten.csv` nennt die 46 Studien je Gruppe, ohne Werte. Keine davon liegt schon in einem Projekt unter `data/projekte/`.
