# Datenwoerterbuch

Zwei Schemata:

- `effect_row.schema.json`: eine Effektzeile (Clean Gold oder Challenge).
- `study.schema.json`: ein Studienrecord je Datensatz.

Beide sind Draft 2020-12. Die Validierung in `scripts/05_validate.py` prueft
Struktur, Typen, Enums und zusaetzlich die semantische Re-Derivation aus den
Registry-Rohdaten und der PMC-XML.

## Effektzeile

| Feld | Bedeutung |
| --- | --- |
| `row_id` | `CG-####` (Clean Gold) oder `CH-####` (Challenge) |
| `dataset` | `clean_gold` oder `challenge_set` |
| `study_id` | NCT-ID, identisch mit `source.reference` |
| `identification` | PMID, PMCID, DOI, Journal, Lizenzklasse, Publikationstitel |
| `population` | Populationsbeschreibung aus dem Registry-Outcome |
| `outcome.name` | Outcome-Titel aus dem Registry |
| `outcome.type` | `continuous` oder `binary` |
| `outcome.param_type` | `MEAN`, `LEAST_SQUARES_MEAN`, `MEDIAN`, `COUNT_OF_PARTICIPANTS`, `NUMBER` |
| `outcome.unit_original` | gedruckte Einheit, unveraendert |
| `outcome.unit_normalized` | kanonische Schreibweise (klein, µ zu u, ohne Punkt) |
| `outcome.timepoint` | `timeFrame`, bei Klassen zusätzlich der Klassen-Titel |
| `outcome.assessment` | `endpoint`, `baseline`, `change_from_baseline` |
| `outcome.class_title`, `category_title` | Qualifier aus der Registry-Struktur |
| `intervention` / `comparator` | Armobjekt, siehe unten |
| `source` | Registry-Zeiger: NCT, SHA-256, Outcome-/Klassen-/Kategorie-Index, groupIds, Denom-Index, Feldpfad |
| `publication_location` | Evidenzstufe, Tabellenindex, Zeilenindex, Spalten, Label-/N-/Outcome-Flags |
| `verification.status` | `table_verified` oder `text_verified` |
| `challenge_tags` | Komplexitaetsmerkmale, z. B. `multi_arm`, `streuung_se`, `subgruppe` |

### Armobjekt

| Feld | Bedeutung |
| --- | --- |
| `label` | Outcome-Gruppentitel aus dem Registry |
| `arm_label` | zugehoerige Armgruppe (exakte Labelgleichheit) |
| `arm_type` | `EXPERIMENTAL`, `PLACEBO_COMPARATOR`, `ACTIVE_COMPARATOR`, `SHAM_COMPARATOR`, `NO_INTERVENTION`, `OTHER` |
| `n` | Gruppengroesse aus `denoms` |
| `value` | zentraler Wert (Mittelwert, Median, LS-Mittel oder Ereigniszahl) |
| `value_type` | `mean`, `least_squares_mean`, `median`, `events` |
| `mean`, `sd` | nur gesetzt, wenn `value_type=mean` und `spread_type=sd` |
| `events` | nur bei binaeren Outcomes |
| `spread`, `spread_type` | Streuung ausser SD (`se`, `ci95`, `iqr`, `range`, `none`) |
| `ci_lower`, `ci_upper` | Grenzen bei 95-%-KI |
| `printed` | exakt gedruckte Zeichenketten aus dem Registry; Grundlage der Pruefung |

## Semantik

- `value` ist immer der Registry-Wert; `printed` ist die gedruckte Form.
- Der Publikationswert wird nicht dupliziert: Clean Gold verlangt exakte
  Gleichheit, deshalb ist der gedruckte Publikationswert identisch mit dem
  Registry-Wert. Die Publikationsseite wird als Fundstelle gespeichert;
  nicht gefundene Werte stehen in `audits/diskordanzen.jsonl`.
- Numerische Felder sind JSON-Zahlen; die exakte Form steht in `printed`.
- `null` bedeutet "nicht berichtet" oder "nicht anwendbar", nie "null".
- Clean Gold verlangt: Endpunkt, ein Messsatz, Mittelwert+SD oder Ereignisse,
  Tabellenzeile mit Armbezug, N und Outcome-Anker in der Publikation.
- Challenge Set: dieselbe Goldprovenienz, mindestens ein Komplexitaetsmerkmal.
- Diskordanzen werden nicht harmonisiert; sie stehen in
  `audits/diskordanzen.jsonl`.

## Evidenzstufen

| Stufe | Bedeutung |
| --- | --- |
| `table_row_bound` | alle Armwerte in einer Zeile, Arm-Labels in der Tabelle, N in der Publikation |
| `table_row` | alle Armwerte in einer Zeile, Arm-Labels im Text, N in der Publikation |
| `table_arm_rows` | je Arm eine Zeile mit Label und Werten, N in der Publikation |
| `table_row_values_only` | Werte in einer Zeile, Arm-Labels nicht gefunden |
| `text_values_only` | Werte in einem Satz, Outcome-Anker im Satz |
