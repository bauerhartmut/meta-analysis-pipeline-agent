# Phase 21 — Gold-Referenz v4

Kein Modellaufruf. Keine Änderung an Toleranzen, Prompt oder Scorer. v3 ist
byte-identisch geblieben (SHA-256 `7f981c3474f6…` vor und nach dem Lauf).

## Ergebnis

| Status | Effekte | Anzahl |
|---|---|---:|
| vollständig (7/7, alle Belege im Bestand) | S001/R001, S004/R001 | **2** |
| vollständig, Tabelle nur zitiert | S007/R001, S007/R002 | 2 |
| teilweise | S002/R001, S002/R002, S003/R001, S003/R002, S005/R001 | 5 |
| `unresolvable_reference` | S004/R002 | 1 |
| `quelle_fehlt` | S006/R001, S006/R002 | 2 |

Die Trennung `vollständig` / `vollständig_zitiert` ist neu. S007 ist
inhaltlich vollständig belegt — Tabelle, Zeile, Spalte und beide Werte
stehen im Text —, aber die zitierte Supplementary Table 1a/2a liegt nicht im
Bestand. Das als „vollständig" ohne Zusatz zu führen wäre derselbe
Anspruch-Beleg-Bruch, den diese Phase aufdeckt.

## Schritt 1 — S004/R002: `unresolvable_reference`

Das Goldpaar ist keine Zelle, sondern ein Zeilenmix:

| Wert | Spalte | Zeile | Fundstelle |
|---|---|---|---|
| `3.85 (0.87)` | AI (treatment) | Perceived Susceptibility | S004.txt:386 |
| `3.88 (0.81)` | Human (control) | Behavioral Intention | S004.txt:393 |

Die CSV nennt als Endpunkt `behavioral intention`. Der Treatment-Wert gehört
damit zu einem anderen Endpunkt als der Kontrollwert. Beide Zahlen sind
einzeln lokalisierbar — als Paar ist die Effektzeile nicht berechenbar. Die
Zeile bleibt im Bestand, aber markiert, nicht gelöscht und nicht künstlich
zusammengeführt.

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
umgerechnet. Zulässig, in v4 als `wert_abgeleitet` geführt — aber eine
Ableitung, kein Originalwert.

## Schritt 4 — S007: vollständig, Tabelle nur zitiert

Der Textlayer nennt beide Koeffizienten im Results-Absatz (Sec3):

> „Study 1: t(892) = 0.27, p = 0.787, b = 0.26, 95% CI = [−1.60, 2.12],
> Bayes Factor (BF01) = 24.57; Study 2: t(1501) = −0.84, p = 0.403,
> b = −0.52, 95% CI = [−1.74, 0.70]"

Tabelle (`Supplementary Table 1a` / `2a`), Zeile (Studie 1 / Studie 2,
LLM vs. Human) und Spalte (`b`) sind belegt. Auch hier ist das Gold-`SE`
(0,95 bzw. 0,62) **nicht gedruckt**, sondern aus dem 95%-CI zurückgerechnet:
`(2.12 − (−1.60)) / 3.92 = 0,949`. Zulässige Umrechnung, als abgeleitet
markiert.

## Schritt 5 — S005 und S006: nicht belegbar

**S005** hat weder PDF noch Zahlen im Textlayer. Die einzige Tabelle im XML
(`pgae034-T1`) enthält Thesenstatements („Most US drone strikes …"), nicht
die Mittelwerte; 51,72 / 30,75 kommen in keinem Textbestandteil vor. Ohne
Originalseite nicht belegbar — unbestimmt, nicht falsch.

**S006** hat kein Quelldokument im Bestand — weder PDF noch Textlayer.
`quelle_fehlt`, ausdrücklich kein Fehler des Extraktors.

## Koordinaten

v4 bindet jede Zeile an eine **Dokumentversion**: `dokument` nennt Datei,
Typ und SHA-256 der Quelle (PDF, sonst Textlayer). Eine Fundstelle gilt damit
für genau diese Datei, nicht für „irgendein PDF dieses Namens".

Je Komponente speichert v4: PDF-Seite, XML-Element-ID, Tabellenname,
Zeilenlabel, Spaltenkopf, Zellbereich und Zitat. Seitenzahlen werden nur
gesetzt, wenn Caption **und** Datenwert auf derselben Seite stehen — sonst
landet man auf der Zitierstelle im Fließtext. Genau dieser Fehler ist beim
ersten Lauf aufgetreten: S002 Seite 10 zitiert nur („Online Appendix Table
A.10 contains…"), die Tabelle steht auf Seite 28. v4 führt beide getrennt
(`pdf_seite: 28`, `zitierende_seite: 10`).

Zellbereiche gibt es nur, wo Tabelle, Zeile und Spalte belegt sind:
S001 (`Table 1, Zeile 'Overall', Spalten 'Claude M (SD)' (2) und 'Human M (SD)' (3)`),
S002/R002 (`Table A.11, Zeile 'Scale DVs', Spalte 'Chatbot vs. Human Coefficient | SE'`)
und S004/R001 (`Table 2, Zeile 'Policy Support', Spalten 'Human M (SD)' (2) und 'AI M (SD)' (3)`).
Für S002/R001, S003 und S007 fehlt die Zeile oder die Tabelle im Bestand —
dort steht `null` statt einer erfundenen Koordinate.

Wo eine Tabelle nur zitiert ist, trägt die Komponente `beleg_art: "zitiert"`
und `im_bestand: false`. `belegt` heißt dann: Die Quelle nennt diese Tabelle
nachweislich, ihr Inhalt liegt aber nicht im Bestand. Genau deshalb heißt der
Status dieser Zeilen `vollstaendig_zitiert` und nicht `vollstaendig`.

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

Diese Dimension prüft **Vorkommen, nicht Zuordnung**: Eine Zahl aus der
falschen Zeile besteht sie. Genau das passiert bei S004 (siehe unten).

### B — Source Attribution Accuracy

S004/R002 ist als unberechenbar markiert; Kontrast und Spalte werden dort
als `nicht_bewertbar` geführt, nicht als Fehler (`not_applicable` zählt nie
als Fehler).

| Komponente | richtig | falsch | unbestimmt | nicht bewertbar |
|---|---:|---:|---:|---:|
| Studie | 5 | 0 | 0 | 0 |
| Tabelle | 4 | 1 | 0 | 0 |
| Kontrast | **1** | **3** | 0 | 1 |
| Spalte | **1** | **3** | 0 | 1 |
| Zeile | 1 | 2 | 2 | 0 |

- Vollständige Quellenidentität (alle bewertbaren Komponenten richtig): **0/5**
- Ohne Falschangabe (Phase-20-Zählung, unbestimmt erlaubt): **1/5**

Beide Zahlen sind gültig und messen Verschiedenes: Die erste fragt „ist die
Identität vollständig", die zweite „hat das Modell etwas Falsches behauptet".

### C — Statistical Interpretation Accuracy

Wertvergleich gegen Gold, einheitenbewusst (Anteil ↔ Prozent), plus Prüfung,
ob der geforderte Statistikktyp geliefert wurde.

| Effekt | Methode | Urteil | Grund |
|---|---|---|---|
| S001/R001 | mean_sd | teilweise | Mittelwerte und SD richtig (0,6752 / 0,2021 / 0,5991 / 19,44), aber `n` = 695 statt 354 — der df |
| S002/R001 | md_se | **falsch** | `0.125 / 0.016` statt `0.014 / 0.027` |
| S002/R002 | md_se | **falsch** | `0.125 / 0.016` statt `−0.059 / 0.025` |
| S004/R001 | mean_sd | **falsch** | liefert `F = 13.42`, `df = 1,343` statt Mittelwerten |
| S004/R002 | mean_sd | **falsch** | derselbe F-Wert für einen anderen Endpunkt |

Bilanz: **0 richtig, 1 teilweise, 4 falsch.**

**Neuer Befund:** S002/R001 und S002/R002 erhalten vom Modell **dieselbe
Schätzung** `0.125 / 0.016`. Die beiden Effekte sind verschiedene Kontraste
mit verschiedenen Goldwerten; das Modell hat sie nicht unterschieden. Das
ist kein Lesefehler, sondern ein Zuordnungsfehler auf Effektebene.

`13.42` ist ebenfalls keine Erfindung: Es ist der F-Wert der Zeile
`Counterarguing` (S004.txt:357) — eine echte Zahl aus einer dritten Zeile,
für beide S004-Effekte wiederverwendet.

## Der eigentliche Befund

| Effekt | A Lesen | B Zuordnung | C Bedeutung |
|---|---|---|---|
| S001/R001 | 4/4 | ohne Falschangabe, nicht vollständig | teilweise |
| S002/R001 | 2/2 | Kontrast falsch | falsch |
| S002/R002 | 2/2 | Tabelle, Kontrast, Zeile, Spalte falsch | falsch |
| S004/R001 | 2/2 | Kontrast, Zeile, Spalte falsch | falsch |
| S004/R002 | 1/1 | nicht bewertbar | falsch |

**Keine der fünf Antworten ist in allen drei Dimensionen korrekt.** Und die
Dimensionen trennen sauber, was ein F1-Score vermischt:

- **S004**: Zahl wörtlich richtig gelesen (A), aber falscher Statistikktyp
  (C) aus falscher Zeile (B). Ein Zahlenscore zählt das als Treffer.
- **S002**: Statistikktyp richtig erkannt (Koeffizient + SE), aber der
  Kontrast ist der Placebo-Vergleich statt Human (B), und die Werte gehören
  zu keinem der beiden Effekte (C).
- **S001**: Quellen vollständig richtig, Werte richtig — nur `n` ist der df
  (C). Der einzige Fall, in dem die Zuordnung trägt.

Damit ist die Ausgangsthese dieser Phase belegt: Lesen gelingt (11/11),
Zuordnung und statistische Bedeutung nicht (0 von 5 vollständig richtig und
0 von 5 richtig in Dimension C).

## Zwei Defekte im Goldbestand

1. **S004/R002 mischt zwei Endpunkte** (Schritt 1). `unresolvable_reference`.
2. **S001 mischt Einheiten.** `M_treatment` 0,6752 und `SD_treatment` 0,2021
   stehen in Anteilen, `M_control` 0,5991 ebenfalls — aber `SD_control`
   steht als 19,44 in Prozent. Der Goldwert ist intern inkonsistent. Genau
   deshalb war der einheitenblinde Scorer aus Phase 16 hier falsch (TP 1 /
   FP 9). v4 dokumentiert den Defekt, ändert ihn aber nicht.

## Was v4 nicht leistet

- **Keine Seite ohne PDF.** Für S003, S005, S006, S007 existiert kein PDF;
  v4 führt dort Sektion und XML-Element-ID, keine Seitenzahl.
- **Dimension A ist grob.** Sie prüft wörtliches Vorkommen, nicht die
  Zuordnung — eine Zahl aus der falschen Zeile besteht sie (S004 zeigt es).
- **n = 5.** Die Dimensionsbilanzen gelten für die fünf bewertbaren Effekte
  aus Phase 19, nicht für alle zwölf.
- **S003 und S007 sind im Gold abgeleitet.** OR aus Prozent, SE aus CI. Das
  ist Standard, aber der Goldbestand enthält damit selbst Werte, die so
  nicht im Paper stehen.

## Kriterien

| # | Kriterium | |
|---|---|---|
| 1 | v3 unverändert | **erfüllt** — SHA-256 identisch, keine Schreiboperation |
| 2 | v4 versioniert, nicht überschreibend | **erfüllt** — eigene Datei, eigenes Verzeichnis |
| 3 | jede Zeile mit Status statt stillem Weglassen | **erfüllt** — 2/2/5/1/2, keine Zeile gelöscht |
| 4 | Fehler zeilengenau dokumentiert | **erfüllt** — S004/R002 mit beiden Fundstellen |
| 5 | Fundstellen unabhängig prüfbar | **teilweise** — 9 Zeilen mit Seite oder Element-ID, davon 4 mit wörtlichem Zitat; für S002/R001, S003, S005, S006 keine Zelle, für S007 keine Tabelle im Bestand |
| 6 | drei Dimensionen getrennt | **erfüllt** — A 11/11, B 0/5 (1/5 ohne Falschangabe), C 0/1/4 |
| 7 | kein Modellaufruf | **erfüllt** — reine Quellen- und Datenarbeit |

Sechs erfüllt, eines teilweise.

**Reproduzierbarkeit:** Zwei aufeinanderfolgende Läufe erzeugen dieselbe
`referenz_v4.json` (SHA-256 `05d160064e403640…`). v3 ist danach unverändert —
`git status` zeigt für `data/meta_nachbau/phase14_referenzvalidierung/` keine
Änderung (andere, ältere Arbeitsbaumänderungen im Repo bleiben unberührt).

## Empfehlung

1. **S004/R002 bleibt `unresolvable_reference`.** Kein Ersatzwert, keine
   Rekonstruktion. Der Effekt fällt aus der Auswertung, bis jemand die
   Zielgröße festlegt — eine wissenschaftliche Entscheidung, keine technische.
2. **S001 braucht eine Einheitenentscheidung.** Der Goldbestand mischt
   Anteile und Prozent in derselben Zeile. Das ist unabhängig von jeder
   Modellfrage und sollte vor dem nächsten Vergleich bereinigt werden — in
   v5, nicht durch Überschreiben von v4.
3. **S005 braucht das PDF.** Ohne Originalseite ist die Zelle nicht belegbar.
   Beschaffung ist der einzige Hebel; Raten ist keiner.

Danach ist der Vergleich zum ersten Mal fair: zwei Zeilen vollständig
belegt, zwei inhaltlich vollständig mit zitierter Tabelle, fünf mit
dokumentierter Lücke, eine als unberechenbar markiert, zwei ohne Quelle.
