# Phase 22 — Architekturprototyp

Kein Modellaufruf. Kein neuer Prompt. Die Interpretation wird aus der
Extraktion herausgelöst und zu einer prüfbaren Rechenaufgabe gemacht.

**Architekturregel (ab jetzt verbindlich):**
Das Modell darf einen statistischen Zusammenhang vorschlagen. Einen Effekt
erzeugen darf nur ein vollständiger Vertrag, der alle Kohärenzprüfungen
besteht. Keine Zahl wird befördert, weil sie plausibel aussieht.

## Die vier Schichten

| Schicht | Was sie tut | Wo im Code |
|---|---|---|
| 1 Evidence Extraction | Modell liest Tabellen und Text, liefert Rohwerte mit Fundstelle | Phase 19 (`lauf.json`) |
| 2 Statistical Interpretation | Vertrag + Kandidaten: welcher Endpunkt, welche Arme, welcher Statistikktyp | `vertrag_bauen`, `kandidaten_bauen` |
| 3 Deterministic Validator | Python prüft Einheiten, Feldtypen, Rechenregeln, Kohärenz | `resolver`, `validator` |
| 4 Effect Construction | Effekt entsteht nur aus freigegebenen Eingaben | `konstruiere` |

Schicht 2 ist die einzige, in der ein Modell später noch mitspielt. Schicht 3
und 4 sind reines Python — reproduzierbar, ohne Temperatur, ohne Prompt.

## Schritt 1 — Interpretationsvertrag für zwölf Zeilen

Jeder Vertrag sagt vor der Tabellenlektüre, was gebraucht wird: Zielgröße,
Zeitpunkt, Treatment, Control, Zeilenlabel, Spalten, Methode, Pflichtfelder
und die erlaubte Herkunft (`berichtet`).

**4 von 12 Zeilen sind vertragsfähig.**

| Effekt | vertragsfähig | fehlt |
|---|---|---|
| S001/R001 | **ja** | – |
| S002/R001 | nein | Zeile |
| S002/R002 | nein | Zeitpunkt |
| S003/R001, S003/R002 | nein | Zeile, Spalte |
| S004/R001 | **ja** | – |
| S004/R002 | nein | Zeile |
| S005/R001 | nein | Zeile, Spalte, Zeitpunkt |
| S006/R001, S006/R002 | nein | Zeile, Spalte, Zeitpunkt |
| S007/R001, S007/R002 | **ja** | – |

Das ist kein Rückschritt, sondern die ehrliche Obergrenze: Ohne belegte Zeile
gibt es keinen Auftrag, den ein Validator prüfen könnte. Die Lücke liegt in
der Referenz, nicht im Validator.

## Schritt 2 — Einheitliches Kandidatenschema

Jeder Kandidat trägt: `feld`, `statistik` (M, SD, n, diff, SE, OR, F, df),
`wert`, `einheit`, `tabelle`, `zeile`, `spalte`, `zeitpunkt`, `herkunft`,
`fundstelle`. Damit ist ein Kandidat kein Zahlenfetzen, sondern eine Aussage
mit Adresse und Statustyp.

## Schritt 3 — Kontrast-Resolver

Der Resolver ordnet Spalten über **Text** zu, nicht über Reihenfolge. Er
unterscheidet zwei Sorten von Spaltenköpfen:

- **Armspalten** (`Claude M (SD)`, `Human M (SD)`) — tragen einen Arm.
- **Kontrastspalten** (`Chatbot vs. Human`) — tragen ein Paar.

Die zweite Sorte ist der S002-Fall. Die echten Spaltenköpfe aus Tabelle A.10
lauten (S002.txt:1025-1026):

```
Chatbot vs. Placebo | Human vs. Placebo | Chatbot vs. Human
```

Der Resolver prüft das **Paar**: `Chatbot vs. Placebo` enthält zwar das Wort
`Chatbot`, ist aber nicht der Vertragskontrast. Ergebnis für die gespeicherte
Antwort: `widerspruch`, fremder Kontrast `chatbot vs. placebo`.

Eine naive Teiltreffer-Logik hätte hier `Human vs. Placebo` als Kontrollarm
akzeptiert, weil „Human" im Text steht. Genau dieser Fehler ist in Test T8
abgesichert.

## Schritt 4 — Kohärenzvalidator

13 Prüfungen, jede mit eigenem Code:

| Code | Prüfung |
|---|---|
| V1 | Vertrag unvollständig |
| V2 | Pflichtfeld fehlt |
| V3 | Wert nicht `berichtet` (abgeleitet) |
| V4 | Zeilenlabel ≠ Zielzeile (falscher Endpunkt) |
| V5 | Zeitpunkt fehlt oder widerspricht |
| V6 | Arm/Kontrast nicht auflösbar |
| V7 | Statistikktyp passt nicht zur Methode |
| V8 | Pflichtfelder aus verschiedenen Zeilen |
| V9 | Pflichtfelder aus verschiedenen Tabellen |
| V10 | Einheit von M und SD inkohärent |
| V11 | Platzhalter als Zeilenlabel (`outcome_var`) |
| V12 | Wert unplausibel (SD ≤ 0, n < 2) |
| V13 | Dieselbe Schätzung für mehrere Effekte (Querschnitt) |

## Schritt 5 — Die gespeicherten Phase-19-Antworten erneut geprüft

**0 von 5 Antworten werden freigegeben.**

| Effekt | Resolver | Verstöße |
|---|---|---|
| S001/R001 | aufgelöst | V3 (`n` = 695 abgeleitet), V5 (Zeitpunkt nicht belegt) |
| S002/R001 | widerspruch | V1 (Zeile fehlt im Vertrag) |
| S002/R002 | widerspruch | V1 (Zeitpunkt fehlt im Vertrag) |
| S004/R001 | unbestimmt | V2, V4, V5, V6, V7 |
| S004/R002 | unbestimmt | V1 (Zeile fehlt im Vertrag) |

Der Querschnitt findet zusätzlich: **S002/R001 und S002/R002 liefern dieselbe
Schätzung `0.125 / 0.016`** (V13). Zwei verschiedene Kontraste, ein Wert —
das ist kein Rundungszufall.

## Schritt 6 — Die sieben bekannten Fehlerfälle als Tests

`scripts/phase22_tests.py`, **9 von 9 bestanden** (7 Fehlerfälle, eine
Positivkontrolle, ein Resolver-Test):

| Fall | Erwartet | Ergebnis |
|---|---|---|
| T0 Positivkontrolle: kohärentes Paar | Freigabe | freigegeben, Effekt 0,04 (SE 0,0433) |
| T1 richtige Zahl, falscher Endpunkt | V4 | V4, V8 |
| T2 richtige Zahl, falscher Arm | V6 | V6 |
| T3 richtige Tabelle, falscher Kontrast | V6 | V6 |
| T4 richtiger Typ, falscher Zeitpunkt | V5 | V5 |
| T5 Mittelwerte richtig, SD aus anderer Zeile | V8 | V4, V8 |
| T6 F-Wert statt `mean_sd` | V7 | V2, V4, V6, V7 |
| T7 SE abgeleitet statt berichtet | V3 | V3 |
| T8 Resolver: Placebo-Spalte | aufgelöst + `Chatbot vs. Human` | aufgelöst, Placebo verworfen |

Die Positivkontrolle ist der wichtigste Test: Sie zeigt, dass der Validator
nicht einfach alles ablehnt. Ein kohärentes Paar geht durch und erzeugt einen
Effekt — `M_diff = 4,21 − 4,17 = 0,04`, `SE = 0,0433` aus den berichteten
SDs und n.

## Was die Architektur an den fünf historischen Fehlern ändert

| Fehler | Neuer Fang | Schicht |
|---|---|---|
| S001: df als n | V3 — `herkunft: abgeleitet` ist kein Pflichtwert | Validator |
| S002: zwei Kontraste, dieselben Werte | V6 + V13 — Placebo-Spalte und identische Schätzung | Resolver + Querschnitt |
| S004: F statt Gruppenmittel | V7 + V2 — Typ passt nicht, Pflichtfelder fehlen | Validator |
| S004/R002: Endpunkte gemischt | V1 — kein Vertrag, weil die Zeile unbestimmt ist | Vertrag |
| S007: SE aus CI | V3, falls als `berichtet` deklariert | Validator |

Vier der fünf werden **vor** der Konstruktion gestoppt, der fünfte (S004/R002)
sogar vor der Validierung, weil die Referenz selbst keine Zeile hergibt.

Eine Korrektur an der Fehlerliste: Bei **S007** stammt die SE-Ableitung aus
dem **Goldbestand**, nicht vom Agenten — das Gold rechnet `(2,12 − (−1,60)) /
3,92 = 0,949`. Der Agent hat S007 nie gesehen. Die Regel greift trotzdem:
Würde ein Agent die SE als berichtet ausgeben, fiele er unter V3.

## Was der Prototyp nicht leistet

- **Er prüft Kohärenz, nicht Wahrheit.** Ein in sich stimmiges, aber falsches
  Paar besteht alle 13 Prüfungen. Der Goldabgleich bleibt eine separate
  Schicht (Phase 21, Dimensionen A/B/C).
- **Vier von zwölf Verträgen.** Für acht Zeilen fehlt die Fundstelle; dort
  verweigert der Prototyp die Arbeit, statt zu raten.
- **Der Resolver liest Text, keine Geometrie.** Bei verschmolzenen
  Spaltenköpfen (S004) bleibt er bei `unbestimmt` — das ist gewollt, aber es
  heißt: ohne saubere Kopfzeile kein Arm.
- **Keine Aussage über Modellgüte.** Es gab keinen Modellaufruf. Getestet ist
  die Entscheidungslogik, nicht das Modell.

## Kriterien

| # | Kriterium | |
|---|---|---|
| 1 | Vertrag für alle zwölf Zeilen | **erfüllt** — 12 angelegt, 4 vollständig, 8 mit benannten Lücken |
| 2 | einheitliches Kandidatenschema | **erfüllt** — 10 Felder je Kandidat |
| 3 | Kontrast-Resolver | **erfüllt** — Textpaar statt Reihenfolge, T8 |
| 4 | Kohärenzvalidator in Python | **erfüllt** — 13 Codes, deterministisch |
| 5 | Phase-19-Antworten neu bewertet | **erfüllt** — 0/5 freigegeben, jeder Grund benannt |
| 6 | Fehlerfälle einzeln ausgewertet | **erfüllt** — 9/9 Tests, inkl. Positivkontrolle |
| 7 | kein Modellaufruf | **erfüllt** |

Sieben von sieben.

## Empfehlung

Der Prototyp ist bereit für einen kleinen Netzlauf — aber nicht mit zwölf
Zeilen. **Vier vertragsfähige Zeilen sind die einzige faire Stichprobe**
(S001, S004/R001, S007/R001, S007/R002). Ein Lauf mit fünf Effekten, von
denen vier keinen Vertrag haben, würde erneut die Referenz messen, nicht das
Modell.

Konkret: ein Lauf, vier Effekte, zwei Bedingungen — freier Extraktionsprompt
gegen Vertrag-plus-Kandidaten. Kosten: ein Lauf, rund 10–12 Aufrufe, keine
Wiederholung nötig, weil der Validator deterministisch ist. Risiko: gering,
weil ein Fehlschlag nichts überschreibt — der Validator verweigert die
Konstruktion, statt eine falsche Zahl zu liefern.

Der größere Hebel bleibt aber die Referenz: Acht Zeilen ohne Vertrag sind
acht Zeilen, die kein Agent je treffen kann. Bevor der nächste Lauf kommt,
sollte S005 mit PDF belegt werden — das ist der einzige Punkt, an dem sich
die Zahl der vertragsfähigen Zeilen ohne Modellaufruf erhöhen lässt.
