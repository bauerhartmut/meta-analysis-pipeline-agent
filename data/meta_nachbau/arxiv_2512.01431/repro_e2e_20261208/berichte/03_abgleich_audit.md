# Reproduktions-Audit: Harness gegen die publizierte Metaanalyse

Original: Hoelbling, Maier & Feuerriegel (2025), arXiv:2512.01431, DOI 10.1038/s41598-025-30783-y. Referenz aus `quellen/robustness_all_vs_peer_reviewed.csv`.

## 0. Kurzbefund

Von **12 publizierten Effekten** hat der Harness **0** auf der Hedges'-g-Skala reproduziert (5 weitere hat er als gedruckten Rohwert richtig gelesen, aber nicht nach g konvertiert; 2 sind ohne freien Volltext nicht pruefbar).

Damit ist die **publizierte Kennzahl nicht reproduziert**: ein Vergleichspool aus Zeilen der g-Skala kommt nicht zustande (0 < 2). Der in Abschnitt 2 zusaetzlich gezeigte Harness-Pool entsteht aus Rohwerten unterschiedlicher Skalen und ist **kein Nachbau** des Originals - er ist der Beleg fuer die Skalenluecke.

## 1. Auf welcher Skala hat der Harness gelesen

| Skala nach `standardize` | Zeilen |
|---|---|
| `raw:mean_diff` | 54 |
| `verworfen: Plausibilitätsgate: kein Effektwert gele` | 47 |
| `verworfen: Doppel-Extraktion widersprüchlich` | 33 |
| `verworfen: Plausibilitätsgate: Fallzahl je Arm nich` | 32 |
| `log_ratio` | 25 |
| `raw:beta` | 23 |
| `verworfen: kein Standardfehler` | 21 |
| `verworfen: Übersichtsarbeit ('Meta-analysis'), kein` | 6 |
| `verworfen: Armwerte ohne Fallzahl je Arm - kein g a` | 4 |
| `verworfen: Kein verifizierter Beleg (Zitat-Span feh` | 4 |
| `raw:other` | 3 |

`raw:mean_diff` / `raw:beta` heisst: der Wert wird **in seiner gedruckten Einheit** gepoolt. Ein `smd`/`g` entsteht nur, wenn das Modell den standardisierten Wert selbst berichtet oder der deterministische Leser zwei Arme mit Fallzahl findet.

## 2. Kennzahlen-Vergleich

| Kennzahl | Original | Harness, g-Skala | Harness, alle Rohskalen |
|---|---|---|---|
| k | 12 | 0 | 105 |
| Gepoolter Effekt | 0.0226 | - | 0.5638 |
| 95 %-KI | [-0.0479; 0.0932] | [-; -] | [0.3496; 0.7780] |
| tau^2 (REML) | 0.0101 | - | 0.9758 |
| I^2 (%) | 75.97 | - | 93.73 |
| Q | 40.067 | - | 1658.709 |
| Egger z | 2.3698 | - | 4.8045 |

Original: Random Effects, tau^2-Schaetzer REML (z-Intervall), k = 12. Der Rohskalen-Pool ist mit dem Original **nicht vergleichbar**: er mischt standardisierte Differenzen, Regressionskoeffizienten und Log-Odds, also Groessen mit verschiedenen Einheiten, in einem einzigen Random-Effects-Modell. Genau diese Zahl entsteht, wenn die Skalenkonvertierung fehlt.

## 3. Studien-fuer-Studien-Abgleich

| Effekt | Originalweg | g Original | Status | Rohwert Harness | Ursache |
|---|---|---|---|---|---|
| S001/R001 | Mean+SD | 0.0055 | gelesen, aber wertfremd (andere Kennzahl) | - | Extraktion/Interpretation |
| S002/R001 | Reg b/SE -> t -> SMD | 0.0176 | gelesen, aber wertfremd (andere Kennzahl) | - | Extraktion/Interpretation |
| S002/R002 | Reg b/SE -> t -> SMD | -0.0703 | Rohwert b/M_diff richtig gelesen, keine g-Skala | -0.059 | Statistik-Modell (Skalenkonvertierung fehlt) |
| S003/R001 | OR to d | 0.3269 | Rohwert OR richtig gelesen, keine g-Skala | 1.812 | Statistik-Modell (Skalenkonvertierung fehlt) |
| S003/R002 | OR to d | 0.1089 | Rohwert OR richtig gelesen, keine g-Skala | 1.219 | Statistik-Modell (Skalenkonvertierung fehlt) |
| S004/R001 | Mean+SD | -0.0703 | gelesen, aber verworfen: Plausibilitätsgate: Fallzahl je Arm nicht berichtet | - | Parsing/Armzuordnung (Fallzahl je Arm fehlt) |
| S004/R002 | Mean+SD | -0.0356 | gelesen, aber verworfen: Plausibilitätsgate: Fallzahl je Arm nicht berichtet | - | Parsing/Armzuordnung (Fallzahl je Arm fehlt) |
| S005/R001 | Mean+SD | -0.1314 | nicht extrahiert | - | Parsing/24k-Fenster |
| S006/R001 | F to d | 0.1485 | Quelle fehlt | - | Volltext-Beschaffung |
| S006/R002 | Mean+SD | 0.1954 | Quelle fehlt | - | Volltext-Beschaffung |
| S007/R001 | Reg b/SE -> t -> SMD | 0.0223 | Rohwert b/M_diff richtig gelesen, keine g-Skala | 0.260 | Statistik-Modell (Skalenkonvertierung fehlt) |
| S007/R002 | Reg b/SE -> t -> SMD | -0.0528 | Rohwert b/M_diff richtig gelesen, keine g-Skala | -0.520 | Statistik-Modell (Skalenkonvertierung fehlt) |

## 4. Fehler- und Engpass-Diagnose

| Kategorie | Anzahl | Effekte |
|---|---|---|
| Statistik-Modell (Skalenkonvertierung fehlt) | 5 | S002/R002, S003/R001, S003/R002, S007/R001, S007/R002 |
| Extraktion/Interpretation | 2 | S001/R001, S002/R001 |
| Parsing/Armzuordnung (Fallzahl je Arm fehlt) | 2 | S004/R001, S004/R002 |
| Volltext-Beschaffung | 2 | S006/R001, S006/R002 |
| Parsing/24k-Fenster | 1 | S005/R001 |

### Textfenster-Befund

Geprueft wird, ob die von den Autoren gedruckten Rohwerte (M/SD, OR, t, F, b/SE aus `daten/effects_raw.csv`) in dem Textfenster vorkommen, das `select_text_for_effects` bei 24.000 Zeichen tatsaechlich auswaehlt.

| Studie/Report | g Original | Textzeichen | Fensterzeichen | Lage der Rohwerte |
|---|---|---|---|---|
| S001/R001 | 0.0055 | 135120 | 23053 | im Fenster |
| S002/R001 | 0.0176 | 114147 | 22927 | im Fenster |
| S002/R002 | -0.0703 | 114147 | 22927 | im Fenster |
| S003/R001 | 0.3269 | 45089 | 23832 | im Text nicht auffindbar |
| S003/R002 | 0.1089 | 45089 | 23832 | im Fenster |
| S004/R001 | -0.0703 | 87876 | 23191 | im Fenster |
| S004/R002 | -0.0356 | 87876 | 23191 | im Fenster |
| S005/R001 | -0.1314 | 27597 | 23573 | nur im Volltext (ausserhalb des Fensters) |
| S006/R001 | 0.1485 | 0 | 0 | im Text nicht auffindbar |
| S006/R002 | 0.1954 | 0 | 0 | im Text nicht auffindbar |
| S007/R001 | 0.0223 | 65618 | 23292 | im Fenster |
| S007/R002 | -0.0528 | 65618 | 23292 | im Fenster |

Der Befund ist eine Heuristik: eine Zahl, die im PDF anders gesetzt ist als in der Autorentabelle, gilt als nicht auffindbar, obwohl sie gedruckt dasteht. Die Lage trennt trotzdem sauber zwischen "der Leser hatte die Zahl" und "das Fenster hat sie weggeschnitten".

### Warum Zeilen aus dem Pool fallen

| Grund | Zeilen | Studien |
|---|---|---|
| Plausibilitätsgate: kein Effektwert gelesen | 47 | arxiv:2505.09662, doi:10.1145/3579592, pmc:PMC12367540 |
| Doppel-Extraktion widersprüchlich | 33 | arxiv:2505.00036, arxiv:2505.09662, pmc:PMC12215518, pmc:PMC12367540 |
| Plausibilitätsgate: Fallzahl je Arm nicht berichtet | 32 | osf:c3549 |
| kein Standardfehler | 21 | arxiv:2505.00036, arxiv:2505.09662 |
| Übersichtsarbeit ('Meta-analysis'), keine Primärstudie | 6 | pmc:PMC12215518 |
| Armwerte ohne Fallzahl je Arm - kein g aus M/SD | 4 | doi:10.1145/3579592 |
| Kein verifizierter Beleg (Zitat-Span fehlt) | 4 | arxiv:2505.09662, doi:10.1145/3579592 |

## 5. Grenzen dieses Audits

- Der Vergleich ist ein Modell-gegen-Modell-Vergleich: das Original liest Tabellen und berichtet g; der Harness liest Text und skaliert Zeilen nach `standardize`. Eine Abweichung ist daher nicht automatisch ein Fehler des einen oder des anderen.
- S006 fehlt als Volltext; zwei der zwoelf Originaleffekte sind damit nicht pruefbar.
- Die Doppellektuere ist eine Modellwiederholung mit anderem Framing, keine unabhaengige menschliche Zweitlesung.
