# Goldschema 2.2.0 — Vorschlag

Status: **Vorschlag**, keine Goldänderung, keine Schemaänderung im Code.
Grundlage: `adjudikation.md` (28 `A_gold_unvollstaendig`, 10 `B_typ_widerspruch`).

## Warum eine Schemaänderung und nicht eine Promptänderung

Die 38 geprueften Zeilen zeigen drei getrennte Probleme:

1. **Statistiktyp.** 37 Zeilen fuehren einen LS-Mean, eine einen Median. Das
   Gold kennt nur `*_mean` und `*_standard_deviation`. Ein korrekt extrahierter
   LS-Mean kann deshalb nicht als richtig gewertet werden.
2. **Streuungsmass.** Bei 37 Zeilen ist die gedruckte Streuung ein
   Standardfehler, nicht eine Standardabweichung. Das Schema hat kein
   `*_standard_error`-Feld, also wird der Unterschied unsichtbar.
3. **Analysepopulation.** Bei 23 Zeilen steht am Wert eine andere Fallzahl als
   im Gold (NCT01855919: 200/209 bzw. 210 am Wert, 226/230 im Gold). Beide
   Zahlen sind korrekt, sie bezeichnen aber verschiedene Populationen.

Bei 10 Zeilen kommt ein vierter Fall dazu: die Registry sagt
`least_squares_mean`, die Publikation druckt `Mean (SD)`. Hier widersprechen
sich zwei Quellen, und ein Schema ohne Provenienz kann diesen Widerspruch nicht
ausdruecken.

## Felder (abgestimmte Namen)

Ein Wert ist ein Objekt, nicht eine Zahl in einer Spalte:

```json
{
  "value": -5.53,
  "statistic_type": "mean",
  "dispersion_type": "standard_deviation",
  "dispersion_value": 12.037,
  "sample_size": 258,
  "analysis_population": "safety_population",
  "timepoint": "week_26",
  "analysis_method": "observed",
  "provenance": {
    "source": "publication",
    "table": 2,
    "row": "Systolic Δ",
    "column": "Dulaglutide 1.5 mg, Week 26",
    "quote": "Mean (SD) vital signs | -5.53 (12.037)",
    "verified": true
  }
}
```

Wertebereiche:

| Feld | Werte |
| --- | --- |
| `statistic_type` | `mean`, `least_squares_mean`, `median`, `events` |
| `dispersion_type` | `standard_deviation`, `standard_error`, `ci95`, `range`, `none` |
| `analysis_population` | `randomised`, `full_analysis_set`, `safety_population`, `per_protocol`, `mitt`, `analysed` |
| `timepoint` | studieeigener Zeitpunkt, z. B. `week_26`, `final_visit` |
| `analysis_method` | `MMRM`, `LOCF`, `BOCF`, `m-BOCF`, `observed`, `unbekannt` |
| `provenance.source` | `publication`, `supplement`, `registry` |
| `provenance.verified` | boolesch; `true` nur nach menschlicher Sichtpruefung |

Regeln:

- Genau ein `statistic_type` je Wert; ein LS-Mean ist nie ein `mean`.
- `dispersion_type` beschreibt das Gedruckte. Eine Zahl aus `Mean (SD)` wird
  `standard_deviation`, auch wenn die Registry `se` behauptet (siehe
  `typkonflikt_pruefung.md`, zehn Zeilen aus NCT01648582).
- `sample_size` ist die Fallzahl, die zum Wert gehoert (die Zahl am Wert). Die
  randomisierte Gruppengroesse bleibt als eigenes Feld erhalten, damit beide
  Populationen unterscheidbar sind.
- `analysis_method` ist Pflicht, sobald eine Tabelle mehrere Methoden fuehrt
  (NCT01855919: MMRM, LOCF, BOCF, m-BOCF mit vier verschiedenen Werten).
- Nur Werte mit `verified: true` duerfen als Gold gelten, gegen das bewertet
  wird.

## Mehrere Schaetzer, drei Fallzahlen, Quellenkonflikt

Eine Zeile ist nicht ein Wert, sondern eine Menge von Schaetzungen zu einem
Outcome und Zeitpunkt. NCT01855919 fuehrt in einer Tabelle vier Methoden mit
vier verschiedenen Werten:

```json
{
  "outcome": "BPI average pain change from baseline",
  "timepoint": "week_14",
  "estimates": [
    {"analysis_method": "MMRM", "value": -2.43, "statistic_type": "least_squares_mean",
     "dispersion": [{"type": "standard_error", "value": 0.11}],
     "n_randomized": 232, "n_analyzed": 209, "n_in_cell": 209},
    {"analysis_method": "LOCF", "value": -2.29, "statistic_type": "least_squares_mean",
     "dispersion": [{"type": "standard_error", "value": 0.11}],
     "n_randomized": 232, "n_analyzed": 230, "n_in_cell": 230}
  ]
}
```

Die drei Fallzahlen bedeuten Verschiedenes und duerfen nicht in einem Feld
verschwinden:

| Feld | Bedeutung | NCT01855919 Duloxetin |
| --- | --- | ---: |
| `n_randomized` | randomisierte Gruppe | 232 |
| `n_analyzed` | Population der Analyse (hier FAS) | 230 |
| `n_in_cell` | Fallzahl in der Zelle hinter dem Wert | 209 (MMRM), 230 (LOCF) |

`dispersion` ist eine Liste, weil eine Zeile mehrere Streuungsmasse drucken kann
(SE und 95-%-KI, SD und Spanne).

## Quellenkonflikt

Wenn zwei Quellen denselben Wert mit verschiedenen Labels fuehren, wird das
dokumentiert statt aufgeloest:

```json
{
  "conflict": {
    "type": "statistic_type",
    "sources": [
      {"source": "publication", "claim": "mean", "quote": "Mean (SD) vital signs", "table": 2},
      {"source": "registry", "claim": "least_squares_mean",
       "quote": "LS means of change from baseline were calculated using a MMRM"}
    ],
    "resolution": "open"
  }
}
```

### Konflikttypen

Ein Widerspruch ist nicht automatisch ein Extraktionskonflikt. Drei Situationen
sind zu unterscheiden, und die vorhandenen Belege entscheiden, welche vorliegt:

| Situation | Bedeutung | `conflict.type` |
| --- | --- | --- |
| 1 | beide Quellen meinen denselben Schaetzer, benennen ihn verschieden | `label_disagreement` |
| 2 | die Quellen meinen verschiedene Schaetzer (anderes Estimand) | `estimand_disagreement` |
| 3 | eine Quelle hat Wert oder Bezeichnung fehlerhaft uebernommen | `source_transcription_error` |
| — | verschiedene Populationen | `population_disagreement` |
| — | verschiedene Zahlen zum selben Schaetzer | `numeric_disagreement` |
| — | Belege reichen fuer keine der Zeilen | `unresolved` |

Stand NCT01648582 nach Phase 3: `unresolved`. Die Publikation druckt
`Mean (SD)`, die Registry beschreibt `LS means ... MMRM`, der Zahlenwert ist in
beiden Quellen derselbe. Damit ist weder `label_disagreement` (dann muesste ein
Label nachweislich falsch sein) noch `estimand_disagreement` (dann muessten zwei
verschiedene Zahlen vorliegen) belegt. `source_transcription_error` bleibt eine
Vermutung ohne Beleg.

`resolution` ist `open` oder `decided` mit Begruendung. Ein offener Konflikt wird
im Scorer **nicht** als Extraktionsfehler gewertet, sondern separat ausgewiesen —
sonst muss das Modell einen Widerspruch erraten, den die Quellen selbst nicht
aufloesen.

## Bewertung

Zwei Kennzahlen getrennt ausweisen:

- **Numerische Trefferquote**: wie heute, Zahl innerhalb der Toleranz.
- **Semantische Trefferquote**: Zahl richtig **und** `statistic` richtig
  **und** Streuungstyp richtig.

Eine Extraktion, die `-2.43` als `mean` mit SD `0.11` liefert, ist numerisch ein
Treffer und semantisch falsch. Die heutige Metrik kann diesen Unterschied nicht
sehen — das ist der Grund, warum F1 0.942 ueber die bereinigten Zeilen keine
semantische Leistung ist.

## Versionierung und Reihenfolge

1. Gold 2.2.0 als eigene Version anlegen, alte Werte unveraendert mitschreiben
   (additive Migration, kein Ueberschreiben).
2. Laufkonfiguration pinnt die Goldversion. Ohne Pin ist ein Vergleich zwischen
   Laeufen nicht zulaessig.
3. Alte Metrik weiter berichten, semantische Metrik zusaetzlich.
4. Test-Split bleibt unangetastet; die zwei Zeilen aus NCT00811395 bleiben
   `audit_exposed` und werden im Ergebnis separat ausgewiesen.

## Offene Entscheidungen (menschlich, nicht technisch)

1. **NCT01648582**: Registry sagt LS-Mean, Tabelle sagt `Mean (SD)`. Welche
   Quelle gilt fuer das Gold? Ohne diese Entscheidung bleiben 10 Zeilen
   `B_typ_widerspruch`.
2. **NCT01855919**: `n_randomisiert` (226/230) und `n_analysiert` (200/209)
   beide fuehren, oder nur eine der beiden mit Regel?
3. **NCT00941798**: Median mit Spannweite — `range_lower`/`range_upper`
   uebernehmen, oder Zeile aus dem Gold nehmen?
4. **Toleranz**: gilt sie weiter fuer gerundete Werte (0.06 vs 0.0601), und
   getrennt je Statistiktyp?

## Nicht Teil dieses Vorschlags

Keine Promptänderung, keine Neumessung, keine Goldedition. Die Reihenfolge
bleibt: Adjudikation → Schema → Neumessung.
