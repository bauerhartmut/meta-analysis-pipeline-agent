# Phase 21 — Gold-Referenz v4

Kein Modellaufruf. Keine Änderung an Toleranzen, Prompt oder Scorer. v3 ist
byte-identisch geblieben (SHA-256 `7f981c3474f6…` vor und nach dem Lauf).

## Ergebnis

| Status | Effekte | Anzahl |
|---|---|---:|
| vollständig (7/7 belegt) | S001/R001, S004/R001, S007/R001, S007/R002 | **4** |
| teilweise | S002/R001, S002/R002, S003/R001, S003/R002, S005/R001 | 5 |
| `unresolvable_reference` | S004/R002 | 1 |
| `quelle_fehlt` | S006/R001, S006/R002 | 2 |

Gegenüber Phase 20 sind zwei Zeilen von „teilweise" zu „vollständig"
aufgestiegen (S007/R001, S007/R002). S003 ist belegt, aber nicht vollständig.

## Schritt 1 — S004/R002: `unresolvable_reference`

Das Goldpaar ist keine Zelle, sondern ein Zeilenmix:

| Wert | Spalte | Zeile | Fundstelle |
|---|---|---|---|
| `3.85 (0.87)` | AI (treatment) | Perceived Susceptibility | S004.txt:386 |
| `3.88 (0.81)` | Human (control) | Behavioral Intention | S004.txt:393 |

Die CSV nennt als Endpunkt `behavioral intention`. Der Treatment-Wert gehört
damit zu einem anderen Endpunkt als der Kontrollwert. Beide Zahlen sind
einzeln lokalisierbar — als Paar ist die Effektzeile nicht berechenbar. Die
Zeile bleibt im Bestand, aber als `unresolvable_reference` markiert, nicht
gelöscht und nicht künstlich zusammengeführt.

## Schritt 2 — S002/R001: Zelle unbestimmt

Tabelle A.10, dritte Kontrastspalte `Chatbot vs. Human` mit `0.014 (0.020)`
sind belegt (S002.txt:1025-1026, 1032). Das Zeilenlabel steht im Textlayer
versetzt auf eigenen Zeilen (1027-1034); welche Endpunktzeile zu 0,014
gehört, ist nicht entscheidbar. Status: Zelle unbestimmt, nicht geraten.

## Schritt 3 — S003: belegt, aber abgeleitet

S003 hat kein PDF im Bestand, aber einen vollständigen Textlayer. Die
Koeffizienten stehen nicht als Tabelle im Dokument — der Text verweist auf
`Supplementary Table 4` („Full numerical results"), die nicht im Bestand ist.
Belegt sind Kontrast, Endpunkt und Zeitpunkt aus dem Results-Absatz (Sec4):

> „… the odds of greater agreement … is +81.2% (95% confidence interval (CI)
> [+26.0%, +160.7%], P < 0.01) higher in the Human-AI (personalized)
> condition"

> „For the Human-AI (+21.9%, 95% CI [−16.2%, +77.3%], P = 0.30) … there is
> insufficient evidence to conclude a difference"

**Wichtig:** Das Gold-`odds_ratio` 1,812 bzw. 1,219 ist keine gedruckte Zahl.
Es ist `1 + 0,812` bzw. `1 + 0,219`, also aus einer relativen Odds-Zunahme
umgerechnet. Das ist zulässig und wird in v4 als `wert_abgeleitet` geführt —
aber es ist eine Ableitung, kein Originalwert.

## Schritt 4 — S007: vollständig

S007 hat ebenfalls kein PDF, aber der Textlayer nennt beide Koeffizienten im
Results-Absatz (Sec3):

> „Study 1: t(892) = 0.27, p = 0.787, b = 0.26, 95% CI = [−1.60, 2.12],
> Bayes Factor (BF01) = 24.57; Study 2: t(1501) = −0.84, p = 0.403,
> b = −0.52, 95% CI = [−1.74, 0.70]"

Damit sind Tabelle (`Supplementary Table 1a` / `2a`), Zeile (Studie 1 /
Studie 2, LLM vs. Human) und Spalte (`b`) belegt. Auch hier gilt: Das
Gold-`SE` (0,95 bzw. 0,62) ist **nicht gedruckt**, sondern aus dem 95%-CI
zurückgerechnet — `(2.12 − (−1.60)) / 3.92 = 0,949`. Zulässige Umrechnung,
in v4 als abgeleitet markiert.

## Schritt 5 — S005 und S006: nicht belegbar

**S005** hat weder PDF noch Zahlen im Textlayer. Die einzige Tabelle im
XML (`pgae034-T1`) enthält Thesenstatements („Most US drone strikes …"),
nicht die Mittelwerte. Die gesuchten Werte (51,72 / 30,75) kommen in keinem
Textbestandteil vor. Ohne PDF-Seite ist die Stelle nicht belegbar; sie bleibt
unbestimmt, nicht falsch.

**S006** hat kein Quelldokument im Bestand — weder PDF noch Textlayer. Das
ist `quelle_fehlt`, ausdrücklich kein Fehler des Extraktors.

## Koordinaten

v4 speichert je Komponente: Dokument, PDF-Seite, XML-Element-ID, Tabellenname,
Zeilenlabel, Spaltenkopf und Zitat. Seitenzahlen werden nur gesetzt, wenn
Caption **und** Datenwert auf derselben Seite stehen — sonst landet man auf
der Zitierstelle im Fließtext. Genau dieser Fehler ist beim ersten Lauf
aufgetreten: S002 Seite 10 zitiert nur („Online Appendix Table A.10
contains…"), die Tabelle steht auf Seite 28. v4 führt beide getrennt
(`pdf_seite: 28`, `zitierende_seite: 10`).

## Schritt 6 — Drei Qualitätsdimensionen, getrennt gemessen

### A — Extraction Accuracy

Anteil der als `berichtet` deklarierten Werte, die wörtlich im Textlayer
stehen: **11/11 (Quote 1,00)**.

| Effekt | berichtet | wörtlich gefunden |
|---|---:|---:|
| S001/R001 | 4 | 4 |
| S002/R001 | 2 | 2 |
| S002/R002 | 2 | 2 |
| S004/R001 | 2 | 2 |
| S004/R002 | 1 | 1 |

### B — Source Attribution Accuracy

Aus Phase 20, unverändert übernommen:

| Komponente | richtig | falsch | unbestimmt |
|---|---:|---:|---:|
| Studie | 5 | 0 | 0 |
| Tabelle | 4 | 1 | 0 |
| Kontrast | **1** | **4** | 0 |
| Spalte | **1** | **4** | 0 |
| Zeile | 1 | 2 | 2 |

Vollständige Quellenidentität: **1/5**.

### C — Statistical Interpretation Accuracy

Wurde der geforderte Statistikktyp geliefert, und sind alle Pflichtfelder
berichtet statt abgeleitet?

| Effekt | Methode | Urteil | Grund |
|---|---|---|---|
| S001/R001 | mean_sd | teilweise | `n` nur aus df abgeleitet (695) |
| S002/R001 | md_se | richtig | Koeffizient + SE |
| S002/R002 | md_se | richtig | Koeffizient + SE |
| S004/R001 | mean_sd | **falsch** | liefert `F = 13.42`, `df = 1,343` statt Mittelwerten |
| S004/R002 | mean_sd | **falsch** | derselbe F-Wert für einen anderen Endpunkt |

`13.42` ist kein erfundener Wert: Es ist der F-Wert der Zeile
`Counterarguing` (S004.txt:357) — also eine echte Zahl aus einer dritten
Zeile, die für beide S004-Effekte wiederverwendet wurde.

Bilanz: **2 richtig, 1 teilweise, 2 falsch.**

## Der eigentliche Befund

Die drei Dimensionen trennen Fehler, die ein F1-Score vermischt:

| Effekt | A Lesen | B Zuordnung | C Bedeutung |
|---|---|---|---|
| S001/R001 | 4/4 | vollständig | teilweise |
| S002/R001 | 2/2 | Kontrast falsch | richtig |
| S002/R002 | 2/2 | Tabelle, Kontrast, Zeile, Spalte falsch | richtig |
| S004/R001 | 2/2 | Kontrast, Zeile, Spalte falsch | falsch |
| S004/R002 | 1/1 | Spalte falsch | falsch |

**Keine der fünf Antworten ist in allen drei Dimensionen korrekt.**

S004 ist der klarste Fall: `13.42` steht wörtlich in der Quelle (A richtig),
aber es ist eine F-Statistik, kein Mittelwert (C falsch), sie stammt aus der
Zeile `Counterarguing` statt aus `Policy Support` (B falsch) — und derselbe
Wert wurde für zwei verschiedene Endpunkte ausgegeben. Ein reiner
Zahlenscore würde das als Treffer zählen, weil die Zahl im Dokument steht.
Genau deshalb ist die Trennung nötig.

Umgekehrt S002: Der Statistikktyp ist richtig erkannt (Koeffizient + SE),
aber der Kontrast ist der Placebo-Vergleich statt Human (B falsch). Lesen
und Bedeutung stimmen, die Zuordnung nicht.

## Was v4 nicht leistet

- **Keine Seite ohne PDF.** Für S003, S005, S006, S007 existiert kein PDF im
  Bestand; v4 führt dort Sektion und XML-Element-ID, keine Seitenzahl.
- **Dimension A ist grob.** Sie prüft wörtliches Vorkommen, nicht Richtigkeit
  der Zuordnung — eine Zahl, die anderswo im Dokument steht, besteht sie.
- **n = 5.** Die Dimensionsbilanzen gelten für die fünf bewertbaren Effekte
  aus Phase 19, nicht für alle zwölf.
- **S003 und S007 sind im Gold abgeleitet.** OR aus Prozent, SE aus CI. Das
  ist Standard, aber es bedeutet: Der Goldbestand enthält selbst Werte, die
  so nicht im Paper stehen.

## Kriterien

| # | Kriterium | |
|---|---|---|
| 1 | v3 unverändert | **erfüllt** — SHA-256 identisch, keine Schreiboperation |
| 2 | v4 versioniert, nicht überschreibend | **erfüllt** — eigene Datei, eigenes Verzeichnis |
| 3 | jede Zeile mit Status statt stillem Weglassen | **erfüllt** — 4/5/1/2, keine Zeile gelöscht |
| 4 | Fehler zeilengenau dokumentiert | **erfüllt** — S004/R002 mit beiden Fundstellen |
| 5 | Fundstellen unabhängig prüfbar | **erfüllt** — Seite, Element-ID, Tabelle, Zeile, Spalte, Zitat |
| 6 | drei Dimensionen getrennt | **erfüllt** — A 11/11, B 1/5, C 2/1/2 |
| 7 | kein Modellaufruf | **erfüllt** — reine Quellen- und Datenarbeit |

Sieben von sieben erfüllt.

**Reproduzierbarkeit:** Zwei aufeinanderfolgende Läufe erzeugen dieselbe
`referenz_v4.json` (SHA-256 `bdcfbbb8…`). v3 ist danach unverändert
(`git status` leer).

## Empfehlung

Der nächste Vision-Lauf ist erst sinnvoll, wenn zwei Dinge entschieden sind:

1. **S004/R002 bleibt `unresolvable_reference`.** Kein Ersatzwert, keine
   Rekonstruktion. Der Effekt fällt aus der Auswertung, bis jemand die
   Zielgröße festlegt — das ist eine wissenschaftliche Entscheidung, keine
   technische.
2. **S005 braucht das PDF.** Ohne Seite 3 der Originalarbeit ist die Zelle
   nicht belegbar. Beschaffung ist der einzige Hebel; Raten ist keiner.

Danach ist der Vergleich zum ersten Mal fair: vier Zeilen vollständig
definiert, fünf mit dokumentierter Lücke, eine als unberechenbar markiert,
zwei ohne Quelle. Der Agent kann ab jetzt nur noch an Stellen scheitern, die
auch ein Mensch ohne Quelle nicht treffen kann.
