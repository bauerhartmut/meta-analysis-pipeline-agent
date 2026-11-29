# Phase 7: S003-R-Reproduktion und Cluster-SE-Audit

Stand 2026-11-29. Ausgangspunkt: Commit `b06cba0`. Alle Zahlen stammen aus den
Skripten in `scripts/` und `analysis/` und den JSON-Dateien daneben; nichts ist
von Hand übertragen. Ein Befehl für alles: siehe Abschnitt 7.

## 1. Was diese Phase klären sollte

Nach Phase 6 blieben zwei methodische Unsicherheiten:

1. Die Python-Reproduktion von S003 traf Parameterzahl, Freiheitsgrade und
   Konfidenzintervalle exakt — sie war aber kein *Lauf* des Originalmodells
   mit `ordinal::clm`.
2. Der Preprint nennt für dieses Modell cluster-robuste Standardfehler
   (Liang-Zeger). Ob die gedruckten Intervalle diese Rechnung tragen, war
   offen.

## Herkunft der Zahlen: Harness oder Agent

Die Validierung trennt zwei Leistungen, die leicht verwechselt werden. Der
Harness ist der Produktionspfad, der aus einem Dokument Zeilen extrahiert
(`pipeline_extraktion_phase5.json`). Alles, was in diesem Bericht gerechnet
wird — R-Modell, Cluster-Varianz, Goldkorrektur —, ist Agentenarbeit.

| Zahl | Quelle | Urheber |
|---|---|---|
| S003 OR 1,812 / 1,219 / 0,843 mit CIs | `pipeline_extraktion_phase5.json`, 33 S003-Zeilen | **Harness** |
| S001 Mittelwertsdifferenz 7,61 Prozentpunkte | dieselbe Datei, 49 S001-Zeilen (`mean_diff`, teils `disputed`) | **Harness** |
| S001 g = 0,3834 | `scripts/phase5_blind_extraktion.py`, von Hand gepflegte Lesungstabelle M 67,52 / SD 20,21 / n 354 | **Agent** (manuelle Lesung, dann gerechnet) |
| S001 t = 5,062, d = 0,3835, g = 0,3831 | `scripts/s001_nachrechnen.py` auf den OSF-Rohdaten | **Agent** |
| S003 Koeffizienten, SEs, CIs, logLik, dof (R und Python) | `s003_clm_r.json`, `s003_clm.json` | **Agent** |
| Cluster-SE CR0/CR1, Score-Kontrolle | `s003_clm.json` | **Agent** |
| Gold-Patch S001 | `gold_patch_s001.json` | **Agent** |

Konsequenz für die Bewertung: In dieser externen Validierung ist die
Extraktionsdimension **nur für S003** durch einen echten Harness-Lauf belegt.
Für S001 hat der Harness die Differenz (7,61) korrekt gelesen, aber keine
effektstarke Zeile (g) geliefert; das g stammt aus einer manuellen Lesung.
Die frühere Formulierung in Phase 6, "der Harness las g = 0,3834", ist dort
korrigiert.

## 2. Phase 1: R-Umgebung

R war auf dem Rechner nicht installiert. Zwei Wege wurden versucht, beide
lokal und ohne Administratorrechte:

| Versuch | Ergebnis |
|---|---|
| conda-forge über micromamba: `r-base 4.5.3`, `r-ordinal 2026.7.26` | **gescheitert**: `library(ordinal)` bricht mit `Mingw-w64 runtime failure: 32 bit pseudo relocation ... out of range` ab. Ursache ist `ucminf.dll` (gfortran). Auch nach Abschalten von `DYNAMIC_BASE` (Skript `scripts/phase7_r_dll_patch.py`, DLL danach zurückgesetzt) bleibt der Fehler: die Relokationsdistanz ist größer als 2 GiB. Das ist ein Build-Defekt des Pakets, kein Modellproblem. |
| CRAN-Installer `R-4.6.2-win.exe`, `install.packages(type="binary")` | **erfolgreich** |

Verwendet wird damit:

| Angabe | Wert |
|---|---|
| R | 4.6.2 (2026-10-29 ucrt) |
| ordinal | 2026.7.26 |
| sandwich | 3.1.3 |
| Matrix | mit ordinal geliefert |
| Installation | `.R-cran/` (gitignored), `docs`/Log in `r_cran_install.log` |

`analysis/s003_clm.R` führt genau den Aufruf aus dem Autoren-Notebook aus:

```r
clm(sideAgreementPostTreatment ~ treatmentType,
    nominal = ~ sideAgreementPreTreatment, link = "logit")
```

mit `ordered()`-Outcome, `factor(1:5)` für die Vorbehandlung,
`backward.diff`-Kontrasten (5×4), Referenz Human-Human und ohne
Random-Effekte. Es wurde nichts an der Spezifikation geändert. Die
Kontrastmatrix ist über ihre **Spaltensummen** = 0 geprüft (das ist die
backward-difference-Kodierung; die Zeilensummen sind absichtlich −2, −1, 0,
1, 2).

## 3. Phase 2: Reproduktionsvergleich

| Größe | R (`ordinal::clm`) | Python-Nachbau | Paper |
|---|---:|---:|---:|
| n | 750 | 750 | 750 |
| Parameter | 23 | 23 | dof 727 ⇒ 23 |
| Freiheitsgrade | 727 | 727 | 727 (Autorenausgabe) |
| logLik | −957,5276 | −957,5276 | — |
| Human-AI logOR | 0,197848 | 0,1978483 | OR 1,219 |
| Human-Human pers. logOR | −0,170948 | −0,1709478 | OR 0,843 |
| Human-AI pers. logOR | 0,594500 | 0,5944993 | OR 1,812 |
| Human-AI SE | 0,191360 | 0,1913594 | — |
| Human-Human pers. SE | 0,192884 | 0,1928855 | — |
| Human-AI pers. SE | 0,185574 | 0,1855759 | — |
| Human-AI OR [95 % CI] | 1,2188 [0,838; 1,773] | 1,2188 [0,838; 1,773] | 1,219 [0,838; 1,773] |
| Human-Human pers. OR | 0,8429 [0,578; 1,230] | 0,8429 [0,578; 1,230] | 0,843 [0,578; 1,230] |
| Human-AI pers. OR | 1,8121 [1,260; 2,607] | 1,8121 [1,260; 2,607] | 1,812 [1,260; 2,607] |

Abweichungen (aus `vergleich_r_python.json`):

| Vergleich | größte relative Abweichung | Toleranz |
|---|---:|---:|
| R gegen Python, Koeffizienten und SEs | **1,06·10⁻⁵** | 1·10⁻⁴ |
| R gegen Python, Odds Ratios | **3,51·10⁻⁷** | 0,5 % |
| Python gegen Paper, Odds Ratios | **0,0183 %** | 0,5 % |
| Python gegen Paper, CI-Grenzen | **0,0815 %** | — |

**Verdikt R-Reproduktion: bestanden.** Das Originalmodell läuft mit
`ordinal::clm`, liefert dieselbe Parameterzahl, denselben dof, dieselbe
Log-Likelihood und dieselben Koeffizienten wie der Nachbau; die gedruckten
Intervalle werden auf drei Nachkommastellen getroffen.

Ein Nebenbefund zur Konvergenz: `clm` mit dem im Paper genannten
BFGS-Solver endet bei `max|grad| = 0,0026` (Warnung
"Model failed to converge"), Newton konvergiert auf `1,26·10⁻⁸`. Die
Koeffizienten unterscheiden sich um höchstens `6,46·10⁻⁵`, das Optimum ist
also dasselbe — aber die BFGS-Ausgabe allein ist kein Konvergenznachweis.
Genau deshalb braucht der Python-Nachbau den Newton-Polish.

## 4. Phase 3: Cluster-robuste Standardfehler

### 4.1 Was der Originalcode und das Paper sagen

| Quelle | Aussage |
|---|---|
| Preprint (arXiv:2403.14380, S. 10, SHA-256 `fe0df35b…24c45d`) | "We compute standard errors using a cluster-robust estimator (Liang and Zeger, 1986) to adjust for inter-debate correlations." |
| Preprint, Tabelle D2 (S. 29) | "Standard errors were computed using the Liang-Zeger cluster-robust estimator." |
| Autoren-Notebook `regressionAnalysisR.ipynb` | **kein** `vcov`, `sandwich`, `vcovCL`, `cluster`-Aufruf für das Hauptmodell. Die einzigen Treffer auf "cluster" sind `topicCluster` (Themen-Stärke), ein inhaltlicher Faktor. |
| Autoren-Repo `scripts/analysis.py` (SHA-256 `aa1c5f5c…12d3ad`) | **kein** `vcov`/`cluster`/`robust`; das Skript liest fertige `model_*.csv` (tidy-Ausgaben) und zeichnet Abbildungen. |

Damit ist die Clustereinheit aus dem Paper-Text bestimmbar, nicht aus dem
Code: **die Debatte** ("inter-debate correlations"). Das ist inhaltlich auch
die einzige Struktur, die es gibt — Human-Human-Debatten haben zwei Zeilen je
Debatte (beide Teilnehmenden), die übrigen Bedingungen eine.

### 4.2 Welche Varianzschätzung, welche Korrektur

Das Paper nennt "Liang and Zeger, 1986" (GEE-Sandwich) und keine
Small-Sample-Korrektur. Geprüft wurden daher zwei Varianten:

* **CR0** — reiner Sandwich, keine Korrektur (Liang-Zeger in der
  Originalform),
* **CR1** — mit `G/(G−1)·(n−1)/(n−p)`, der üblichen Stata-Korrektur.

### 4.3 Warum `sandwich::vcovCL` hier nicht anwendbar ist

`vcovCL(model, cluster = ~ debateID)` bricht ab:

```
estimating functions for scale regression not implemented yet
```

Der Grund steht im Quelltext von `sandwich::estfun.clm`: die Methode prüft
`if (length(model.matrix(x)) > 1L) stop(...)`. Ein `nominal`-Term erzeugt
eine **Liste** von Design-Matrizen (`X` und die nominalen Terme); die
`estfun`-Methode deckt nur Modelle mit einem einzigen Design-Block und
flexiblen Schwellen ab. Für das tatsächliche S003-Modell existiert in
`sandwich` also keine Score-Funktion. `vcovCL` zu erzwingen hieße, ein
anderes Modell zu rechnen.

Die cluster-robuste Varianz wurde deshalb explizit nach der Liang-Zeger-Formel
gebildet:

```
V_CL = A⁻¹ · (Σ_g s_g s_gᵀ) · A⁻¹        s_g = Σ_{i∈g} u_i
```

mit `A⁻¹` = modellbasierte Varianz aus `ordinal::clm` und `u_i` = analytische
Score-Beiträge je Beobachtung (`scripts/s003_clm.py`). Die Score-Matrix ist
dreifach kontrolliert:

| Kontrolle | Wert |
|---|---|
| Σ u gegen den Gradienten | 7,48·10⁻⁵ (identisch mit `max|grad|` des Fits) |
| analytisch gegen zentrale Differenzen (25 Beobachtungen × 23 Parameter, Seed 20261129) | max. absolute Abweichung 1,81·10⁻⁹, relativ 7,79·10⁻⁹ |
| Sandwich ohne Cluster gegen modellbasiert | max. 5,06 % (erwartete endliche Abweichung, kein Identitätstest) |

### 4.4 Ergebnis

600 Cluster (Debatten), max. 2 Zeilen je Debatte, CR1-Faktor 1,031981.

| Kontrast | SE modell | SE CR0 | SE CR1 | CI modell | CI CR0 | CI CR1 | CI Paper |
|---|---:|---:|---:|---|---|---|---|
| Human-AI | 0,1914 | 0,1946 | 0,1976 | [0,838; 1,773] | [0,832; 1,785] | [0,827; 1,795] | [0,838; 1,773] |
| Human-Human pers. | 0,1929 | 0,2004 | 0,2035 | [0,578; 1,230] | [0,569; 1,248] | [0,566; 1,256] | [0,578; 1,230] |
| Human-AI pers. | 0,1856 | 0,1748 | 0,1775 | [1,260; 2,607] | [1,287; 2,552] | [1,280; 2,566] | [1,260; 2,607] |

Abstand der jeweiligen CI-Grenzen zum gedruckten Intervall (Maximum der
beiden Grenzen, relativ):

| Kontrast | modellbasiert | CR0 | CR1 | Topic-Cluster CR1 (Gegenprobe) |
|---|---:|---:|---:|---:|
| Human-AI | **0,047 %** | 0,672 % | 1,271 % | 1,62 % |
| Human-Human pers. | **0,082 %** | 1,535 % | 2,147 % | 8,31 % |
| Human-AI pers. | **0,034 %** | 2,108 % | 1,562 % | 6,61 % |

Die gedruckten Intervalle liegen auf drei Nachkommastellen **exakt** auf den
modellbasierten SEs und bis zu 2,1 % daneben, wenn man Liang-Zeger rechnet.
Die Gegenprobe mit dem Themen-Cluster (30 Cluster) weicht mit 1,6–8,3 %
deutlich stärker ab und scheidet als Erklärung aus.

p-Werte ändern sich nicht in der Substanz: Human-AI personalisiert bleibt
signifikant (CR0 p = 0,0007, CR1 p = 0,0008 gegen 0,0014 modellbasiert),
die beiden anderen Kontraste bleiben nicht signifikant (CR1 p = 0,317 und
0,401 gegen 0,301 und 0,375 modellbasiert). Die Untergrenze des
personalisierten Intervalls bleibt in allen Varianten über 1.

**Verdikt Cluster-SE: ungeklärt im Sinne der Autorenangabe, aber entschieden
im Sinne der gedruckten Zahlen.** Die gedruckten Intervalle tragen die
modellbasierte Rechnung; die im Paper beschriebene Liang-Zeger-Korrektur ist
im veröffentlichten Code nicht implementiert und verschiebt die Grenzen um
bis zu 2,1 %. Welche der beiden Zahlen die Autoren für ihre Inferenz
verwendet haben, lässt sich aus Code und Paper nicht abschließend klären —
die Inferenz selbst (Signifikanz von Human-AI personalisiert) ist von der
Wahl unberührt.

## 5. Phase 4: S001-Goldstandard

### 5.1 Der Befund ist präziser als in Phase 6

Die Goldzeile S001/R001 führt **zwei Einheiten in derselben Zeile**:

| Feld | Wert | Einheit |
|---|---:|---|
| `M_treatment` | 0,6752 | Anteil (0–1) |
| `SD_treatment` | 0,2021 | Anteil (0–1) — entspricht 20,21 Punkten |
| `M_control` | 0,5991 | Anteil (0–1) |
| `SD_control` | **19,44** | **Prozentpunkte (0–100)** |
| `n_total` | 708 | 354 + 354 |
| `t_value` / `df` | 5,06 / 695 | wie im Paper |

Leer sind: `M_diff`, `SE_treatment`, `SE_control`, `cohens_d`, `hedges_g`,
`M_treatment_perc`, `M_control_perc`. Das ist eine Korrektur an Phase 6: dort
stand, `M_diff = 0,0761` sei "richtig (Anteil)" gefüllt — das Feld ist leer,
0,0761 ist die rechnerische Differenz 0,6752 − 0,5991.

### 5.2 Rechnerische Prüfung

| Variante | Rechnung | d |
|---|---|---:|
| **A** Prozent, konsistent | M 67,52/59,91, SD 20,21/19,44 | **0,383786** |
| **B** Anteile, konsistent | M 0,6752/0,5991, SD 0,2021/0,1944 | **0,383786** |
| C nur `SD_treatment` = 20,21, M bleibt Anteil | M 0,6752/0,5991, SD 20,21/19,44 | 0,003838 |
| D Goldstand unverändert | M 0,6752/0,5991, SD 0,2021/19,44 | 0,005536 |
| Rohdaten (OSF) | n 351/346, M 67,517/59,911, SD 20,212/19,438 | 0,383518 |

A und B sind identisch (Differenz < 10⁻¹²) — nur die **Konsistenz** der
Einheiten zählt. A trifft die Rohdaten auf 0,07 % (Rundung der gedruckten
Werte). Hedges g für A: **0,383372** (Rohdaten 0,383104).

**Wichtig:** Die in Phase 6 vorgeschlagene Einzelkorrektur
`SD_treatment = 20.21` genügt **nicht** — sie ergibt 0,0038, weil M dann
weiter in Anteilen steht. Es muss die ganze Zeile in einer Einheit geführt
werden.

### 5.3 Der Patch

`gold_patch_s001.json` (Status `vorschlag_nicht_angewendet`) schlägt Variante
A vor, weil das Paper Prozent druckt:

| Feld | alt | neu |
|---|---:|---:|
| `M_treatment` | 0,6752 | 67,52 |
| `M_control` | 0,5991 | 59,91 |
| `SD_treatment` | 0,2021 | 20,21 |
| `SD_control` | 19,44 | 19,44 (unverändert) |
| `M_diff` | leer | 7,61 |
| `SE_treatment` | leer | 1,0742 (= 20,21/√354) |
| `SE_control` | leer | 1,0451 (= 19,44/√346) |
| `cohens_d` | leer | 0,3838 |
| `hedges_g` | leer | 0,3833 |
| `n_total` | 708 | 697 (351 + 346 ausgewertet) |

Die Golddatei wurde nicht verändert; das Skript vergleicht ihren SHA-256 vor
und nach dem Lauf und bricht bei Abweichung ab.

**Verdikt S001-Goldkorrektur: bestätigt, in der Sache präzisiert.**
Einheitenfehler belegt, Patch vorgeschlagen, Gold unangetastet.

## 6. Entscheidungen

| Frage | Entscheidung |
|---|---|
| **R-Reproduktion** | **bestanden** — `ordinal::clm` liefert n 750, 23 Parameter, dof 727, logLik −957,5276, Koeffizienten und SEs auf 10⁻⁵ relativ zum Nachbau, die gedruckten CIs exakt |
| **Cluster-SE-Reproduktion** | **ungeklärt** — die Papierbeschreibung (Liang-Zeger) ist im Code nicht implementiert; `sandwich::vcovCL` ist für dieses Modell nicht verfügbar. Die gedruckten CIs sind modellbasiert (Abstand ≤ 0,082 %); Liang-Zeger weicht bis 2,1 % ab und ändert keine Signifikanz |
| **S001-Goldkorrektur** | **bestätigt** — Einheitenfehler belegt, konsistente Korrektur gerechnet (d 0,3838), Patch als Vorschlag abgelegt, Gold unverändert |
| **Produktionsänderung** | **NO-GO** — kein Defekt im Produktionspfad nachgewiesen; Goldstand wird nicht überschrieben |
| **Externe Validierung insgesamt** | **abgeschlossen mit einer benannten Einschränkung**: S003 ist jetzt in der Originalimplementierung reproduziert. Offen bleibt allein, welche Varianzschätzung die Autoren für die gedruckten Intervalle tatsächlich verwendet haben — die Zahlen zeigen modellbasiert, der Text sagt cluster-robust |

## 7. Reproduktion mit einem Befehl

```bash
python scripts/phase7_reproduzieren.py
```

Das Skript führt aus: `analysis/s003_clm.R` (R), `scripts/s003_clm.py`
(Nachbau + Cluster), `scripts/phase7_vergleich.py`,
`scripts/phase7_gold_patch_s001.py`, `scripts/phase7_paper_zitate.py` — und
gibt 0 nur zurück, wenn jeder Schritt erfolgreich war. Ohne R:
`python scripts/phase7_reproduzieren.py --ohne-r` (dann entfällt der
R-Vergleich).

Einrichtung von R und der Pakete: `README.md` in diesem Ordner.

## 8. Grenzen

* **`sandwich::vcovCL` nicht anwendbar** (keine `estfun`-Methode für
  nominale Terme). Die cluster-robuste Varianz ist deshalb eine eigene
  Implementierung der Liang-Zeger-Formel, keine Bibliotheksfunktion. Sie ist
  über die Score-Matrix validiert (7,8·10⁻⁹ relativ), aber sie ist kein
  Referenzlauf von `sandwich`.
* **Die Small-Sample-Korrektur der Autoren ist unbekannt.** Geprüft wurden
  CR0 und CR1; andere Varianten (CR2, CR3, Bootstrap) wurden nicht gerechnet.
  Bei 600 Clustern mit maximal zwei Zeilen ist der Spielraum klein, aber er
  ist nicht null.
* **Der R-Lauf nutzt `ordinal 2026.7.26`**, das Autoren-Notebook lief mit
  einer älteren Version (2024). Das Ergebnis stimmt mit dem Notebook und dem
  Paper überein, eine versionsbedingte Abweichung ist damit aber nicht
  ausgeschlossen, sondern nur nicht sichtbar.
* **conda-forge-R ist auf diesem Rechner nicht lauffähig** (Build-Defekt in
  `ucminf.dll`); der Workaround-Versuch ist als Skript dokumentiert, die DLL
  wurde zurückgesetzt.
* **Der Preprint ist nicht das publizierte Paper.** Die Cluster-Aussage ist
  im Preprint (arXiv:2403.14380) wörtlich belegt; ob die Zeitschrift
  (Nat Hum Behav 2025) dieselbe Formulierung führt, wurde nicht geprüft.
* **Keine Prüfung** der übrigen Studien (S002, S004, S005, S006, S007) in
  dieser Phase.

## 9. Nächste Schritte

1. **S004 als dritten Fall** prüfen — dort ist die Autorentabelle die
   Extraktionsquelle, also ein Test für Gold-Herkunft statt Rohdaten.
2. **S001-Goldkorrektur beantragen** (Patch liegt vor); vorher die
   Poolwirkung mit der vollständigen Variante A neu beziffern, nicht nur mit
   der Einzelkorrektur aus Phase 6.
3. **Cluster-Frage abschließen**: Autoren kontaktieren oder die
   Supplement-Reproduktion prüfen, welche Varianz die gedruckten Intervalle
   trägt. Ohne diese Antwort bleibt der Punkt "ungeklärt", nicht "bestanden".
