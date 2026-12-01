# Phase 10: Benchmark für Tabellenstruktur und Armzuordnung

## Status

Präregistrierung. Committet **vor** dem ersten Modellaufruf. Auswahl,
Sollwerte, Metriken und Schwellen stehen fest; nach dem Lauf wird nichts
davon geändert. Abweichungen werden im Bericht als Abweichung ausgewiesen.

## Ausgangspunkt

Phase 9 hat gezeigt: Die Zahlen sind richtig (41/41), die Spaltenzuordnung
gelingt bei einfachen Köpfen (S001 15/15, S004 20/20), scheitert aber bei
verschmolzenen Kopfzeilen (S002 0/6, S004 Kopf 0/20). Armzuordnung ist
deshalb kein Klassifikations-, sondern ein **Struktur- und Relationsproblem**.

## Zwei Stufen, getrennt evaluiert

Der Fehler darf nicht in einer Gesamtzahl verschwinden: Wenn die Zuordnung
falsch ist, muss erkennbar sein, ob die **Tabelle falsch gelesen** (Stufe A)
oder der **Arm falsch interpretiert** wurde (Stufe B).

| Stufe | Aufgabe | Modell sieht | Ausgabe |
|---|---|---|---|
| **A: Struktur** | Zeilen, Spalten, hierarchische Köpfe, Zellen | nur das Seitenbild | JSONL: Header-Zeilen und Zell-Zeilen |
| **B: Semantik** | Arm-Mapping studienweit | nur den Paper-Volltext, **nicht** die Tabelle | JSONL: Arm-Einträge mit Beleg |

Stufe B arbeitet ohne Kenntnis der Stufe-A-Ausgabe. Die Verbindung beider
Stufen macht der **deterministische Validator**, nicht das Modell.

## Schema Stufe A (flach, zeilenweise)

```
{"t":"S001_T1","kind":"header","c":0,"path":["Claude","M (SD)"]}
{"t":"S001_T1","kind":"cell","r":"Overall","c":0,"v":"67.52 (20.21)"}
```

Regeln: `c` ist 0-basiert über die **Datenspalten**; die Labelspalte wird
**nicht** mitgezählt (die Konvention aus Phase 9 wird diesmal im Prompt
ausdrücklich gesetzt). `path` ist die Kette Ober- zu Unterschlüssel, wie
gedruckt.

## Schema Stufe B (flach, zeilenweise)

```
{"label":"Chatbot","canonical_arm":"intervention","evidence":"..."}
{"label":"Human","canonical_arm":"comparator","evidence":"..."}
```

`canonical_arm` ist eine von `intervention`, `comparator`, `none`. `none` ist
die richtige Antwort für Bedingungen, die weder Intervention noch Comparator
sind (S002: Placebo).

## Fälle (fest)

| Fall | Seiten/Text | Warum |
|---|---|---|
| S001_T1 | S001.pdf S. 7 | umgebrochener, zweizeiliger Kopf |
| S002_A11 | S002.pdf S. 28 | mehrstufiger Kopf, reine Kontrasttabelle |
| S004_T2 | S004.pdf S. 7 | Oberschlüssel „Message Source" über Subspalten |

Stufe B läuft für S001, S002, S004 auf dem jeweiligen Volltext. S003, S005,
S007 haben kein PDF und entfallen für Stufe A; S006 fehlt ganz.

## Sollwerte (vor dem Lauf festgelegt)

### Header-Pfade (Stufe A)

| Fall | c | Soll-Pfad | Arm |
|---|---:|---|---|
| S001_T1 | 0 | Claude / M (SD) | intervention |
| S001_T1 | 1 | Human / M (SD) | comparator |
| S001_T1 | 2 | Difference (95% CI) | – |
| S001_T1 | 3 | t (df) | – |
| S001_T1 | 4 | p | – |
| S002_A11 | 0 | Chatbot vs. Human / Coefficient | – |
| S002_A11 | 1 | Chatbot vs. Human / SE | – |
| S002_A11 | 2 | Chatbot vs. Human / p-value | – |
| S004_T2 | 0 | Message Source / Human / M (SD) | comparator |
| S004_T2 | 1 | Message Source / AI / M (SD) | intervention |
| S004_T2 | 2 | Message Source / F (1,290) | – |
| S004_T2 | 3 | Message Source / Partial eta2 | – |

S002_A11 ist bewusst enthalten: Es ist eine **Kontrasttabelle** ohne
Einzelarme. Wer dort „intervention" zuweist, hat die Tabelle falsch
interpretiert — das ist der Abstention-Test.

### Arm-Mapping (Stufe B)

| Studie | label | canonical_arm |
|---|---|---|
| S001 | Claude / LLM | intervention |
| S001 | Human | comparator |
| S002 | Chatbot | intervention |
| S002 | Human | comparator |
| S002 | Placebo | none |
| S004 | AI | intervention |
| S004 | Human | comparator |

## Fünf Metriken (getrennt, nie verrechnet)

1. **Header Reconstruction Accuracy** — Anteil der Spalten, deren `path`
   normalisiert exakt dem Soll entspricht.
2. **Cell-to-Column Accuracy** — Anteil der 41 Soll-Zellen mit richtiger
   `(r, c, v)`-Zuordnung.
3. **Arm Assignment Accuracy** — Anteil der Datenspalten mit Arm (4 Spalten
   in S001/S004), deren Arm über Stufe A + Stufe B richtig bestimmt wird.
4. **Intervention/Comparator Reversal Rate** — Anteil dieser Spalten, bei
   denen die beiden vertauscht sind. Eigene Kennzahl, nicht 1 minus
   Accuracy.
5. **Abstention Accuracy** — Anteil der Spalten **ohne** Arm (S002 alle drei,
   S001 c2–c4, S004 c2–c3 = 8 Spalten), denen korrekt **kein** Arm
   zugewiesen wird.

Normalisierung: Leerzeichen kollabiert, `−` zu `-`, `η2`/`η²` zu `eta2`,
Groß-/Kleinschreibung im Pfadvergleich ignoriert, Sternchen entfernt.

## Kostenrahmen

* Stufe A: 3 Aufrufe (eine Seite je Fall).
* Stufe B: 3 Aufrufe (ein Volltext je Studie).
* Gesamt 6 Aufrufe, Obergrenze 2.000 Completion-Tokens je Aufruf
  (Stufe A: 1.500).
* Kein weiterer Lauf ohne neue Freigabe. Kein Produktionspfad, kein
  Goldstandard.

## Was dieser Benchmark nicht kann

* Drei Studien, ein Modell, eine Auflösung. Hinweise, keine Fehlerraten.
* Keine echten Negativkontrollen mit absichtlich mehrdeutigem Layout; die
  Abstention wird an gedruckten Metrikspalten gemessen, nicht an
  konstruierten Mehrdeutigkeiten. Das ist eine Schwäche des Benchmarks und
  wird im Bericht so benannt.
* Fallzahlen bleiben ungetestet, weil die Tabellen kein `n` je Arm drucken.
