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
| Diagnostic-Kern | 16 | 12 | 16 | alle lösbaren Goldzellen, je Quellenstelle genau eine |
| Diagnostic-breit | 67 | 12 | 16 | alle lösbaren Goldzellen (auch Geschwister derselben Stelle) |
| Representative-50 | 50 | 35 | 42 | systematische Stichprobe über `sha256('E22-R'｜record｜field)`, kein Filter |

Lösbarkeit wird über zwei unabhängige Wege geprüft (`e22_bench.py:pruefe_fall`):

* **Tabelle:** Zelle mit dem Goldwert an der typkorrekten Position (Mittelwert = erste
  Zahl, Streuung = zweite Zahl der Klammer, Ereignisse = erste Zahl, Gruppengröße =
  einzige Zahl oder `n =` im Kopf), Zielarm im Spaltenkopf/Zeilenschild belegt und der
  Gegenarm nicht, Messgröße explizit, Zeitpunkt explizit und dokumentweit der letzte,
  Wert in diesem Armkontext genau einmal.
* **Fließtext:** genau ein Satz ohne Tabellenzeichen, der den Wert genau einmal nennt,
  höchstens sechs Zahlen trägt und Zielarm, Messgröße und Zeitpunkt in ≤ 150 Zeichen
  um den Wert herum belegt.

Jeder Fall trägt Quelle, Zitat, Offset, Feldtyp, Arm, Zeitpunkt und die erfüllten
Kriterien (`e22_diagnostic*.jsonl`, `e22_representative_50.jsonl`).

## 3. Der erste Befund: 50 unabhängige Fälle gibt es nicht

Von **1 471** numerischen Goldzellen der 379 Dev-Records sind **67 (4,6 %)**
streng belegbar. Diese 67 Zellen stammen aus nur **16 verschiedenen Quellenstellen**
in 12 Dokumenten — mehrere Records zitieren dieselbe Tabelle oder denselben Satz.
Ein Diagnostic-50 aus unabhängigen Fällen ist damit nicht baubar.

| Grund (jeweils erster Befund) | Zellen |
| --- | --- |
| kein Satz mit Wert + Zielarm + Messgröße + Zeitpunkt | 1 029 |
| Zielarm im Kopf/Zeilenschild nicht belegt | 179 |
| Messgröße nicht explizit benannt | 71 |
| Zeitpunkt fehlt in der Tabelle | 52 |
| Wert mehrfach im Zielarm | 40 |
| Zeitpunkt fehlt im Satz | 28 |
| Satz mehrdeutig | 13 |
| Wert auch im Gegenarm | 2 |

Das ist kein Artefakt der Stichprobe: In der repräsentativen Stichprobe erfüllen nur
**2 von 50** Goldzellen dieselben Kriterien.

## 4. Ergebnisse des unveränderten Harness

| Satz | Harness (deterministisch) | Eingefrorener Produktionsstand |
| --- | --- | --- |
| Diagnostic-Kern (16) | **1 / 16** (6,3 %) | **15 / 16** (93,8 %) |
| Diagnostic-breit (67) | **2 / 67** (3,0 %) | **66 / 67** (98,5 %) |
| Representative-50 | **2 / 50** (4,0 %) · TP 2 / FP 1 / FN 47 | **39 / 50** (78,0 %) |

Der Produktionspfad löst klar lösbare Fälle fast vollständig. Der deterministische
Harness (`process_record` ohne Modell) löst sie nicht, weil er Fließtext nicht liest
und die Arm-/Größenbindung an der Kopfzeile hängt.

## 5. Fehlerlokalisierung

Stufen: s1 Quelle → s2 Parsing → s3 Kandidat → s4 Feldtyp → s5 Arm → s6 Zeitpunkt
→ s7 Ausgabe → s8 korrekt. Erster falscher Schritt je Fall (`e22_auswertung.json`):

| Engpass | Diagnostic-Kern | Diagnostic-breit | Representative-50 |
| --- | --- | --- | --- |
| s2 Parsing (Wert nicht als Zahlzelle) | 10 | 49 | 28 |
| s3 Kandidatengenerierung | 2 | 12 | 6 |
| s4 Feldtyp | 0 | 0 | 4 |
| s6 Zeitpunkt | 4 | 6 | 6 |
| s7 keine Ausgabe | 0 | 0 | 1 |
| s1 Wert nicht im Text | 0 | 0 | 5 |

Der Produktionsstand scheitert auf Representative-50 in 11 Fällen: **4** Goldwerte
stehen überhaupt nicht im Dokument, **6** nur im Fließtext oder sind aus anderen
Werten rückgerechnet, **1** ist ein falsch ausgelesener Wert (72 statt 68; 769 statt
754). Kein Fehler entsteht in der Arm- oder Zeitpunktzuordnung des Modellpfads.

### Oracle-Diagnostik (vorgegebene Zwischenstände, getrennt von den Benchmarks)

| Kontrolle | Diagnostic-Kern | Representative-50 |
| --- | --- | --- |
| O1 Goldkandidat vorhanden | 4 Fälle | 14 Fälle |
| … Feldtyp richtig | 4 | 10 |
| … Arm richtig | 4 | 10 |
| … **Zeitpunkt richtig** | **0** | **1** |
| O2 Zuordnung vollständig richtig → korrekt ausgegeben | 0 von 0 | 0 von 1 |
| O3 Zahlzelle vorhanden, kein Kandidat | 2 | 6 |
| O4 Wert im Text, keine Zahlzelle | 10 | 28 |

Sobald ein Kandidat existiert, stimmen Typ und Arm fast immer (4/4 bzw. 10/14). Der
Zeitpunkt stimmt fast nie (0/4 im Kern, 1/14 repräsentativ) — er ist die einzige
Stufe, die auch bei korrektem Kandidaten systematisch ausfällt.

## 6. Die drei belegten Engpässe

1. **Messgrundlage (Gold).** 95,4 % der Goldzellen lassen sich nicht auf eine
   eindeutige Quellenstelle zurückführen. 4 von 50 repräsentativen Goldwerten stehen
   nicht im Dokument, 6 weitere nur im Fließtext oder sind rückgerechnet. Jede
   F1-Verbesserung auf diesen Zellen ist nicht ursächlich prüfbar.
2. **Dokumentmodell.** 29 von 67 Dokumenten (43 %) liefern keine Tabelle. 23 884
   Zahlzellen werden vor jeder Entscheidung wegen fehlender Armbenennung verworfen,
   1 741 davon trotz eines Armnamens im Text. 7 866 Kandidaten erhalten ihre Größe aus
   der Zellform statt aus dem Kopf, 5 022 ihren Arm aus dem Lexikon statt aus der
   Tabelle. Am Ende stehen 101 `FOUND` von 3 032 Zellen.
3. **Zeitpunkt.** Es gibt keine geordnete Zeitpunktliste je Dokument und keine
   Prüfung gegen die Yun-Regel. Ein Zeitpunkt entsteht nur, wenn Kopf oder Caption
   zufällig ein Token tragen. In der Oracle-Diagnostik ist er 1 von 15 richtig.

## 7. Architekturentscheidung

Keine weiteren Fixes an der bestehenden Architektur. Die Messung zeigt: Auf
eindeutig lösbaren Fällen arbeitet der Produktionspfad (15/16, 66/67); der
verbleibende Verlust entsteht überwiegend dort, wo die Zielwerte selbst nicht
belegbar sind. Weitere Prompt- und Filterrunden würden gegen ein Ziel optimieren,
dessen Herkunft nicht prüfbar ist.

Empfohlene Reihenfolge für einen Folgeauftrag (nicht in E22 umgesetzt):

1. **Gold aus belegbaren Aussagen neu aufbauen.** Die 16 Kernfälle sind der Seed;
   jeder neue Fall braucht Quelle, Offset, Arm, Typ, Zeitpunkt und eine zweite
   unabhängige Prüfung. Das ist die Voraussetzung für jede belastbare Kennzahl.
2. **Armmodell je Dokument.** Arme aus dem Design-Absatz ableiten (welche Gruppen,
   welche Zuordnung) und den Tabellenspalten zuordnen, statt den Armnamen im
   Spaltenkopf zu suchen. Das adressiert 23 884 verworfene Zellen.
3. **Zeitpunkt als geordnete Dokumentliste.** Alle Zeitpunkte je Dokument sammeln,
   ihre Reihenfolge explizit machen und die Yun-Regel („primär, sonst letzter“)
   einmal je Dokument anwenden, nicht je Zelle über ein Regex-Token.

Geschätztes Potenzial: Auf dem belegbaren Teil ist der Produktionspfad bereits bei
93,8–98,5 %; der messbare Gewinn liegt nicht in einem besseren Modell, sondern in
einem größeren belegbaren Ziel. Eine F1-Steigerung auf Dev379 über die 4,6 %
belegbarer Zellen hinaus ist ohne neue Goldbasis nicht interpretierbar.

## 8. Grenzen dieser Untersuchung

* **Zwei Prüfungen, nicht zwei Personen.** Tabelle und Fließtext sind zwei
  unabhängige Quellenwege, beide vom selben Agenten ausgeführt. Die vom Auftrag
  verlangte zweite menschliche Prüfung ist offen; die Kriterien und Zitate liegen je
  Fall vor und sind nachprüfbar.
* **Keine Modellaufrufe.** Phase 4 nutzt den eingefrorenen Stand und den
  deterministischen Harness. Der Oracle-Test „korrektes Zwischenergebnis → Entscheidung
  des Modells“ ist nicht gelaufen.
* **Diagnostic-Ziel verfehlt.** 16 statt 30–50 unabhängige Fälle; Ursache und
  Alternativsatz (67 Zellen) sind ausgewiesen. Der Satz ist stark auf Gruppengrößen
  konzentriert (62 von 67), weil Mittelwerte und Streuungen im Korpus selten
  eindeutig belegbar sind.
* **Konservativer Prüfer.** 1 029 Zellen scheitern, weil kein einzelner Satz Arm,
  Messgröße und Zeitpunkt gemeinsam nennt. Ein Mensch mit Studiensdesign-Wissen
  könnte einen Teil davon auflösen. Die 95,4 % sind daher eine Obergrenze des
  Korpusdefizits, keine Untergrenze.

## 9. Reproduktion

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
| `e22_bench.py` | `34efa3129ed8c7394b5aeb2f3eafd44ea2079d6e013e051730bcad5f7c2ba21a` |
| `e22_pool.jsonl` | `b08d139fd768892b6625945f3ba421473ad46d258920555a9361dc29cbf0b7e8` |
| `e22_diagnostic.jsonl` | `917b10f9af5d629cc1ec252264e3464c4a576e2d953bf694210b2cdac37e9b73` |
| `e22_diagnostic_breit.jsonl` | `0de65c749f9ff7b461e9c564e28238c35a97b69c31848d48b9cd5722226a7e0c` |
| `e22_representative_50.jsonl` | `6b9560cd92540d154d9cdce8cff57c9a038ca0839740cced2d26b1b0f35b3fbb` |
| `e22_lauf.jsonl` | `c54357e8828b0654df525117a8948b14f96e9daec97d03067a49b8f7998a25fc` |
| `e22_auswertung.json` | `014ba9a1734e5269327839b26c11808efa00450f975eb85a947d4330f97f75b8` |
| `e22_orakel.json` | `d785ef9d279c83d0872d768e5f121477f35a0065c1a9c23eaa5c13dfb983fa36` |

Unverändert: Gold, Scorer, Matching, Toleranz, Baseline und alle Dateien aus E17–E20.
Die Baseline bleibt bei TP/FP/FN 1 127/273/344 (F1 0,7851 vor dem E17-Filter).
