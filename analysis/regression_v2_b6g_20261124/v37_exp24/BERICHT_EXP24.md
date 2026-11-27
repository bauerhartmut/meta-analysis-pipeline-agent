# E24 — Model Extraction Performance Audit (V23b + E17, eingefroren)

Datum: 2026-11-27 · offline, kein Modellaufruf, kein Netz · Gold, Scorer und
Predictions unverändert · Skript `e24_audit.py`

## 1. Auftrag und wichtigste Einschränkung

Bewertet wird der vorhandene Stand `v31_exp17/predictions_e17_kombi.jsonl`
(SHA256 im Befund unter `wp1.hashes.predictions_kombi`). Es wurde nichts neu
erzeugt.

**Einschränkung, die die Fehleranalyse begrenzt:** Die Predictions speichern je
Zelle nur `field`, `arm` und `value`. Zeitpunkt, Evidenzstelle und Promptantwort
sind nicht enthalten. Ursachen wie „falscher Messzeitpunkt" oder „falsches
Outcome" sind deshalb nicht direkt ablesbar; sie werden aus dem Fundort des
Werts im Dokument rekonstruiert. Diese Rekonstruktion ist nachvollziehbar, aber
schwächer als eine gespeicherte Evidenzkette.

## 2. WP1 — Stand

| Punkt | Wert |
| --- | --- |
| Modell | `gwdg/glm-5.3`, Temperatur 0.0 |
| Verfahren | Two-Pass: Pass 1 = V2-Vorhersage, Pass 2 nur fehlende/unplausible Felder mit Dokumentkontext |
| E17-Filter | V2.1-Outcome-Filter, 10 Zellen entfernt, davon 8 FP, 0 TP |
| E17-Coverage | 4 deterministische Ersetzungen, davon 3 richtig |
| Records | 379 gelesen, **359 mit Vorhersagezellen**, 18 ohne jede Zelle |
| Vorhersagezellen | 1 397 gegen 1 471 Goldzellen |
| Dokumente | 67 |

Hashes von Predictions, Scorer, Metriken und Records stehen in `e24_befunde.json`
unter `wp1.hashes`; `--pruefen` vergleicht sie erneut.

## 3. WP2 — Vollständige Evaluation

Kopfzahlen stimmen mit dem echten Scorer überein (1130/262/341, F1 0.7894 gegen
0.789382 gerundet).

| Kennzahl | Wert |
| --- | --- |
| TP / FP / FN | 1 130 / 262 / 341 |
| Precision | 0,8118 |
| Recall | 0,7682 |
| **F1** | **0,7894** |

Je Feld:

| Feld | TP | FP | FN | F1 |
| --- | --- | --- | --- | --- |
| intervention_group_size | 293 | 46 | 71 | 0,8336 |
| comparator_group_size | 298 | 40 | 66 | 0,8490 |
| intervention_mean | 121 | 49 | 42 | 0,7267 |
| comparator_mean | 113 | 54 | 51 | 0,6828 |
| intervention_standard_deviation | 104 | 20 | 33 | 0,7969 |
| comparator_standard_deviation | 99 | 25 | 38 | 0,7586 |
| intervention_events | 51 | 13 | 20 | 0,7556 |
| comparator_events | 51 | 15 | 20 | 0,7445 |

Je Arm: intervention F1 0,7947, comparator 0,7841. Der Unterschied ist klein;
Armfehler sind **kein** Schwerpunkt.

Recordebene: 374 Records mit Gold, davon **209 vollständig korrekt** (55,9 %),
36 ohne einen einzigen Treffer, 18 ohne Vorhersagezelle; mittlerer Record-F1
0,7733.

Auf den E23-Mengen (Zellwerte, FP lokal über Record+Feld gezählt):

| Menge | TP | FP | FN | Precision | Recall | F1 |
| --- | --- | --- | --- | --- | --- | --- |
| Vollkette 436 | 371 | 41 | 65 | 0,9005 | 0,8509 | **0,8750** |
| belastbar 428 | 363 | 41 | 65 | 0,8985 | 0,8481 | 0,8726 |
| unabhängig validiert (54) | 48 | 2 | 2 | 0,9600 | 0,9600 | **0,9600** |
| Arm fehlt (C) | 412 | 70 | 127 | 0,8548 | 0,7644 | 0,8071 |
| Zeitpunkt (E) | 286 | 40 | 52 | 0,8773 | 0,8462 | 0,8614 |
| Wert fehlt (D) | 61 | 29 | 97 | 0,6778 | 0,3861 | 0,4919 |

Das ist der Kernbefund zur Leistungsfähigkeit: Wo die Evidenz klar ist, liegt der
Modellpfad bei **0,96**; über den ganzen Benchmark bei **0,79**. Die Lücke ist
kein gleichmäßiges Rauschen, sondern konzentriert sich auf Zellen mit schwacher
oder fehlender Belegbarkeit.

Die 39/50 aus E22 waren eine Erfolgsquote auf einer disjunkten Stichprobe von 50
Zellen. Auf den 436 Audit-Zellen liegt der F1 bei 0,875. Beide Zahlen messen
Verschiedenes (Zelltreffer einer Auswahl gegen F1 einer anderen Menge) und
sollten nicht nebeneinander zitiert werden.

## 4. WP3 — Fehlerursachen

Jede FP- und FN-Zelle hat genau eine Ursache (Regelwerk schließt Mehrfachklassen
aus; siehe Grenze in Abschnitt 6). Insgesamt 603 Zellen.

| Ursache | Zellen | Anteil | Bedeutung |
| --- | --- | --- | --- |
| FN: Wert nur im Fließtext, nicht extrahiert | 103 | 30,2 % der FN | Zahl steht im Satz, Modell liest sie nicht |
| FP: Wert nur im Fließtext | 127 | 48,5 % der FP | Zahl aus dem Satz, aber keine Goldzelle |
| FN: Wert in Tabelle, nicht extrahiert | 89 | 26,1 % | Zeile/Spalte übersehen |
| FN: Goldwert nicht im Dokument | 78 | 22,9 % | Korpus-/Goldlücke, kein Modellfehler |
| FN: Record ohne jede Vorhersage | 48 | 14,1 % | 18 Records, Modell liefert nichts |
| FP: Wert aus anderer Zeile/Spalte | 70 | 26,7 % | Tabellenstruktur falsch gelesen |
| FN: als FP im anderen Arm | 18 | 5,3 % | Arm vertauscht, doppelt bestraft |
| FP: Wert in anderer Armspalte | 22 | 8,4 % | Armspalte verwechselt |
| FP: Wert nicht im Dokument | 14 | 5,3 % | ohne Evidenz ausgegeben |
| FP: Zahl aus Spaltenkopf `n =` | 11 | 4,2 % | Kopfzahl als Zellwert |
| FP: Wert aus Totalzeile | 10 | 3,8 % | Gesamtzeile als Armwert |
| FP: Arm vertauscht | 8 | 3,1 % | Wert im richtigen Feld, falscher Arm |
| FN: Wert im Spaltenkopf, nicht extrahiert | 5 | 1,5 % | `n =` übersehen |

Beispiele (Record, Feld, Gold, Vorhersage):

* Fließtext-FN: `yun2024:116 comparator_mean`, Gold 70,0, keine Vorhersage; der
  Wert steht in einem Satz, nicht in der Tabelle.
* Tabellen-FN: `yun2024:110 intervention_mean`, Gold 2,5, keine Vorhersage; der
  Wert steht in der Tabelle, das Modell liefert stattdessen 2,42.
* Fließtext-FP: `yun2024:118 intervention_group_size`, Vorhersage 19,0 ohne
  Goldzelle; die 19 stammt aus „19 patients (59,4 %)".
* Zeilen-FP: `yun2024:110 intervention_mean`, Vorhersage 2,42 ohne Goldzelle;
  die Zahl steht in einer anderen Zeile derselben Tabelle.
* Totalzeilen-FP: `yun2024:291 intervention_standard_deviation`, Vorhersage 14,0;
  die 14 ist eine Gesamtangabe.

## 5. WP4 — Priorisierung nach F1-Wirkung

Kontrafaktische Obergrenze: die Klasse wird vollständig behoben, alles andere
bleibt. Das ist eine Obergrenze, keine Prognose; die Klassen überlappen sich in
Records.

| Rang | Ursache | Zellen | F1-Obergrenze | ΔF1 |
| --- | --- | --- | --- | --- |
| 1 | FN: Wert nur im Fließtext | 103 | 0,8314 | **+0,0420** |
| 2 | FP: Wert nur im Fließtext | 127 | 0,8260 | **+0,0366** |
| 3 | FN: Wert in Tabelle nicht extrahiert | 89 | 0,8259 | **+0,0365** |
| 4 | FN: Goldwert nicht im Dokument | 78 | 0,8215 | +0,0321 |
| 5 | FN: Record ohne Vorhersage | 48 | 0,8093 | +0,0200 |
| 6 | FP: Wert aus anderer Zeile/Spalte | 70 | 0,8092 | +0,0198 |
| 7 | FN: als FP im anderen Arm | 18 | 0,7969 | +0,0076 |

Die drei größten **modellseitigen** Hebel sind damit: Fließtext-Extraktion
(Recall und Precision, zusammen 230 Zellen), Tabellenzeilenauswahl (89 + 70
Zellen) und die 48 Zellen in 18 Records ohne jede Ausgabe.

Nicht modellseitig: 78 Goldzellen stehen nach strenger Tokenprüfung nicht im
Dokument. Sie begrenzen jede Extraktion. Selbst wenn alle im Dokument
vorhandenen Goldwerte korrekt extrahiert würden und die FP unverändert blieben,
läge der F1 bei **0,8913** (TP 1 393, FP 262, FN 78); mit zusätzlich null FP bei
0,973. Die realistische Decke des Korpus liegt also unter 0,90.

## 6. Grenzen

* Keine Evidenzfelder in den Predictions: Zeitpunkt- und Outcome-Fehler sind
  nicht sauber trennbar; „Fließtext" kann auch „falscher Zeitpunkt" heißen.
* Genau eine Ursache je Zelle. Mehrfachursachen (z. B. Arm **und** Zeile falsch)
  sind im Regelwerk ausgeschlossen, weil die Regeln in fester Reihenfolge greifen.
  Die 603 Zellen tragen je eine Klasse; echte Koinzidenz ist damit nicht
  gemessen, nur nicht ausgeschlossen.
* Die Zuordnung „Wert steht im Dokument" nutzt dieselbe strenge Zahlenerkennung
  wie E23. Für Zellen der Klasse D (Wert nicht gefunden) ist die Aussage
  „Goldwert nicht im Dokument" deshalb eine Aussage über unsere Suche, nicht über
  den Korpus: 61 D-Zellen trifft der Modellpfad trotzdem.
* Die FP-Zählung der Teilmengen ist lokal (gleicher Record und Feld), nicht
  global; sie ist mit der Gesamtprecision nicht direkt vergleichbar.
* Ein Dokument kann mehrere Records tragen; Zellzahlen sind Record-Zellen.

## 7. Antwort auf die Leitfrage

V23b + E17 ist **ein funktionsfähiger, aber kein robuster Extraktionskern**. Auf
Zellen mit nachweisbarer Evidenz erreicht er 0,96, auf dem Gesamtbenchmark 0,79.
Es gibt keine einzelne dominante Fehlerquelle: Der größte Einzelhebel ist die
Fließtext-Extraktion (+0,042), dicht gefolgt von Fließtext-FPs (+0,037) und
Tabellen-FNs (+0,037). Armfehler sind mit 18 + 22 + 8 Zellen klein.

Damit ist die Frage beantwortet: keine fundamentalen Grenzen des Modellansatzes,
aber eine strukturelle Schwäche bei Zahlen, die nicht in der Haupttabelle stehen,
und bei der Zeilen-/Spaltenauswahl. Beides ist mit Evidenzketten adressierbar.

## 8. Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v37_exp24/e24_audit.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v37_exp24/e24_audit.py --pruefen
```

`--pruefen`: jede Zelle hat einen Status, Summen stimmen mit dem Scorer überein,
jede FP/FN hat eine Ursache, Prediction-Hash unverändert.

| Datei | Inhalt |
| --- | --- |
| `e24_zellen.jsonl` | 1 733 Zeilen: 1 471 Goldzellen (tp/fn) und 262 FP, je mit Ursache und E23-Klasse |
| `e24_befunde.json` | WP1 bis WP4, Hashes, alle Tabellen |
