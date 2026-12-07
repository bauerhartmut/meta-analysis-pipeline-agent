# Stufe 4 — Adjudikation der defekten Benchmark-Records

Read-only erzeugt von `61_stufe4_adjudikation.py`, ohne Netz und ohne Modellaufrufe. Die Gold-Dateien bleiben **unveraendert**; dieses Dokument ist die Referenz fuer ein bereinigtes Kern-Set.

Der Dateiname ist historisch: die „6“ sind die sechs Kern-Ausschluesse; der siebte Record unten liegt ausserhalb des Kerns.

Kern-Records: **57**, davon bewertbar **57**; ausgeschlossen **6**, bereinigt **51**.

Ein weiterer Papier-Mismatch (`06a5575e`) liegt **ausserhalb** des Kerns im 95er-Set; er ist unten dokumentiert und aendert keine Zahl dieses Dokuments.

## Messung

| Messmenge | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| alle 57 Kern-Records | 200 | 8 | 16 | 0.9615 | 0.9259 | 0.9434 |
| bereinigt (51) | 190 | 2 | 2 | 0.9896 | 0.9896 | 0.9896 |

Die bereinigte Zahl ist **keine Modellverbesserung**: sie beschreibt dieselben Antworten auf einer Messmenge, aus der Records ohne belegbaren Goldwert entfernt sind.

## Records mit Papier-Mismatch

### `081df6a7` — `ausschliessen_wegen_paper_mismatch`

- PMCID: PMC5433345 | Studie: NCT00811395
- Arme: Teriflunomide 14 mg + IFN-β vs. Placebo + GA
- Outcome: Overview of Adverse Events [AE]
- Gold: {"intervention_group_size": 38.0, "intervention_events": 3.0, "comparator_group_size": 40.0, "comparator_events": 2.0}
- Widerspruch: Intervention nennt den IFN-β-Arm, das Paper (PMC5433345) ist die GA-Add-on-Studie; Gold-N 38 steht dort an keiner Stelle als N.
- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht 11 mal im Text (nur narrativ, Verweise auf die Schwesterstudie); als Tabellenspalte 0 mal.
- Gold-N in Tabellenspalten: {"38": [], "40": ["Placebo + GA > Initial 24-week study (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Placebo + GA > 48 week (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Teriflunomide 14 mg + GA > 48 week (n = 40)"]}

### `841e8089` — `ausschliessen_wegen_paper_mismatch`

- PMCID: PMC5433345 | Studie: NCT00811395
- Arme: Teriflunomide 7 mg + IFN-β vs. Placebo + GA
- Outcome: Overview of Adverse Events [AE]
- Gold: {"intervention_group_size": 37.0, "intervention_events": 3.0, "comparator_group_size": 40.0, "comparator_events": 2.0}
- Widerspruch: Gold-N 37 ist im Paper nur die Placebo-Extensionsspalte (`Placebo + GA > 24-week extension (n = 37)`), nicht der IFN-β-Arm des Records.
- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht 11 mal im Text (nur narrativ, Verweise auf die Schwesterstudie); als Tabellenspalte 0 mal.
- Gold-N in Tabellenspalten: {"37": ["Placebo + GA > 24-week extension (n = 37)"], "40": ["Placebo + GA > Initial 24-week study (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Placebo + GA > 48 week (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Teriflunomide 14 mg + GA > 48 week (n = 40)"]}

### `6f0bff0a` — `ausschliessen_wegen_paper_mismatch`

- PMCID: PMC5433345 | Studie: NCT00811395
- Arme: Teriflunomide 14 mg + IFN-β vs. Placebo + GA
- Outcome: Overview of AE With Potential Risk of Occurence
- Gold: {"intervention_group_size": 38.0, "intervention_events": 4.0, "comparator_group_size": 40.0, "comparator_events": 1.0}
- Widerspruch: Wie `081df6a7`: IFN-β-Arm gegen GA-Paper, Gold-N 38 nicht gedruckt.
- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht 11 mal im Text (nur narrativ, Verweise auf die Schwesterstudie); als Tabellenspalte 0 mal.
- Gold-N in Tabellenspalten: {"38": [], "40": ["Placebo + GA > Initial 24-week study (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Placebo + GA > 48 week (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Teriflunomide 14 mg + GA > 48 week (n = 40)"]}

### `af549414` — `ausschliessen_wegen_paper_mismatch`

- PMCID: PMC5433345 | Studie: NCT00811395
- Arme: Teriflunomide 7 mg + IFN-β vs. Placebo + GA
- Outcome: Liver Function: Number of Participants With Potentially Clinically Significant Abnormalities [PCSA]
- Gold: {"intervention_group_size": 37.0, "intervention_events": 0.0, "comparator_group_size": 40.0, "comparator_events": 1.0}
- Widerspruch: Wie `841e8089`: Gold-N 37 ist die Placebo-Extension, nicht der IFN-β-Arm.
- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht 11 mal im Text (nur narrativ, Verweise auf die Schwesterstudie); als Tabellenspalte 0 mal.
- Gold-N in Tabellenspalten: {"37": ["Placebo + GA > 24-week extension (n = 37)"], "40": ["Placebo + GA > Initial 24-week study (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Placebo + GA > 48 week (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Teriflunomide 14 mg + GA > 48 week (n = 40)"]}

### `284ddecb` — `ausschliessen_wegen_paper_mismatch`

- PMCID: PMC5433345 | Studie: NCT00811395
- Arme: Teriflunomide 7 mg + GA vs. Placebo + GA
- Outcome: Overview of AE With Potential Risk of Occurence
- Gold: {"intervention_group_size": 42.0, "intervention_events": 5.0, "comparator_group_size": 40.0, "comparator_events": 4.0}
- Widerspruch: Ziel-Outcome `peripheral neuropathy` kommt im Volltext 0-mal vor; das Paper berichtet diesen AE nicht.
- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht 11 mal im Text (nur narrativ, Verweise auf die Schwesterstudie); als Tabellenspalte 0 mal.
- Gold-N in Tabellenspalten: {"42": ["Teriflunomide 7 mg + GA > Initial 24-week study (n = 42)", "Teriflunomide 7 mg + GA > 24 week (n = 42)", "Teriflunomide 7 mg + GA > 48 week (n = 42)", "Teriflunomide 7 mg + GA > 24 week (n = 42)", "Teriflunomide 7 mg + GA > 48 week (n = 42)"], "40": ["Placebo + GA > Initial 24-week study (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Placebo + GA > 48 week (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Teriflunomide 14 mg + GA > 48 week (n = 40)"]}

### `61bfffb0` — `ausschliessen_wegen_paper_mismatch`

- PMCID: PMC10097606 | Studie: NCT02447991
- Arme: Rizatriptan vs. Placebo
- Outcome: Episodes With Photophobia/Phonophobia Reduced From Moderate/Severe to None/Mild
- Gold: {"intervention_group_size": 75.0, "intervention_events": 59.0, "comparator_group_size": 39.0, "comparator_events": 33.0}
- Widerspruch: Gold paart Teilnehmer-N (75/39) mit Episoden-Nennern (59/151, 33/89); keine Datenzeile enthaelt ein Goldpaar.
- Beleg: Episoden-Nenner im Text: 33/89*, 59/151*.
- Gold-N in Tabellenspalten: {"75": [], "39": []}

## Ausserhalb des Kerns — siebter Papier-Mismatch

Die Benchmark hat 95 Records; 16 davon liegen ausserhalb des 79er-Kerns. Der folgende Record traegt dieselbe Signatur wie die fuenf ausgeschlossenen Records aus PMC5433345 und wird nach demselben Protokoll dokumentiert, damit eine spaetere Erweiterung des Kerns nicht bei null beginnt. An den Messzahlen dieses Dokuments aendert er nichts.

### `06a5575e` — `dokumentiert_ausserhalb_kern`

- PMCID: PMC5433345 | Studie: NCT00811395 | Kern: nein (95er-Set)
- Arme: Teriflunomide 14 mg + IFN-β vs. Placebo + GA
- Outcome: Overview of Adverse Events [AE]
- Gold: {"intervention_group_size": 38.0, "intervention_events": 1.0, "comparator_group_size": 40.0, "comparator_events": 6.0}
- Widerspruch: Wie `081df6a7`: die Intervention nennt den IFN-β-Arm, das Paper (PMC5433345) ist die GA-Add-on-Studie. Gold-N 38 steht in 0 Spaltenpfaden und 0 Bruchangaben; das Modell liest folgerichtig den GA-Arm, den das Paper druckt.
- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht 11 mal im Text, als Tabellenspalte 0 mal.
- Gold-N in Tabellenspalten: {"38": [], "40": ["Placebo + GA > Initial 24-week study (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Placebo + GA > 48 week (n = 40)", "Teriflunomide 14 mg + GA > 24 week (n = 40)", "Teriflunomide 14 mg + GA > 48 week (n = 40)"]}
- Modellantwort (`run_190`, Arm v8): [{"field": "intervention_group_size", "value": 41.0}, {"field": "intervention_events", "value": 2.0}, {"field": "comparator_group_size", "value": 40.0}, {"field": "comparator_events", "value": 6.0}]
- Eigene Quellenangabe des Modells: {"row_label": "Any serious adverse event", "intervention_label": "Teriflunomide 14 mg + GA", "comparator_label": "Placebo + GA"} — gelesen wurde also der GA-Arm, den das Paper druckt.
- Treffer in dieser Antwort: 2 von 4 Goldzellen.

## Pruefung `de9c5218` (bleibt im Kern)

- PMCID: PMC5113250 | Gold: {"intervention_group_size": 230.0, "comparator_group_size": 226.0}
- Modellantwort: [{"field": "intervention_group_size", "value": 209.0}, {"field": "comparator_group_size", "value": 200.0}]
- Modelleigene Quelle: `{"spaltenkopf_vorhanden": true, "zeilen_klammer": ["(200)", "(209)", "(200)", "(209)"]}`
- Gatekeeper: {"230": {"behalten": true, "grund": "", "wert": 230.0}, "209": {"behalten": true, "grund": "", "wert": 209.0}}

Befund: Gold 230/226 steht im Spaltenkopf (`Duloxetine N = 230`, `Placebo N = 226`) und zusaetzlich in Table 1 als Basis-N. Der Gatekeeper haette den Spaltenkopf-Wert akzeptiert (oben belegt); das Modell hat stattdessen die analysierte Population aus der Outcome-Zeile genommen (`2.46 ± 0.07 (209)`). Beide Zellen sind damit loesbar — der Record bleibt im bereinigten Kern und liefert die 2 verbleibenden FP und FN.

## Grenzen

- Die Empfehlungen sind Antraege, keine Gold-Aenderung: die Originaldateien sind unberuehrt, eine Entscheidung braucht Freigabe.

- `valid_kern_records` ist eine Referenzliste im JSON, kein neuer Split.

