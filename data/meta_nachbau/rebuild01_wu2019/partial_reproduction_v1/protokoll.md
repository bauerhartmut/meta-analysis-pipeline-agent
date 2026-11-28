# Protokoll Partial Reproduction Harness v1

**Fall:** Wu et al. 2019, SGLT2-Hemmer + Insulin (DOI `10.1111/jdi.12876`, PMC6400156).
**Lauf:** `partial_reproduction_v1`, angelegt 2026-11-28.
**Status:** vorläufige Teilreproduktion über **8 von 10** Primärstudien. Keine
vollständige Reproduktion. Keine Netzabrufe, keine Modellaufrufe, keine
Imputation.

## 1 Datenbasis

Lokal vorhanden und inhaltlich geprüft (Phase B, `phase_b_zugang.json`):

| Studie | DOI | Datei | Format |
|---|---|---|---|
| JPW 2009 | `10.2337/dc09-0517` | `quellen/PMC2732143.xml` | JATS |
| JPW 2014 | `10.1111/dom.12187` | `volltexte/jpw_2014.pdf` | PDF |
| JR 2014 | `10.2337/dc13-3055` | `volltexte/jr_2014.pdf` | PDF |
| JR 2015 | `10.1111/dom.12503` | `quellen/PMC5034797.xml` | JATS |
| NI 2016 | `10.1186/s12933-016-0407-4` | `quellen/PMC4912792.xml` | JATS |
| HI 2016 | `10.1111/dom.12745` | `quellen/PMC5484364.xml` | JATS |
| KS 2016 | `10.14740/jocmr2741w` | `quellen/PMC5047019.xml` | JATS |
| YT 2017 | `10.1111/dom.12957` | `quellen/PMC5637911.xml` | JATS |

Nicht vorhanden: **BN 2015** (`10.2337/dc14-1237`), **EA 2016** (`10.1111/dom.12853`).
Sie fehlen in jedem Pool und wurden nicht ersetzt.

## 2 Methodik, wörtlich aus dem Original

Aus PMC6400156, Abschnitt „Statistical analysis":

> „We calculated pooled outcomes for weighted mean differences (WMDs) and 95%
> confidence intervals (CIs) using a random‐effects model. Heterogeneity was
> assessed using the I 2 statistic. Values >50% were viewed as indicative of
> moderate‐to‐high heterogeneity. […] We used Review Manager version 5.3 […]
> and Stata/SE 12.0."

Daraus folgt für diesen Lauf:

- **Effektmaß WMD**, Intervention minus Kontrolle (negativ = SGLT2-Hemmer niedriger).
- **Random Effects mit DerSimonian–Laird**, weil RevMan 5.3 DL verwendet; das
  τ²-Verfahren selbst nennt der Text nicht.
- **Wald-Intervall 1,96 · SE**, ebenfalls RevMan-5.3-Verhalten.
- **I² und Q** wie berichtet.

Das ist eine **benannte Abweichung von der Hausregel**: `research_agent/meta/pooling.py`
nutzt Hartung–Knapp-Sidak als Standardintervall. Hier wird bewusst Wald gerechnet,
weil sonst nicht das Original nachgebildet, sondern eine andere Analyse
gerechnet würde. Die Hausregel bleibt für alle anderen Läufe unangetastet.

## 3 Entscheidungen, die das Original offenlässt

1. **Dosisarm.** Bei mehreren Dosen gegen eine Kontrolle ist der **höchste Arm**
   gewählt (JPW 2009: 20 mg; JPW 2014: 10 mg; JR 2014: 25 mg; JR 2015: 25 mg).
   Begründung: RevMan kann eine Kontrollgruppe nicht zweimal verwenden; welche
   Regel die Autoren hatten, steht nicht im Text. Die Wahl ist damit eine
   dokumentierte Annahme, keine Reproduktion.
2. **Zeitpunkt.** Je Studie der **primäre Endpunkt**, sonst der letzte
   berichtete Zeitpunkt der Doppelblindphase: JPW 2009 Woche 12, JPW 2014
   Woche 104, JR 2014 Woche 18 (Insulin Woche 52), JR 2015 Woche 18 (Insulin
   Woche 78), NI 2016/HI 2016 Ende Behandlung, KS 2016 Woche 24, YT 2017
   Woche 16. Der gepoolte Zeithorizont ist damit gemischt — genau wie im
   Original, das nur das Gesamt-k nennt.
3. **Wertquelle.** Vorrang hat die **berichtete Gruppendifferenz mit KI**
   (oder SE). Nur wo sie fehlt, wird sie aus armweisen Änderungen abgeleitet
   (SE = √(SE₁² + SE₂²)). Die Spalte `status` in `extraction_results.csv`
   trennt `berichtet`, `berichtet_umgerechnet` und `abgeleitet`.
4. **Einheiten.** FPG/PPG in mg/dL wurden mit **18,0182** nach mmol/L
   umgerechnet. Der Faktor ist der Glukose-Molekulargewichtsfaktor; die
   Umrechnung ist damit rechnerisch nachvollziehbar, nicht geschätzt.
5. **KS 2016.** Der Glargine-Arm ist **nicht** verwendet: er ist keine
   „SGLT2-Hemmer zusätzlich zu Insulin"-Bedingung im Sinne der Frage, sondern
   eine andere Vergleichsgruppe. Verwendet ist Insulin+Tofogliflozin gegen
   Insulin.

## 4 Als ungeklärt geführt (nicht geschätzt)

| Studie | Was fehlt | Warum |
|---|---|---|
| JPW 2014 | SBP/DBP | nur armweise Mittelwerte im Text (−0,5/−1,3 vs −7,5/−4,0 mmHg), keine Streuung berichtet |
| JR 2014 | SBP bei 25 mg | nur 10 mg mit Zahlen im Text; 25 mg ausdrücklich „did not reach significance", Werte in Supplementary Table 2 |
| JR 2015 | SBP/DBP | in Table 1 nicht enthalten |
| NI 2016 | Insulin | Table 3 führt Insulin nicht als eigene Zeile |
| HI 2016 | SBP/DBP, Insulin | SBP/DBP nur als Prosa ohne Streuung; Insulin nur als Regeltext |
| JPW 2009 | SBP/DBP | Table 2 enthält nur A1C, FPG, Gewicht, TDDI, PPG |

Diese Lücken sind der Grund, warum SBP (k = 3), DBP (k = 4) und PPG (k = 2)
nur Sichtungscharakter haben.

## 5 Was der Lauf nicht enthält

- **Keine Sicherheitsendpunkte.** Hypoglykämie und Genitalinfektionen sind
  RR-Pools aus Supplement „Data S5", das lokal nicht vorliegt. Die im
  Artikeltext genannten Werte (RR 1,09 [1,02; 1,17]; RR 5,25 [3,55; 7,74])
  sind **nicht** nachgerechnet.
- **Kein Uric-acid-Pool.** Der publizierte Wert steht nur in Abbildung 8,
  nicht im Text; ohne die Abbildung fehlt die Vergleichszahl.
- **Keine Publikationsbias- oder Subgruppenanalysen.** Deren Studienbesatz ist
  ohne die Forest-Plot-Zahlen nicht rekonstruierbar.

## 6 Prüfungen

- `sensitivity_checks.csv`: Leave-one-out je Endpunkt (keine Einzelstudie
  verschiebt einen Pool um mehr als 2,2 Einheiten), Sensitivität „nur
  berichtete Differenzen", Fixed-Effect-Vergleich.
- Summenprobe: die WMD-Werte in `reconstructed_effects.csv` sind aus
  `extraction_results.csv` mit `scripts/partial_reproduction_v1.py`
  reproduzierbar; das Skript prüft nichts nach, es rechnet nur — die
  Extraktion selbst ist die Annahme.
- Die sechs Referenzwerte des Auftraggebers sind mit diesem Lauf **gegen den
  Artikeltext verifiziert** (HbA1c −0,49; FPG −1,10; SBP −3,17; Gewicht
  −2,13; RR Hypoglykämie 1,09; RR Genitalinfektion 5,25). Sie dürfen damit in
  Phase 6 als Referenz gelten — nicht als Zielwert der Extraktion.

## 7 Reproduktion

```
python scripts/partial_reproduction_v1.py
```

Schreibt `study_inventory.csv`, `outcome_study_matrix.csv`,
`reconstructed_effects.csv`, `reconstructed_effects.json`,
`original_comparison.csv`, `sensitivity_checks.csv` und
`partial_reproduction_report.md` in dieses Verzeichnis.
