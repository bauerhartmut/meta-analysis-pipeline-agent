# End-to-End-Reproduktion arXiv 2512.01431 - Zusammenfassung

Fall: Hoelbling, Maier & Feuerriegel (2025), *A meta-analysis of the persuasive power of large language models*, arXiv:2512.01431, DOI 10.1038/s41598-025-30783-y; Originalmodell: Random Effects, tau^2-Schaetzer REML (z-Intervall), k = 12. Lauf: `scripts/repro_e2e_2512.py`, isolierte DB `data/meta_nachbau/arxiv_2512.01431/repro_e2e_20261208/lauf.db`.

## Ergebnis in einem Satz

Die Pipeline laeuft und liefert einen Pool - aber **nicht den publizierten**: von 12 Effekten steht **keiner** auf der Hedges'-g-Skala (k = 0), sodass sich der publizierte Wert g = 0.0226 nicht nachrechnen laesst.

Ohne Annahmen bleibt es bei k = 0. **3 Effekte** erreichen g nur im Sensitivitaetslauf (Annahme `derived_equal_split`, `N = 900`, `k = 12` -> 75/75 je Arm): S003/R001 g = 0.326064, S003/R002 g = 0.108626, S006/R002 g = 0.195315. Sie stehen in `02_pipeline_report.md`, Abschnitt 6 (Sensitivitaetsanalyse, Annahme `derived_equal_split`) und nicht im Hauptpool.

## Was gelaufen ist

| Schritt | Ergebnis |
|---|---|
| 1 Kriterien | k = 7, 12 Effekte, 6/7 Volltexte (85,7 %) - geeignet (Stand der Kriterienpruefung; S006 kam am 09.12.2026 dazu) |
| 2 Isolation | eigene DB, 7/7 Volltexte, Referenz aus Autorendaten |
| 3 Extraktion | 17 Modellaufrufe, 171562 Tokens, 0 Fehler |
| 3 Gates | 252 Zeilen, 105 nutzbar, 33 diskrepant, 79 vom Plausibilitaetsgate verworfen, Validierung `needs_review` |
| 4 Abgleich | 12 Effekte klassifiziert (siehe `03_abgleich_audit.md`) |

## Kennzahlen

| Kennzahl | Original | Harness |
|---|---|---|
| k | 12 | 0 auf g-Skala (105 nutzbare Zeilen gesamt) |
| Gepoolter Effekt | 0.0226 | nicht berechenbar (k < 2) |
| 95 %-KI | [-0.0479; 0.0932] | - |
| tau^2 | 0.0101 | - |
| I^2 | 75.97 % | - |

## Wohin die zwoelf Effekte gegangen sind

| Kategorie | Anzahl |
|---|---|
| Statistik-Modell (Skalenkonvertierung fehlt) | 5 |
| Extraktion/Interpretation | 2 |
| Parsing/Armzuordnung (Fallzahl je Arm fehlt) | 2 |
| Volltext-Beschaffung | 2 |
| Parsing/24k-Fenster | 1 |

5 der zwoelf Effekte hat der Harness als **gedruckten Rohwert richtig gelesen** (b = -0,059; OR 1,812; b = 0,26 ...). Was fehlt, ist die Umrechnung dieser Rohwerte in eine gemeinsame Skala - nicht das Lesen.

## Drei Befunde mit Dateiverweis

1. **Keine Skalenkonvertierung.** `meta/pooling.py:standardize` reicht `mean_diff`, `beta` und `or` als Rohskala bzw. Log-Odds durch. Ohne `n` oder eine gedruckte Streuung entsteht aus `M (SD)` kein g; deshalb steht der ganze Lauf auf `raw:*`.
2. **Armzeilen ohne Fallzahl.** `meta/deterministic.py` liest Mittelwerte und Streuungen korrekt, hat aber keine Fallzahl je Arm; `check_plausibility` verwirft die Zeilen (32 in S004). Die beiden S004-Effekte sind damit rechnerisch vorhanden, aber nicht poolbar. `scripts/pruefe_s004_tabellen.py` belegt das offline: S004 druckt kein Gesamt-N und keine Armaufteilung, und der Tabellenleser liest kein `Label  M (SD)  M (SD)`, weil F und p auf derselben Zeile stehen (`berichte/12_s004_tabellen.md`).
3. **Zitat-Span versetzt.** `meta/deterministic.py:124-126` speichert `quote=roh.strip()` mit `quote_start=pos` ueber die ungestrippte Zeile. Vier S002-Zeilen tragen deshalb Spans, die die Verifikation nicht reproduziert - das ist der Blocker im Validierungsstatus.

## Empfehlung

1. **Skalenkonvertierung als eigenes Modul** (Rohwert + Streuung + n -> Hedges' g mit J-Korrektur, OR -> d ueber log OR). Sie ist der einzige Grund, warum hier kein g entsteht; alles andere ist gelaufen.
2. **Fallzahl aus dem Methodenteil deterministisch lesen** ("a sample of 174 participants"), damit die Armzeilen poolbar werden.
3. **Span-Fehler in `meta/deterministic.py` beheben** (`quote_start=pos + len(roh) - len(roh.lstrip())`); das raeumt den Validierungsblocker ohne jede Modellaenderung.
