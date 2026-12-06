# Offline-Diagnose der letzten Treffer-Luecke

Schritt `60_zeilenbindung_diagnose.py`, ohne Netz und ohne Modellaufrufe.
Modellantworten stammen aus dem abgeschlossenen Lauf `run_ziel_felder`.

## Befund

1. **Zeilenbindung rettet die vier `falsche_zeile`-Records nicht.** Ihre Intervention (`Teriflunomide + IFN-β`) gehoert nicht zu diesem Paper (Add-on zu GA). Herkunft der Gold-Fallzahl je Record: `bmv2:f236cfd30` nirgends, `bmv2:e37c812f8` kopf, `bmv2:7904803d6` nirgends, `bmv2:e7112d51a` kopf. 38 steht an keiner Stelle als N, 37 nur in der Placebo-Extensionsspalte. Eine Regel 'Zeilen-N vor Spaltenkopf-N' kann einen Wert nicht erzeugen, der dort nicht gedruckt ist.

2. **Dieselbe Regel wuerde bmv2:5aa94f6ede9c5218 beschaedigen.** Dort ist der Spaltenkopf-N Gold (230/226), die Outcome-Zeile druckt aber die analysierte Population (209/200). Aus zwei TP wuerden zwei FP.

3. **Die Kuerzung grosser Tabellen bringt nichts.** Zeilen mit beiden Goldzahlen: 75+59 = 0, 39+33 = 1 (die eine ist die abgedruckte Suchstrategie, keine Datenzeile), 75+39 = 6 (Teilnehmerzahl-Spalte). Die Goldzellen mischen also Teilnehmer-N (75/39) mit Episoden-Nennern (59/151, 33/89): das Paar existiert in keiner Datenzeile.

4. **`bmv2:af343be1284ddecb` ist eine korrekte Abstention.** Das Ziel-Outcome ('peripheral neuropathy') steht 0 mal im Text; das Papier berichtet es nicht, und das Geschwister `bmv2:a5f9277c237161a8` (Hair loss) zeigt, dass die Tabellenzeile selbst bedienbar waere.

## A. Wo steht die Gold-Fallzahl als N?

| Herkunft | Gold-Fallzahlen |
| --- | ---: |
| `kopf` | 94 |
| `nirgends` | 50 |
| `zeile_bruch` | 2 |

Legende: `kopf` = nur als Spaltenkopf-N (`(n = 41)`), `zeile_klammer` = als Klammer-N der Outcome-Zeile (`2.46 (209)`), `zeile_bruch` = als Bruch (`59/151`), `nirgends` = an keiner Stelle als Fallzahl gedruckt.

### `bmv2:f236cfd3081df6a7` — Overview of Adverse Events [AE]

- PMC: PMC5433345 | Arm: Teriflunomide 14 mg + IFN-β
- Gold: {"intervention_group_size": 38.0, "intervention_events": 3.0, "comparator_group_size": 40.0, "comparator_events": 2.0}
- intervention_group_size = 38: **nirgends**
- comparator_group_size = 40: **kopf**, Kopf `Placebo + GA > Initial 24-week study (n = 40)`
- Modell: intervention_group_size = 41 aus `Teriflunomide 14 mg + GA > 48 week (n = 41)`
- Modell: intervention_events = 5 aus `Teriflunomide 14 mg + GA > 48 week (n = 41)`
- Modell: comparator_group_size = 40 aus `Placebo + GA > 48 week (n = 40)`
- Modell: comparator_events = 2 aus `Placebo + GA > 48 week (n = 40)`

### `bmv2:e37c812f841e8089` — Overview of Adverse Events [AE]

- PMC: PMC5433345 | Arm: Teriflunomide 7 mg + IFN-β
- Gold: {"intervention_group_size": 37.0, "intervention_events": 3.0, "comparator_group_size": 40.0, "comparator_events": 2.0}
- intervention_group_size = 37: **kopf**, Kopf `Placebo + GA > 24-week extension (n = 37)`
- comparator_group_size = 40: **kopf**, Kopf `Placebo + GA > Initial 24-week study (n = 40)`
- Modell: intervention_group_size = 42 aus `Teriflunomide 7 mg + GA > 48 week (n = 42)`
- Modell: intervention_events = 3 aus `Teriflunomide 7 mg + GA > 48 week (n = 42)`
- Modell: comparator_group_size = 40 aus `Placebo + GA > 48 week (n = 40)`
- Modell: comparator_events = 2 aus `Placebo + GA > 48 week (n = 40)`

### `bmv2:7904803d6f0bff0a` — Overview of AE With Potential Risk of Occurence

- PMC: PMC5433345 | Arm: Teriflunomide 14 mg + IFN-β
- Gold: {"intervention_group_size": 38.0, "intervention_events": 4.0, "comparator_group_size": 40.0, "comparator_events": 1.0}
- intervention_group_size = 38: **nirgends**
- comparator_group_size = 40: **kopf**, Kopf `Placebo + GA > Initial 24-week study (n = 40)`
- Modell: intervention_group_size = 41 aus `Teriflunomide 14 mg + GA > 48 week (n = 41)`
- Modell: intervention_events = 7 aus `Teriflunomide 14 mg + GA > 48 week (n = 41)`
- Modell: comparator_group_size = 40 aus `Placebo + GA > 48 week (n = 40)`
- Modell: comparator_events = 1 aus `Placebo + GA > 48 week (n = 40)`

### `bmv2:e7112d51af549414` — Liver Function: Number of Participants With Potentially Clinically Significant Abnormalities [PCSA]

- PMC: PMC5433345 | Arm: Teriflunomide 7 mg + IFN-β
- Gold: {"intervention_group_size": 37.0, "intervention_events": 0.0, "comparator_group_size": 40.0, "comparator_events": 1.0}
- intervention_group_size = 37: **kopf**, Kopf `Placebo + GA > 24-week extension (n = 37)`
- comparator_group_size = 40: **kopf**, Kopf `Placebo + GA > Initial 24-week study (n = 40)`
- Modell: intervention_group_size = 42 aus `Teriflunomide 7 mg + GA > 48 week`
- Modell: intervention_events = 0 aus `Teriflunomide 7 mg + GA > 48 week`
- Modell: comparator_group_size = 40 aus `Placebo + GA > 48 week`
- Modell: comparator_events = 1 aus `Placebo + GA > 48 week`

### `bmv2:5aa94f6ede9c5218` — Patient Global Impression of Improvement (PGI-I) at Week 14

- PMC: PMC5113250 | Arm: Duloxetine
- Gold: {"intervention_group_size": 230.0, "comparator_group_size": 226.0}
- intervention_group_size = 230: **kopf**, Kopf `Duloxetine (n = 230)`, Zeile `MMRM 5.09 ± 1.04 (226) −1.96 ± 0.11 (200) 5.14 ± 1.11 (230) `
- comparator_group_size = 226: **kopf**, Kopf `Placebo (n = 226)`, Zeile `MMRM 5.09 ± 1.04 (226) −1.96 ± 0.11 (200) 5.14 ± 1.11 (230) `
- Modell: intervention_group_size = 209 aus `Duloxetine N = 230 > Week 14 LS Mean Change ± SE (n)`
- Modell: comparator_group_size = 200 aus `Placebo N = 226 > Week 14 LS Mean Change ± SE (n)`

### `bmv2:af343be1284ddecb` — Overview of AE With Potential Risk of Occurence

- PMC: PMC5433345 | Arm: Teriflunomide 7 mg + GA
- Gold: {"intervention_group_size": 42.0, "intervention_events": 5.0, "comparator_group_size": 40.0, "comparator_events": 4.0}
- intervention_group_size = 42: **kopf**, Kopf `Teriflunomide 7 mg + GA > Initial 24-week study (n = 42)`
- comparator_group_size = 40: **kopf**, Kopf `Placebo + GA > Initial 24-week study (n = 40)`
- Modell: keine Zelle

### `bmv2:a5f9277c237161a8` — Overview of AE With Potential Risk of Occurence

- PMC: PMC5433345 | Arm: Teriflunomide 7 mg + GA
- Gold: {"intervention_group_size": 42.0, "intervention_events": 5.0, "comparator_group_size": 40.0, "comparator_events": 1.0}
- intervention_group_size = 42: **kopf**, Kopf `Teriflunomide 7 mg + GA > Initial 24-week study (n = 42)`
- comparator_group_size = 40: **kopf**, Kopf `Placebo + GA > Initial 24-week study (n = 40)`
- Modell: intervention_group_size = 42 aus `Teriflunomide 7 mg + GA > 48 week (n = 42)`
- Modell: intervention_events = 5 aus `Teriflunomide 7 mg + GA > 48 week (n = 42)`
- Modell: comparator_group_size = 40 aus `Placebo + GA > 48 week (n = 40)`
- Modell: comparator_events = 1 aus `Placebo + GA > 48 week (n = 40)`

## B. Grosse Tabelle kuerzen statt auslassen

- Record `bmv2:8ed5e4bc61bfffb0`, Tabellen im Input: [2, 3, 4, 7], ausgelassen: [0, 1, 5, 6]
- Eingabe 14050 Zeichen; Goldzellen im Input: {"intervention_group_size": false, "intervention_events": true, "comparator_group_size": true, "comparator_events": true}
- Gekuerzte GRADE-Tabelle (8933 Zeichen) enthaelt: {"intervention_group_size": true, "intervention_events": false, "comparator_group_size": true, "comparator_events": false}

| Aufbau | Goldzellen im Eingabetext | Records ohne volle Abdeckung |
| --- | ---: | ---: |
| ohne Kuerzung (produktiv) | 269 / 270 (99.6%) | 1 |
| mit Kuerzung (verworfen) | 266 / 270 (98.5%) | 2 |

Auszug des gekuerzten GRADE-Kopfs:

```
[1 GRADE profile: Triptans versus placebo for acute attacks of vestibular migraine] (id CD015322-tbl-0002; gekuerzt: nur Zeilen mit Ziel-Begriffen)
| Spalte 1 | Spalte 2 | Spalte 3 | Spalte 4 | Spalte 5 | Spalte 6 | Spalte 7 | Spalte 8 | Spalte 9 | Spalte 10 | Spalte 11 | Spalte 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| № of studies | Study design | Risk of b
```

Die Kuerzung gewinnt **0** Goldzellen und verliert **3** (`bmv2:4b4997cbab0`, `bmv2:8ed5e4bc61b`). Sie bleibt deshalb aus dem produktiven Pfad (`kuerze_tabelle` ist Messwerkzeug).

## Abdeckung des produktiven Pfads

- Goldzellen im Eingabetext: 269 von 270 (99.6%)
- Arm-B-False-Negatives im Eingabetext: 21 von 22
- Records ohne volle Goldabdeckung: 1

| Record | Goldzellen | in Eingabe |
| --- | ---: | ---: |
| `bmv2:8ed5e4bc61bfffb0` | 4 | 3 |

## C. Einzelfall `284ddecb`

- Goldzahlen im Input: {"intervention_group_size": true, "intervention_events": true, "comparator_group_size": true, "comparator_events": true}
- Modellantwort: keine Zelle
- Geschwister `bmv2:a5f9277c237161a8`: Gold {"intervention_group_size": 42.0, "intervention_events": 5.0, "comparator_group_size": 40.0, "comparator_events": 1.0}, Antwort [{"field": "intervention_group_size", "value": 42.0, "col_label": "Teriflunomide 7 mg + GA > 48 week (n = 42)", "row_label": "Hair lossb"}, {"field": "intervention_events", "value": 5.0, "col_label": "Teriflunomide 7 mg + GA > 48 week (n = 42)", "row_label": "Hair lossb"}, {"field": "comparator_group_size", "value": 40.0, "col_label": "Placebo + GA > 48 week (n = 40)", "row_label": "Hair lossb"}, {"field": "comparator_events", "value": 1.0, "col_label": "Placebo + GA > 48 week (n = 40)", "row_label": "Hair lossb"}]

## Grenzen

- Die Klassifikation prueft, **wo** eine Zahl gedruckt steht, nicht ob die Zeile fachlich die richtige ist.

- Ohne Modellaufruf ist nicht belegbar, wie ein Prompt mit der Regel tatsaechlich antwortet; hier steht nur, ob die Goldzahl als Zeilen-N ueberhaupt existiert.

