# Volltexte der Yun-Artikel: Ablage und erster Abgleich

Stand: 21.11.2026 · Lauf: `lade_volltexte_20261121.py --ja` · Manifest: `volltexte_manifest_20261121.json` · Ablage: `public_benchmark/raw_data/yun_volltexte_20261121/xml/` (gitignoriert)

## Download

| Größe | Wert |
|---|---:|
| Artikel angefragt | 120 |
| geladen | **120** (0 Fehler, 0 Wiederholungen nötig) |
| davon Volltext (`<body>`) | **119** |
| davon nur Abstract | 1 (`PMC5079604`) |
| mit Tabellen (`<table-wrap>`) | 114 |
| Datenmenge | 10.633.374 Bytes (10,6 MB) |
| Ablage | `public_benchmark/raw_data/yun_volltexte_20261121/xml/PMC*.xml` |

Alle 120 Dateien sind vorhanden und tragen ein `<article>`-Element; die SHA-256-Summen im Manifest stimmen mit den Dateien überein. Das Verzeichnis hat eine eigene `.gitignore` (`*` außer sich selbst), damit kein Artikeltext im Repository landet — 43 der 120 Artikel stehen unter CC BY-NC.

## Lizenzverteilung

| Gruppe | Artikel |
|---|---:|
| CC BY (4.0: 45, 2.0: 17, 3.0: 8, 2.5: 2, BY-ND 4.0: 1) | 73 |
| CC BY-NC (NC 3.0: 10, NC-SA 3.0: 10, NC 4.0: 8, NC-ND 4.0: 7, NC-ND 3.0: 6, NC 2.0: 1, NC-SA 2.5: 1) | 43 |
| unklar (`sonstige` 2, `nicht_angegeben` 2) | 4 |

## Erster Abgleich: 34 von 164

Die 164 FN der Klasse „Information im Dokument nicht vorhanden" wurden gegen die Volltexte geprüft, mit Wortgrenzen (damit `20` nicht in `120` oder `20.5` trifft):

| Ergebnis | Werte |
|---|---:|
| Zahl steht wörtlich im Volltext | **34** |
| Zahl steht auch im Volltext nicht | **130** |

Das ist eine **grobe Untergrenze der Abdeckung**, keine belastbare Messung: Der Abgleich sucht Zeichenketten im XML. Werte, die über zwei Tabellenzellen verteilt sind (`<td>2</td><td>79</td>`), als Bereich („2,6–2,9") oder in einer Abbildung stehen, werden nicht gefunden. Ein sauberer Abgleich muss die Tabellenstruktur parsen und Bereiche auflösen.

Klar ist nach diesem Lauf: **Die Beschaffbarkeit ist gelöst, die Abdeckung nicht.** Der Volltext ist für 119 Artikel da, aber er erklärt nicht automatisch die 164 fehlenden Goldwerte. Die frühere Formulierung, die Decke von 0,9409 sei „eine Korpusgrenze", ist damit zu optimistisch; sie ist eine Frage der Annotation und der Tabellenauswertung, die erst nach dem strukturierten Abgleich beantwortet werden kann.

## Grenzen

- Der Abgleich ist ein Zeichenketten-Test, kein Tabellenverständnis.
- 16 Goldwerte stammen aus dem Abstract-only-Artikel oder aus Records, deren Artikel mehrere Outcomes tragen; die Zuordnung Wert → Stelle ist nicht geprüft.
- Es wurden nur XML-Antworten gespeichert. Reine PDF-Artikel gibt es in dieser Menge nicht (119/120 Volltext).

## Nächster Schritt

Strukturierter Abgleich: Tabellen aus dem JATS-XML extrahieren, Zellen und Bereiche normalisieren, dann die 164 Werte erneut prüfen. Erst dessen Ergebnis entscheidet, ob die 0,95-Marke überhaupt erreichbar ist.
