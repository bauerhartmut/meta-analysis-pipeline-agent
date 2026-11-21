# Prüfung der Evaluationslogik (Phase B)

**Stand:** 21.11.2026 · **Art:** Offline-Audit der vorhandenen Predictions ·
**Gold:** unverändert · Grundlage: `deckung_20261121.py`, Ergebnis in
`coverage_analysis.json`

## 1. Der Befund in einem Satz

Der Wert **F1 = 0,109** ist keine Extraktionsqualität, sondern eine
**End-to-End-Zahl über 699 Records, von denen 596 nie vorhergesagt wurden**:
Von 2.603 False Negatives stammen **2.488 aus Records ohne jede
Vorhersagezeile**. Auf den tatsächlich bearbeiteten Records liegt dieselbe
Predictionsdatei bei **F1 = 0,6159**, die ursprüngliche Pipeline auf dem
gesamten Datensatz bei **0,7389** (End-to-End) bzw. **0,8152** (Conditional).

## 2. Grundgesamtheit

| Größe | Wert |
|---|---:|
| Records in `yun699.jsonl` | 699 |
| Goldzellen gesamt | 2.773 |
| Records ohne eine einzige Goldzelle | 31 |

Die 31 Records ohne Gold sind nicht bewertbar. Ihre Vorhersagezellen zählen
nicht als FP, sondern getrennt (`zellen_ohne_gold`); sonst würde eine Antwort
auf einen nicht annotierten Record als Fehler erscheinen. Diese Regel stammt
aus `yun_full/werte_p5_aus.py` und gilt hier für **alle** Quellen, nicht nur für
`yun2024:653`.

## 3. Deckung je Quelle

| Quelle | Records | mit Zeile | mit Zellen | vollständig | Goldzellen | vorhergesagt | vergleichbar |
|---|---:|---:|---:|---:|---:|---:|---:|
| GLM 699 (`glm_auswertung_20261117`) | 699 | 699 | 559 | 459 | 2.773 | 2.254 | 2.121 |
| P5 (`yun699_p5_24000_20261118`) | 103 | 103 | 67 | 43 | 423 | 271 | 241 |
| Referenz 20 | 20 | 20 | 17 | 14 | 78 | 67 | 63 |
| Referenz 60 | 60 | 60 | 49 | 38 | 236 | 180 | 173 |

„Vollständig" heißt: jeder Goldschlüssel des Records hat eine Vorhersagezelle.
Das sagt nichts über den Wert — ein vollständiger Record kann falsch sein.

## 4. Zwei Bewertungen, sauber getrennt

**End-to-End:** alle Goldzellen der Grundgesamtheit zählen. Ein Record ohne
Vorhersage trägt seine Goldzellen als FN bei; diese stehen zusätzlich in
`fn_ohne_vorhersage`, damit „nicht bearbeitet" von „falsch gelesen"
unterscheidbar bleibt.

**Conditional:** nur Records mit mindestens einer numerischen Vorhersagezelle.
Gold und Vorhersage anderer Records gehen in keinen Zähler ein.

| Quelle / Menge | Umfang | Records bewertet | TP | FP | FN (ohne Vorhersage) | P | R | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| GLM 699 | End-to-End | 668 | 1.844 | 374 | 929 (467) | 0,8314 | 0,6650 | **0,7389** |
| GLM 699 | Conditional | 545 | 1.844 | 374 | 462 | 0,8314 | 0,7997 | **0,8152** |
| P5 103, projiziert auf 699 | End-to-End | 668 | 170 | 97 | 2.603 (2.488) | 0,6367 | 0,0613 | **0,1118** |
| P5 103 | Conditional | 66 | 170 | 97 | 115 | 0,6367 | 0,5965 | **0,6159** |
| Hybrid (GLM + P5) | End-to-End | 668 | 2.014 | 471 | 759 (182) | 0,8105 | 0,7263 | **0,7661** |
| Hybrid (GLM + P5) | Conditional | 611 | 2.014 | 471 | 577 | 0,8105 | 0,7773 | **0,7935** |
| Referenz 20 | End-to-End | 19 | 59 | 8 | 19 (8) | 0,8806 | 0,7564 | **0,8138** |
| Referenz 20 | Conditional | 17 | 59 | 8 | 11 | 0,8806 | 0,8429 | **0,8613** |
| Referenz 60 | End-to-End | 57 | 144 | 34 | 92 (36) | 0,8090 | 0,6102 | **0,6957** |
| Referenz 60 | Conditional | 48 | 144 | 34 | 56 | 0,8090 | 0,7200 | **0,7619** |

Der Sprung von 0,1118 auf 0,6159 ist **kein Modellfortschritt**, sondern der
Unterschied zwischen „alle Goldzellen zählen" und „nur die bearbeiteten
Records zählen". Beide Zahlen sind richtig; nur die Frage ist eine andere.

## 5. Ist P5 eine „neue Architektur"?

Nein. Die P5-Zeilen tragen denselben Prompt (`v2_timepoint`; das `_cb` der
GLM-699-Zeilen ist laut `versions.py` nur ein Cache-Buster), dasselbe Modell
(`gwdg/glm-5.3`), dieselbe Temperatur (0,0) und dieselbe Recordquelle. Sie
unterscheiden sich in zwei Punkten:

1. **Budget:** 24.000 statt 8.000 Completion-Tokens.
2. **Recordmenge:** genau die Records, an denen der 8.000er-Lauf mit
   `length_ohne_ergebnis` abgebrochen ist. Geprüft: Die 103 Record-IDs von P5
   und die 103 `length_ohne_ergebnis`-Zeilen des GLM-Laufs sind mengengleich
   (keine ID nur in einer der beiden Mengen).

P5 ist damit ein **Reparaturlauf an den Ausfällen der alten Pipeline**, kein
Vergleich zweier Architekturen. Der dokumentierte Anstieg von F1 0,381 auf
0,493 (Selbstprüfung, 19.11.) ist der Erfolg dieser Reparatur — nicht der Beleg
einer neuen Architektur.

## 6. Warum die alte Zahl 507 und die neue 471 FP lautet

Dieselbe Hybrid-Menge ergibt in `vergleiche_20261120.py` 507 FP, hier 471. Die
Differenz ist vollständig erklärt:

| Posten | Zellen |
|---|---:|
| FP bei `vergleiche_20261120.py` | 507 |
| Vorhersagezellen von `yun2024:653` (dort ausgenommen, hier ebenfalls) | +0 |
| Vorhersagezellen der übrigen **Records ohne Goldannotation** | −36 |
| **FP hier** | **471** |

Vor der Generalisierung der Regel „ohne Gold kein FP" lag dieser Lauf bei 511
(507 + 4 Zellen von `yun2024:653`, die nur dort ausgenommen waren). Die
Definition ist also nicht stillschweigend geändert, sondern **auf alle Records
ausgedehnt** und hier offengelegt. Die TP-Zahl (2.014) und die FN-Zahl (759)
sind unverändert.

## 7. Was die Zahlen beantworten — und was nicht

| Frage | richtige Zahl |
|---|---|
| Wie gut liest die Pipeline, wenn sie liest? | Conditional: GLM 0,8152, Hybrid 0,7935, P5 0,6159 |
| Wie gut ist die Pipeline über den ganzen Datensatz? | End-to-End: GLM 0,7389, Hybrid 0,7661 |
| Wie gut ist P5 allein über 699 Records? | 0,1118 — **keine Modellaussage**, sondern eine Deckungsaussage |
| Wie viel fehlt durch Ausfälle? | GLM: 467 Goldzellen in Records ohne Zelle; P5: 138 FN |
| Wie viel fehlt durch falsche Bindung? | Hybrid: 295 FN und 270 FP |

## 8. Regeln für die Berichterstattung

1. Jede F1-Zahl trägt ihren **Umfang** (End-to-End oder Conditional) und ihre
   **Recordmenge** im Namen.
2. `fn_ohne_vorhersage` wird immer mitberichtet; eine Zahl ohne diesen Posten
   lädt zur Verwechslung von Ausfall und Fehler ein.
3. Conditional-Zahlen verschiedener Varianten sind **nur bei gleicher Deckung**
   vergleichbar. Im A/B-Test (`ab_test_results.md`) steigt die Deckung von 17
   auf 18 Records; deshalb sinkt dort der Conditional-F1, obwohl zwei Zellen
   richtig hinzukommen. End-to-End ist für Variantenvergleiche die richtige
   Basis.
4. Die historische Yun-Logik (`yun_alt`) bleibt reproduzierbar, wird aber nicht
   mehr als Vergleichsmaß verwendet, weil sie Dubletten und Fremdschlüssel nicht
   als FP führt.

## 9. Offen (Phase E)

Ein vollständiger 699er-Lauf mit der ursprünglichen Pipeline für die 140
Records ohne Zelle ist **nicht** durchgeführt worden: Er braucht Netzaufrufe und
fällt damit unter die Projektregel „keinen Lauf ohne ausdrückliche Freigabe".
Vorbereitet ist er nicht; die vorhandenen Predictions decken 559 der 699
Records mit Zellen ab. Für die 103 Ausfall-Records existiert mit P5 bereits ein
Lauf bei höherem Budget; für die übrigen 37 Records ohne Zelle (559 + 103 = 662,
699 − 662 = 37) fehlt jeder Versuch.
