# Datenwoerterbuch

Zwei Schemata:

- `effect_row.schema.json`: eine Effektzeile (Clean Gold, Challenge oder
  Values-only).
- `study.schema.json`: ein Studienrecord je Datensatz.

Beide sind Draft 2020-12. Die Validierung in `scripts/05_validate.py` prueft
Struktur, Typen, Enums und zusaetzlich die semantische Re-Derivation aus den
Registry-Rohdaten und der PMC-XML.

## Datensaetze

| `dataset` | `row_id` | Bedeutung |
| --- | --- | --- |
| `clean_gold` | `CG-####` | vollstaendig gebundene, einfache Endpunktzeile |
| `challenge_set` | `CH-####` | vollstaendig gebunden, mit Komplexitaetsmerkmal |
| `values_only` | `VO-####` | Werte gedruckt, aber Arm/N/Zeitpunkt nicht vollstaendig belegt; **kein Gold** |

## Effektzeile

| Feld | Bedeutung |
| --- | --- |
| `row_id` | `CG-####`, `CH-####` oder `VO-####` |
| `dataset` | `clean_gold`, `challenge_set` oder `values_only` |
| `study_id` | NCT-ID, identisch mit `source.reference` |
| `identification` | PMID, PMCID, DOI, Journal, Lizenzklasse, XML-SHA-256, Publikationstitel |
| `population` | Populationsbeschreibung aus dem Registry-Outcome |
| `outcome.name` | Outcome-Titel aus dem Registry |
| `outcome.type` | `continuous` oder `binary` |
| `outcome.param_type` | `MEAN`, `LEAST_SQUARES_MEAN`, `MEDIAN`, `COUNT_OF_PARTICIPANTS`, `NUMBER` |
| `outcome.unit_original` | gedruckte Einheit, unveraendert |
| `outcome.unit_normalized` | kanonische Schreibweise (klein, µ zu u, ohne Punkt) |
| `outcome.timepoint` | `timeFrame`, bei Klassen zusaetzlich der Klassen-Titel |
| `outcome.assessment` | `endpoint`, `baseline`, `change_from_baseline` |
| `outcome.class_title`, `category_title` | Qualifier aus der Registry-Struktur |
| `intervention` / `comparator` | Armobjekt, siehe unten |
| `source` | Registry-Zeiger: NCT, SHA-256, Outcome-/Klassen-/Kategorie-Index, groupIds, Denom-Index, Feldpfad |
| `publication_location` | Evidenzstufe, Tabelle, Zeile, Spalten, Publikationszellen, Flags |
| `verification.status` | `table_verified`, `text_verified` oder `unbound` |
| `challenge_tags` | Komplexitaetsmerkmale, z. B. `multi_arm`, `streuung_se`, `subgruppe` |

### Armobjekt

| Feld | Bedeutung |
| --- | --- |
| `label` | Outcome-Gruppentitel aus dem Registry |
| `arm_label` | zugehoerige Armgruppe (exakte Labelgleichheit, Klammer-Alias erlaubt) |
| `arm_type` | `EXPERIMENTAL`, `PLACEBO_COMPARATOR`, `ACTIVE_COMPARATOR`, `SHAM_COMPARATOR`, `NO_INTERVENTION`, `OTHER` |
| `n` | Gruppengroesse aus `denoms` |
| `value` | zentraler Wert (Mittelwert, Median, LS-Mittel oder Ereigniszahl) |
| `value_type` | `mean`, `least_squares_mean`, `median`, `events` |
| `mean`, `sd` | nur gesetzt, wenn `value_type=mean` und `spread_type=sd` |
| `events` | nur bei binaeren Outcomes |
| `spread`, `spread_type` | Streuung ausser SD (`se`, `ci95`, `iqr`, `range`, `none`) |
| `ci_lower`, `ci_upper` | Grenzen bei 95-%-KI |
| `printed` | exakt gedruckte Zeichenketten aus dem Registry; Grundlage der Pruefung |

### Publikationsort

| Feld | Bedeutung |
| --- | --- |
| `tier` | `table_row_bound`, `table_row`, `table_arm_rows`, `table_row_values_only`, `text_values_only` |
| `table_index`, `row_index`, `second_row_index` | Zeiger in die JATS-Tabelle |
| `table_label` | Tabellenlabel/Caption |
| `columns` | Datenspalten der gebundenen Werte |
| `cells` | je Arm die konkrete Publikationszelle `{column, text}`; der gedruckte Publikationswert |
| `text_excerpt` | Satzausschnitt bei Text-Evidenz |
| `match_kind` | `zeile_alle_werte`, `arm_zeilen` oder `satz` |
| `labels_in_table` | Armidentitaet im Tabellenkopf gefunden |
| `labels_in_pub` | Armidentitaet im Publikationstext gefunden |
| `labels_in_sentence` | Armidentitaet im selben Satz gefunden |
| `timepoint_ok` | Zeitpunkt in Zeilenlabel, Header oder Qualifier belegt |
| `n_in_pub` | Gruppengroesse in der Publikation gefunden |
| `n_in_table` | Gruppengroesse in derselben Tabelle gefunden |
| `outcome_anchor` | Outcome-Anker in derselben Zeile/dem selben Satz |

## Semantik

- `value` ist immer der Registry-Wert; `printed` ist die gedruckte Form.
- Der Publikationswert wird je Arm in `cells` gespeichert. Bei Goldzeilen ist
  er identisch mit dem Registry-Wert; die Zelle belegt die Fundstelle.
- Nicht gefundene Registry-Werte stehen in `audits/diskordanzen.jsonl`.
- `null` bedeutet "nicht berichtet" oder "nicht anwendbar", nie "null".
- Clean Gold verlangt: Endpunkt, ein Messsatz, genau ein Experimental- und
  ein Komparatorarm, Mittelwert+SD oder Ereignisse, Tabellenzeile mit zwei
  getrennten Datenspalten, Armidentitaet (Tabelle oder Text), N (Tabelle oder
  Text) und Zeitpunkt belegt. Text-only ist kein Clean Gold.
- Challenge Set: dieselbe Goldprovenienz, mindestens ein
  Komplexitaetsmerkmal.
- Values-only: Werte gedruckt, aber mindestens eine Bindungsbedingung fehlt;
  `verification.status = unbound`. Nicht als Gold verwenden.
- Diskordanzen werden nicht harmonisiert.

## Evidenzstufen

| Stufe | Bedeutung |
| --- | --- |
| `table_row_bound` | alle Armwerte in einer Zeile, Arm-Labels in der Tabelle, N belegt |
| `table_row` | alle Armwerte in einer Zeile, Arm-Labels im Text, N belegt |
| `table_arm_rows` | je Arm eine Zeile mit Label und Werten, N belegt |
| `table_row_values_only` | Werte in einer Zeile, Arm-Labels oder N nicht belegt |
| `text_values_only` | Werte in einem Satz; kein Gold |
