# Pipeline-Steckbrief — eingefrorener Stand

Kompakte, nachrechenbare Übersicht über die finale Extraktions-Pipeline, ihre
Entwicklung und ihren Aufruf. Alle Zahlen stammen aus den Artefakten in diesem
Ordner; jede Zeile nennt ihre Quelle. Kein Netzlauf gehört zu diesem Dokument.

**Eingefrorener Stand:** Commits `75e0250` (PDF-Eingabe, ID-Normalisierung) und
`d61c37d` (22-Call-Lauf und Bilanz), davor `7d97a94`, `afd4563`, `a3ebc8d`.
Teststand: **105 Tests grün** (`pytest benchmark_v2/tests -q`).

**Tag:** `pipeline-v1-0.98f1` (Name nach der adjudizierten 0,9789) markiert genau
diesen Commit; `git checkout pipeline-v1-0.98f1` stellt den Stand wieder her.
Der Tag ist lokal — ein Push hat nie stattgefunden. Die Antwortdateien der
Netzläufe sind untracked: `61_stufe4_adjudikation.py` braucht
`experiments/v8/run_190/antworten.jsonl`, um den kern-externen Record zu
belegen, und `experiments/v8/run_ziel_felder/antworten.jsonl` für die sechs
Kern-Records.

---

## 1. Die Produktiv-Architektur

Vier Stufen, jede ohne Modell und ohne Zufall. Nur Stufe 3 kostet Guthaben.

### Stufe 1a — Tabellen aus JATS-XML (`jats_tabellen.py`)

`rowspan`/`colspan` werden aufgelöst, mehrzeilige Kopfzeilen zu
**Spaltenpfaden** zusammengesetzt (`Week 12 > Mean (SD)`), führende `th`-Zellen
zum **Zeilenpfad**; dazu Tabellen-ID, Label, Caption und `<table-wrap-foot>`.
Konservativ: eine Zelle mit `colspan` belegt mehrere Rasterplätze mit demselben
Text — welche Spalte gemeint ist, entscheidet der Leser anhand der Pfade.

### Stufe 1b — Tabellen aus PDF-Volltexten (`pdf_eingabe.py`)

Dieselbe Struktur für die Studien ohne XML: `[Table n]`-Caption, erste
Pipe-Zeile als Spaltenkopf, erste Spalte als Zeilenlabel, Sektionszeilen
(`Laboratory`, `Body Size`) als eigene Rasterzeile, gleiches Markdown über
`jats_tabellen.als_markdown`. Die Tabelle trägt die **gedruckte ID**
(`Table 2`), damit die Belegprüfung sie wiederfindet.

Die im PDF-Text verlorenen `colspan`-Gruppen werden **nicht** rekonstruiert
(PMC3606881, Table 2: `Placebo` steht einmal über sechs Spalten). Solche
Spalten heißen im Markdown `Spalte n` — eine offene Lücke, keine geratene
Zuordnung.

### Stufe 2 — Eingabeaufbau (`jats_eingabe.baue_eingabe`)

Drei Blöcke unter einem Kopf:

1. **KOPF** — Studie, Outcome (Text und Typ), beide Arme, Ziel-Zeitpunkt,
   **Ziel-Felder** (aus den Feldnamen des Auftrags, nie aus Goldwerten) und
   `FELD_REGEL`.
2. **TABELLEN** — strukturiert, Baseline-Tabelle zuerst (dort steht das
   randomisierte N), dann nach Begriffstreffern, bis 75 % des Budgets.
3. **ABSAETZE** — Fließtext, deterministisch bewertet: Begriffstreffer, Bonus
   für Armgrößen (`n = 41`, `112 patients`), Malus für reine Verweise und
   Baseline-Prosa.

Budget 14 000 Zeichen. Die Tabellenkürzung (`kuerze_tabelle`) ist **nicht** im
produktiven Pfad, sondern Messwerkzeug der Diagnose: sie gewann 0 Goldzellen
und verlor 3 (`zeilenbindung_diagnose.md`).

### Stufe 3 — Prompt (`run_extended_extraction.build_prompt` + `BELEG`)

`build_prompt` mit `target_timepoint`, `cell_timepoint=True`,
`group_size_mode="aus"`, `quellenzeile=True`; danach der `BELEG`-Block aus
`52_ab_lauf.py`: jede Zelle nennt `source_table_id`, `row_label`,
`col_label` und `verbatim_quote`, sonst wird sie verworfen.
`reasoning_effort: low`, Temperatur 0, `--workers 1`, Modell `glm`.

### Stufe 4 — Nachbearbeitung und Belegprüfung

- `jats_eingabe.nur_ziel_felder` — deterministischer Schema-Filter: Zellen
  außerhalb des Auftrags fallen weg. Das ist der Schritt, der die 50 False
  Positives aus Arm B auf 8 senkt (`ziel_felder_auswertung.md`).
- `evidenz.pruefe` — Gatekeeper. Behalten wird eine Zelle, wenn (1) die
  genannte Tabelle existiert (ID-Vergleich schreibweisen-tolerant:
  `TABLE 1.` == `Table 1`, aber nie eine andere Nummer), (2) das Zitat in genau
  dieser Tabelle steht, (3) der Wert im Zitat, im Kopf der zitierten Spalte
  oder im zitierten Zeilentext steht — bei Textzellen zusätzlich als Zahlenwort
  ("two") oder Negation ("no events" = 0). Das Vorzeichen kommt aus dem
  gedruckten Zeichen (U+2212/U+2013 zählen als Minus).
- `source_table_id: "text"` ist der Rückfall für Sätze des Fließtexts.

Der **wertbasierte Baseline-Blocker** ist abgeschaltet und bleibt es: er
entfernt 13 False Positives und kostet 13 True Positives
(`gatekeeper.md`). Er ist kein Precision-Filter, sondern eine Diagnose.

### Stufe 5 — Ausführung (`auftragsstatus.py`)

Zustandsmaschine statt Retry-Sturm: Klassen `ok`, `voruebergehend`,
`dauerhaft`, `leer`; Zustände inklusive `inhalt_unlesbar` (HTTP 200 mit
unlesbarem Inhalt ist **kein** Erfolg und wird nicht identisch wiederholt);
Full-Jitter-Backoff, `Retry-After` des Servers gewinnt; adaptive Drosselung bei
429/503; Exit-Code ungleich 0, solange ein Auftrag aufgegeben wurde.

Messergebnis der Läufe nach dem Umbau: **20/20** (Wiederaufnahme der 20 offenen
Aufträge des 190er-Laufs), **114/114** (A/B Stufe 1), **57/57** (Ziel-Felder),
**22/22** (PDF-Eingabe) — jeweils mit lesbarem Inhalt, keine leeren 200er.
Vor dem Umbau hatte derselbe Runner 20 von 190 Aufträgen zunächst verloren; sie
wurden später vollständig nachgeholt (`auftragsstatus.md`).

---

## 2. Die Entwicklungsreise in Zahlen

| Stand | Records | TP / FP / FN | F1 | Entscheidung | Beleg |
| --- | ---: | --- | ---: | --- | --- |
| Kanonischer Snapshot (209 Records) | 209 | — | 0,4545 End-to-End (95/209), Reliability 0,5694 | Ausgangslage | `drei_leistungswerte.md` |
| v8-Quellendisziplin (v7 gegen v8) | 95 | 334 / 84 / 30 | 0,8542 gegen 0,8535 | **verworfen** (kein Zugewinn: McNemar 4 gegen 2, p = 0,6875) | `v8_auswertung.md` |
| Prompt-Gate v8 | — | — | — | v8 nur mit `--quellenzeile` **und** `--cell-timepoint` erreichbar; ein sauberer Test kostet 190 Aufrufe | `v8_prompt_gate.md` |
| A: Volltext | 57 | 196 / 56 / 20 | 0,8376 | — | `ab_57.md` |
| B: JATS + Belegpflicht | 57 | 194 / 50 / 22 | 0,8435 | Struktur allein: +0,0059, **nicht signifikant** (p = 0,7539); 44 der 50 FP sind `wert_im_text` | `ab_57.md` |
| Harter Baseline-Blocker | 79 paarweise | — | 13 FP gegen 13 TP | **verworfen** | `gatekeeper.md` |
| Tabellen-Dekomposition (Stufe 2) | Teilmenge | 107 / 7 / 79 | 0,7133 gegen 0,9274 | **verworfen** (Recall bricht ein) | `dekomposition_auswertung.md` |
| Arm B + Ziel-Filter (Trockenlauf) | 57 | 194 / 8 / 22 | 0,9282 | Feldbeschränkung wirkt | `ziel_felder_auswertung.md` |
| **Ziel-Felder im Prompt** | 57 | 200 / 8 / 16 | **0,9434** | **behalten** (+0,0152, 6 Zellen gewonnen, 0 verloren, p = 0,0312) | `ziel_felder_auswertung.md` |
| Tabellenkürzung | 57 | 0 gewonnen / 3 verloren | — | **verworfen**, bleibt Messwerkzeug | `zeilenbindung_diagnose.md` |
| Adjudizierte XML-Basis (51) | 51 | 190 / 2 / 2 | 0,9896 | Referenz, keine Gold-Änderung | `adjudikation_6_records.md` |
| PDF-Eingabe, bisheriger v8-Stand | 22 | 88 / 4 / 6 | 0,9462 | Vorher | `abschlussbilanz_79.md` |
| **PDF-Eingabe, neuer Stand** | 22 | 89 / 3 / 5 | **0,9570** | **behalten** (+0,0108, p = 1,0000 — Richtung, kein Nachweis) | `abschlussbilanz_79.md` |
| **79 Kern-Records roh** | 79 | 289 / 11 / 21 | **0,9475** | Endstand roh | `abschlussbilanz_79.md` |
| **73 Kern-Records adjudiziert** | 73 | 279 / 5 / 7 | **0,9789** | Endstand, ohne 6 Paper-Mismatches | `abschlussbilanz_79.md` |

Die v8-Zeile ist auf dem **vollständigen** Lauf gerechnet: nach der Wiederaufnahme
antworteten beide Arme für alle 95 Records. Der früher dokumentierte Wert
(0,8209 gegen 0,8495, p = 0,0051, 10 gegen 28) war der Stand davor, in dem 20
Aufträge fehlten — 26 der 28 „Regressionen“ waren verlorene Aufträge, kein
Modellfehler (Stand vor dem Resume:
`git show 39c7b67:benchmark_v2/audits/goldluecken_20261205/v8_paarvergleich.json`,
Feld `richtig_zu_keine_zellen_aus_verlust`). Die Entscheidung bleibt: v8 bringt
keinen Zugewinn — auf den vom Resume unberührten 79 Kern-Records steht es
0,8834 gegen 0,8869 (0 Zellen gewonnen, 2 verloren; `gatekeeper.md`).

Die Lehre aus der Reise: nicht die Tabellenstruktur allein brachte den Sprung
(+0,0059, nicht signifikant), sondern die **Feldbeschränkung** — und sie wirkt
erst im Prompt, nicht als nachträglicher Filter (+0,0152, p = 0,0312).

### Aufrufkosten der Validierung

| Lauf | Records | Aufrufe | Versuche | Dauer | Ergebnis |
| --- | ---: | ---: | ---: | ---: | --- |
| Wiederaufnahme nach dem Reliability-Fix | 20 | 20 | 20 | 1285 s | 20/20 ok (`run_190/lauf_bericht.json`, `auftragsstatus.md`) |
| A/B Stufe 1 | 57 | 114 | 119 | 3234 s | 114/114 ok (`ab_57.md`) |
| Ziel-Felder (XML) | 57 | 57 | 60 | 453 s | 57/57 ok (`ziel_felder_auswertung.md`) |
| PDF-Eingabe | 22 | 22 | 25 | 122 s | 22/22 ok (`abschlussbilanz_79.md`) |

`validierung_20.md` ist **kein** Lauf, sondern eine manuelle Stichprobe von 20
Kontrollfällen aus einem Rahmen von 115; sie zählt hier nicht als Aufruf.

---

## 3. Aufruf auf neue RCT-Studien

### 3.1 Der reproduzierbare Weg (dieselben Skripte)

```bash
# Prompt-Prüfung ohne Netz: Ziel-Felder, Feldregel, Belegpflicht, Tabellen-IDs
.venv/bin/python benchmark_v2/scripts/58_ziel_felder_lauf.py --pruefen   # XML-Kern
.venv/bin/python benchmark_v2/scripts/63_pdf_lauf.py --pruefen          # PDF-Records

# Lauf (Modell, Effort und workers sind im Skript fest: glm, low, 1 Thread)
.venv/bin/python benchmark_v2/scripts/58_ziel_felder_lauf.py
.venv/bin/python benchmark_v2/scripts/63_pdf_lauf.py

# Auswertung und Bilanz (ohne Netz)
.venv/bin/python benchmark_v2/scripts/64_abschlussbilanz.py
```

Der API-Schlüssel kommt aus `get_config()` (`research_agent/config.py`), nicht
aus der Kommandozeile. Antworten, Aufrufjournal und Prompt-Hashes landen in
`benchmark_v2/experiments/v8/run_ziel_felder/` und `.../run_pdf_eingabe/`; ein
Neustart nimmt nur offene Aufträge wieder auf.

**Wichtig:** Die Record-Auswahl ist an die Kernliste dieses Audits gebunden
(`paarweise_kern.json` plus vorhandener XML-Cache). Für neue Studien braucht es
einen eigenen Driver mit denselben fünf Aufrufen:

```python
import jats_tabellen as JT, jats_eingabe as JE, pdf_eingabe as P, evidenz as EV
from extended_benchmark import run_extended_extraction as R
from jats_eingabe import ziel_felder, nur_ziel_felder

tabellen = JT.tabellen_aus_datei(xml_pfad)          # XML
# tabellen = P.tabellen_aus_text(volltext)          # PDF
eingabe  = JE.baue_eingabe(record, tabellen, volltext, budget=14000)   # bzw. P.baue_eingabe
prompt   = R.build_prompt(record, eingabe["text"], limit=60000, target_timepoint=ziel,
                          cell_timepoint=True, group_size_mode="aus",
                          quellenzeile=True, fallback=True) + BELEG   # BELEG aus 52_ab_lauf
zellen, fehler = EV.parse_zellen(antwort["content"])
behalten, gruende = EV.filtere(nur_ziel_felder(zellen, ziel_felder(record, "auftrag")), tabellen)
```

### 3.2 Was ein neuer Record mitbringen muss

- `context.outcome`, `context.outcome_type`, beide Arme, Ziel-Zeitpunkt.
- `gold.cells[].field` — daraus entsteht der Ziel-Feldsatz. Ohne Auftrag kein
  Feld-Filter; dann verhält sich die Pipeline wie Arm B (0,8435).
- Ein Dokument (XML oder Volltext). Fehlt beides, gibt es keine strukturierten
  Tabellen und die Eingabe besteht nur aus Fließtext.

### 3.3 Woran man einen schlechten Lauf erkennt

- **Viele FP der Klasse `wert_im_text`**: das Modell liest Zahlen aus dem
  Fließtext statt aus der Zelle. Abhilfe ist die Tabellenauswahl, nicht der
  Gatekeeper.
- **`keine_zellen` bei einzelnen Records**: der Parser liest die Antwort nicht.
  Erst dort nachsehen, dann wiederholen — identische Wiederholung hilft nicht.
- **`Zahl steht nicht im Zitat`**: das Modell hat die richtige Zahl mit der
  falschen Fundstelle belegt. Das ist ein Prompt-/Tabellenproblem; im
  PDF-Lauf traf es 2 von 94 Zellen (Armgröße 20 mit einer Mittelwertzeile
  zitiert, `abschlussbilanz_79.md`).

---

## 4. Offene Punkte außerhalb des 79er-Kerns

Von den 95 Records der Benchmark liegen **16 außerhalb** des Kerns. Alle haben
ein Dokument, und alle 54 Goldwerte stehen in ihrem Text — der
Vorhandenheits-Test trennt hier aber nichts: er liefert auch für die 6 bekannten
Kern-Mismatch-Records 4/4. Er ist kein Mismatch-Detektor.

Geprüft wurde deshalb gezielt an den Auffälligkeiten:

- **`06a5575e`** (PMC5433345, Teriflunomide 14 mg + IFN-β gegen Placebo + GA,
  Gold-N 38/40, Gold-Events 1/6) trägt **dieselbe Signatur** wie die fünf
  ausgeschlossenen Records dieses Papiers: der IFN-β-Arm steht in **0**
  Spaltenpfaden, `IFN-β` kommt nur narrativ vor (11 Erwähnungen). Der Record
  ist nicht im Kern und deshalb als **siebter Papier-Mismatch** in
  `adjudikation_6_records.md` dokumentiert (Abschnitt „Ausserhalb des Kerns“) —
  ohne Einfluss auf die Bilanz. Im Lauf `run_190` (Arm v8) antwortete das
  Modell mit 41/2/40/6 und benannte als Quelle selbst `Teriflunomide 14 mg +
  GA`; 2 von 4 Goldzellen stimmen.
- **Sechs Records auf PMC5113250** (Duloxetine gegen Placebo, Gold-N 230/226)
  sind sauber: `Duloxetine (n = 230)` und `Placebo (n = 226)` stehen als
  Spaltenpfade. Sie tragen nur das Risiko, das bei `de9c5218` dokumentiert ist
  — Spaltenkopf-N gegen Zeilen-N — und sind deshalb nicht auffällig.
- Die übrigen neun Records (PMC4322191, PMC6133042 ×2, PMC9237801,
  PMC12455392, PMC6611587, PMC9617838 ×3) haben ihre Goldwerte im Text und
  keinen Hinweis auf einen Papier-Mismatch.

**Konsequenz:** Der 79er-Kern ist die belastbare Messmenge. Eine Erweiterung
auf die 95 braucht vor dem ersten Lauf dieselbe Record-für-Record-Adjudikation,
die Stufe 4 für den Kern gemacht hat — nicht einen weiteren Netzlauf.

---

## 5. Was dieser Stand nicht sagt

- **Roh 0,9475 liegt unter 0,95.** Über 0,95 liegt die adjudizierte Menge
  (0,9789) und die PDF-Teilmenge (0,9570). Es fehlen 2 Treffer für 0,9510 roh;
  bewusst wurde **kein** Einzelrecord-Sonderlauf gemacht, weil das Overfitting
  auf eine Zelle wäre.
- Der Vergleich der 22 PDF-Records ist ein Vorher/Nachher gegen `run_190`, kein
  Ein-Faktor-Experiment: der alte Prompt hatte keine Belegpflicht (0 von 92
  Zellen mit Belegen), ein nachträglicher Gatekeeper darauf würde alles
  verwerfen.
- Eine Messung, Temperatur 0, keine Wiederholung, kein Inter-Rater auf diesen
  Läufen. Die McNemar-Werte sind Richtungsangaben.
- Der Gatekeeper prüft die **Herkunft**, nicht die fachliche Richtigkeit.
