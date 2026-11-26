# Experiment 13: FN Reachability Audit

Stand: 26.11.2026 · Dev379 · read-only, kein Modellaufruf, kein Netz

## Auftrag

Untersucht werden die **344 False Negatives** der eingefrorenen Baseline V2 + Pass 2B. Ziel ist nicht eine Ursachenetikette, sondern die Frage, welche FN durch eine konkrete technische Aenderung noch erreichbar sind.

Die FN-Menge wurde mit denselben Bausteinen des Scorers (`gold_zellen`, `vorhersage_zellen`, `_aufbereiten`) nachgebildet und trifft die Baselinzahlen exakt: TP 1127, FP 273, FN 344, F1 0.7851. Die 344 Zellen verteilen sich auf 139 Records und 48 Dokumente; es sind also keine unabhaengigen Fehler, sondern typischerweise mehrere Felder desselben Records.

## Wie die Kette geprueft wurde

Je FN wird von hinten nach vorne geprueft; die erste Schicht, in der der exakte Wert fehlt, bestimmt die Gruppe.

1. **Modellkontext**: `v23.dokumentkontext` wird aus dem gespeicherten Markdown neu gebaut. Der Nachbau ist kein Naherungsverfahren: die Antwortdatei speichert die Kontextlaenge je Aufruf.
   Ergebnis: **229 von 229** gespeicherten Aufrufen stimmen in der Zeichenzahl exakt ueberein.
2. **Markdown**: der gelieferte Volltext (`markdown_v2`).
3. **JATS-XML**: Tabellenzelle, Prosa, taggestrippter Rohtext.

Die Zahlenpruefung ist numerisch und schliesst Literaturstellen wie `[12]` aus (dieselbe Funktion wie in Experiment 11).

## Verteilung auf die Gruppen

| Gruppe | FN | Anteil | Kontext belegt | nachgewiesen | plausibel |
|---|---:|---:|---:|---:|---:|
| `source_missing` | 82 | 23.8 % | 0 | 82 | 0 |
| `context_missing` | 30 | 8.7 % | 0 | 0 | 30 |
| `markdown_loss` | 1 | 0.3 % | 1 | 1 | 0 |
| `prompt_loss` | 5 | 1.5 % | 5 | 5 | 0 |
| `extraction_miss` | 136 | 39.5 % | 126 | 27 | 109 |
| `mapping_error` | 16 | 4.7 % | 16 | 16 | 0 |
| `unresolved` | 74 | 21.5 % | 48 | 0 | 0 |
| **Summe** | **344** | 100 % | **196** | **131** | **139** |

## Was die Gruppen technisch bedeuten

| Gruppe | betroffene Komponente | möglicher Hebel | Risiko für TP |
|---|---|---|---|
| `source_missing` | Quellenlage / Benchmark | keiner im Harness (Benchmark-/Quellenproblem) | keines (nicht erreichbar) |
| `context_missing` | Dokumentaufbereitung (Kontextbindung) | Tabellenbindung an Arm/Outcome | hoch: Arm-Bindung ist im Korpus selbst mehrdeutig |
| `markdown_loss` | Markdown-Export | Markdown-Export nachbessern (1 Zelle) | keines (nur Export) |
| `prompt_loss` | Kontextauswahl Pass 2 | Kontextbudget bzw. Tabellenprioritaet | niedrig (Kontext wird nur ergaenzt) |
| `extraction_miss` | V2-Extraktion bzw. Pass 2 (Modell) | Modell (Prompt, Tabellenrendering, weiterer Durchlauf) | hoch: jede Ersetzung kann bestehende TP beschaedigen (Exp 10: 6 Korrekturen / 14 Schaeden) |
| `mapping_error` | Feldzuordnung (Arm/Outcome) | Arm-Bindung vor der Ausgabe | hoch: ein Tausch ohne Armbeleg kehrt auch korrekte Zellen um |
| `unresolved` | Diagnosegrenze | keiner mit den vorhandenen Artefakten | keines (nicht entscheidbar) |

## Detail je Gruppe

### `source_missing` — 82 FN (23.8 %)

- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): 0 von 82
- in einer beschrifteten Tabellenzelle: 0
- Arm durch den eigenen Binder zugeordnet: 0
- Sicherheit: 82 nachgewiesen, 0 plausibel, 0 unentscheidbar
- davon ohne Pass-2-Beauftragung: 20
- betroffene Dokumente: 17, Records: 42
- Felder: `intervention_standard_deviation` 16, `comparator_standard_deviation` 16, `intervention_mean` 11, `intervention_group_size` 9, `intervention_events` 8, `comparator_events` 8
- Beispiele:
  - `yun2024:110` `intervention_standard_deviation` = 2.79 — beauftragt, in keiner verfuegbaren Quelle
  - `yun2024:110` `comparator_standard_deviation` = 2.71 — beauftragt, in keiner verfuegbaren Quelle
  - `yun2024:111` `intervention_standard_deviation` = 2.76 — beauftragt, in keiner verfuegbaren Quelle

### `context_missing` — 30 FN (8.7 %)

- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): 0 von 30
- in einer beschrifteten Tabellenzelle: 0
- Arm durch den eigenen Binder zugeordnet: 9
- Sicherheit: 0 nachgewiesen, 30 plausibel, 0 unentscheidbar
- davon ohne Pass-2-Beauftragung: 19
- betroffene Dokumente: 14, Records: 22
- Felder: `intervention_group_size` 11, `comparator_group_size` 9, `comparator_mean` 3, `intervention_mean` 2, `comparator_standard_deviation` 2, `intervention_events` 2
- Beispiele:
  - `yun2024:118` `intervention_group_size` = 10 — nicht beauftragt; Zahl ohne belegbaren Kontext
  - `yun2024:22` `intervention_mean` = 48.13 — nicht beauftragt; Zahl ohne belegbaren Kontext
  - `yun2024:22` `comparator_standard_deviation` = 20.98 — nicht beauftragt; Zahl ohne belegbaren Kontext
- Die Zahl steht im Dokument, aber nicht in einer beschrifteten Tabellenzelle und nicht in Prosa, die den Endpunkt nennt.

### `markdown_loss` — 1 FN (0.3 %)

- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): 1 von 1
- in einer beschrifteten Tabellenzelle: 1
- Arm durch den eigenen Binder zugeordnet: 0
- Sicherheit: 1 nachgewiesen, 0 plausibel, 0 unentscheidbar
- davon ohne Pass-2-Beauftragung: 0
- betroffene Dokumente: 1, Records: 1
- Felder: `intervention_group_size` 1
- Beispiele:
  - `yun2024:137` `intervention_group_size` = 121 — beauftragt, im XML, nicht im Markdown

### `prompt_loss` — 5 FN (1.5 %)

- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): 5 von 5
- in einer beschrifteten Tabellenzelle: 5
- Arm durch den eigenen Binder zugeordnet: 1
- Sicherheit: 5 nachgewiesen, 0 plausibel, 0 unentscheidbar
- davon ohne Pass-2-Beauftragung: 0
- betroffene Dokumente: 4, Records: 4
- Felder: `intervention_events` 2, `comparator_standard_deviation` 1, `intervention_mean` 1, `comparator_mean` 1
- Beispiele:
  - `yun2024:114` `comparator_standard_deviation` = 1.67 — beauftragt, im Markdown, nicht im Modellkontext
  - `yun2024:389` `intervention_events` = 86 — beauftragt, im Markdown, nicht im Modellkontext
  - `yun2024:674` `intervention_mean` = 23.5 — beauftragt, im Markdown, nicht im Modellkontext

### `extraction_miss` — 136 FN (39.5 %)

- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): 126 von 136
- in einer beschrifteten Tabellenzelle: 74
- Arm durch den eigenen Binder zugeordnet: 41
- Sicherheit: 27 nachgewiesen, 109 plausibel, 0 unentscheidbar
- davon ohne Pass-2-Beauftragung: 103
- betroffene Dokumente: 33, Records: 75
- Felder: `comparator_mean` 30, `intervention_group_size` 26, `comparator_group_size` 21, `intervention_mean` 20, `comparator_standard_deviation` 17, `intervention_standard_deviation` 14
- Beispiele:
  - `yun2024:110` `intervention_group_size` = 459 — nicht beauftragt (V2-Wert plausibel, aber falsch); Wert belegt im Dokument
  - `yun2024:110` `intervention_mean` = 2.5 — nicht beauftragt (V2-Wert plausibel, aber falsch); Wert belegt im Dokument
  - `yun2024:110` `comparator_mean` = 2.84 — nicht beauftragt (V2-Wert plausibel, aber falsch); Wert belegt im Dokument
- Innerhalb der Gruppe ist der Unterschied entscheidend: bei den einen wurde Pass 2 nie beauftragt, weil V2 einen plausiblen Wert geliefert hatte; bei den anderen wurde das Feld beauftragt und trotzdem nicht geliefert.

### `mapping_error` — 16 FN (4.7 %)

- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): 16 von 16
- in einer beschrifteten Tabellenzelle: 8
- Arm durch den eigenen Binder zugeordnet: 1
- Sicherheit: 16 nachgewiesen, 0 plausibel, 0 unentscheidbar
- davon ohne Pass-2-Beauftragung: 13
- betroffene Dokumente: 6, Records: 14
- Felder: `comparator_group_size` 11, `intervention_group_size` 2, `intervention_standard_deviation` 2, `intervention_mean` 1
- Beispiele:
  - `yun2024:113` `intervention_group_size` = 456 — Wert steht im Endstand unter comparator_group_size
  - `yun2024:113` `comparator_group_size` = 459 — Wert steht im Endstand unter intervention_group_size
  - `yun2024:115` `intervention_group_size` = 456 — Wert steht im Endstand unter comparator_group_size

### `unresolved` — 74 FN (21.5 %)

- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): 48 von 74
- in einer beschrifteten Tabellenzelle: 17
- Arm durch den eigenen Binder zugeordnet: 40
- Sicherheit: 0 nachgewiesen, 0 plausibel, 74 unentscheidbar
- davon ohne Pass-2-Beauftragung: 14
- betroffene Dokumente: 17, Records: 43
- Felder: `intervention_group_size` 22, `comparator_group_size` 22, `comparator_mean` 9, `intervention_events` 8, `intervention_mean` 7, `comparator_events` 3
- Beispiele:
  - `yun2024:127` `intervention_events` = 11 — nicht beauftragt; Zahl kommt vor, Fundstelle nicht belegbar
  - `yun2024:128` `intervention_events` = 10 — nicht beauftragt; Zahl kommt vor, Fundstelle nicht belegbar
  - `yun2024:208` `intervention_group_size` = 8 — Zahl kommt vor, Fundstelle ohne Groessenmerkmal nicht belegbar
- Diese Zellen sind meist kleine ganze Zahlen (8, 12, 14), deren Ziffernfolge an vielen Stellen im Dokument steht. Ohne Groessenmerkmal an der Fundstelle ist nicht entscheidbar, ob die Zahl als Gruppengroesse gemeint war.

## Was diese Verteilung nicht sagt

- `extraction_miss` ist die schwaechste Kategorie: sie behauptet nur, dass der Wert im Kontext stand und das Modell ihn nicht geliefert hat. Ob es ihn ueberlesen, verworfen oder falsch zugeordnet hat, ist aus den Artefakten nicht entscheidbar. Deshalb `plausibel`, nicht `nachgewiesen`.
- Die Kontextpruefung ist eine Textsuche. Ein Wert, der im Kontext steht, ist damit noch nicht *auffindbar*: er kann in einer Tabelle ohne Spaltenbezug, in einem 18 000-Zeichen-Block am Ende oder in einer Zeile mit unklarem Arm stehen. Umgekehrt kann ein Wert fehlen und das Modell ihn trotzdem rechnerisch erschliessen.
- `context_missing` heisst hier nur: die Zahl steht an keiner Stelle in einer beschrifteten Tabellenzelle, und keine Prosa in ihrer Umgebung nennt den Endpunkt. Das ist eine enge, nachpruefbare Definition; ein Modell kann den Zusammenhang trotzdem herstellen. Die Gruppe ist deshalb eine Obergrenze, keine Untergrenze.

## Abschlussentscheidung: hoechstens drei Kandidaten

### Kandidat 1: Kontextbudget und Tabellenprioritaet korrigieren

- erreichbare FN: **5** (1.5 % aller FN)
- technische Umsetzbarkeit: hoch: rein deterministisch in der Kontextauswahl (Budget oder Tabellenvorrang), kein neuer Modellschritt
- Risiko für bestehende TP: niedrig: der Kontext wird nur ergaenzt. Ein Risiko bleibt, weil zusaetzlicher Text die Modellantwort veraendern kann; messbar mit einem Lauf auf denselben Records
- erwarteter F1-Gewinn: 0.7851 → **0.7872** (+0.0021) bei vollstaendigem Erfolg
- Begruendung: 5 Zellen sind nachweislich im Markdown vorhanden und fehlen im Modellkontext. Das ist der einzige mechanische Verlust mit klarer Ursache.

### Kandidat 2: Belegte Ersetzung: Pass 2 auch fuer belegte V2-Werte, aber nur mit Zellennachweis

- erreichbare FN: **23** (6.7 % aller FN)
- technische Umsetzbarkeit: mittel: braucht einen weiteren Modelllauf, der auf diese Zellen begrenzt ist (rund 23 Aufrufe)
- Risiko für bestehende TP: hoch: Experiment 10 hat genau diese Ersetzung ohne Nachweisbedingung gemessen - 6 Korrekturen gegen 14 Schaeden. Der Zellennachweis ist die einzige Aenderung, die den Nettoeffekt drehen koennte; belegt ist das nicht
- erwarteter F1-Gewinn: 0.7851 → **0.8011** (+0.0160) bei vollstaendigem Erfolg
- Begruendung: 169 FN wurden nie beauftragt, weil V2 einen plausiblen Wert hatte. Davon liegen 23 in einer beschrifteten Tabellenzelle, deren Arm und Endpunkt der eigene Binder zuordnet. Das ist die Obergrenze; der Erwartungswert liegt nach Exp 10 deutlich darunter.

## Empfehlung

Der Engpass ist nicht die Harness-Architektur. Nur 6 von 344 FN (1.7 %) gehen in einer Verarbeitungsschicht des Harness verloren (Markdown-Export, Kontextauswahl, Zusammenfuehrung). Alles andere ist Quellenlage oder Modellleistung.

Konkret: 112 FN (Quelle), 152 FN (Modell), 74 FN (mit den Artefakten nicht entscheidbar). Ein weiterer Umbau der Pipeline kann daher hoechstens die wenigen mechanischen Zellen holen.

Empfohlen: Kandidat 1 umsetzen (deterministisch, risikoarm, klein) und Kandidat 2 als billigen Pilot auf den bezeichneten Zellen fahren, statt eine neue Architekturstufe zu bauen. Wenn Kandidat 2 den Nettoeffekt aus Experiment 10 nicht dreht, ist die Modellschicht mit diesem Benchmark ausgereizt; dann ist der naechste Hebel die Goldabdeckung, nicht der Extraktor.
