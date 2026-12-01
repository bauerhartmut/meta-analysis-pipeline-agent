# Phase 22 — Architekturprototyp

Kein Modellaufruf. Kein neuer Prompt. Die Interpretation wird aus der
Extraktion herausgelöst und zu einer prüfbaren Rechenaufgabe gemacht.

**Architekturregel (ab jetzt verbindlich):**
Das Modell darf einen statistischen Zusammenhang vorschlagen. Einen Effekt
erzeugen darf nur ein vollständiger Vertrag, dessen **Auswahl** alle
Kohärenzprüfungen besteht. Validator und Konstruktion lesen dieselbe Auswahl
— es gibt keinen zweiten Eigentümer für „der gewählte Wert".

## Die vier Schichten

| Schicht | Was sie tut | Wo im Code |
|---|---|---|
| 1 Evidence Extraction | Modell liest Tabellen und Text, liefert Rohwerte mit Fundstelle | Phase 19 (`lauf.json`) |
| 2 Statistical Interpretation | Vertrag, Kandidaten, Auswahl: welcher Endpunkt, welche Arme, welcher Statistikktyp | `vertrag_bauen`, `kandidaten_bauen`, `auswaehlen` |
| 3 Deterministic Validator | Python prüft Einheiten, Feldtypen, Rechenregeln, Kohärenz | `resolver`, `validator` |
| 4 Effect Construction | Effekt entsteht nur aus der geprüften Auswahl | `konstruiere` |

Schicht 2 ist die einzige, in der ein Modell später mitspielt. Schicht 3 und
4 sind reines Python — reproduzierbar, ohne Temperatur, ohne Prompt.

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
| S003/R001, S003/R002 | nein | Zeile |
| S004/R001 | **ja** | – |
| S004/R002 | nein | Zeile |
| S005/R001 | nein | Zeile, Zeitpunkt |
| S006/R001, S006/R002 | nein | Zeile, Zeitpunkt |
| S007/R001, S007/R002 | **ja** | – |

Das ist kein Rückschritt, sondern die ehrliche Obergrenze: Ohne belegte Zeile
gibt es keinen Auftrag, den ein Validator prüfen könnte. Die Lücke liegt in
der Referenz, nicht im Validator.

## Schritt 2 — Einheitliches Kandidatenschema

Jeder Kandidat trägt: `feld`, `statistik` (M, SD, n, diff, SE, OR, F, df),
`wert`, `einheit`, `tabelle`, `zeile`, `spalte`, `zeitpunkt`, `herkunft`.
Damit ist ein Kandidat kein Zahlenfetzen, sondern eine Aussage mit Adresse
und Statustyp.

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
`Chatbot`, ist aber nicht der Vertragskontrast. Eine naive Teiltreffer-Logik
hätte `Human vs. Placebo` als Kontrollarm akzeptiert, weil „Human" im Text
steht. Test T8 sichert das ab.

Dabei ist ein Fehler aufgefallen und behoben: Der Vertrag für S002/R001
lautete zunächst `control = "Human , dritte Kontrastspalte"`, weil der
Klammerausdruck entfernt wurde, der Fließtext aber stehen blieb. Mit diesem
Vertrag hätte der Resolver auch die **richtige** Spalte verworfen. Jetzt
schneidet `arm_name()` am Komma und prüft danach.

## Schritt 3b — Die Auswahlstufe

Zwischen Pool und Prüfung sitzt `auswaehlen()`: je Pflichtfeld genau ein
Kandidat, und zwar nur aus Spalten, die der Resolver dem Vertrag zuordnet.

Das schließt zwei Lücken:

1. **Kein Bypass.** Vorher las der Validator das erste Vorkommen eines Feldes,
   die Konstruktion das letzte. Ein zweiter `M_treatment`-Wert am Ende des
   Pools erzeugte einen Effekt aus einer Zahl, die nie geprüft wurde
   (reproduziert: 5,82 statt 0,04). Jetzt gilt: zwei Kandidaten für dasselbe
   Feld sind `V14_mehrdeutig`, keine Auswahl nach Reihenfolge.
2. **Der Pool darf Störwerte enthalten.** Eine F-Statistik aus derselben
   Tabelle stört nicht mehr, solange sie nicht ausgewählt wird. Genau das
   verlangt der Kandidatenvergleich: erst alle plausiblen Kandidaten, dann
   eine gemeinsame Prüfung der ausgewählten.

Die Auswahl bindet außerdem **Feld an Arm**: `M_treatment` darf nur aus einer
Treatment-Spalte kommen, `M_control` nur aus der Kontrollspalte, und bei
`md_se` müssen beide Werte aus derselben Kontrastspalte stammen. Ohne diese
Bindung tauscht ein vertauschtes Paar stillschweigend die Arme — der Effekt
bekommt das falsche Vorzeichen und besteht trotzdem jede Kohärenzprüfung.
Genau das war im dritten Audit reproduzierbar (`−0,04` statt `+0,04`); jetzt
greift V18.

## Schritt 4 — Kohärenzvalidator

17 Prüfungen je Effekt, jede mit eigenem Code:

| Code | Prüfung |
|---|---|
| V1 | Vertrag unvollständig |
| V2 | Pflichtfeld nicht in der Auswahl |
| V3 | Wert nicht `berichtet` (abgeleitet) |
| V4 | Zeilenlabel ≠ Zielzeile (falscher Endpunkt) |
| V5 | Zeitpunkt widerspricht dem Vertrag |
| V6 | Arm/Kontrast nicht auflösbar |
| V7 | Statistikktyp passt nicht zur Methode |
| V8 | Pflichtfelder aus verschiedenen Zeilen |
| V9 | Pflichtfelder aus verschiedenen Tabellen |
| V10 | Einheit von M und SD inkohärent |
| V11 | Platzhalter als Zeilenlabel (`outcome_var`) |
| V12 | Wert unplausibel (SD ≤ 0, n < 2) |
| V14 | Mehrere Kandidaten für dasselbe Pflichtfeld |
| V15 | Feld vorhanden, aber in einer Nicht-Vertragsspalte |
| V16 | Tabelle widerspricht dem Vertrag |
| V17 | Wert nicht als Zahl lesbar (verweigert statt abzustürzen) |
| V18 | Feld nicht aus der Spalte seines eigenen Arms |

Dazu eine Querschnittsprüfung **V13**: dieselbe Schätzung für zwei
verschiedene Effekte. Sie läuft über den ganzen Korpus, nicht je Zeile.

## Schritt 5 — Die gespeicherten Phase-19-Antworten erneut geprüft

**0 von 5 Antworten werden freigegeben.**

| Effekt | Resolver | Verstöße |
|---|---|---|
| S001/R001 | aufgelöst | V2, V15, V18 — `n` steht nur in der Spalte `t (df)`, also der df, und damit in keiner Armspalte |
| S002/R001 | widerspruch | V1 — Zeile fehlt im Vertrag |
| S002/R002 | widerspruch | V1 — Zeitpunkt fehlt im Vertrag |
| S004/R001 | unbestimmt | V2, V6, V7, V18 — F/df statt Mittelwerten, Spalte `Message Source` trägt keinen Arm |
| S004/R002 | unbestimmt | V1 — Zeile fehlt im Vertrag |

Der Querschnitt findet zusätzlich: **S002/R001 und S002/R002 liefern dieselbe
Schätzung `0.125 / 0.016`** (V13). Zwei verschiedene Kontraste, ein Wert.

Ein Hinweis zur Lesart: Dass S001 nur an `n` scheitert, ist kein Freispruch.
Die Antwort ist in Phase 21 schon an der Quellenidentität gescheitert; der
Validator prüft nur, ob aus **dieser** Antwort ein Effekt gebaut werden darf.

## Schritt 6 — Die Fehlerfälle als Tests

`scripts/phase22_tests.py`, **15 von 15 bestanden**: sieben bekannte
Fehlerfälle, eine Positivkontrolle, ein Resolver-Test, ein Bypass-Test,
ein Tabellentest, ein Unlesbarkeitstest, ein echter Vertragsbau-Test und
zwei Arm-Sonden.

| Fall | Erwartet | Ergebnis |
|---|---|---|
| T0 Positivkontrolle: kohärentes Paar | Freigabe | freigegeben, Effekt 0,04 (SE 0,0433) |
| T1 richtige Zahl, falscher Endpunkt | V4 | V4, V8 |
| T2 richtige Zahl, falscher Arm | V6 | V15, V18, V2, V6 |
| T3 richtige Tabelle, falscher Kontrast | V6 | V15, V18, V2, V6 |
| T4 richtiger Typ, falscher Zeitpunkt | V5 | V5 |
| T5 Mittelwerte richtig, SD aus anderer Zeile | V8 | V4, V8 |
| T6 F-Wert statt `mean_sd` | V7 | V18, V2, V6, V7 |
| T7 SE abgeleitet statt berichtet | V3 | V3 |
| T9 doppelter Wert für dasselbe Pflichtfeld | V14 | V14, V15, V2 |
| T10 kohärentes Paar aus falscher Tabelle | V16 | V16 |
| T11 Wert nicht lesbar | V17 | V17, kein Absturz |
| T8 Resolver: Placebo-Spalte | aufgelöst + `Chatbot vs. Human` | aufgelöst, Placebo verworfen |
| T12 echter Vertragsbau S002 | `Chatbot | Human` | `Chatbot | Human` |
| T13 Arme vertauscht | V18 | V15, V18, V2 |
| T14 `M_diff`/`SE_diff` aus verschiedenen Spalten | V2 | V15, V18, V2 |

Die Positivkontrolle ist der wichtigste Test: Sie zeigt, dass der Validator
nicht einfach alles ablehnt. Ein kohärentes Paar geht durch und erzeugt einen
Effekt — `M_diff = 4,21 − 4,17 = 0,04`, `SE = 0,0433` aus den berichteten
SDs und n.

T9 ist der Test, der aus dem Audit entstanden ist: Er hätte vor der
Auswahlstufe einen Effekt mit dem Wert 5,82 erzeugt. T10 und T11 schließen
die beiden Lücken, die der zweite Audit gefunden hat: eine kohärente
Zahlenmenge aus der falschen Tabelle und ein unlesbarer Wert, der vorher
abstürzte statt zu verweigern. T12 prüft den echten Vertragsbau statt eines
handgeschriebenen Test-Dicts.

## Was die Architektur an den fünf historischen Fehlern ändert

| Fehler | Neuer Fang | Schicht |
|---|---|---|
| S001: df als n | V18 + V15 — der Wert steht in der df-Spalte, also in keiner Armspalte | Auswahl |
| S002: zwei Kontraste, dieselben Werte | V6 + V13 — Placebo-Spalte und identische Schätzung | Resolver + Querschnitt |
| S004: F statt Gruppenmittel | V7 + V2 — Typ passt nicht, Pflichtfelder fehlen | Auswahl + Validator |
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
  Paar besteht alle 17 Prüfungen. Der Goldabgleich bleibt eine separate
  Schicht (Phase 21, Dimensionen A/B/C).
- **Tabellenbindung nur mit Tabellen-ID.** Nennt der Kandidat keine Nummer
  (`Results of the two-way ANOVA…`), kann V16 nicht entscheiden; das Urteil
  trägt dann `tabelle_pruefbar: false`. Eine Ablehnung wäre dort falsch, weil
  die Caption die richtige Tabelle sein kann.
- **Einheiten nur intern.** V10 vergleicht M gegen SD desselben Arms. Der
  Vertrag trägt keine Soll-Einheit, deshalb würde der S001-Einheitenmix aus
  Phase 21 hier nicht auffallen.
- **Vier von zwölf Verträgen.** Für acht Zeilen fehlt die Fundstelle; dort
  verweigert der Prototyp die Arbeit, statt zu raten.
- **Der Resolver liest Text, keine Geometrie.** Bei verschmolzenen
  Spaltenköpfen (S004) bleibt er bei `unbestimmt` — gewollt, aber es heißt:
  ohne saubere Kopfzeile kein Arm.
- **Keine Aussage über Modellgüte.** Es gab keinen Modellaufruf. Getestet ist
  die Entscheidungslogik, nicht das Modell.

## Kriterien

| # | Kriterium | |
|---|---|---|
| 1 | Vertrag für alle zwölf Zeilen | **erfüllt** — 12 angelegt, 4 vollständig, 8 mit benannten Lücken |
| 2 | einheitliches Kandidatenschema | **erfüllt** — 10 Felder je Kandidat |
| 3 | Kontrast-Resolver | **erfüllt** — Textpaar statt Reihenfolge, T8 |
| 4 | Kohärenzvalidator in Python | **erfüllt** — 17 Prüfungen + Querschnitt, deterministisch |
| 5 | Phase-19-Antworten neu bewertet | **erfüllt** — 0/5 freigegeben, jeder Grund benannt |
| 6 | Fehlerfälle einzeln ausgewertet | **erfüllt** — 15/15 Tests, inkl. Positivkontrolle, Bypass, Armtausch und Tabellenbindung |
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

Der größere Hebel bleibt die Referenz: Acht Zeilen ohne Vertrag sind acht
Zeilen, die kein Agent je treffen kann. Bevor der nächste Lauf kommt, sollte
S005 mit PDF belegt werden — das ist der einzige Punkt, an dem sich die Zahl
der vertragsfähigen Zeilen ohne Modellaufruf erhöhen lässt.
