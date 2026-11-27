# Architektur und Prozess: CT.gov/PMC-Benchmark

Stand: 27.11.2026. Beschreibt den Ist-Zustand der Pilot-Infrastruktur
(`public_benchmark/extended_benchmark/ctgov_pmc_pilot_5/`) und die Stellen, an
denen Fehler entstehen können. Keine Änderung am Produktions-Harness.

## 1. Datenfluss

```
ClinicalTrials.gov API v2 (studies?query.term=…)
  │  hasResults, RESULT-Referenz mit PMID, Arme, primäres Outcome
  ▼
Kandidat (NCT, PMID, Armtitel, Goldzellen aus resultsSection)
  │
  ├─ Europe PMC search: EXT_ID:<PMID> AND OPEN_ACCESS:Y  →  PMCID
  │
  ▼
Europe PMC fullTextXML  →  xml/<PMCID>.xml
  │
  ▼
research_agent.coverage.manager._xml_to_text   (JATS → Markdown-Text, Tabellen als Pipe-Zeilen)
  │
  ▼
harness_v3.parsing.parse_jats                  (separater Tabellenparser, im v2-Prompt ungenutzt)
  │
  ▼
run_extended_extraction.build_prompt(limit=45000)  →  baue_payload  →  /chat/completions
  │
  ▼
parse_cells  →  evaluate_extended.evaluate_numeric (Feld + Arm, |Δ| ≤ 1e-6)
```

## 2. Verknüpfung CT.gov ↔ Publikation

1. **Studie → PMID:** erste Referenz mit `type == "RESULT"` und gesetzter `pmid`.
   Kein Abgleich von Titel, Autor oder DOI. Eine RESULT-Referenz ist nicht
   zwingend die Primärpublikation des Outcomes, das ausgewertet wird.
2. **PMID → PMCID:** Europe PMC-Suche mit `OPEN_ACCESS:Y`, gebündelt zu 40
   PMIDs je Abfrage, Ergebnis in `epmc_pmcid_cache.json`.
3. **PMCID → Volltext:** `fullTextXML`, lokal gecacht.

Fehlerquellen: mehrere RESULT-Referenzen (die erste gewinnt), Preprint statt
Zeitschriftenfassung, Open-Access-Fassung ≠ Registrierungsanalyse.

## 3. Arme, Population, Zeitpunkt

1. **Protokollarme** (`armGroups`) mit `label`, `type`, `interventionNames`,
   `description`.
2. **Gruppentitel des Outcomes** (`outcome.groups[].title`) werden über die
   längste gemeinsame Zeichenkette einem Protokollarm zugeordnet
   (`resolve_arm`): mindestens 6 Zeichen und eindeutig vor dem zweiten Arm,
   sonst bleibt die Gruppe ungebunden und die Studie fällt raus.
3. **Armtyp** kommt aus dem Protokollarm; gesucht wird EXPERIMENTAL gegen
   PLACEBO_COMPARATOR, dann ACTIVE_COMPARATOR, NO_INTERVENTION, OTHER.
   **Es wird nur das erste passende Paar genommen** — bei drei oder mehr
   Gruppen ist das eine Auswahl, keine vollständige Abbildung.
4. **Armname im Prompt** (`context.intervention/comparator`) ist die erste
   Schreibweise aus Gruppentitel, Titel ohne Präfix, Interventionsname,
   Arm-Label oder Beschreibung, die wörtlich im Dokumenttext vorkommt. Ohne
   Treffer wird der Kandidat verworfen.
5. **Zeitpunkt:** `timeframe` des CT.gov-Outcomes wandert als `timepoint.target`
   in den Record; der Prompt `v2_timepoint` fordert die Extraktion genau an
   diesem Zeitpunkt.

Fehlerquellen: Armnamen, die zwar im Text vorkommen, aber nicht den Arm
bezeichnen („Control", „Surgery"); Populationen, die im Register anders
zugeschnitten sind als in der Tabelle (ITT vs. PP vs. Micro-ITT); Zeitpunkte,
die im Paper nur als „end of treatment" stehen.

## 4. Goldwerte

`measure_values` liest je Gruppe `denoms[].counts[].value` (N) und je
Messung `value` plus `spread`. `outcome_gold` bildet daraus vier bzw. sechs
Zellen:

* dichotom: `*_group_size`, `*_events` (`COUNT_OF_PARTICIPANTS`)
* kontinuierlich: `*_group_size`, `*_mean`, `*_standard_deviation`
  (`MEAN` + `STANDARD_DEVIATION`)

Nur `PRIMARY`-Outcomes werden betrachtet. Das Gold ist damit **eine
Registrierungszahl**, keine aus der Publikation gelesene Zahl. Genau hier
entstand der Fehler des ersten Piloten: die Zahlen wurden nur auf
„kommt irgendwo im XML vor" geprüft, inklusive gerundeter Varianten.

## 5. Scoring

`evaluate_extended.evaluate_numeric`:

* Gold- und Vorhersagezellen werden über `(field, arm)` gepaart; Treffer bei
  `|Δ| ≤ 1e-6` (rel. 0).
* `precision = TP / |Vorhersage|`, `recall = TP / |Gold|`, `F1` daraus.
* Jede zusätzliche Vorhersage ist ein FP; jede nicht beantwortete Goldzelle
  ein FN. **Abstention wird also als FN gewertet, nicht als korrekte
  Enthaltung.** Für einen Benchmark mit nicht lösbaren Zellen ist das die
  entscheidende Eigenschaft: bleiben U-Zellen im Gold, ist die Obergrenze
  strukturell unter 1.
* `record_exact` verlangt alle Goldzellen getroffen **und** keine überzählige
  Zelle.
* Zusätzlich: MAE über gepaarte Zellen ohne Toleranz, Armvertauschungszähler.

## 6. Wo Fehler entstehen können

| Stelle | Mechanismus | Im Pilot aufgetreten |
|---|---|---|
| Referenzwahl | erste RESULT-Referenz ist nicht die ausgewertete Publikation | nein |
| Armabbildung | Register führt 7 Kohorten, Auswertung nimmt Kohorte 1 | ja (NCT02788188) |
| Population | Register- und Paper-Population verschieden (Micro-ITT, PP) | ja (NCT02784704, NCT05780437) |
| Rundung | Paper rundet anders als das Register | ja (NCT03309020) |
| Goldprüfung | Teilstring-/Rundungstreffer statt Zeilenbeleg | ja, systemisch im ersten Lauf |
| Dokumenttext | `_xml_to_text` verliert Referenzlisten (gewollt), Tabellen bleiben | nein |
| Tabellenparser | `parse_jats` verwirft Tabellen, wenn `is_numeric_cell` alle Zellen als Text sieht | ja (PMC2911053; im v2-Prompt ungenutzt) |
| Promptfenster | 45.000 Zeichen schneiden späte Tabellen ab | ja (mehrere Kandidaten) |
| Scoring | Enthaltung = FN; U-Zellen im Gold senken die Obergrenze | strukturell |

## 7. Konsequenzen für den neuen Benchmark

1. Kandidatenpool **ohne** Lösbarkeits-Vorfilter aufbauen; nur strukturelle
   Kriterien (siehe `baue_pool.py`).
2. Goldzellen vor dem Modelllauf zellweise auditieren (R1/R2/U1/U2/U3) mit
   Belegstelle, Population und Zeitpunkt.
3. Die Obergrenze nicht per Formel behaupten, sondern mit dem echten Scorer
   simulieren (`freeze.py`).
4. Der Pilot von fünf Studien zählt nicht als unabhängige Stichprobe; seine
   Records bleiben als Entwicklungsmaterial markiert.
