# Vorbereitung der nächsten Experimente (read-only, keine Modellaufrufe)

Belege je Aussage mit Datei und Zeile. Nichts an Gold, Scorer, Split, Prompt oder
Pipeline geändert.

---

## Teil A — Truncation-Recovery: Ergebnis

Prototyp: `benchmark_v2/scripts/39_truncation_recovery.py`, Bericht
`truncation_recovery.md/.json`. Regel: nur **balancierte** JSON-Objekte
(Klammer-Stack, String-/Escape-bewusst), nichts ergänzt, nichts geschätzt.
Originalantwort bleibt unverändert gespeichert, Scorer unberührt.

Die 49 nicht parsebaren Zeilen zerfallen in drei Gruppen:

| Gruppe | Zeilen | `content` | Rettbar |
| --- | ---: | --- | --- |
| HTTP 0 / 429 / 503 (kein Antwortkörper) | 34 | leer | nein |
| `finish_reason=length`, kein Inhalt | 14 | leer | nein |
| `json_fehler`, mitten im String abgebrochen | 1 | 1353 Zeichen | **ja** |

Ergebnis für den einen Fall `bmv2:819faceceddbbd4a`:

| Größe | Original | Recovery |
| --- | ---: | ---: |
| Zellen | 0 | 6 |
| Goldtreffer | 0 | **6** |
| ohne Goldtreffer | 0 | 0 |

Wirkung, falls übernommen (nicht angewendet): TP 341 → 347, FN 469 → 463,
Precision 0,8005 → 0,8032. Das ist **ein Record von 209**, also +2,9 % relative
Verbesserung bei der Precision und +1,3 % beim Recall — kein Hebel, aber ein
belegter Beweis, dass die Verwerfung ganzer Antworten Zellen kostet.

Wichtig für die Erwartung: 48 der 49 Zeilen sind **nicht** reparierbar, weil vor
dem ersten Token abgebrochen. Recovery ist damit kein Volumenhebel, sondern eine
Härtung. Die Regel „nur geschlossene Objekte“ ist eingehalten und im Code
sichtbar (Funktion `vollstaendige_objekte`).

---

## Teil B — `v8_quellenzeile`: Implementierungsanalyse

Quelle: `public_benchmark/extended_benchmark/run_extended_extraction.py:217-252`.

`v8` ist `v7` plus ein bindender Zusatz (Zeilen 245-252):

> „Source discipline (binding): name your source before the cells. Add
> `"source": {"row_label": "<verbatim text of the table row or sentence you read>",
> "intervention_label": "<verbatim column header or group label>",
> "comparator_label": "<...>"}` as the first key of the JSON object. Every cell
> must come from that single row and that single time point. … If the labels are
> not printed in the excerpt, use an empty string rather than a guess.“

**Was das Modell zusätzlich bekommt:** nichts. Der Prompt ist identisch zu v7
(gleicher Text, gleiches Zeichenlimit, gleicher Zielzeitpunkt).
**Was es zusätzlich liefern muss:** drei Label-Felder, die belegen, aus welcher
Zeile die Zellen stammen.

**Kann v8 Tabellenzeilen identifizieren?** Es *benennt* sie, es *prüft* sie
nicht. Es gibt keine zweite Stufe, die `row_label` als Teilstring des Texts
verifiziert. Damit sind zwei Ausgänge möglich: das Modell zitiert die richtige
Zeile (dann ist die Zuordnung belegbar) oder es erfindet ein plausibles Label
(dann sieht die Antwort nur besser aus). Genau diese Unterscheidung muss das
Experiment messen — sonst ist v8 nicht bewertbar.

**Anlass laut Docstring:** Fehleranalyse vom 16.11.2026, 13 von 29 falschen
Zellen Arm- oder Populationsfehler, 4 weitere falsche Tabellenzeilen. `v8` wurde
danach gebaut, aber nie gemessen.

### Versuchsplan (identisch bis auf eine Variable)

| Punkt | Festlegung |
| --- | --- |
| Datensatz | exakt die 95 Records des Snapshots `2026-12-05_2134` mit Antwort |
| Modell | `gwdg/glm-5.3`, `temperature 0.0`, `max_tokens 24000` |
| Text | dieselben `texts/*.txt`, gleiches Zeichenlimit (60000) |
| Einzige Variable | `--quellenzeile` (v8) statt v6 |
| Aufrufe | 95 (ein Aufruf je Record), Wiederholungen unverändert |
| Kontrolle | Referenzzahlen des Snapshots, nicht neu berechnet |

**Metriken:** TP, FP, FN, Precision, Recall, F1; zusätzlich
1. **Label-Verifikation:** Anteil der `row_label`, die wörtlicher Teilstring des
   Dokuments sind (deterministisch prüfbar, keine Modellkosten),
2. Anteil leerer Labels („ehrliche Abstinenz“),
3. FP-Klassen wie in `fehlerdiagnose.md` (Verortung/Vorzeichen/Zeile),
4. Abstentionen und Truncationen,
5. Tokenverbrauch je Aufruf (aus `data/tudagpt_tokens.jsonl`).

**Risiken:** mehr Output durch drei zusätzliche Felder (Truncation-Risiko steigt);
Label-Zitate kosten Tokens; bei den 9 mehrdeutigen NCT00811395-Fällen kann v8
nichts lösen, weil das Gold die Zeile selbst nicht kennt — dort darf ein
scheinbar präzises Label nicht als Lösung gelten.

**Kosten:** 95 Aufrufe, etwa eine Stunde bei 2 Threads. Das Kontingent
(3000/h, geteilt) reicht, solange kein Parallelmandant dazukommt.

---

## Teil C — Strukturierte Tabellen: Integrationsanalyse

Vorhanden: `research_agent/research/jats_tables.py`, rein deterministisch
(Docstring Zeile 1-10).

| Struktur | Felder |
| --- | --- |
| `JatsTable` (Zeile 55-70) | `label`, `caption`, `header[]`, `rows[]` |
| `JatsRow` (Zeile 38-53) | `cells[]`, `row_group` (Label aus rowspan-Zelle), `has_se`, `has_ci`, `has_sd`, `has_n`, `numbers`, `stat_rich` |
| `blocks_from_jats` (Zeile 325-360) | `table_label`, `caption`, `body` (Pipe-Zeilen), `effect_cells[]` mit Flags |

Damit existiert genau die Information, die im Benchmark fehlt: Tabellenlabel,
Caption, Spaltenkopf, Zeilengruppe und die Markierung statistischer Zeilen.

**Integrierbar ohne Umbau?** Technisch ja, aber die Vorbedingung ist offen. Der
Runner braucht die JATS-XML, nicht den gerenderten `.txt`. Geprüft: im Repo
liegen 1 283 XML-Dateien, **keine** davon ist nach dem PMCID der 25
Snapshot-Studien benannt (`PMC10097606`, `PMC10653654`, … alle ohne Treffer).
Eine Zuordnung PMCID → XML-Pfad gibt es im Benchmark-Repo also nicht; sie müsste
aus der Agent-Datenbank kommen (`research_agent/database.py`, Kernbaustein,
nicht geprüft). Ohne diese Zuordnung ist Teil C nicht umsetzbar, unabhängig vom
Aufwand.

**Informationsverlust im heutigen Pipe-Text** (belegt am Beispiel
`texts/PMC4322191.txt`):

| verloren | Beispiel |
| --- | --- |
| Tabellen-Caption als Struktur | `[Table 2] Time to first serious exacerbation …` steht als Zeile im Text, nicht als Feld |
| Spaltenkopf-Zuordnung | ` | QMF149(n=749) | MF(n=759) |` ist eine Zeile, keine Kopfdefinition |
| Zeilengruppe aus rowspan | bei mehrzeiligen Blöcken nicht mehr rekonstruierbar |
| Statistik-Flags | `has_se`, `has_sd`, `has_ci` existieren im Text nicht |
| Zellkoordinaten | „dritte Spalte, siebte Zeile“ ist nicht adressierbar |

Das erklärt die 57 Verortungsfehler mechanisch: das Modell sieht Zeilen ohne
Kopfzeilenbindung. Es erklärt auch, warum `v8` allein begrenzt wirkt — es bittet
das Modell, eine Struktur zu benennen, die im Input nicht explizit ist.

---

## Teil D — Output-Budget

Daten (Median, Snapshot):

| Gruppe | n | Textzeichen | Tabellen im Text | Goldzellen |
| --- | ---: | ---: | ---: | ---: |
| `finish_reason=length` | 15 | 29 124 | 0 | 2 |
| erfolgreich | 95 | 29 744 | 3 | 4 |

Die abgeschnittenen Fälle haben **nicht** mehr Text und **nicht** mehr Tabellen
als die erfolgreichen — im Median sogar weniger. Eine Budgetformel „nach
Textlänge und Tabellenzahl“ ist damit **nicht** belegbar; die Truncation entsteht
im Denkpfad des Modells, nicht aus der Dokumentgröße.

Belegt ist dagegen die Enge des Limits: erfolgreiche Aufrufe verbrauchen
10 843–18 627 Completion-Tokens bei `max_tokens 24000`
(`data/tudagpt_tokens.jsonl`), also 45–78 % des Budgets für im Median 4 Zellen.

**Empfehlung:** kein dynamisches Budget, sondern zwei einfache Maßnahmen —
`max_tokens` auf 32000 (Kopffreiheit) und `v7`-Regel „JSON zuerst“, die den
Denkpfad verkürzt. Beides ist Konfiguration, nicht Modellwechsel; die Wirkung
auf Truncationen ist messbar (Ziel: 15 → 0).

---

## Empfehlung: was zuerst freigegeben werden sollte

**`v8_quellenzeile` auf den 95 Records — mit Label-Verifikation als
Pflichtmetrik.** Begründung: es ist das einzige Experiment, das die eigentliche
Fehlerursache adressiert (57 von 85 FP sind Verortungsfehler), es ist sauber
isoliert (eine Variable), es kostet 95 Aufrufe, und die Verifikation der Labels
ist deterministisch und kostenlos. Ohne diese Metrik wäre ein besseres Ergebnis
nicht von einem schöneren Selbstbericht zu unterscheiden.

Truncation-Recovery ist erledigt und braucht keine Freigabe mehr (6 Zellen,
offline belegt), sollte aber als Härtung in den nächsten produktiven Parser
einfließen — mit eigenem Commit und neuer Snapshot-ID, nicht rückwirkend.

Die strukturierte Tabellenrepräsentation ist der größere Architekturgewinn, aber
sie braucht erst eine Machbarkeitsprüfung (XML für alle 25 Studien vorhanden?),
bevor sie Aufwand bindet. Sie sollte **nicht** mit v8 in einem Lauf vermischt
werden.

## Offen

- Ob `v8` die Verortung senkt: unbekannt, nie gemessen.
- Ob XML für alle 25 Studien vorliegt: 1 283 XMLs vorhanden, aber keines nach
  PMCID benannt; die Zuordnung ist ungeklärt (Teil C, Vorbedingung).
- Ob die 9 mehrdeutigen Fälle durch irgendeinen Prompt lösbar sind: nein, das
  Gold kennt die Zeile nicht.
