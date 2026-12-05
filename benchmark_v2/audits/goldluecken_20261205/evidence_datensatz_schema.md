# Evidenz-Datensatz je extrahierter Zelle (Schema, nicht implementiert)

Vorschlag fuer die naechste Ausbaustufe. Status: **Entwurf**. Nichts davon ist in
der Pipeline aktiv, der kanonische Snapshot bleibt unveraendert.

## Zweck

Heute traegt eine Vorhersage nur `field`, `arm`, `value` und einen Zeitpunkt-Text.
Damit ist im Nachhinein nicht pruefbar, aus welcher Zeile und Spalte der Wert
stammt — genau das macht die 57 Verortungsfehler schwer angreifbar. Ein
Evidenz-Satz je Zelle macht die Herkunft pruefbar, ohne das Gold anzufassen.

## Felder

| Merkmal | Typ | Beispiel |
| --- | --- | --- |
| `table_id` | string | `Table 2` |
| `row_label` | string | `Patients with serious asthma exacerbation` |
| `column_label` | string | `QMF149 (n=749)` |
| `outcome` | string | `Time to first serious exacerbation` |
| `timepoint` | string | `Up to 21 months` |
| `printed_text` | string | `2 (0.3%)` |
| `certainty` | enum | `eindeutig` / `mehrdeutig` |
| `reason` | string | warum mehrdeutig, falls mehrdeutig |

## Regeln

1. **Keine Zelle ohne Evidenz.** Eine Vorhersage ohne `table_id`, `row_label` und
   `printed_text` gilt als nicht belegt.
2. **`mehrdeutig` heisst keine Zelle.** Wenn zwei Zeilen dasselbe Label und
   denselben Zeitpunkt tragen und die Zahl in beiden steht, wird die Zelle nicht
   ausgegeben, sondern mit `certainty: mehrdeutig` und `reason` protokolliert.
   Das ist die Regel, die der Leseprototyp fuer NCT00811395 begruendet: dort
   teilen bis zu vier Gold-Records Outcome und Zeitpunkt.
3. **Zahlenaehe ist kein Zuordnungskriterium.** Eine Zelle wird nur ueber
   `row_label` + `column_label` + `timepoint` zugeordnet, nie ueber den Wert.
4. **Evidenz wird nicht nachtraeglich erfunden.** Wo die Quelle kein Label
   hergibt (verschmolzene Zeilen, fehlende Kopfzeile), bleibt `row_label` leer und
   `certainty` ist `mehrdeutig`.

## Ablage

Eine Datei je Lauf, `evidence.jsonl`, eine Zeile je Zelle mit
`record_id`, `field`, `arm`, `value` und den acht Feldern oben. Der bestehende
`predictions.jsonl` bleibt unveraendert; die Evidenz ist eine Zusatzspur, damit
alte Laeufe vergleichbar bleiben.

## Warum das vor einer Regel kommen muss

Ohne `row_label` ist die Zuordnung bei mehrdeutigen Tabellen nicht pruefbar, und
jede automatische Reparatur waere eine Entscheidung ohne Beleg. Mit
`certainty: mehrdeutig` wird aus einer falschen Zelle eine dokumentierte
Abstention — nach der Projektregel „Unsicher heisst abstinieren, nicht raten“.
