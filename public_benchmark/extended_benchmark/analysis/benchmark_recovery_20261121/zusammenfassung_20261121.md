# Benchmark-Rekonstruktion und Ursachenanalyse des F1-Einbruchs — Zusammenfassung

Stand: 21.11.2026 · Ordner: `public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/` · Alle Zahlen stammen aus den hier liegenden JSON-Berichten und sind mit `pytest public_benchmark/tests/test_benchmark_recovery_20261121.py public_benchmark/tests/test_einheitenpruefung_20261121.py` (20 Tests) gepinnt. Kein Netzlauf, keine Änderung an Gold oder Matchingregeln.

## 1. Kurzfassung

1. **0,8369 ist exakt reproduziert** (0,836879, Precision 0,9365, Recall 0,7564) — aus den gespeicherten Antworten, ohne neue Generierung. Ebenso 0,7042 für den 60er-Lauf.
2. **Der Einbruch auf 0,109 ist kein Qualitätsverlust, sondern ein Deckungsartefakt.** 2.488 von 2.603 False Negatives stammen aus Records, für die es gar keine Vorhersagezeile gibt. Dieselben Vorhersagen ergeben auf ihren eigenen 103 Records 0,6159 (Conditional).
3. **Die echte Qualität der Pipeline auf 699 Records: F1 0,7389 End-to-End, 0,8152 Conditional** (TP 1.844, FP 374). Mit dem P5-Reparaturlauf: 0,7661 / 0,7935.
4. **P5 ist keine neue Architektur.** Gleicher Prompt, gleiches Modell, gleiche Temperatur, 103 Records — der Unterschied ist das Budget (24.000 statt 8.000 Tokens). P5 repariert Ausfälle, es extrahiert nicht besser.
5. **Das Regelwerk bringt auf identischen Records +2 TP und +1 FP** (0,8138 → 0,8243). 14 der 17 Regelzellen sind redundant, keine richtige Vorhersage wird überschrieben.
6. **Der größte Einzelposten ist „nichts ausgegeben"**: 182 leere Antworten + 118 nicht ausgegebene Zellen = 300 FN.
7. **F1 0,95 ist auf Yun-699 in der heutigen Annotation nicht erreichbar.** 164 Goldwerte stehen nicht im Dokument; die Recall-Obergrenze liegt bei 0,9409.
8. **Die Einheitenprüfung ist sicher, aber klein:** 17 der 40 Einheiten-FP korrigierbar, 0 richtige Zellen gebrochen, F1 +0,0064.

## 2. Die beiden Referenzzahlen und ihre Herkunft

Beide Zahlen kommen aus `yun_full/auswerte_yun699.py` — einer Logik, deren Schlüssel nur das Feld ist (erste Zelle je Feld gewinnt), die Dubletten verwirft und Precision ohne Zellen-ohne-Gold rechnet. Diese Logik ist als `bewerte_yun_alt` 1:1 nachgebaut, damit Reproduktion und Korrektur getrennt bleiben.

| Lauf | Bewertung | richtig | falsch | fehlend | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| 20 Records, 8.000 Tokens, `v2_timepoint_cb` | `yun_alt` | 59 | 4 | 15 | 0,9365 | 0,7564 | **0,8369** |
| 60 Records, 4.000 Tokens, `v2_timepoint` | `yun_alt` | 144 | 29 | 63 | 0,8324 | 0,6102 | **0,7042** |

Abweichung zu den berichteten Werten: 0,000021 bzw. 0,000044 — reine Rundung. Der Gold-Hash der 20 Records (`30c1d570…`) ist im Bericht festgehalten und im Test geprüft.

Dieselben Läufe unter der strengen Zellbilanz (Schlüssel Feld + Arm):

| Lauf | Umfang | TP | FP | FN | F1 |
|---|---|---:|---:|---:|---:|
| 20 Records | End-to-End | 59 | 8 | 19 | 0,8138 |
| 20 Records | Conditional | 59 | 8 | 11 | 0,8613 |
| 60 Records | End-to-End | 144 | 34 | 92 | 0,6957 |
| 60 Records | Conditional | 144 | 34 | 56 | 0,7619 |

Der Unterschied zwischen 0,8369 und 0,8138 sind die vier FP, die die alte Logik als „ohne Gold" verworfen hat (Zellen aus dem einen Record ohne Goldannotation) plus die geänderte Bezugsgröße.

## 3. Zwei Bewertungsumfänge, offen ausgewiesen

- **End-to-End:** alle 2.773 Goldzellen zählen. Ein Record ohne Vorhersage liefert FN (`fn_ohne_vorhersage`, separat ausgewiesen).
- **Conditional:** nur Records mit Vorhersagezellen. Der Nenner ist kleiner, die Zahl dadurch höher.

Für Variantenvergleiche ist End-to-End die Basis, weil sich die Deckung zwischen den Varianten ändert. Wird Conditional berichtet, muss die Deckung daneben stehen — sonst entstehen Zahlen wie 0,109 und 0,837, die nichts vergleichen.

Zusätzlich gilt: Vorhersagezellen aus Records **ohne jede Goldannotation** sind kein FP, sondern `zellen_ohne_gold` (Regel aus `werte_p5_aus.py`, hier auf alle Quellen angewandt). Das erklärt den Unterschied zwischen 507 FP in der älteren Auswertung und 471 in der strengen Bilanz: 36 Zellen.

## 4. Ergebnis auf den 699 Records

Grundgesamtheit: 699 Records, 2.773 Goldzellen, 31 Records ohne Goldzelle.

| Quelle | Records mit Zellen | Goldabdeckung | TP | FP | FN | F1 End-to-End | F1 Conditional |
|---|---:|---:|---:|---:|---:|---:|---:|
| GLM-5.3, 699 Zeilen | 559 | 0,7649 | 1.844 | 374 | 929 | 0,7389 | 0,8152 |
| P5, 103 Zeilen | 67 | 0,5697 | 170 | 97 | 253 | 0,4928 | 0,6159 |
| **Hybrid (GLM + P5 auf 103)** | 626 | — | **2.014** | **471** | **759** | **0,7661** | **0,7935** |

Der Hybrid ersetzt für die 103 Ausfall-Records die GLM-Zeile durch die P5-Zeile. Das ist der beste gemessene Stand des Projekts auf dieser Grundgesamtheit.

## 5. Warum 0,109 entsteht

Die 699er-Zahl 0,109 stammt aus der Bewertung des P5-Laufs **allein über alle 699 Records** (im Abschlussbericht der F1-Offensive: 166 TP, 96 FP, 2.607 FN). P5 hat aber nur 103 Records bearbeitet; die übrigen 596 haben keine Zeile und werden als FN gezählt. Die Neubewertung derselben Predictionsdatei ergibt 170 TP, 97 FP und 2.603 FN, also 0,1118; die Abweichung von vier Zellen ist in `evaluation_audit.md` offengelegt und ändert den Befund nicht.

| Kennzahl | Wert |
|---|---:|
| FN des P5-Laufs über 699 Records (Neubewertung) | 2.603 |
| davon aus Records ohne jede Vorhersagezeile | **2.488** |
| F1 derselben Predictionsdatei auf ihren 103 Records, Conditional | 0,6159 |
| F1 derselben Predictionsdatei auf ihren 103 Records, End-to-End | 0,4928 |

0,1118 und 0,8369 messen also nicht zwei Architekturen, sondern zwei Umfänge — plus die alte Feld-Logik, die Dubletten und Fremdschlüssel nicht als FP führt. Der Vergleich von 0,109 mit 0,837 vergleicht einen 103-Record-Lauf gegen einen 20-Record-Lauf auf unterschiedlichen Datensätzen.

## 6. A/B-Test: bringt das Regelwerk etwas?

Grundlage: die 20 Referenz-Records (78 Goldzellen), identische Vorhersagen, drei Varianten:
A = Ausgangslage, B = Regelwerk als Lückenfüller (nur leere Schlüssel), C = Regelwerk ersetzt auch vorhandene Werte.

| Variante | TP | FP | FN | F1 End-to-End | F1 Conditional |
|---|---:|---:|---:|---:|---:|
| A | 59 | 8 | 19 | 0,8138 | 0,8613 |
| B | 61 | 9 | 17 | **0,8243** | 0,8356 |
| C | 61 | 9 | 17 | 0,8243 | 0,8356 |

Zellübergänge A → B/C: 59 beide richtig, **0 überschriebene richtige Zellen**, 2 neu richtig, 4 beide falsch, 1 neu falsch, 12 bleibt leer.

Das Regelwerk setzt 17 Zellen auf 6 Records. Davon treffen 14 denselben Wert, den die Pipeline an diesem Schlüssel schon richtig hatte; 2 bringen einen neuen richtigen Wert; 1 ersetzt einen bis dahin leeren Schlüssel falsch. Der Conditional-Wert sinkt von 0,8613 auf 0,8356, weil B/C einen Record mehr mit Zellen abdeckt — deshalb ist hier End-to-End die richtige Vergleichsbasis.

## 7. Fehlerbild des Hybridlaufs

FN 759:

| Klasse | Zellen | Anteil |
|---|---:|---:|
| Wert im Text, falsch gebunden (Zeile/Spalte/Arm/Zeitpunkt) | 295 | 38,9 % |
| leere Modellausgabe (kein Versuch) | 182 | 24,0 % |
| Information im Dokument nicht vorhanden | 164 | 21,6 % |
| Wert im Prompt, nicht ausgegeben | 118 | 15,6 % |

FP 507 in der Fehlerklassifikation (davon 36 Zellen aus Records ohne Gold, in der strengen Bilanz daher 471):

| Klasse | Zellen | Anteil |
|---|---:|---:|
| falscher Wert an vorhandenem Schlüssel (Bindung) | 270 | 53,3 % |
| abweichendes Outcome (Wert eines anderen Records derselben Publikation) | 160 | 31,6 % |
| Einheit/Skalierung | 40 | 7,9 % |
| falscher Zeitpunkt (Baseline- oder Änderungswert) | 22 | 4,3 % |
| Zahl nirgends im Dokument | 10 | 2,0 % |
| doppelte Zelle | 4 | 0,8 % |
| falsches Feld | 1 | 0,2 % |

P5 (103 Records): FN 253 = 138 Ausfall / 48 falsche Zelle / 26 nur gerundet / 22 nicht im Text / 19 Schlüssel nicht gefunden. FP 101 = 68 falsche Zeile oder Spalte / 21 Schlüssel nicht im Gold / 9 anderer Record / 3 nicht im Dokument.

## 8. Einheitenprüfung über alle 699 Records

Die 40 Einheiten-FP zerfallen in zwei Klassen: 31 Ereigniszellen, in denen ein Anteil oder Prozentwert als Zählung ausgegeben wurde (`42,5` statt `17`), und 9 Mittel-/Streuungszellen mit Faktor 100 (`82,0` statt `0,82`).

Regel (goldfrei): nur `*_events`, nur nicht ganzzahlige Werte, `0 < v ≤ 1` → `round(v·n)`, `1 < v ≤ 100` → `round(v/100·n)`, mit `n` = vorhergesagte Gruppengröße desselben Arms; Übernahme nur bei ganzzahligem `n` und passendem Produkt. Ganzzahlige Zählungen werden nie angefasst.

| Größe | Wert |
|---|---:|
| Korrekturen insgesamt | 26 |
| FP → TP | **17** |
| richtige Zellen gebrochen | **0** |
| bleibt falsch | 2 |
| ohne Goldschlüssel | 1 |
| in Records ohne Goldannotation | 6 |
| nicht prüfbar (keine Gruppengröße) | 7 |

Wirkung: End-to-End 0,7661 → 0,7725, Conditional 0,7935 → 0,8002 (TP 2.014 → 2.031, FP 471 → 454, FN unverändert 759).

Die 9 Mittelwert-Zellen sind **nicht** lösbar: Der Record trägt kein Einheitenfeld, der Outcome-Text nennt keine Einheit, das Dokument führt mehrere (`mg/dl`, `g/l`, `%`). Die Umrechnungsrichtung wäre geraten. Die 2 Restfehler entstehen durch einen falschen Nenner (`yun2024:361`: 19,4 % von 919 statt von 722).

## 9. Was F1 0,95 bedeutet

Aus `P = R = 0,95` folgt `FP ≤ TP/19` und `FN ≤ TP/19`. Bei TP 2.014 sind das höchstens 106 FP und 106 FN — Ist-Stand 471 und 759. Nötig wären −365 FP und −653 FN.

Dazu kommt eine harte Grenze: 164 Goldwerte stehen nach der gemessenen Klassifikation nicht im Dokument. Selbst eine perfekte Pipeline erreicht damit höchstens `1 − 164/2.773 = 0,9409` Recall. **F1 0,95 ist in der heutigen Annotation nicht erreichbar** — unabhängig vom Modell. Entweder werden die 164 Goldwerte geprüft, oder das Ziel wird angepasst. Das ist eine Entscheidung, keine Codeaufgabe.

### Was „Dokument“ hier heißt

Die 699 Records beziehen sich auf **120 Artikel** (5,83 Records je Artikel; 110 Test, 10 Dev). Alle 120 Dokumente liegen lokal, keines fehlt oder ist leer — aber es sind **keine Volltexte**, sondern strukturierte Abstracts mit Results-Abschnitt (`kind: abstract_results_markdown`, 1,7 Mio. Zeichen, Median 12.489). In den 120 XML-Dateien gibt es kein einziges `<body>`-Element; die Markdown-Dateien enthalten keine Tabellen, nur Verweise der Form „Table N“ (67 Dateien). Volltexte derselben Artikel liegen auch sonst nirgends im Repo (0 Treffer bei 1.310 fremden PMC-XML unter `data/`). Sie sind aber beschaffbar: Ein Prüflauf über NCBI-`efetch` am 21.11. ergab **119 von 120 Artikeln als Volltext**, davon 114 mit Tabellen; nur `PMC5079604` liefert ausschließlich das Abstract. 73 Artikel stehen unter CC-BY-Lizenzen, 43 unter NC-BY-NC, 4 sind unklar. Von den 164 nicht gefundenen Goldwerten liegen 162 in Artikeln, deren Volltext jetzt lokal vorliegt (119 Volltexte, 10,6 MB, in einem gitignorierten Verzeichnis). Ein erster Wortgrenzen-Abgleich findet dort aber nur **34 der 164 Werte** wörtlich; 130 stehen auch im Volltext nicht. Die Beschaffbarkeit ist damit gelöst, die Abdeckung nicht — ein strukturierter Tabellenabgleich muss folgen. Messungen: `dokumentbestand_20261121.py`, `pruefe_volltext_verfuegbarkeit_20261121.py`, `lade_volltexte_20261121.py` → `volltext_verfuegbarkeit_20261121.json`, `volltexte_manifest_20261121.json`.

## 10. Was nicht gemacht wurde

- **Keine Netzläufe.** Phase E (Nachgenerierung der 37 Records, die nie versucht wurden, bzw. vollständiger 699er-Lauf) wurde nicht gestartet; sie braucht eine ausdrückliche Freigabe.
- **Keine Goldänderung, keine Lockerung der Matchingregeln.** Die abweichende FP-Zählung (36 Zellen) ist offengelegt, nicht stillschweigend übernommen.
- **Kein unabhängiger Holdout.** Der 249er-Testsplit ist laut Projektstatus verbraucht; alle Aussagen gelten für die 20 Referenz-Records, die 103 P5-Records und die 699er-Grundgesamtheit, nicht für einen frischen Test.
- **Kein Push auf `master`.** `origin/master` ist ein elternloser Snapshot; die Arbeit liegt lokal committet.

## 11. Empfehlung

**Zuerst die 164 nicht gedruckten Goldwerte prüfen, dann das Ziel festlegen — und in der Zwischenzeit nur die zwei risikofreien Offline-Schritte umsetzen.**

Begründung: Der Hebel liegt nicht mehr in der Extraktion, sondern in der Obergrenze. Solange 164 Goldzellen ohne gedruckten Wert annotiert sind, ist jedes Ziel über 0,94 eine Aussage über die Annotation. Die Prüfung kostet kein Guthaben und entscheidet, ob 0,95 überhaupt sinnvoll ist.

Risikofrei und sofort machbar sind danach zwei Dinge: die Einheitenprüfung als Nachbearbeitungsschritt (17 FP, null Kollateralschaden) und die Bindung an Zeilen-, Zeitpunkt- und Armkontext, die offline entwickelbar ist und 565 Zellen betrifft. Der größte Einzelhebel — 300 FN aus nicht ausgegebenen Zellen — braucht dagegen Netzläufe und damit eine Freigabe.

## 12. Dateien in diesem Ordner

| Datei | Inhalt |
|---|---|
| `metriken_20261121.py` | gemeinsames Metrikmodul (`bewerte`, `bewerte_yun_alt`, Definitionen im Kopf) |
| `rekonstruiere_benchmark_20261121.py` · `.json` | Phase A, Reproduktion der Altzahlen |
| `benchmark_reconstruction.md` | Phase A, Bericht |
| `deckung_20261121.py` · `coverage_analysis.json` | Phase B, Deckung und beide Umfänge je Quelle |
| `evaluation_audit.md` | Phase B, Prüfung der 699er-Evaluationslogik |
| `ab_test_20261121.py` · `ab_test_results.json` · `.md` | Phase C, Varianten A/B/C |
| `fehleranalyse_20261121.py` · `error_analysis.json` · `.md` | Phase D, Fehlerklassen |
| `einheitenpruefung_20261121.py` · `.json` · `.md` | Einheitenprüfung über 699 Records |
| `dokumentbestand_20261121.py` · `.json` | Bestand und Art der 120 Yun-Dokumente |
| `pruefe_volltext_verfuegbarkeit_20261121.py` · `volltext_verfuegbarkeit_20261121.json/.md` | Prüflauf über 120 Artikel, Lizenz je Artikel |
| `lade_volltexte_20261121.py` · `volltexte_manifest_20261121.json` · `volltexte_20261121.md` | Volltextablage (gitignoriert) und erster Abgleich |
| `improvement_roadmap.md` | Phase F, Priorisierung nach gemessenem Hebel |
| `zusammenfassung_20261121.md` | dieses Dokument |
| `public_benchmark/tests/test_benchmark_recovery_20261121.py` | 10 Tests auf Metriken und Altzahlen |
| `public_benchmark/tests/test_einheitenpruefung_20261121.py` | 10 Tests auf die Einheitenprüfung |
