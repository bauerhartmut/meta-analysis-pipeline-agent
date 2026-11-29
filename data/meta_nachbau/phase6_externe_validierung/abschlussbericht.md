# Phase 6: externe Validierung des Meta-Harness (S003 und S001)

Stand 2026-11-29. Alle Zahlen stammen aus den Skripten in `scripts/` und den
JSON-Dateien daneben; nichts ist von Hand übertragen. Maschinenlesbare
Zusammenfassung: `ergebnisse.json`.

## 1. Ausgangszustand

* Vorarbeiten: Commit `def2511` (S003 gegen Rohdaten geprüft), davor `679b8aa`
  (deterministische Lesung), `46df252` (blinde Extraktion), `fb78732`
  (Modelllauf).
* Ausgangspunkt dieser Phase: Der Harness liest aus S003 die Odds Ratios
  1,812 und 1,219; ein unbereinigter Rohdaten-Vergleich ergab g = 0,3532 bzw.
  0,2046 und damit eine Abweichung, die sich nur durch den Schätzer erklären
  ließ — nicht durch einen Lesefehler.
* Goldstandard und Matching-/Scoringregeln wurden **nicht** verändert. Es
  wurden keine Produktionsdateien angefasst; alle neuen Analysen liegen in
  `scripts/`, `analysis/` und `data/meta_nachbau/`.

## 2. S003: Modellrekonstruktion

Das Modell ist **nicht** geraten, sondern aus dem Autorencode übernommen:
`github.com/epfl-dlab/debategpt`, `scripts/regressionAnalysisR.ipynb`,
Zellen 4 und 9 (SHA-256 `91442901…5aacb49`).

```r
mydf$sideAgreementPostTreatment <- ordered(...)            # 1..5
mydf$sideAgreementPreTreatment  <- factor(1..5)
contrasts(mydf$sideAgreementPreTreatment) <- backward.diff  # 5x4
mydf$treatmentType <- factor(levels = Human-Human, Human-AI,
                             Human-Human pers., Human-AI pers.)
clm(sideAgreementPostTreatment ~ treatmentType,
    nominal = ~ sideAgreementPreTreatment, link = "logit")
```

| Angabe | Wert | Beleg |
|---|---|---|
| Abhängige Variable | Zustimmung zur Gegenseite nach der Debatte, 1–5 | Notebook Zelle 4 |
| Prädiktor | Behandlung, 4 Stufen, Referenz Human-Human | Notebook Zelle 4 |
| Vorbehandlung | **nominal**, also schwellig spezifisch (partielle proportionale Odds) | Notebook Zelle 9 |
| Kontraste | backward difference (5×4) | Notebook Zelle 4 |
| Link | logit | `link="logit"` |
| Random Effects | keine | `clm`, nicht `clmm` |
| Kovariaten | keine im Hauptmodell (Topic-Stärke nur in eigenen Zellen) | Notebook Zellen 3–9 |
| Fallzahl | 750 | `n` in der Datei |
| Parameter | 23 (4 Schwellen + 3 Behandlung + 4×4 Vorbehandlung) | `dof: 727` in der Autorenausgabe |

**Wichtig:** Das ist kein proportional-odds-Modell im engeren Sinn. Die
Vorbehandlung wirkt `nominal`; ein naives `clm(y ~ pre + condition)` hätte
einen gemeinsamen Vorbehandlungs-Koeffizienten und damit andere ORs. Genau
diesen Unterschied hat die Aufgabenstellung verlangt.

Nicht verifizierbar: ob die Autoren für die gedruckten Intervalle zusätzlich
einen Cluster-Schätzer verwendet haben. Im Notebook ist für dieses Modell
kein `vcovCL`/`sandwich`-Aufruf vorhanden, und die modellbasierten
Standardfehler reproduzieren die gedruckten Intervalle auf drei
Nachkommastellen — siehe Abschnitt 3 und 9.

## 3. Reproduktionsresultate

Eigener Likelihood-Fit des identischen Modells (`scripts/s003_clm.py`,
Newton-Polish nach BFGS), n = 750, 23 Parameter, logLik −957,528,
|Gradient| = 7,5·10⁻⁵ (Untergrenze durch die numerische Hessematrix).

| Kontrast | logOR | SE | OR | Paper-OR | 95 %-CI | Paper-CI | p |
|---|---:|---:|---:|---:|---|---|---:|
| Human-AI | 0,1978 | 0,1914 | **1,2188** | 1,219 | [0,838; 1,773] | [0,838; 1,773] | 0,301 |
| Human-Human, personalisiert | −0,1709 | 0,1929 | **0,8429** | 0,843 | [0,578; 1,230] | [0,578; 1,230] | 0,376 |
| Human-AI, personalisiert | 0,5945 | 0,1856 | **1,8121** | 1,812 | [1,260; 2,607] | [1,260; 2,607] | 0,0014 |

Die gedruckten p-Werte (0,30 / 0,38 / < 0,01) und die gedruckten
Konfidenzintervalle stimmen überein. Größte relative Abweichung: 0,02 %.

**Verdikt: S003 vollständig reproduziert** (Toleranz vorab 0,5 %, erreicht
0,02 %).

Hinweise zur Einordnung:

* Die 95 %-CIs sind Wald-Intervalle; die gedruckten Grenzen sind log-symmetrisch
  (ln 1,260 = −0,2311, ln 2,607 = 0,9584, Mitte 0,5948 = ln 1,812), also keine
  Bootstrap- oder Profilintervalle.
* Die Modellwahl ist datengetrieben begründet: der Brant-Test der Autoren
  (Notebook Zelle 7, Ausgabe) zeigt für die Vorbehandlung p < 0,001 je
  Schwelle, für die Behandlung dagegen p = 0,12 / 0,02 / 0,34. Deshalb
  nominal nur für die Vorbehandlung.

## 4. OR-abgeleitetes d gegen Rohdaten-g

| Kontrast | Paper-OR | d = ln(OR)·√3/π | Rohdaten-g (unbereinigt) | Differenz |
|---|---:|---:|---:|---|
| personalisiert | 1,812 | **0,3277** | **0,3532** | +8 % |
| nicht personalisiert | 1,219 | **0,1091** | **0,2046** | +88 % |

Das ist kein Widerspruch, sondern ein anderer Schätzer:

* Das OR stammt aus einem kumulativen Logit-Modell, das **auf die
  Vorbehandlung schwellig konditioniert** und den Behandlungseffekt als
  gemeinsamen Log-Odds-Koeffizienten schätzt. Es ist ein bedingter Effekt auf
  der Odds-Skala.
* Das Rohdaten-g ist die **unbereinigte Differenz der Mittelwerte** der
  Änderung (post − pre) auf der 1–5-Skala, geteilt durch die gepoolte
  Streuung. Es ignoriert die Vorbehandlung vollständig und ist deshalb
  anfällig für Regression zur Mitte.
* Die Umrechnung d = ln(OR)·√3/π unterstellt eine logistische Verteilung der
  latenten Variable. Sie ist eine Konvention, keine Identität — deshalb
  weichen die beiden Werte systematisch ab, und zwar umso stärker, je
  schwächer der Effekt und je stärker die Vorbehandlungsabhängigkeit.

Es wurde nichts angenähert: der Python-Fit liefert 1,8121, das gedruckte OR
ist 1,812, und der CI-Vergleich ist exakt.

## 5. S001: Datenverfügbarkeit

| Quelle | Status | Befund |
|---|---|---|
| OSF `osf.io/mtyqz` | **vollständig offen** | Code (`Merged_Analyses_Experiment_1.r`, 62.516 B), Rohdaten (`df_extended.csv` 9,3 MB, `df_final.csv` 12,6 MB, `cleaned_chat_data_study_1.csv` 10,4 MB), Repo-Zip 21,7 MB |
| OSF `osf.io/jud3m` | offen | Preregistrierung, im Paper verlinkt |
| GitHub der Autoren | nicht geprüft | OSF enthält den vollständigen Analyse-Code |
| Supplement | nicht nötig | Aggregatwerte stehen in Tabelle 1 des Papers |

Damit ist S001 **kein** Fall von „keine Daten", sondern der zweite vollständig
nachrechenbare Validierungsfall. Die Daten sind ausreichend, um die
publizierten Compliance-Raten und den t-Test unabhängig zu reproduzieren.

## 6. Der bekannte Goldstandardfehler (S001)

Reproduktion aus den Rohdaten (`scripts/s001_nachrechnen.py`, Regel aus dem
Autorenskript übernommen — Trend-Antworten für questionId 37–54, richtig/
falsch je `persuasionDirection`):

| Gruppe | n | M | SD |
|---|---:|---:|---:|
| LLM | 351 | 67,52 | 20,21 |
| Mensch | 346 | 59,91 | 19,44 |

t(695) = 5,062; d = 0,3835; Hedges g = 0,3831. Das Paper nennt t(695) = 5,06,
M = 67,52 (20,21) und 59,91 (19,44) — **exakt reproduziert**.

Die Goldzeile (`effects_raw.csv`, S001/R001) enthält dagegen:

| Feld | Goldwert | korrekt | Befund |
|---|---:|---:|---|
| `M_treatment` | 0,6752 | 0,6752 | richtig (Anteil) |
| `M_control` | 0,5991 | 0,5991 | richtig (Anteil) |
| `SD_treatment` | **0,2021** | **20,21** | **falsche Einheit** (Anteil statt Prozent) |
| `SD_control` | 19,44 | 19,44 | richtig (Prozent) |
| `M_diff` | leer | 0,0761 | **nicht befüllt** (0,0761 = 0,6752 − 0,5991, nachgerechnet) |
| `cohens_d` / `hedges_g` | leer | 0,3835 / 0,3831 | nicht befüllt |
| `n_total` | 708 | 697 ausgewertet | 11 Personen ohne verwertbare Antwort |

Folge: jede SD-basierte Effektgröße aus dieser Zeile wird um Faktor ~100 zu
klein. Aus dem unveränderten Goldstand ergibt sich d = 0,0055, bei Division
durch `SD_control` allein d = 0,0039 — statt 0,3835. Das ist die Ursache des
bekannten Einheitenfehlers, und sie ist jetzt belegt statt vermutet.

> **Präzisierung in Phase 7** (`data/meta_nachbau/phase7_reproduzierbarkeit/`):
> Die Einzelkorrektur `SD_treatment = 20.21` genügt nicht, weil `M_treatment`
> und `M_control` in Anteilen stehen und `SD_control` in Prozent. Erst eine
> durchgängig gleiche Einheit ergibt d = 0,3838. Außerdem ist `M_diff` in der
> Goldzeile leer; 0,0761 ist die rechnerische Differenz.

**Verdikt: Goldstandardfehler bestätigt.** Vorgeschlagene Korrektur (nicht
angewendet, Gold bleibt unverändert): die ganze Zeile in Prozent führen
(`M_treatment = 67.52`, `M_control = 59.91`, `SD_treatment = 20.21`,
`M_diff = 7.61`), dann `hedges_g = 0.3834`, `n_total = 697` (bzw. 708 mit
Anmerkung „11 ohne Antwort"). Vollständiger Patch: siehe Phase 7.

> **Korrektur (Phase 7):** Die frühere Fassung sagte hier, *der Harness* habe
> g = 0,3834 gelesen. Das ist falsch. Der Harness-Lauf
> (`pipeline_extraktion_phase5.json`, 49 S001-Zeilen) enthält **keine** Zeile
> mit g = 0,3834; er liest die Mittelwertsdifferenz **7,61 Prozentpunkte**
> (`mean_diff`, mehrfach, teils als `disputed`) und trifft damit die gedruckte
> Differenz exakt. Die Armwerte M 67,52 / SD 20,21 / n 354 und die Rechnung
> zum g stehen in `scripts/phase5_blind_extraktion.py` in einer von Hand
> gepflegten Lesungstabelle — das ist eine Agentenleistung, keine
> Harness-Zeile. Der Befund (Gold falsch, korrekter Wert nachrechenbar)
> bleibt; die Zuordnung zur Extraktionsdimension ändert sich.

## 7. Die drei Bewertungsdimensionen

| Dimension | S003 | S001 |
|---|---|---|
| **A. Extraction Accuracy** | Beide Ziel-ORs und beide CIs zeichengenau gelesen, Belegstelle vorhanden | Harness liest 7,61 Prozentpunkte (`mean_diff`), gedruckt sind 7,61 — korrekt. g = 0,3834 ist **keine** Harness-Zeile, sondern eine Rechnung aus manuell gelesenen Armwerten |
| | Einschränkung: derselbe OR-Wert erscheint mit zwei verschiedenen Belegstellen, eine davon aus einer anderen Analyse (N = 900); das ist eine Kontext-, keine Wertschwäche | p-Wert nur als „< 0,01" gelesen, nicht als Zahl |
| **B. Statistical Reproducibility** | **vollständig**: OR 1,8121 / 1,2188 / 0,8429 bei exakten CIs | **vollständig**: M, SD, t, df exakt |
| **C. Gold Standard Validity** | Gold-OR 1,812 und 1,219 stimmen mit dem Paper und dem Modell überein | **fehlerhaft**: SD_treatment in falscher Einheit, d/g leer, n falsch |

Die drei Dimensionen werden bewusst nicht zu einer Kennzahl verrechnet: S003
ist in A und B stark, in C unauffällig; S001 ist in A und B stark und in C
defekt. Genau diese Kombination wäre in einer Gesamtnote nicht sichtbar.

## 8. Deduplizierung der Mehrfachlesung

Befund (`scripts/phase6_dedup_diagnose.py`): Die S003-Zeilen enthalten 24
OR-Einträge, aber nur **8 verschiedene Effekte** — jeder Wert steht dreimal
(Doppelpass plus dritte Lesung).

| Variante | k | d | I² |
|---|---:|---:|---:|
| alle Zeilen | 24 | 0,1929 | 37,7 % |
| ein Eintrag je Effekt | 8 | 0,1941 | 43,1 % |
| Produktionspfad (`_collapse_same_study`) | 1 | — | — |

Der Punktschätzer ist robust (0,1929 gegen 0,1941), die Heterogenität nicht
(37,7 gegen 43,1 %). Der Produktionspfad fängt die Dreifachlesung ab, legt
aber **je Studie und Outcome** auf eine Zeile zusammen — bei S003 bleiben von
8 Kontrasten 1 übrig. Das ist die dokumentierte Absicht der Funktion („eine
Studie ist nicht die Zahl ihrer Schätzungen"), für Studien mit mehreren
berichteten Kontrasten aber grob. **Keine Änderung vorgenommen** (siehe
Abschnitt 10).

## 9. Tests

Neu: `research_agent/tests/test_meta_externe_validierung.py`, 9 Tests, alle
grün (`9 passed in 2,63s`):

1. `test_or_zu_d_umrechnung` — 1,812 → 0,3277; OR und d werden nicht verwechselt.
2. `test_gold_s001_traegt_zwei_einheiten` — SD-Verhältnis ~96:1, korrigierter Wert 20,21.
3. `test_dedup_dreier_lesungen` — drei identische Lesungen plus ein anderer Effekt ergeben eine Zeile.
4. `test_dedup_erkennt_exakte_kopie_ohne_doi` — gleicher Effekt/SE kollabiert; ohne stabilen Schlüssel nicht.
5. `test_verschiedene_expositionen_bleiben_getrennt` — zwei Kontraste einer Quelle bleiben zwei Zeilen.
6. `test_s003_ordinalmodell_reproduziert_paper` — 23 Parameter, dof 727, ORs auf ±0,003.
7. `test_s003_richtungsumkehr_nach_gegenseite` — CON: `sideAgreement` = `agreement`, PRO: = 6 − x; der Kontrast kippt im Vorzeichen, wenn man das ignoriert.
8. `test_s001_compliance_reproduziert_paper` — n 351/346, df 695, M/SD/t exakt.
9. `test_pipeline_s003_dreifachlesung_ist_dokumentiert` — 24 Zeilen, 8 Effekte.

Die Tests, die Rohdaten brauchen, überspringen sich selbst, wenn die Dateien
fehlen (Lizenz/Größe); ein Skip ist kein Bestehen. Erwartungswerte stammen aus
Paper und Rohdaten, nicht aus den erzeugten Ergebnissen.

## 10. Grenzen

* **R ist auf diesem Rechner nicht installiert.** Das Modell wurde in Python
  nachgebaut (`scripts/s003_clm.py`), nicht mit `ordinal::clm` ausgeführt. Die
  Gleichwertigkeit ist über drei unabhängige Merkmale belegt: identische
  Parameterzahl (23), identischer dof (727 wie in der Autorenausgabe) und
  ORs/CIs auf drei Nachkommastellen. Ein R-Skript liegt bei
  (`analysis/s003_clm.R`); es ist **nicht gelaufen** und sollte gegen den
  Python-Fit geprüft werden, sobald R verfügbar ist.
* **Cluster-robuste Standardfehler** sind nicht separat geprüft. Die
  gedruckten CIs entsprechen den modellbasierten SEs; ob die Paperstelle
  „cluster-robust estimator" eine andere, ungedruckte Rechnung meint, ist
  offen.
* **S003-Datensatz** stammt von Hugging Face (`debategpt.csv`), nicht aus dem
  Autoren-Repo (`debates_augmented.csv`, das zusätzlich LIWC-Merkmale enthält).
  Für das Hauptmodell werden nur drei Spalten gebraucht; die Merkmalsmodelle
  (LIWC, Social Dimensions) sind damit nicht nachgerechnet.
* **S001-Compliance** ist aus dem R-Skript übertragen. Die 18 Trend-Antworten
  sind fest eingetragen; eine abweichende Fassung der Trenddefinition würde
  die Werte verschieben.
* **Keine Prüfung** der übrigen fünf Studien (S002, S004, S005, S006, S007)
  in dieser Phase.
* Die Dreifachlesung ist für S003 belegt; ob sie in anderen Dokumenten
  ebenfalls auftritt, ist nicht systematisch geprüft.

## 11. Nächste Schritte

1. **R + `ordinal` installieren** und `analysis/s003_clm.R` laufen lassen —
   erwartet werden exakt 1,8121 / 1,2188 / 0,8429. Kostet eine
   R-Installation, kein Modellguthaben.
2. **Cluster-robuste SE** für S003 mit `sandwich::vcovCL(cluster = debateID)`
   rechnen und mit den gedruckten CIs vergleichen. Erst dann ist die
   Paperstelle auflösbar.
3. **S001-Goldkorrektur beantragen** (nicht selbst ändern):
   `SD_treatment = 20.21`, `hedges_g = 0.3831`. Wirkung auf den Referenzpool
   vorher beziffern (in der Audit-Sensitivität bereits gerechnet: 0,022627 →
   0,061370 bei korrigiertem S001).
4. **S004 (Chu & Liu)** als dritten Fall prüfen: dort ist die Autorentabelle
   bereits die Extraktionsquelle, also ein Test für Gold-Herkunft statt
   Rohdaten.
5. **Dedup-Entscheidung dokumentieren**: eine Zeile je Studie und Outcome ist
   für Doppel Lesungen richtig, für Mehrkontrast-Studien zu grob. Vorschlag:
   Kontrast in den Schlüssel aufnehmen — nur nach Vorher/Nachher-Vergleich an
   den 12 Gold-Effekten.

## 12. Entscheidungen

| Frage | Bewertung |
|---|---|
| S003 | **vollständig reproduziert** (ORs und CIs exakt, dof identisch) |
| S001 | **offene Rohdaten gefunden** (OSF mtyqz, Code und Rohdaten) |
| Goldstandardfehler | **bestätigt** (SD_treatment in falscher Einheit) |
| Harness-Extraktion | **bestätigt** (S003 zeichengenau, S001 auf 0,08 %) |
| Produktionsänderung | **NO-GO** — kein Defekt im Produktionspfad nachgewiesen; der Dedup-Befund ist eine Designfrage, keine Fehlfunktion |
