# Experiment 22 — Solvable Benchmark & Fundamental Harness Diagnosis

Datum: 2026-11-27 · Strang: `v35_exp22` · Status: **Diagnose abgeschlossen, keine Pipeline-Änderung**
· Ausgangspunkt `bcdbf9c` · kein Modellaufruf, kein Netz

## 1. Auftrag und Abgrenzung

Die inkrementelle Optimierung (E17–E20) ist pausiert. E22 prüft zuerst, ob der
bestehende Harness eine **nachweislich lösbare** Aufgabe überhaupt bewältigt, und
lokalisiert andernfalls die Stufe, an der er scheitert.

Nicht getan: kein neuer Prompt, kein Filter, kein Kandidatengenerator, keine
Sonderbehandlung, keine Änderung an Gold, Scorer, Matching, Toleranz oder Baseline.
Phase 4 lief mit dem **eingefrorenen** Produktionsstand (v23b + E17-Filter, F1 0,7894)
und dem **unveränderten** deterministischen Harness — beides offline.

## 2. Was gebaut wurde

Drei getrennte Sätze, Auswahl ohne Merkmal der Kandidaten- oder Ausgabestufe
(`e22_bench.json`). Der Harness-Parser dient nur zum Auffinden der Tabelle; der
numerische Wortlaut-Abgleich im Rohtext ist die unabhängige Gegenprobe.

| Satz | Fälle | Dokumente | Belegstellen | Auswahl |
| --- | --- | --- | --- | --- |
| Diagnostic-Kern | 17 | 14 | 17 | alle lösbaren Goldzellen, je Quellenstelle genau eine |
| Diagnostic-breit | 74 | 14 | 17 | alle lösbaren Goldzellen (auch Geschwister derselben Stelle) |
| Representative-50 | 50 | 35 | 41 | systematische Stichprobe über `sha256('E22-R'｜record｜field)`, kein Filter |

Die Sätze sind disjunkt. Lösbarkeit wird über zwei unabhängige Wege geprüft
(`e22_bench.py:pruefe_fall`):

* **Tabelle:** Zelle mit dem Goldwert an der typkorrekten Position (Mittelwert = erste
  Zahl, Streuung = zweite Zahl der Klammer, Ereignisse = erste Zahl, Gruppengröße =
  einzige Zahl oder `n =` im Kopf), Zielarm im Spaltenkopf/Zeilenschild belegt und der
  Gegenarm nicht, Messgröße explizit, Zeitpunkt explizit und dokumentweit der letzte,
  Wert in diesem Armkontext genau einmal.
* **Fließtext:** genau ein Satz ohne Tabellenzeichen, der den Wert genau einmal nennt,
  höchstens sechs Zahlen trägt und Zielarm, Messgröße und Zeitpunkt in ≤ 150 Zeichen
  um den Wert herum belegt. Für Gruppengrößen gilt der Zeitpunkt „Allokation“ ohne
  eigene Angabe; alle anderen Größen brauchen ein explizites Zeitpunkt-Token.

Jeder Fall trägt Quelle, Zitat, Offset, Feldtyp, Arm, Zeitpunkt und die erfüllten
Kriterien (`e22_diagnostic*.jsonl`, `e22_representative_50.jsonl`).

## 3. Der erste Befund: 50 unabhängige Fälle gibt es nicht

Von **1 471** numerischen Goldzellen der 379 Dev-Records sind **76 (5,2 %)**
streng belegbar. Diese 76 Zellen stammen aus nur **17 verschiedenen Quellenstellen**
in 14 Dokumenten — mehrere Records zitieren dieselbe Tabelle oder denselben Satz.
Ein Diagnostic-50 aus unabhängigen Fällen ist damit nicht baubar.

| Grund (jeweils erster Befund) | Zellen |
| --- | --- |
| kein Satz mit Wert + Zielarm + Messgröße + Zeitpunkt | 1 079 |
| Zielarm im Kopf/Zeilenschild nicht belegt | 179 |
| Zeitpunkt fehlt in der Tabelle | 37 |
| Wert mehrfach im Zielarm | 36 |
| Zeitpunkt nicht der letzte der Tabelle | 21 |
| Messgröße nicht explizit benannt | 20 |
| Satz mehrdeutig | 13 |
| Wert auch im Gegenarm | 7 |
| Zeitpunkt fehlt im Satz | 3 |

Noch schärfer ist die Verteilung nach Messgröße: die 74 belegbaren Zellen sind
**73 Gruppengrößen und eine Standardabweichung** — kein Mittelwert, keine
Ereigniszahl. Nicht weil es sie nicht gibt, sondern weil im Korpus kein einzelner
Satz und keine armgebundene Tabellenspalte Mittelwert oder Ereigniszahl so belegt,
dass ein Mensch den Wert ohne Studiensdesign-Wissen eindeutig zuordnen kann.

In der repräsentativen Stichprobe erfüllen nur **2 von 50** Goldzellen dieselben
Kriterien.

## 4. Ergebnisse des unveränderten Harness

| Satz | Harness korrekt | Harness TP/FP/FN | Produktionsstand korrekt |
| --- | --- | --- | --- |
| Diagnostic-Kern (17) | **1 / 17** (5,9 %) | 1 / 1 / 15 | **14 / 17** (82,4 %) |
| Diagnostic-breit (74) | **2 / 74** (2,7 %) | 2 / 6 / 66 | **67 / 74** (90,5 %) |
| Representative-50 | **2 / 50** (4,0 %) | 2 / 1 / 47 | **39 / 50** (78,0 %) |

Der Produktionspfad löst klar lösbare Fälle weit überwiegend. Der deterministische
Harness (`process_record` ohne Modell) löst sie nicht, weil er Fließtext nicht liest
und die Arm-/Größenbindung an der Kopfzeile hängt.

## 5. Fehlerlokalisierung

Stufen: s1 Quelle → s2 Parsing → s3 Kandidat → s4 Feldtyp → s5 Arm → s6 Zeitpunkt
→ s7 Ausgabe → s8 korrekt. Erster falscher Schritt je Fall (`e22_auswertung.json`):

| Engpass | Diagnostic-Kern | Diagnostic-breit | Representative-50 |
| --- | --- | --- | --- |
| s1 Wert nicht im Text | 0 | 0 | 5 |
| s2 Parsing (Wert nicht als Zahlzelle) | 9 | 36 | 28 |
| s3 Kandidatengenerierung | 3 | 24 | 6 |
| s4 Feldtyp | 3 | 9 | 4 |
| s6 Zeitpunkt | 2 | 5 | 6 |
| s7 keine Ausgabe | 0 | 0 | 1 |

Der Produktionsstand scheitert auf Representative-50 in 11 Fällen: **4** Goldwerte
stehen überhaupt nicht im Dokument, **6** nur im Fließtext oder sind aus anderen
Werten rückgerechnet, **1** ist ein falsch ausgelesener Wert (72 statt 68; 769 statt
754). Kein Fehler entsteht in der Arm- oder Zeitpunktzuordnung des Modellpfads.

### Oracle-Diagnostik (vorgegebene Zwischenstände, getrennt von den Benchmarks)

| Kontrolle | Diagnostic-Kern | Diagnostic-breit | Representative-50 |
| --- | --- | --- | --- |
| O1 Goldkandidat vorhanden | 5 | 14 | 14 |
| … Feldtyp richtig | 2 | 5 | 10 |
| … Arm richtig | 2 | 5 | 10 |
| … **Zeitpunkt richtig** | **0** | **0** | **1** |
| O2 Zuordnung vollständig richtig → korrekt ausgegeben | 0 von 0 | 0 von 0 | 0 von 1 |
| O3 Zahlzelle vorhanden, kein Kandidat | 3 | 24 | 6 |
| O4 Wert im Text, keine Zahlzelle | 9 | 36 | 28 |

Sobald ein Kandidat existiert, stimmen Typ und Arm im Modellpfad fast immer. Der
Zeitpunkt stimmt fast nie — er ist die einzige Stufe, die auch bei korrektem
Kandidaten systematisch ausfällt. Im deterministischen Harness bricht zusätzlich die
Typ-/Armbindung weg (5 von 14).

## 6. Die drei belegten Engpässe

1. **Messgrundlage (Gold).** 94,8 % der Goldzellen lassen sich nicht auf eine
   eindeutige Quellenstelle zurückführen. 4 von 50 repräsentativen Goldwerten stehen
   nicht im Dokument, 6 weitere nur im Fließtext oder sind rückgerechnet. Belegbar
   sind fast ausschließlich Gruppengrößen. Jede F1-Verbesserung auf den übrigen
   Zellen ist nicht ursächlich prüfbar.
2. **Dokumentmodell.** 29 von 67 Dokumenten (43 %) liefern keine Tabelle. 23 884
   Zahlzellen werden vor jeder Entscheidung wegen fehlender Armbenennung verworfen,
   1 741 davon trotz eines Armnamens im Text. 7 866 Kandidaten erhalten ihre Größe aus
   der Zellform statt aus dem Kopf, 5 022 ihren Arm aus dem Lexikon statt aus der
   Tabelle. Am Ende stehen 101 `FOUND` von 3 032 Zellen.
3. **Zeitpunkt.** Es gibt keine geordnete Zeitpunktliste je Dokument und keine
   Prüfung gegen die Yun-Regel. Ein Zeitpunkt entsteht nur, wenn Kopf oder Caption
   zufällig ein Token tragen. In der Oracle-Diagnostik ist er 1 von 33 richtig.

## 7. Architekturentscheidung

Keine weiteren Fixes an der bestehenden Architektur. Auf eindeutig lösbaren Fällen
arbeitet der Produktionspfad (14/17, 67/74); der verbleibende Verlust entsteht
überwiegend dort, wo die Zielwerte selbst nicht belegbar sind. Weitere Prompt- und
Filterrunden würden gegen ein Ziel optimieren, dessen Herkunft nicht prüfbar ist.

Empfohlene Reihenfolge für einen Folgeauftrag (nicht in E22 umgesetzt):

1. **Gold aus belegbaren Aussagen neu aufbauen.** Die 17 Kernfälle sind der Seed;
   jeder neue Fall braucht Quelle, Offset, Arm, Typ, Zeitpunkt und eine zweite
   unabhängige Prüfung. Ohne Mittelwert- und Ereignisfälle ist keine Aussage über
   diese Feldtypen möglich.
2. **Armmodell je Dokument.** Arme aus dem Design-Absatz ableiten (welche Gruppen,
   welche Zuordnung) und den Tabellenspalten zuordnen, statt den Armnamen im
   Spaltenkopf zu suchen. Das adressiert 23 884 verworfene Zellen.
3. **Zeitpunkt als geordnete Dokumentliste.** Alle Zeitpunkte je Dokument sammeln,
   ihre Reihenfolge explizit machen und die Yun-Regel („primär, sonst letzter“)
   einmal je Dokument anwenden, nicht je Zelle über ein Regex-Token.

Geschätztes Potenzial: Auf dem belegbaren Teil ist der Produktionspfad bereits bei
82–91 %; der messbare Gewinn liegt nicht in einem besseren Modell, sondern in einem
größeren belegbaren Ziel. Eine F1-Steigerung auf Dev379 über die 5,2 % belegbarer
Zellen hinaus ist ohne neue Goldbasis nicht interpretierbar.

## 8. Grenzen dieser Untersuchung

* **Zwei Prüfungen, nicht zwei Personen.** Tabelle und Fließtext sind zwei
  unabhängige Quellenwege, beide vom selben Agenten ausgeführt. Die vom Auftrag
  verlangte zweite menschliche Prüfung ist offen; die Kriterien und Zitate liegen je
  Fall vor und sind nachprüfbar.
* **Keine Modellaufrufe.** Phase 4 nutzt den eingefrorenen Stand und den
  deterministischen Harness. Der Oracle-Test „korrektes Zwischenergebnis → Entscheidung
  des Modells“ ist nicht gelaufen.
* **Diagnostic-Ziel verfehlt.** 17 statt 30–50 unabhängige Fälle; Ursache und
  Alternativsatz (74 Zellen) sind ausgewiesen.
* **Konservativer Prüfer.** 1 079 Zellen scheitern, weil kein einzelner Satz Arm,
  Messgröße und Zeitpunkt gemeinsam nennt. Ein Mensch mit Studiensdesign-Wissen
  könnte einen Teil davon auflösen. Die 94,8 % sind daher eine Obergrenze des
  Korpusdefizits, keine Untergrenze.

## 9. Ein korrigierter Messfehler (Transparenz)

Der erste Lauf las `H` aus „HA“ als Zeitpunkt, weil das Muster die Einheit `h` auch
ohne Zahl akzeptierte. Dadurch waren 8 Fließtextfälle scheinbar zeitpunktbelegt
(Diagnostic-Kern 16, breit 67). Das Muster verlangt jetzt eine Zahl bei kurzen
Einheiten; beide Benchmarks wurden vollständig neu abgeleitet, alle Zahlen in diesem
Bericht stammen aus dem korrigierten Lauf. Der Commit `42b265f` enthält den ersten,
fehlerhaften Stand; der Korrektur-Commit ersetzt die Artefakte und diesen Bericht.

## 10. Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v35_exp22/e22_bench.py --phase1
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v35_exp22/e22_bench.py --pool --bench
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v35_exp22/e22_bench.py --lauf --orakel
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v35_exp22/e22_bench.py --pruefen
```

`e22_pruefung.json`: alle 11 Prüfungen bestanden, Auswahl zweimal unabhängig
reproduziert. Hashes:

| Datei | SHA256 |
| --- | --- |
| `e22_bench.py` | `661919bb75ffe5113a03b8c9739cb02571f5c5280b44a3828938f45cec3734c8` |
| `e22_pool.jsonl` | `d2e59f052685e1567b4b491521fcedebf1444467fd5670506e05fad9283e58e2` |
| `e22_diagnostic.jsonl` | `1a4d7e89aa79072b90c2c6350694d8690a47faf8f0c2eebc9609d7a566ac5bfc` |
| `e22_diagnostic_breit.jsonl` | `5d1f3f07b1f942eedcf7e3db9e3781fa196dc6926e499b3fa5e917d85ea7420f` |
| `e22_representative_50.jsonl` | `7fc68fe60aadbdb839ef30d4eaf2d33d53e59e56d81da57f60224d41f56262a7` |
| `e22_lauf.jsonl` | `b26742159a1840a05d5dc4d57e73ffdbb098e366f634714e25f9ac98677f79fe` |
| `e22_auswertung.json` | `bb90d6f77b6ef7d5c59de089eaec3e6f19aed0acebafc436e306949adba61cf8` |
| `e22_orakel.json` | `b2d177f4de355a6663b9cdd7b97b5882c030b09d2fc2a901ec0f9ddd88670751` |

Unverändert: Gold, Scorer, Matching, Toleranz, Baseline und alle Dateien aus E17–E20.
Die Baseline bleibt bei TP/FP/FN 1 127/273/344 (F1 0,7851 vor dem E17-Filter).
