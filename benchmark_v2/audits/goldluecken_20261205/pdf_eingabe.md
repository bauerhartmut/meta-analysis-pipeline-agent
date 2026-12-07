# Stufe 5 — strukturierte Eingabe fuer die sieben PDF-Studien

Read-only erzeugt von `pdf_eingabe.py`, ohne Netz und ohne Modellaufrufe.
Geparst werden die `[Table n]`-Bloecke der `nur_pdf`-Volltexte: erste
Pipe-Zeile als Spaltenkopf, erste Spalte als Zeilenlabel, Sektionszeilen
als eigene Rasterzeile. Format und Absatzauswahl sind identisch mit dem
JATS-Pfad (`jats_tabellen.als_markdown`, `jats_eingabe.baue_eingabe`).

| Kennzahl | Wert |
| --- | ---: |
| Studien / Records | 6 / 22 |
| Goldzellen | 94 |
| in einer Pipe-Zeile, Zaehler aus Schritt 62 (`^\|`) | 30 |
| in einer **geparsten** Tabellenzelle oder im Spaltenkopf | 94 |
| im fertigen Eingabetext | 94 (100.0%) |
| davon mit **eindeutigem** Wert (steht in genau einer Zelle) | 15 |
| eindeutig **und** im Eingabetext | 15 |
| Sektionszeilen (Gruppenkoepfe) | 239 |
| Gatekeeper: ideale Antwort behalten / abgelehnt | 94 / 0 |
| Tabellen geparst / gewaehlt / ausgelassen | 63 / 62 / 1 |
| Zeichen min / median / max | 13802 / 13900 / 13980 |
| Records ueber Budget | 0 |
| Modellaufrufe fuer einen einmaligen Lauf | 22 |

## Je Record

| Record | PMCID | Gold | alt (Pipe) | strukturiert | in Eingabe | Zeichen | Tabellen (geparst/gewaehlt/aus) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `b2d41a43` | PMC4300953 | 4 | 2 | 4 | 4 | 13843 | 3/3/0 |
| `96aa3baf` | PMC4300953 | 4 | 2 | 4 | 4 | 13843 | 3/3/0 |
| `22296cde` | PMC10752368 | 4 | 0 | 4 | 4 | 13915 | 3/3/0 |
| `815f988d` | PMC10752368 | 4 | 0 | 4 | 4 | 13867 | 3/3/0 |
| `5d27b60d` | PMC12622771 | 6 | 2 | 6 | 6 | 13958 | 5/4/1 |
| `ac433191` | PMC3606881 | 4 | 0 | 4 | 4 | 13802 | 2/2/0 |
| `5fd6607d` | PMC4300953 | 4 | 2 | 4 | 4 | 13980 | 3/3/0 |
| `7403cc20` | PMC4300953 | 4 | 2 | 4 | 4 | 13891 | 3/3/0 |
| `baa29093` | PMC4300953 | 4 | 2 | 4 | 4 | 13900 | 3/3/0 |
| `bb5de6ba` | PMC4300953 | 4 | 2 | 4 | 4 | 13971 | 3/3/0 |
| `4c7acc69` | PMC4300953 | 4 | 2 | 4 | 4 | 13973 | 3/3/0 |
| `dd61dce5` | PMC4300953 | 4 | 2 | 4 | 4 | 13885 | 3/3/0 |
| `cd6a8927` | PMC4300953 | 4 | 2 | 4 | 4 | 13977 | 3/3/0 |
| `2e0f9dfe` | PMC4300953 | 4 | 2 | 4 | 4 | 13973 | 3/3/0 |
| `a20d1c59` | PMC4300953 | 4 | 2 | 4 | 4 | 13889 | 3/3/0 |
| `40be938c` | PMC4300953 | 4 | 2 | 4 | 4 | 13890 | 3/3/0 |
| `abc23135` | PMC4300953 | 4 | 2 | 4 | 4 | 13891 | 3/3/0 |
| `91fa597c` | PMC4300953 | 4 | 2 | 4 | 4 | 13894 | 3/3/0 |
| `55fa776a` | PMC3543828 | 4 | 0 | 4 | 4 | 13893 | 2/2/0 |
| `2b5fb0e3` | PMC3543828 | 4 | 0 | 4 | 4 | 13978 | 2/2/0 |
| `868c3023` | PMC8186294 | 6 | 0 | 6 | 6 | 13941 | 2/2/0 |
| `eb7a6610` | PMC8186294 | 6 | 0 | 6 | 6 | 13903 | 2/2/0 |

## Was der Schritt klaert

- Der alte Wert **30/94** war kein Befund ueber die Tabellen, sondern ein Fehler des Zaehlers: `^\s*\|.*\|` trifft nur Kopfzeilen, weil die Koerperzeilen ihre Zellen mit `" | "` ohne fuehrendes Pipe trennen.
- Nach dem Parsen stehen **94/94** Goldzahlen in einer Tabellenzelle oder einem Spaltenpfad.
- Im fertigen Eingabetext stehen **94/94** (100.0%).
- Von den 94 Goldzellen haben **15** einen Wert, der in genau einer Zelle steht (Trennschaerfe); alle anderen sind Zahlen wie 0, 4 oder 28, die in fast jeder Tabelle vorkommen. Der Zuwachs von 30 auf 94 ist damit vor allem ein Nachweis, dass die Zeilen **gedruckt vorliegen und gelesen werden** — nicht, dass die Zelle richtig zugeordnet wird.
- Gatekeeper-Gegenprobe: eine **richtige** Antwort je Goldzelle (gedruckte ID `Table n`, Zelltext als Zitat) wird **94/94** Mal behalten, 0 Mal abgelehnt. Die `[Table n]`-IDs sind also belegfaehig; `source_table_id: "text"` bleibt der Rueckfallpfad fuer Zellen aus dem Fliesstext.

## Grenzen

- Zellenzahl und Zahlenwert werden geprueft, nicht die Zeilen- und
  Spaltenzuordnung. Eine Zahl an der falschen Stelle gilt hier als
  „vorhanden"; die Zuordnung ist die Frage des Netzlaufs.
- Die im PDF-Text verlorenen `colspan`-Gruppen werden nicht
  rekonstruiert: PMC3606881, Table 2 druckt den Kopf `Placebo` ueber
  sechs Spalten, im Text steht er einmal. Diese Spalten heissen im
  Markdown `Spalte n`, bis eine sichere Regel existiert.
- Fussnoten der Tabellen fehlen: die Volltexte setzen Marker (`†`)
  inline, aber drucken keinen Fussnotenblock.
- Der Text ist gebaut und gemessen, nicht im Modell erprobt.

