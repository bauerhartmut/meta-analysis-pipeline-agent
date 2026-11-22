# Gesamtbilanz des v2-Volltextlaufs

Stand: 2026-11-22T16:17:39 · Lauf `glm_volltext699_v2_20261121` · Quelle: `gesamtbilanz_v2_20261121.json` (dieses Skript erzeugt beide Dateien).

## 0. Prüfpunkte vor der Lesart

| Prüfpunkt | Wert |
|---|---|
| Gold zwischen v2-Korpus und Original identisch | **True** |
| Gold-Hash v2-Korpus | `e46fb5a1c59e2748…` |
| Gold-Hash Original | `e46fb5a1c59e2748…` |
| Records ohne Original-Gegenstück | 0 |
| Zeilenmenge v2 | zusammengeführt: 699 Zeilen (eine je Record), Rohdatei 737 |
| Regel | je `record_id` die letzte Zeile mit Zellen, sonst die erste |
| Selbsttest zusammengeführt | **True** (E2E 0.7633, conditional 0.7804) |
| Nachzug-Zeilen | 38 (19 mit Zellen) |
| v2 abgeschlossen (Hauptlauf) | 699/699 |
| Fehlerklassen | {'ok': 661, 'length_ohne_ergebnis': 33, 'json_kaputt': 5} |
| Ausgabe-Tokens | 2,663,786 |
| Modellzeit je Record | 24.46 s |

Kein Goldwert wurde verändert, keine Matchingregel gelockert. Beide Umfänge sind getrennt ausgewiesen: **End-to-End** zählt alle Goldzellen, **Conditional** nur Records mit Vorhersagezellen.

## Kurzbefund

- Auf allen 699 Records liegt v2 **End-to-End** bei 0.7633 gegen 0.7389 für die Baseline (+0.0244). Der Gewinn ist Abdeckung: v2 beantwortet 648 Records, die Baseline 559.
- **Conditional** liegt v2 zurück: 0.7804 gegen 0.8152 (-0.0348). Das ist ein Zusammensetzungs-Effekt, kein Qualitätsverlust: auf den 629 Records, die schon der Hauptlauf beantwortet hat, steht conditional vorher wie nachher bei 0.7862. Die vom Nachzug neu beantworteten Records treffen schlechter als der Schnitt und ziehen die Kennzahl nach unten; Vergleichsbasis für Aussagen über den Lauf ist End-to-End.
- Auf den 20 Referenz-Records liegt v2 in der alten Logik bei 0.8750 gegen 0.7907 für die Baseline; die berichtete 0,8369 stammt aus einem Lauf auf genau diesen 20 Records.
- Auf den 103 P5-Records liegt v2 vorn: 0.5208 gegen 0.4928 für den P5-Lauf (+0.0280). Der Unterschied ist Abdeckung, nicht Trefferqualität: Precision 0.6288 gegen 0.6367, Recall 0.4444 gegen 0.4019.

## 1. Alle 699 Records (Grundgesamtheit)

`v2_volltext` ist die zusammengeführte Zeilenmenge (eine Zeile je Record). `v2_erstlauf` ist dieselbe Messung mit der alten Regel „erste Zeile gewinnt“: sie liest die 38 Nachzug-Zeilen nicht und steht nur zum Abgleich dort. Die Zeile `hybrid_v2_p5` ersetzt v2-Zeilen ohne Zellen durch die P5-Zeile; sie ist der Anschluss an die früher berichtete 0,7661 und keine eigene Messung. `v1_vorlauf` ist der abgebrochene Lauf und deckt nur seine eigenen Records ab.

| Quelle | Records mit Zellen | TP | FP | FN | P | R | F1 E2E | F1 Conditional | F1 `yun_alt` |
|---|---:|---:|---:|---:|---|---|---|---|---|
| v2_volltext | 648/699 | 2027 | 511 | 746 | 0.7987 | 0.7310 | **0.7633** | 0.7804 | 0.7853 |
| v2_erstlauf | 629/699 | 1989 | 490 | 784 | 0.8023 | 0.7173 | **0.7574** | 0.7862 | 0.7791 |
| baseline | 559/699 | 1844 | 374 | 929 | 0.8314 | 0.6650 | **0.7389** | 0.8152 | 0.7519 |
| v1_vorlauf | 286/699 | 782 | 154 | 1991 | 0.8355 | 0.2820 | **0.4217** | 0.7241 | 0.4247 |
| hybrid_v2_p5 | 654/699 | 2041 | 522 | 732 | 0.7963 | 0.7360 | **0.7650** | 0.7781 | 0.7871 |

## 2. Die 20 Referenz-Records (78 Goldzellen)

`yun20_historic` ist der Lauf hinter der berichteten 0,8369. Der Abstand zu 0,8369 ist reine Rundung; die Zahl entsteht in der alten `yun_alt`-Logik, die Dubletten und Fremdschlüssel nicht als FP führt.

| Quelle | Records mit Zellen | TP | FP | FN | P | R | F1 E2E | F1 Conditional | F1 `yun_alt` |
|---|---:|---:|---:|---:|---|---|---|---|---|
| v2_volltext | 18/20 | 63 | 6 | 15 | 0.9130 | 0.8077 | **0.8571** | 0.8690 | 0.8750 |
| baseline | 14/20 | 51 | 0 | 27 | 1.0000 | 0.6538 | **0.7907** | 0.9533 | 0.7907 |
| yun20_historic | 17/20 | 59 | 8 | 19 | 0.8806 | 0.7564 | **0.8138** | 0.8613 | 0.8369 |

## 3. Die 103 P5-Records (Budget-Ausfälle der Baseline)

`p5_24000` ist derselbe Prompt mit 24.000 Tokens auf genau diesen 103 Records. Ein Vergleich mit P5 über alle 699 wäre ein Deckungsartefakt (596 Records ohne Zeile).

| Quelle | Records mit Zellen | TP | FP | FN | P | R | F1 E2E | F1 Conditional | F1 `yun_alt` |
|---|---:|---:|---:|---:|---|---|---|---|---|
| v2_volltext | 84/103 | 188 | 111 | 235 | 0.6288 | 0.4444 | **0.5208** | 0.5767 | 0.5407 |
| p5_24000 | 67/103 | 170 | 97 | 253 | 0.6367 | 0.4019 | **0.4928** | 0.6159 | 0.5120 |
| baseline | 0/103 | 0 | 0 | 423 | n. d. | 0.0000 | **n. d.** | n. d. | n. d. |

## 4. Lesart und Grenzen

- Die 20 Referenz-Records sind eine geschichtete Stichprobe, kein unabhängiger Holdout; bei 78 Goldzellen sind Abstände unter etwa 0,05 nicht belastbar.
- Der v2-Korpus enthält Tabellen aus `<back>`/`<floats-group>`, der Baseline-Korpus nicht. Der Unterschied zwischen den Quellen ist deshalb **Textzugang plus Prompt-Länge**, nicht das Modell.
- End-to-End ist die Vergleichsbasis, weil sich die Deckung zwischen den Quellen ändert. Conditional-Zahlen ohne Deckungsangabe sind nicht vergleichbar.
- Modell, Temperatur und Prompt-Fassung sind in allen Läufen identisch (`gwdg/glm-5.3`, Temperatur 0,0, `v2_timepoint_cb`).
- Die 19 vom Nachzug geretteten Records liefen mit 8.000 statt 32.000 Antwort-Tokens. Für die Bilanz ist das unerheblich (jede Zelle wird gleich gezählt), für die Frage „warum scheiterte der Hauptlauf“ schon; die Abrechnung steht in `nachzug_bilanz_20261122.md`.
