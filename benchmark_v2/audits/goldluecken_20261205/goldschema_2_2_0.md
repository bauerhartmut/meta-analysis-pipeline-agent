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

## Felder

Je Arm einer Zeile:

| Feld | Typ | Bedeutung |
| --- | --- | --- |
| `mean` | Zahl | arithmetischer Mittelwert |
| `least_squares_mean` | Zahl | adjustierter Mittelwert (LS-Mean) |
| `median` | Zahl | Median |
| `standard_deviation` | Zahl | SD |
| `standard_error` | Zahl | SE |
| `ci_lower` / `ci_upper` | Zahl | Grenzen des 95-%-KI |
| `range_lower` / `range_upper` | Zahl | Spannweite (bei Median) |
| `n_randomisiert` | Ganzzahl | randomisierte Gruppe |
| `n_analysiert` | Ganzzahl | Fallzahl der Analyse, wie am Wert gedruckt |
| `analysis_method` | Text | `MMRM`, `LOCF`, `BOCF`, `m-BOCF`, `observed`, … |

Regeln:

- Genau eines von `mean`, `least_squares_mean`, `median` ist gesetzt.
- Streuung nur, wenn sie gedruckt ist: SE nie in `standard_deviation` ablegen.
- `n_analysiert` nur, wenn die Zahl in derselben Zelle oder Spalte steht wie
  der Wert. Sonst bleibt das Feld leer und `n_randomisiert` traegt die
  Gruppengroesse.
- `analysis_method` ist Pflicht, sobald eine Tabelle mehrere Methoden fuehrt
  (NCT01855919: MMRM, LOCF, BOCF, m-BOCF mit vier verschiedenen Werten).

## Provenienz

Zusaetzlich je Wert, nicht je Zeile:

```json
{
  "value": -2.43,
  "statistic": "least_squares_mean",
  "spread": {"type": "se", "value": 0.11},
  "n_analysiert": 209,
  "analysis_method": "MMRM",
  "provenance": {
    "source": "publication",
    "table": "Table 2",
    "row": "MMRM",
    "column": "Week 14 LS Mean Change ± SE (n)",
    "quote": "-2.43 ± 0.11 (209)",
    "verified": "manual"
  }
}
```

`source` unterscheidet `publication`, `supplement`, `registry`. `verified` steht
auf `manual`, sobald ein Mensch die Stelle gelesen hat; nur solche Werte duerfen
als Gold gelten, gegen die bewertet wird.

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
