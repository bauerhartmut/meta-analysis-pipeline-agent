# Verifikation der beiden Korrekturen (offline, 0 Tokens)

Lauf-DB: `data/meta_nachbau/arxiv_2512.01431/repro_e2e_20261208/lauf.db`. Erzeugt von `scripts/repro_e2e_2512_verifikation.py`.

## 1. Span-Fix in `meta/deterministic.py`

- alte deterministische S002-Zeilen ersetzt: **4**
- neu gelesen: **4**
- Zeilen, deren Span das Zitat nicht deckt: **0**

| Outcome | quote_start | quote_end | Zitat |
|---|---|---|---|
| Binary DVs | 66675 | 66733 | `Binary DVs  -0.001                         0.010     0.896` |
| Scale DVs | 66754 | 66812 | `Scale DVs   -0.059                         0.025     0.018` |
| Binary DVs | 68049 | 68104 | `Binary DVs  0.001                          0.013  0.913` |
| Scale DVs | 68125 | 68180 | `Scale DVs   -0.044                         0.038  0.243` |

## 2. Validierung vorher/nachher

| Kennzahl | vorher | nachher |
|---|---|---|
| Status | `blocked` | `needs_review` |
| Blocker | 4 | **0** |
| davon `quote_mismatch` | 4 | **0** |
| Zeilen ohne reproduzierbaren Beleg | 35 | 35 |

- Warnung `effects_without_rob`: 5 Quelle(n) mit Effektzeilen haben noch keine maschinelle Risk-of-Bias-Lektüre.

## 3. Skalenkonvertierung: die sechs woertlich gelesenen Rohwerte

| Effekt | Rohwert | n1/n2 | g (convert) | g (publiziert) | \|diff\| | Skala im Pool |
|---|---|---|---|---|---|---|
| S002/R001 | keine Zeile in der DB | - | - | - | - | - |
| S002/R002 | -0.059 | 2235/2276 | -0.070266978 | -0.070266978 | 1.08e-10 | `hedges_g` |
| S003/R001 | 1.812 | 150/150 | 0.326901592 | 0.326901592 | 0.00e+00 | `hedges_g` |
| S003/R002 | 1.219 | 150/150 | 0.108905117 | 0.108905117 | 1.39e-17 | `hedges_g` |
| S007/R001 | 0.26 | 300/300 | 0.022341772 | 0.022318182 | 2.36e-05 | `hedges_g` |
| S007/R002 | -0.52 | 504/504 | -0.052585663 | -0.052794343 | 2.09e-04 | `hedges_g` |

Groesste Abweichung mit den Eingaben der Lauf-DB: **2.087e-04** ueber 5 von 6 Effekten. Ziel < 1e-6 ist damit fuer 3 von 5 erreicht.

### Formel oder Eingabe? Die Trennrechnung

| Effekt | SE in der Lauf-DB | Herkunft in der DB | Herkunft der Autorenzahl | SE gedruckt | g mit DB-SE | g mit gedrucktem SE | \|diff\| gedruckt |
|---|---|---|---|---|---|---|---|
| S007/R001 | 0.948997 | `(leer)` | `reported` | 0.95 | 0.022341772 | 0.022318184 | 1.96e-09 |
| S007/R002 | 0.622460 | `(leer)` | `reported` | 0.62 | -0.052585663 | -0.052794345 | 1.63e-09 |

`se_source` ist leer (das heisst: keine Aussage), weil die Lauf-DB vor der Migration geschrieben wurde; die Spalte ist additiv und alte Zeilen behalten ihren Wert. Neu gelesene Zeilen tragen sie: `reported`, wenn der Standardfehler im Text steht, `derived_from_ci`, wenn er aus den Grenzen kommt. `pooling._convert_to_g` gibt dann dem gedruckten SE den Vorrang (Patch `pooling_se_source_vorrang_20261208.md`).

Der Unterschied ist **kein Formelfehler, sondern die Herkunft der Praezision**: der Extraktor hat den Standardfehler aus dem berichteten Intervall abgeleitet (`(2.12 + 1.6)/3.92 = 0.948997`), die Autorentabelle druckt `0.95`. Mit dem gedruckten SE trifft dieselbe Formel den publizierten Wert auf 1e-9 - belegt in `research_agent/tests/test_meta_convert.py`.

Die Fallzahl je Arm stammt aus der Autorentabelle. Der Harness hat sie in diesen Zeilen **nicht** gelesen; die Konvertierung prueft damit die Formel, nicht die Extraktion. Ohne diese n bleibt die Zeile auf ihrer Rohskala - `standardize` konvertiert nur, was belegbar ist.

## 4. Pool der sechs konvertierten Effekte

| Modell | k | g | 95 %-KI | tau^2 | I^2 |
|---|---|---|---|---|---|
| REML | 5 | 0.0477 | [-0.0863; 0.1816] | 0.0174 | 75.53 % |
| HKSJ | 5 | 0.0437 | [-0.1489; 0.2363] | - | - |

Das ist eine Sensitivitaetsrechnung ueber 5 der 12 Effekte (S002/R001 wurde nie als `b = 0.014` gelesen), **nicht** der publizierte Pool - dort stehen k = 12 und g = 0.0226.

## 5. Skalenverteilung der Lauf-DB nach der Aenderung

| Skala | Zeilen |
|---|---|
| `raw:mean_diff` | 54 |
| `verworfen: Doppel-Extraktion widersprüchlich` | 33 |
| `verworfen: Plausibilitätsgate: Fallzahl je Arm nicht be` | 32 |
| `log_ratio` | 25 |
| `raw:beta` | 23 |
| `verworfen: kein Standardfehler` | 21 |
| `verworfen: Plausibilitätsgate: kein Effektwert gelesen` | 10 |
| `verworfen: Übersichtsarbeit ('Meta-analysis'), keine Pr` | 6 |
| `raw:other` | 3 |
| `verworfen: Kein verifizierter Beleg (Zitat-Span fehlt)` | 3 |

`hedges_g` bleibt hier bei den Zeilen stehen, die die Zutaten selbst tragen. Dass es nach der Aenderung nicht mehr sind, ist der Befund: die Luecke war die fehlende Fallzahl je Arm, nicht die Formel.
