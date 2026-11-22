# Harness v3 — Benchmark (gemessen, 22.11.2026)

Alle Zahlen dieses Dokuments stammen aus Rohdateien im Repository und sind mit
den Befehlen unten reproduzierbar. Kein Wert ist geschätzt. Varianten, die
einen Modellaufruf brauchen, sind als **nicht gemessen** ausgewiesen.

## 1. Datenbasis und Selbsttest

| Größe | Wert |
|---|---|
| Records | 699 (`public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`) |
| Dokumente | 120 (699 Records, 120 eindeutige PMC-IDs und Dateihashes) |
| Rohzeilen Vorhersagen | 737 → 699 zusammengeführt (je Record letzte Zeile mit Zellen) |
| Goldzellen (numerisch) | 2 773 (End-to-End-Grundmenge) |
| Vorhersagezellen | 2 581 |
| Conditional-Grundmenge | 631 Records |

Der **Selbsttest** läuft vor jeder Messung und prüft die veröffentlichte
v2-Bilanz. Ergebnis: bestanden.

```
python -m research_agent.harness_v3.cli benchmark \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --predictions public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl \
  --variants A B --gaps --out data/harness_v3/benchmark_20261122b
```

## 2. Varianten A und B

| Variante | Umfang | TP | FP | FN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| A v2 unverändert | End-to-End | 2 027 | 511 | 746 | 0,7987 | 0,7310 | **0,7633** |
| A v2 unverändert | Conditional | 2 027 | 511 | 630 | 0,7987 | 0,7629 | **0,7804** |
| B v3-Hartfilter (goldfrei) | End-to-End | 2 027 | 496 | 746 | 0,8034 | 0,7310 | **0,7655** |
| B v3-Hartfilter (goldfrei) | Conditional | 2 027 | 496 | 630 | 0,8034 | 0,7629 | **0,7826** |

**Variante A ist bitgenau die veröffentlichte v2-Bilanz** (TP 2 027 / FP 511 /
FN 746; conditional FN 630). Damit ist der Port der Metriken belegt und jede
weitere Zahl auf derselben Basis messbar.

Variante B entfernt 15 FP und **keine** TP: +0,0022 End-to-End-F1,
+0,0023 Conditional-F1. Das ist kein Fortschritt der Extraktion, sondern eine
Nachbereinigung — genau die Rolle, die der Auftrag dem harten Filter zuweist.

### 2.1 Warum B nicht besser ist als der v2-Filter

Der veröffentlichte v2-Filter (Konsistenzfilter 21.11.) erreichte 2 027 / 491 /
630 (F1 0,7662). v3 kommt auf 2 027 / 496 / 630. Die Differenz von 5 Zellen
hat einen Grund, der im Bericht stehen muss:

* Der v2-Filter nimmt für „Ereignisse > Gruppe" die **Gold**-Gruppengröße
  („Gold zuerst, sonst Vorhersage").
* Die v3-Regel nimmt ausschließlich die **vorhergesagte** Gruppengröße.
  Fehlt sie oder ist sie falsch, schweigt die Regel. Das kostet 5 Treffer und
  ist der Preis für Goldfreiheit.

Ein Filter, der Gold liest, ist als Messung zulässig, als Produktivfilter
nicht. v3 wählt die kleinere, aber ehrliche Zahl.

## 3. Regel-Sweep: jede Regel einzeln

```
python -m research_agent.harness_v3.cli rule-sweep \
  --records …/yun699_volltext_v2.jsonl --predictions …/predictions_nachzug_20261122.jsonl
```

| Regel | TP-Treffer | FP-Treffer | F1 | Δ F1 |
|---|---:|---:|---:|---:|
| H3-EVT-001 Ereignisse > Gruppe | 0 | 13 | 0,7652 | +0,0019 |
| H3-SD-002 IQR als SD | 0 | 2 | 0,7636 | +0,0003 |
| **H3-EVT-001 + H3-SD-002** | **0** | **15** | **0,7655** | **+0,0022** |
| H3-NEG-003 negative Streuung/Anzahl | 0 | 0 | 0,7633 | ±0 |
| H3-PCT-006 Prozent als Anzahl | 0 | 0 | 0,7633 | ±0 |
| H3-CNT-007 Anzahl als Prozent | 0 | 0 | 0,7633 | ±0 |
| H3-COPY-008 Streuung = Mittelwert | 0 | 0 | 0,7633 | ±0 |
| H3-DUP-005 Dublette | 0 | 0 | 0,7633 | ±0 |
| H3-ROW-009 Baseline-Zeile | 0 | 0 | 0,7633 | ±0 |
| H3-TP-010 Zeitpunkt unbelegt | 0 | 0 | 0,7633 | ±0 |
| H3-PRV-004 kein Beleg | 2 027 | 554 | — | −0,7633 |

Drei Befunde, die die Regelarbeit bestimmen:

1. **H3-PRV-004 ist offline nicht anwendbar.** Die v2-Zeilen tragen keine
   Evidence-IDs; die Regel entfernt folgerichtig alles. Sie ist die
   DoD-Regel für den v3-Ausgabepfad, nicht für eine Nachbereinigung. Deshalb
   ist sie nicht Teil von Variante B.
2. **H3-NEG-003 wurde durch die Messung korrigiert.** In der ersten Fassung
   galt sie für alle Felder und traf **45 korrekte Goldzellen** — Mittelwerte
   dürfen negativ sein (Change from baseline). Sie gilt jetzt nur für
   Gruppengröße, Ereigniszahl und Streuung. Das ist der Auftrag §11 in
   Reinform: „ungewöhnliche Werte sind nicht automatisch falsch".
3. Die übrigen Regeln treffen auf diesem Predictionssatz nichts, weil ihre
   Eingaben (Statistik je Zelle, Zeilenschild, Evidence) in den v2-Zeilen
   fehlen. Sie sind deshalb **nicht** als wirkungslos abzutun, sondern
   offline schlicht nicht prüfbar. Aktiv bleiben nur EVT und SD.

## 4. Evidenz, Coverage, Kosten

| Kennzahl | Wert | Bedeutung |
|---|---:|---|
| Record-Coverage | 0,9027 | 631 von 699 Records tragen Zellen |
| Zell-Coverage | 0,9153 | 2 581 Vorhersagezellen zu 2 773 Goldzellen |
| Evidenzabdeckung | **0,0** | v2-Zeilen tragen keine Evidence-IDs |
| verifiziert / strittig | nicht erhoben | ohne Evidence nicht definierbar |
| Antwort-Tokens | 2 167 249 | 3 100,5 je Record |
| Laufzeit | 15 222 s | 21,78 s je Record (Summe der Zeilen) |
| Feldgenauigkeit | 0,9750 | unter Zellen, deren Zahl als Goldwert vorkommt |
| Armgenauigkeit | 0,9822 | dito |
| Zeitpunkt/Statistik/Einheit | nicht erhoben | v2 erfasst sie nicht je Zelle |

Die Evidenzabdeckung 0,0 ist die zentrale Aussage: der v2-Lauf liefert keine
Zelle, die auf eine Quelleinheit zeigt. Genau das kann v3 strukturell nicht
nachrüsten — es braucht einen Lauf mit dem v3-Extraktionspfad.

## 5. FP nach Fehlerklasse

Alle 554 FP (Zellen ohne Gold, auf Records mit Gold) — zwei Sichten, weil die
erste sonst alles verdeckt:

| Sicht | Klassen |
|---|---|
| mit Belegprüfung | `fehlende_evidenz` 554 |
| **ohne Belegprüfung** | `wert_im_dokument` 303, `schluessel_ohne_gold` 190, `wert_anderer_schluessel` 25, `falscher_arm` 12, `skalierung` 12, `unbekannt` 9, `dublette` 3 |

Die zweite Sicht ist die fachlich relevante: **303 FP stehen als Zahl im
Dokument** (falsche Zeile/Arm/Statistik), 190 Schlüssel existieren im Gold
gar nicht, 25 sind Werte eines anderen Feldes, 12 Armfehler, 12
Skalierungsfehler. Nur 9 bleiben unerklärt.

Wichtig zur Einordnung: Gold wird hier **nur zur Bewertung** gelesen, nie im
Retrieval oder in der Extraktion. Die Fehlerklassifikation ist Diagnose, keine
Pipeline.

## 6. Goldlücken (Auftrag §17)

746 nicht getroffene Goldzellen (End-to-End-Recall-Verlust) wurden gegen den
Volltext geprüft. Gold unverändert (`gold_changed: false`):

| Status | Zellen |
|---|---:|
| `wert_im_volltext` — Zahl steht wörtlich im Text | 632 |
| `nur_indirekt_ableitbar` — Endpunktbegriffe ja, Zahl nicht wörtlich | 92 |
| `unklar` | 22 |
| `dokument_fehlt` / `volltext_leer` | 0 |

Damit ist die frühere Annahme „die 164 fehlenden Werte stehen nicht im
Volltext" für den 699er-Lauf **nicht** haltbar: 85 % der verfehlten Goldzellen
sind im Text vorhanden. Einschränkung: geprüft wird, ob die Zahlzeichenfolge
irgendwo im Dokument vorkommt — bei kurzen Ganzzahlen ist ein Zufallstreffer
möglich. Die Zahl ist eine **Obergrenze der Verfügbarkeit**, kein Beweis der
richtigen Stelle. `wert_im_volltext` heißt: der Lauf hat sie verfehlt, obwohl
sie lesbar war.

## 7. Splits (Auftrag §18)

Hashbasiert auf **Dokumentebene** (`sha256("harness-v3:" + PMC-ID)`), damit kein
Paper über zwei Splits verteilt wird:

| Split | Dokumente | Records |
|---|---:|---:|
| dev | 67 | 379 |
| validation | 30 | 195 |
| holdout | 23 | 125 |

`assert_development()` bricht ab, wenn ein Holdout-Dokument in der Entwicklung
auftaucht. Der Holdout wurde in dieser Sitzung **nicht** benutzt (keine
Prompt-, Regel- oder Schwellenwahl auf ihm).

## 8. Was nicht gemessen ist

| Variante | Status | Grund |
|---|---|---|
| C Retrieval + Evidence Objects | nicht gemessen | braucht Modellaufruf je Record |
| D C + Semantic Validation | nicht gemessen | dito; Semantik läuft deterministisch mit |
| E vollständiger v3-Harness | nicht gemessen | dito plus Verifikationslauf |
| Ablationen (ohne Tabellenlayout, ohne adversarialen Prüfer …) | nicht gemessen | setzen C–E voraus |

Es wird für C–E **keine Zahl geschätzt**. Der Auftrag verbietet, einen
Fortschritt ohne Messung zu behaupten; dieselbe Regel gilt hier für die
Nichtmessung.

Was gemessen wurde, ist der komplette Offline-Pfad: Ingestion (120 Dokumente,
0 Identitätskonflikte), Parsing/Index auf dem echten Korpus, Kandidaten und
Verifikation auf drei echten Records (`test_pipeline_runs_on_real_corpus`),
68 Tests, Varianten A und B sowie der Regel-Sweep.

Ein Befund aus dem ersten Lauf auf echten Records ist inzwischen behoben und
durch zwei Tests abgesichert: `yun2024` meldete einen Wertkonflikt für eine
Gruppengröße, die es nicht gab (regionales Zeilenschild als Arm, `0 (0)` als
Gruppengröße). Ebenso belegt: derselbe Lauf fand in `yun2024:3` einen
wörtlichen SD-Wert aus einer Tabelle zu einem **anderen** Endpunkt — numerisch
korrekt, semantisch falsch. Die Endpunktprüfung ist offener Punkt 8 im
Implementierungsplan.
