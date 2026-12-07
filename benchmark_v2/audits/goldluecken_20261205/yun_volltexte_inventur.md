# Yun-Volltexte — Inventur und Wirkung auf die Ausschlüsse

Pfad: `public_benchmark/raw_data/yun_volltexte_20261121`. Read-only, erzeugt von `benchmark_v2/scripts/72_yun_volltexte_inventur.py`.

## 1. Was liegt da

| Bestand | Dateien | Bytes |
| --- | ---: | ---: |
| XML | 120 | 10.633.374 |
| Markdown v1 | 120 | 3.325.456 |
| Markdown v2 | 120 | 3.468.029 |

- XML mit `<body>`: **119** von 120; ohne Body: PMC5079604
- `<table-wrap>`: **388**, davon **329** mit parsebarer `<table>` und **59** nur Bild/leer (115 mit `graphic`)
- Records: 699, distinkte PMCIDs: 120, fehlende XML: 0

## 2. Markdown v2

- Zeichen: min 2.025, median 28.641, max 68.372, Summe 3.450.675
- Abschnitte: Abstract 119, Methods 117, Results 119 (von 120)

### Ausreißer

- `PMC5079604`: Markdown 2.025 Zeichen, Quelle 20.409 Zeichen (20.896 Bytes), XML ohne Body: ja — `public_benchmark/raw_data/yun_llm_meta_analysis/evaluation/data/no_attributes_markdown_files/PMC5079604.md`

## 3. Wirkung auf die 23 Abstract-Ausschlüsse

- **17 der 23** haben mindestens eine Goldzahl in exakter Form im Markdown v2 und wären mit dem Volltext bewertbar.
- **6** bleiben ohne Beleg: `yun2024:362`, `yun2024:514`, `yun2024:515`, `yun2024:624`, `yun2024:8`, `yun2024:9`

## 4. Warum der V2-Lauf 11 statt 6 ausschließt

Der V2-Lauf hat 11 `ohne_beleg`; Schnitt mit den 23: 6. Die 5 Differenz-Records haben die Zahl in der Benchmark-Quelle, aber nicht im Markdown v2:

| Record | PMCID | Werte | Quelle belegt | MD belegt | Ursache |
| --- | --- | --- | ---: | ---: | --- |
| `yun2024:167` | PMC5079604 | 28, 20 | 3 | 0 | `xml_ohne_body` |
| `yun2024:168` | PMC5079604 | 28, 20 | 3 | 0 | `xml_ohne_body` |
| `yun2024:442` | PMC4467620 | 8, 8 | 2 | 0 | `markdown_tabellenverlust` |
| `yun2024:443` | PMC4467620 | 8, 8 | 2 | 0 | `markdown_tabellenverlust` |
| `yun2024:444` | PMC4467620 | 8, 8 | 2 | 0 | `markdown_tabellenverlust` |

## 5. Grenzen

- Die Quelle der 23 ist `abstract_results_markdown` (Abstract + Results), nicht der XML-Body; ein Vergleich der Belegquote ist deshalb nur je Quelle gültig.
- `markdown_tabellenverlust` heißt: die Zahl steht in der Quelle als eigene Form, im Markdown v2 nicht; der Grund ist nicht je Tabelle geprüft.
- Die 6 weiter unbelegten Records sind Kandidaten für einen Gold-Audit gegen PDF/Supplement, nicht für einen Modelllauf.

