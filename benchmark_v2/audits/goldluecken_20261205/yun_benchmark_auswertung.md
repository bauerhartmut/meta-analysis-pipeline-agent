# Yun-Benchmark — Gesamtauswertung der eingefrorenen Pipeline

Stand `pipeline-v1-0.98f1` auf der bereinigten Menge (`yun_benchmark_clean_set.json`, sha256 `18f56fe625a4f988…`): 88 Records, 7 ausgeschlossen, 0 Zellen ausgeschlossen. Herkunft: `offiziell`.

Nachbearbeitung wie im Lauf: Zellen lesen, auf die Ziel-Felder des Auftrags filtern, Belege pruefen (`evidenz.filtere`), dann bewerten. Gold, Scorer und Split sind unveraendert.

## 1. Der Lauf

- Antwortdateien: `run_yun_clean/antworten.jsonl`
- Auftraege / Versuche / Dauer: 88 / 103 / 734.016 s, Exit 0
- Zustaende: {'ok': 88} (HTTP-ok; 87 von 88 mit mindestens einer Zelle)
- Inhaltlich leer (Zellenliste `[]`): 1 — nach der Regel `inhalt_lesbar` ein Ergebnis, kein Fehlversuch (`22296cde`).
- Zellen: 330 gelesen, 330 nach dem Ziel-Filter, 328 vom Gatekeeper behalten.
- Vollstaendig: ja (88 von 88 Records)

## 2. Gesamtmetriken

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Gesamt** | 88 | 317 | 11 | 19 | 0.9665 | 0.9435 | 0.9548 |
| JATS-Teilmenge | 66 | 232 | 8 | 10 | 0.9667 | 0.9587 | 0.9627 |
| PDF-Teilmenge | 22 | 85 | 3 | 9 | 0.9659 | 0.9043 | 0.9341 |
| davon 73 Kern-Records | 73 | 275 | 5 | 11 | 0.9821 | 0.9615 | 0.9717 |
| davon 15 Ergaenzungs-Records | 15 | 42 | 6 | 8 | 0.8750 | 0.8400 | 0.8571 |

Goldzellen: 336, vom Modell behalten: 328. Die Zeilen `73 Kern-Records` und `15 Ergaenzungs-Records` zerlegen die 88; die Begruendung steht in Abschnitt 6.

## 3. Arm-Zuordnung

### 3.1 Getrennt nach Arm

| Arm | Gold | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| intervention | 168 | 159 | 5 | 9 | 0.9695 | 0.9464 | 0.9578 |
| comparator | 168 | 158 | 6 | 10 | 0.9634 | 0.9405 | 0.9518 |

### 3.2 Arm-Vertauschungen

Gemessen an den **behaltenen** Zellen (nach Ziel-Filter und Gatekeeper). Eine vertauschte Zelle, die der Gatekeeper verwirft, erscheint hier nicht als Vertauschung, sondern als FN. Eine Zellvertauschung ist **eine der FP**, keine zusaetzliche Fehlerklasse.

- Zellebene (jede behaltene Zelle einzeln): **1**, davon **0** Teil eines vollstaendigen Paartauschs. Der Wert entspricht dem Gold des anderen Arms und nicht dem eigenen.
- Paarebene (beide Arme des Feldes vorliegend und vollstaendig vertauscht): **0**.
- Einseitig (beide Arme liegen vor, genau eine Seite gleich dem anderen Arm): **1** — ein einseitiger Treffer ist schwach (bei kleinen ganzzahligen N auch Zufall), der vollstaendige Paartausch ist der belastbare Fall.

| Record | Feld | Arm | Modellwert | Gold anderer Arm | Gold eigener Arm |
| --- | --- | --- | ---: | ---: | ---: |
| `ac433191` | `comparator_group_size` | comparator | 23 | 23.0 | 25.0 |

### 3.3 Spaltenkopf-N gegen Zeilen-N

172 Gruppengroessen-Zellen geprueft. Befunde: `{'treffer': 166, 'nicht_klassifiziert': 2, 'zeilen_n_statt_spaltenkopf': 4}`.

| Befund | Bedeutung |
| --- | --- |
| `treffer` | Modellwert gleich Goldwert |
| `zeilen_n_statt_spaltenkopf` | Gold steht im Spaltenkopf `(n = …)`, das Modell liefert die analysierte Population aus der Zeilenklammer `(209)` |
| `spaltenkopf_statt_zeilen_n` | umgekehrt: Gold aus der Zeile, Modell aus dem Kopf |
| `andere_zahl_gleiche_quelle` | andere Zahl, aber dieselbe Fundstelle |
| `nicht_klassifiziert` | Zahl steht weder im Spaltenkopf noch in einer Zeilenklammer (etwa eine eigene N-Spalte ohne Klammer) |

| Record | PMCID | Feld | Gold (Kopf) | Modell (Zeile) |
| --- | --- | --- | ---: | ---: |
| `de9c5218` | PMC5113250 | `intervention_group_size` | 230 | 209 |
| `de9c5218` | PMC5113250 | `comparator_group_size` | 226 | 200 |
| `d8c3e745` | PMC5113250 | `intervention_group_size` | 230 | 209 |
| `d8c3e745` | PMC5113250 | `comparator_group_size` | 226 | 200 |

Die 2 `nicht_klassifiziert`-Zellen im Einzelnen: `ac433191` `intervention_group_size` (Gold 23, Modell 20), `ac433191` `comparator_group_size` (Gold 25, Modell 23).

## 4. Fehleranalyse

Verbleibend: **11 FP** und **19 FN**.

### 4.1 False Positives

`wert_im_text`: die Zahl steht im Dokument, ist aber nicht der Goldwert dieses Feldes. `nicht_zelle`: zu diesem Feld gab es keine behaltene Zelle (nicht geliefert oder vom Gatekeeper verworfen). `keine_zellen`: der Record lieferte eine leere Zellenliste. Die Klasse `arm_vertauscht` kann der Scorer nicht vergeben, weil der Arm im Feldnamen steht; Vertauschungen zaehlt Abschnitt 3.2 separat. Eine Zelle kann deshalb dort als Vertauschung und hier als `wert_im_text` stehen (`ac433191`).

| Record | Feld | Arm | Modellwert | Gold (naechster) | Klasse |
| --- | --- | --- | ---: | ---: | --- |
| `5d27b60d` | `comparator_standard_deviation` | comparator | 4.4 | 4.3 | `wert_im_text` |
| `ac433191` | `intervention_group_size` | intervention | 20 | 23.0 | `wert_im_text` |
| `ac433191` | `comparator_group_size` | comparator | 23 | 25.0 | `wert_im_text` |
| `30869353` | `intervention_mean` | intervention | -2.44 | 35.19 | `wert_im_text` |
| `30869353` | `intervention_standard_deviation` | intervention | 19.38 | 24.38 | `wert_im_text` |
| `30869353` | `comparator_mean` | comparator | -3.04 | 30.48 | `wert_im_text` |
| `30869353` | `comparator_standard_deviation` | comparator | 19.76 | 20.94 | `wert_im_text` |
| `de9c5218` | `intervention_group_size` | intervention | 209 | 230.0 | `wert_im_text` |
| `de9c5218` | `comparator_group_size` | comparator | 200 | 226.0 | `wert_im_text` |
| `d8c3e745` | `intervention_group_size` | intervention | 209 | 230.0 | `wert_im_text` |
| `d8c3e745` | `comparator_group_size` | comparator | 200 | 226.0 | `wert_im_text` |

### 4.2 False Negatives

Klassen wie in 4.1.

| Record | Feld | Arm | Goldwert | Modellwert | Klasse |
| --- | --- | --- | ---: | ---: | --- |
| `ab0f3dda` | `intervention_events` | intervention | 110 | — | `nicht_zelle` |
| `ab0f3dda` | `comparator_events` | comparator | 96 | — | `nicht_zelle` |
| `22296cde` | `intervention_group_size` | intervention | 419 | — | `keine_zellen` |
| `22296cde` | `intervention_events` | intervention | 230 | — | `keine_zellen` |
| `22296cde` | `comparator_group_size` | comparator | 419 | — | `keine_zellen` |
| `22296cde` | `comparator_events` | comparator | 223 | — | `keine_zellen` |
| `5d27b60d` | `intervention_group_size` | intervention | 20 | — | `nicht_zelle` |
| `5d27b60d` | `comparator_group_size` | comparator | 20 | — | `nicht_zelle` |
| `5d27b60d` | `comparator_standard_deviation` | comparator | 4.3 | 4.4 | `wert_im_text` |
| `ac433191` | `intervention_group_size` | intervention | 23 | 20.0 | `wert_im_text` |
| `ac433191` | `comparator_group_size` | comparator | 25 | 23.0 | `wert_im_text` |
| `30869353` | `intervention_mean` | intervention | 35.19 | -2.44 | `wert_im_text` |
| `30869353` | `intervention_standard_deviation` | intervention | 24.38 | 19.38 | `wert_im_text` |
| `30869353` | `comparator_mean` | comparator | 30.48 | -3.04 | `wert_im_text` |
| `30869353` | `comparator_standard_deviation` | comparator | 20.94 | 19.76 | `wert_im_text` |
| `de9c5218` | `intervention_group_size` | intervention | 230 | 209.0 | `wert_im_text` |
| `de9c5218` | `comparator_group_size` | comparator | 226 | 200.0 | `wert_im_text` |
| `d8c3e745` | `intervention_group_size` | intervention | 230 | 209.0 | `wert_im_text` |
| `d8c3e745` | `comparator_group_size` | comparator | 226 | 200.0 | `wert_im_text` |

### 4.3 Vom Gatekeeper verworfene Zellen

**2** Zellen nach dem Ziel-Filter verworfen, davon **2** mit einem Wert, der dem Gold entspricht. Sie sind keine FP: der Wert fehlt als FN. Verworfen wird, wenn die genannte Tabelle oder das Zitat den Wert nicht traegt. Eine verworfene richtige Zelle ist der Preis der Belegpflicht: kein Rechenfehler, aber eine falsche Belegstelle des Modells.

| Record | Feld | Arm | Wert | Gold richtig | Grund | Quelle | Zitat |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| `5d27b60d` | `intervention_group_size` | intervention | 20 | ja | Zahl steht nicht im Zitat | `text` | `9.7±7.3 vs. 8.7±4.4 minutes` |
| `5d27b60d` | `comparator_group_size` | comparator | 20 | ja | Zahl steht nicht im Zitat | `text` | `9.7±7.3 vs. 8.7±4.4 minutes` |

## 5. Reproduzierbarkeit des eingefrorenen 73er-Kerns

Derselbe Prompt (SHA-identisch), dieselben 73 Records, zwei Laeufe: der eingefrorene Stand und dieser Lauf.

| Lauf | TP | FP | FN | F1 |
| --- | ---: | ---: | ---: | ---: |
| eingefrorener Stand (279/5/7) | 279 | 5 | 7 | 0.9789 |
| dieser Lauf | 275 | 5 | 11 | 0.9717 |

**4** Zellen kippten von richtig zu falsch, **0** umgekehrt — bei identischem Prompt ist das Antwortvarianz des Modells bei Temperatur 0, kein Unterschied der Pipeline. Der Gesamtwert 0,9548 ist deshalb nicht mit 0,9789 zu vergleichen, ohne diesen Schritt zu nennen.

Die 51 adjudizierten XML-Records ergeben in diesem Lauf 190/2/2 (F1 0.9896) — exakt der veroeffentlichte Stand 190/2/2. Der Unterschied des 73er-Kerns sitzt allein in `22296cde` (PDF).

Auch die Sampling-Parameter sind in allen drei `run_config.json` gleich: Modell `glm` (`gwdg/glm-5.3`), `max_tokens` 24000, `temperature` 0.0, `reasoning_effort` `low`, System-Prompt sha256 `d16dfd4f…`, `workers` 1. Der Unterschied ist also weder Prompt noch Einstellung.

Alle 4 Zellen stammen aus `22296cde`: der eingefrorene Lauf beantwortete den Record, dieser Lauf lieferte eine leere Zellenliste. Das ist ein Record, nicht 4 unabhaengige Kippvorgaenge.

| Record | Feld | Arm | Gold | alter Lauf | dieser Lauf |
| --- | --- | --- | ---: | --- | --- |
| `22296cde` | `intervention_group_size` | intervention | 419 | `richtig` | `keine_zellen` |
| `22296cde` | `intervention_events` | intervention | 230 | `richtig` | `keine_zellen` |
| `22296cde` | `comparator_group_size` | comparator | 419 | `richtig` | `keine_zellen` |
| `22296cde` | `comparator_events` | comparator | 223 | `richtig` | `keine_zellen` |

## 6. Grenzen

- Ein Aufruf je Record, Temperatur 0, keine Wiederholung: die Zahlen sind eine Messung, keine Verteilung.
- Arm-Vertauschung heisst: der Wert steht exakt am anderen Arm desselben Feldes. Ein Wert, der an beiden Armen gedruckt ist, wird nicht gezaehlt. Ein einseitiger Treffer auf den anderen Arm kann bei kleinen ganzzahligen N ein Zufall sein; belastbar ist der vollstaendige Paartausch.
- Die Vertauschungsanalyse zaehlt nur behaltene Zellen; eine vertauschte Zelle, die der Gatekeeper verwirft, erscheint als FN, nicht als Vertauschung.
- Spaltenkopf-N und Zeilen-N werden aus der gedruckten Tabelle gelesen; steht dieselbe Zahl an beiden Stellen, lautet die Quelle `beides`.
- Der Gatekeeper prueft die Herkunft, nicht die fachliche Richtigkeit.
- Die 88 Records sind keine Zufallsstichprobe; sie sind die um sieben belegte Paper-Mismatches bereinigte Benchmark.
- Ein Record (`22296cde`) lieferte eine leere Zellenliste; die Regel `inhalt_lesbar` wertet das als Ergebnis, nicht als Fehlversuch. Ein Nachlauf nur dieses Records waere eine Stichprobenverzerrung und unterblieb. Seine 4 FN sind Modellverhalten, kein Transportfehler.
- Der 73er-Kern ist bereits adjudiziert; die 15 Ergaenzungs-Records sind nur auf Wertvorhandensein geprueft, nicht Record fuer Record. Ihr niedrigerer F1 ist deshalb auch eine Aussage ueber diese 15 nicht einzeln geprueften Records, nicht nur ueber das Modell.

