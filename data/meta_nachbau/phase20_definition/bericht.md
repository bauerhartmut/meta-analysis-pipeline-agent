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
| S002/R002 | nein | Zeitpunkt |
| S004/R001 | **ja** | – |
| S004/R002 | nein | Zeile |
| S003/R001, S003/R002 | nein | Tabelle, Zeitpunkt, Zeile, Spalte |
| S005/R001 | nein | Tabelle, Zeitpunkt, Zeile, Spalte |
| S006/R001, S006/R002 | nein | Tabelle, Zeitpunkt, Zeile, Spalte |
| S007/R001, S007/R002 | nein | Tabelle, Zeitpunkt, Zeile, Spalte |

Kontrast und Endpunkt sind bei diesen Zeilen belegt (CSV); es fehlen die
Fundstellen in der Quelle, nicht die Zielangabe.

**Je Komponente belegt:**

| Komponente | belegt |
|---|---:|
| Studie | 12/12 |
| **Kontrast** | **12/12** |
| **Endpunkt** | **12/12** |
| Tabelle | 5/12 |
| Zeitpunkt | 4/12 |
| Spalte | 5/12 |
| Zeile | 3/12 |

**2 von 12 Goldzeilen sind vollständig definiert** (S001/R001, S004/R001).
Kontrast und Endpunkt
stehen für alle zwölf in `effects_raw.csv` (`Comparison type`,
`Outcome variable`) — der frühere Eindruck, neun Zeilen wüssten nicht,
welcher Kontrast gemeint ist, war falsch und ist korrigiert. Was fehlt,
sind **Tabelle, Zeile, Spalte und Zeitpunkt**: ohne Tabellenanker im
Textlayer lässt sich die Fundstelle nicht belegen.

## 2. Zwei Definitionsdefekte, die ich nicht glätten konnte

**S002/R001 — Zeile unbestimmt.** Der Kontrast ist belegbar
(`Chatbot vs. Human`, dritte Spalte, `S002.txt:1025-1026`), der Endpunkt
aus der CSV, der Wert `0,014 (0,020)` steht in Zeile 1032. Aber die Labels
stehen im Textlayer versetzt auf eigenen Zeilen (`1027-1034`); **welche
Zeile** zu 0,014 gehört, ist daraus nicht zu entscheiden. Nicht der
Endpunkt ist offen, sondern die Fundstelle.

**S004/R002 — das Goldpaar mischt zwei Zeilen.** `3.85 (0.87)` ist die
**AI-Spalte** von `Perceived Susceptibility` (S004.txt:386), `3.88 (0.81)`
die **Human-Spalte** von `Behavioral Intention` (S004.txt:393). Die CSV nennt
als Endpunkt `behavioral intention`. Der Treatment-Wert gehört also zu einem
anderen Endpunkt als der Kontrollwert — das ist kein Messfehler des Agenten,
sondern ein Defekt der Referenzzeile.

## 3. Die drei Regeln, umgesetzt

| Regel | Umsetzung |
|---|---|
| 1 Effektdefinition vor Tabellenwahl | `definitionen.json`: Kontrast, Endpunkt, Zeitpunkt vor der Tabelle |
| 2 Kontrastidentität ist Quellenidentität | Bewertung komponentenweise; Kontrast aus der **extrahierten Spalte**, nicht aus der Begründung |
| 3 keine Ableitung als Originalwert | `abgeleitet` zählt nie als `present`; Prüfung: **2 Pflichtfelder sind nur durch Ableitung gefüllt** — `n_treatment` und `n_control` bei S001 mit Wert 695, also der df |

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
| Komponente Spalte | **1 richtig / 4 falsch** |
| Werttreue v2 (einheitenbewusst, Armspalte und deklarierte Einheit geprüft) | 4/6 (5 UNSCORABLE: 2 aus S002/R001 ohne A.10-Snapshot, 3 aus S004) |
| Pflichtfelder nur durch Ableitung gefüllt | **2** (S001 `n_treatment`, `n_control` = 695) |

**Der entscheidende Befund:** Die Tabelle ist bei vier von fünf Effekten
richtig — **der Kontrast nur bei einem**. S002/R001 hatte in Phase 19 die
richtige Tabelle (A.10) und wurde als „falsche Tabelle" gezählt; tatsächlich
war der Kontrast falsch (Placebo statt Human). Genau diese Verwechslung
verhindert Regel 2.

## 5. Kriterien

| # | Kriterium | Ergebnis |
|---|---|---|
| 1 | jede Goldzeile eindeutig definiert | **verletzt** — 2/12 vollständig |
| 2 | Zielgröße von Zusatzanalysen abgegrenzt | teilweise — nur für die 5 Effekte aus Phase 19 formuliert |
| 3 | Kontrast eindeutig identifiziert | **erfüllt** — 12/12 in der Definition; die Antworten treffen ihn nur 1/5 |
| 4 | Lokalisierung nach Feldbedeutung | erfüllt (Methodik); Ergebnis Tabelle 4/5, Spalte 1/5 |
| 5 | Werttreue mit Einheit und Armzuordnung | erfüllt (Methodik); 4/6. Die Einheitenprüfung erreicht nur die 4 Werte, die Tabelle, Zeile und Spalte bestehen (alle S001) — **keine Trennschärfe**, weil kein anderer Wert bis dorthin kommt |
| 6 | alte Ergebnisse unverändert reproduzierbar | **erfüllt** — Hash `7039e848…` vor und nach dem Lauf identisch, Datei zurückgesetzt |

Vier erfüllt (3, 4, 5, 6), eines teilweise (2), eines verletzt (1).

Die Trennung von Kriterium 3 ist wichtig: Die **Definition** ist jetzt
vollständig, die **Antwort** trifft sie in einem von fünf Fällen. Ein
richtig definierter Kontrast macht den Fehler sichtbar, statt ihn zu
verdecken.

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
