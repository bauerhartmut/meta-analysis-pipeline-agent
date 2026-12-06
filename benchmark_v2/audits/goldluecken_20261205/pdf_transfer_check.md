# Transfer-Check: die sieben Studien ohne JATS-XML

Read-only erzeugt von `62_pdf_transfer_check.py`, ohne Netz und ohne Modellaufrufe. Grundlage sind die im Repo vorhandenen Volltexte der v8-Records und die Klassifikation aus `xml_verfuegbarkeit.json`.

- Studien `nur_pdf`: **7** klassifiziert, davon **6** mit v8-Records
- Records: **22**, Goldzellen: **94**
- Goldzahlen im Volltext: **94** (100.0%); davon in einer Pipe-Tabellenzeile: **30**
- Modellaufrufe fuer einen einmaligen Validierungslauf: **22** (mit der Retry-Quote des 57er-Laufs rund 23 Versuche)

## Je Studie

| PMCID | Records | Goldzellen |
| --- | ---: | ---: |
| `PMC10752368` | 2 | 8 |
| `PMC12622771` | 1 | 6 |
| `PMC3543828` | 2 | 8 |
| `PMC3606881` | 1 | 4 |
| `PMC4300953` | 14 | 56 |
| `PMC8186294` | 2 | 12 |

## Je Record

| Record | PMCID | Outcome | Zeichen | Pipe-Zeilen | Captions | Gold | im Text | in Tabelle | Ziel-Felder |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `b2d41a43` | PMC4300953 | Biochemically Verified Abstinence  | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `96aa3baf` | PMC4300953 | Biochemically Verified Abstinence  | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `22296cde` | PMC10752368 | Heart Transplanted | 28880 | 0 | 3 | 4 | 4 | 0 | 4 |
| `815f988d` | PMC10752368 | Weaned Off Vasopressors | 28880 | 0 | 3 | 4 | 4 | 0 | 4 |
| `5d27b60d` | PMC12622771 | Submaximal Exercise Capacity (Exer | 38680 | 1 | 5 | 6 | 6 | 2 | 6 |
| `ac433191` | PMC3606881 | Change in Left Ventricular End-dia | 33929 | 1 | 2 | 4 | 4 | 0 | 4 |
| `5fd6607d` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `7403cc20` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `baa29093` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `bb5de6ba` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `4c7acc69` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `dd61dce5` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `cd6a8927` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `2e0f9dfe` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `a20d1c59` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `40be938c` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `abc23135` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `91fa597c` | PMC4300953 | Adverse Medication Effects | 29744 | 3 | 3 | 4 | 4 | 2 | 4 |
| `55fa776a` | PMC3543828 | Efficacy | 28997 | 0 | 2 | 4 | 4 | 0 | 4 |
| `2b5fb0e3` | PMC3543828 | Patient Global Impression of Impro | 28997 | 0 | 2 | 4 | 4 | 0 | 4 |
| `868c3023` | PMC8186294 | Eye Tracking: Fixation Count | 42584 | 4 | 2 | 6 | 6 | 0 | 6 |
| `eb7a6610` | PMC8186294 | Eye Tracking: Dwell Duration Time | 42584 | 4 | 2 | 6 | 6 | 0 | 6 |

## Ist die Architektur uebertragbar?

- **`target_fields` im Prompt: ja.** Die Felder kommen aus dem Auftrag (`gold.cells[].field`), nicht aus dem Dokument; die Records existieren bereits.
- **Belegpflicht: ja, aber ohne Tabellen-IDs.** Die Volltexte haben keine `<table-wrap>`-IDs; Zellen muessen mit `source_table_id: "text"` und einem woertlichen Zitat belegt werden — dieser Pfad existiert im Gatekeeper (`evidenz.pruefe`) und akzeptiert Zahlen im Zitat.
- **`reasoning_effort: low`: ja.** Das ist eine Lauf-Einstellung, unabhaengig vom Dokumentformat.
- **Strukturierte Tabellen: nein.** Die Tabellen liegen als Pipe-Zeilen mit `[Table n]`-Caption vor, ohne Spaltenpfade und ohne Zeilenindizes; der Spaltenkopf ist die erste Pipe-Zeile. Genau die Struktur, die im JATS-Pfad den Unterschied machte, fehlt hier.

## Grenzen

- `gold_im_text` und `gold_in_tabelle` pruefen nur, ob die Zahl irgendwo vorkommt; bei kleinen Zahlen (4, 8, 57) ist das kaum trennscharf. Beide Werte sind Obergrenzen der Erreichbarkeit, keine Trefferquote.

- `PMC10653654` ist als `nur_pdf` klassifiziert, hat aber keinen v8-Record; er zaehlt in der Klassifikation, nicht in der Record-Zahl.

- Die Retry-Quote stammt aus einem Lauf mit 57 Records und ist eine Schaetzung fuer die Aufwandsplanung, keine Messung.

