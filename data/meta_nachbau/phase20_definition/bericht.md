# Phase 20: Operative Definition und Neubewertung — Bericht

Kein Modellaufruf. Die gespeicherten Phase-19-Antworten sind unverändert; die
Neubewertung steht separat in `bewertung_v2.json`, die alte in
`phase19_vision_struktur/auswertung.json`.

## 1. Operative Definition je Goldzeile

Jede Zeile trägt die sieben Komponenten
`Studie → Tabelle → Endpunkt → Zeitpunkt → Kontrast → Zeile → Spalte`,
jede mit Belegstatus und Fundstelle (`definitionen.json`).

| Effekt | vollständig belegt | fehlend |
|---|---|---|
| S001/R001 | **ja** | – |
| S002/R001 | nein | Zeile |
| S002/R002 | **ja** | – |
| S004/R001 | **ja** | – |
| S004/R002 | nein | Zeile |
| S003/R001, S003/R002 | nein | Tabelle, Endpunkt, Zeitpunkt, Kontrast, Zeile, Spalte |
| S005/R001 | nein | dito |
| S006/R001, S006/R002 | nein | dito |
| S007/R001, S007/R002 | nein | dito |

**3 von 12 Goldzeilen sind vollständig operativ definiert.** Das ist der
Befund dieser Phase: Neun Zeilen sagen nicht, welcher Kontrast, welche
Tabelle oder welcher Endpunkt gemeint ist — fünf davon, weil kein
Tabellenanker im Textlayer existiert, vier aus Definitionslücken.

## 2. Zwei Definitionsdefekte, die ich nicht glätten konnte

**S002/R001 — Zeile unbestimmt.** Der Kontrast ist belegbar
(`Chatbot vs. Human`, dritte Spalte, `S002.txt:1025-1026`), der Wert
`0,014 (0,020)` steht in Zeile 1032. Aber die Labels stehen im Textlayer
versetzt auf eigenen Zeilen (`1027-1034`); welcher Endpunkt zu 0,014 gehört,
ist daraus nicht zu entscheiden.

**S004/R002 — kein kohärentes Zellenpaar.** Das Goldpaar `3.85 (0.87)` /
`3.88 (0.81)` steht in **zwei verschiedenen Zeilen**: `3.85` in Zeile 386
(`Perceived Susceptibility`), `3.88` in Zeile 393 (`Behavioral Intention`).
Die CSV nennt als Endpunkt `behavioral intention`. Das Paar ist so nicht als
eine Zelle belegbar.

## 3. Die drei Regeln, umgesetzt

| Regel | Umsetzung |
|---|---|
| 1 Effektdefinition vor Tabellenwahl | `definitionen.json`: Kontrast, Endpunkt, Zeitpunkt vor der Tabelle |
| 2 Kontrastidentität ist Quellenidentität | Bewertung komponentenweise; Kontrast aus der **extrahierten Spalte**, nicht aus der Begründung |
| 3 keine Ableitung als Originalwert | `abgeleitet` zählt nie als `present`; Prüfung: 0 Verstöße |

## 4. Neubewertung der Phase-19-Antworten

| Effekt | Tabelle | Kontrast | Zeile | Identität vollständig |
|---|---|---|---|---|
| S001/R001 | richtig | **richtig** | richtig | **ja** |
| S002/R001 | **richtig** (A.10) | falsch (Placebo) | unbestimmt | nein |
| S002/R002 | falsch (A.10 statt A.11) | falsch | falsch | nein |
| S004/R001 | richtig | falsch | falsch | nein |
| S004/R002 | richtig | falsch | unbestimmt | nein |

| Kennzahl | Wert |
|---|---|
| Quellenidentität vollständig korrekt | **1/5** |
| Komponente Tabelle | 4 richtig / 1 falsch |
| Komponente Kontrast | **1 richtig / 4 falsch** |
| Komponente Zeile | 1 richtig / 2 falsch / 2 unbestimmt |
| Werttreue v2 (einheitenbewusst, Armspalte geprüft) | 4/6 (5 UNSCORABLE) |
| `abgeleitet` als `present` | 0 |

**Der entscheidende Befund:** Die Tabelle ist bei vier von fünf Effekten
richtig — **der Kontrast nur bei einem**. S002/R001 hatte in Phase 19 die
richtige Tabelle (A.10) und wurde als „falsche Tabelle" gezählt; tatsächlich
war der Kontrast falsch (Placebo statt Human). Genau diese Verwechslung
verhindert Regel 2.

## 5. Kriterien

| # | Kriterium | Ergebnis |
|---|---|---|
| 1 | jede Goldzeile eindeutig definiert | **verletzt** — 3/12 |
| 2 | Zielgröße von Zusatzanalysen abgegrenzt | teilweise — für die 3 definierten belegt (Truthful/Deceptive, Binary/Scale, F 0,34), für 9 nicht |
| 3 | Kontrast eindeutig identifiziert | **verletzt** — 5/12 definiert, 1/5 in der Antwort richtig |
| 4 | Lokalisierung nach Feldbedeutung | erfüllt (Methodik); Ergebnis 4/6 |
| 5 | Werttreue mit Einheit und Armzuordnung | erfüllt (Methodik); 4/6 |
| 6 | alte Ergebnisse unverändert reproduzierbar | **erfüllt** — Hash `7039e848…` vor und nach dem Lauf identisch |

Drei erfüllt, zwei verletzt, eines teilweise.

## 6. Interpretation

Der Engpass ist nicht die Bilderkennung. Er ist die **Definition des Ziels**:
Von zwölf Goldzeilen lassen sich drei vollständig operativ beschreiben. Wo
die Definition fehlt, kann der Agent sie nicht treffen — und der Scorer kann
ihn nicht begründet bewerten.

Das verschiebt die Priorität: Vor einem zweiten Vision-Lauf müssen die
Goldzeilen definiert werden, nicht der Prompt verbessert. Sonst misst der
Lauf wieder eine Zielgröße, die nur im Scorer existiert.

## Grenzen

* Die Definitionen für S003/S005/S006/S007 stammen aus der Referenz, nicht aus
  erneuter Quellenprüfung; sie sind als `unbestimmt` markiert, nicht geschätzt.
* Die Neubewertung nutzt die vorhandenen Antworten; sie ersetzt keinen Lauf.
* Werttreue bleibt bei n = 6 prüfbaren Werten.
* Fünf Effekte sind eine diagnostische Stichprobe.
