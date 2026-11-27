# E25 — Benchmark Solvability & F1 Ceiling Audit

Datum: 2026-11-27 · offline, kein Modellaufruf, kein Netz · Gold, Scorer,
Predictions und Harness unverändert · Skript `e25_loesbarkeit.py`

## 1. Auftrag und Methode

Alle 1 471 Goldzellen werden einer Kategorie A–G zugeordnet. Quellen sind die
Markdown-Fassung **und** die JATS-XML-Fassung jedes Dokuments (120 XML-Dateien,
für 100 % der 67 verwendeten Dokumente vorhanden); Tabellen werden aus
XML-Zeilen mit `<th>`-Kopf gelesen, nicht nur aus Markdown.

Die Suche ist bewusst **permissiver** als in E23/E24: eigene Zahlenerkennung
(auch `2,5` und `1.234,5`), XML-Rohtext, Tabellen mit Kopfzeile. Aus E23/E24
wird nichts übernommen; beide dienen nur dem Abgleich in Abschnitt 5.

Kategorien: **A** Wert, Arm und Zeitpunkt an einer Stelle; **B** Wert belegt,
Arm über eine Design-Definition an anderer Stelle; **C** rechnerisch
rekonstruiert (nachgewiesene Formel); **D** Wert vorhanden, Zuordnung
mehrdeutig; **E** nicht berichtet; **F** Gold widersprüchlich; **G** mit den
Quellen nicht abschließend entscheidbar.

## 2. WP1 — Verteilung

| Kategorie | Zellen | Anteil |
| --- | --- | --- |
| A eindeutig | 165 | 11,2 % |
| B verteilt | 83 | 5,6 % |
| C rekonstruiert | 40 | 2,7 % |
| D mehrdeutig | 510 | 34,7 % |
| E nicht berichtet | 93 | 6,3 % |
| F Gold widersprüchlich | 1 | 0,1 % |
| G nicht entscheidbar | 579 | 39,4 % |

Nach Feldtyp (A/B/C/D/E/G):

| Feldtyp | A | B | C | D | E | G |
| --- | --- | --- | --- | --- | --- | --- |
| Gruppengröße | 141 | 37 | 9 | 168 | 20 | 353 |
| Mittelwert | 13 | 32 | 9 | 149 | 48 | 76 |
| Streuung | 8 | 33 | 14 | 143 | 22 | 53 |
| Ereignisse | 3 | 21 | 8 | 49 | 3 | 58 |

Rund 40 % der Zellen sind **G**: Der Wert steht im Dokument, aber weder Spalte
noch Zeile noch Design-Satz benennen den Arm so, dass es mechanisch entscheidbar
wäre. Typisches Beispiel `yun2024:110`: Gold sagt `intervention_mean = 2,5`, die
Tabelle hat die Spalte „Basic n=459", der Record nennt den Arm „Individual
cognition and self-regulation processes intervention", der Comparator „Control".
Ohne inhaltliche Deutung, welcher Tabellenarm „Basic" ist, bleibt die Zuordnung
offen. Genau das ist die Kategorie G.

## 3. WP3 — Drei Obergrenzen

Rechenannahme: alle Zellen der Kategorie sind erreichbar, keine erreichbare
Zelle wird verfehlt, Precision 1. „FP-Sockel" ist die Variante mit den heutigen
262 Fehlgriffen.

| Szenario | erreichbar | nicht erreichbar | max Recall | max F1 (P=1) | max F1 mit FP-Sockel |
| --- | --- | --- | --- | --- | --- |
| streng (A) | 165 | 1 306 | 0,1122 | **0,2017** | 0,1739 |
| realistisch (A+B) | 248 | 1 223 | 0,1686 | **0,2885** | 0,2504 |
| erweitert (A+B+C) | 288 | 1 183 | 0,1958 | **0,3275** | 0,2850 |

**Diese Zahlen sind keine Obergrenze für erreichbaren F1.** Sie sind die Menge
der Zellen, deren Zuordnung sich **mechanisch nachweisen** lässt. Der
Modellpfad erreicht auf demselben Benchmark 0,7894 und liegt damit weit über
allen drei Werten — er ordnet Zellen zu, deren Evidenz nicht explizit ist. Die
Kategorien messen somit Explizitheit der Evidenz, nicht Lösbarkeit.

Was daraus folgt: Die Frage „wie viel F1 ist erreichbar" lässt sich mit einem
Regelwerk allein nicht beantworten. Belegbar sind nur die Ränder:

* **Untere Kante:** 0,3275 — so viel ist ohne jede inhaltliche Deutung
  nachweisbar erreichbar.
* **Obere Kante:** Wird jede der 93 nicht berichteten Goldzellen (E) als
  unerreichbar gesetzt und alles andere als erreichbar, ergibt sich bei
  heutiger FP-Zahl 262: Recall 0,9368, Precision 0,8402, **F1 0,886**; ohne FP
  F1 0,967.
* Dazwischen liegen 1 089 Zellen der Kategorien D und G, deren Lösbarkeit
  inhaltliche Prüfung braucht.

## 4. WP4 — Fehlerbilanz der 341 FN

| Kategorie | FN | Anteil |
| --- | --- | --- |
| A eindeutig, trotzdem verfehlt | 22 | 6,5 % |
| B verteilt, verfehlt | 17 | 5,0 % |
| C rekonstruiert, verfehlt | 31 | 9,1 % |
| D mehrdeutig, verfehlt | 48 | 14,1 % |
| E nicht berichtet | 55 | 16,1 % |
| G nicht entscheidbar, verfehlt | 168 | 49,3 % |

Damit stehen **286 der 341 FN (83,9 %) im Dokument** und sind modellseitig
adressierbar; das Modell hat sie nicht geholt oder falsch zugeordnet. Nur 55
(16,1 %) sind nicht behebbar, weil der Wert nicht berichtet ist. 31 der 286
sind nur über eine Rechnung erreichbar.

Die 262 FP wurden in E24 klassifiziert; E25 ändert daran nichts, prüft aber die
Goldseite: 1 Zelle widerspricht dem Gold (F). Weitere Goldfehler sind mit
mechanischen Mitteln nicht nachweisbar — F ist eine Untergrenze, keine Zählung.

## 5. WP2 — Abgleich mit E23 und E24

| Vergleich | Ergebnis |
| --- | --- |
| E24-FN „Gold nicht im Dokument" (78) | 53 sind auch hier E oder G; **25 sind A/B/C/D**, unsere frühere Suche hat sie übersehen |
| E23-Klasse D (158 Zellen „Wert fehlt") | 103 sind E/G, **38 sind A/B/C**, 17 D |
| E23 A/B (Vollketten) | 140 A, 15 B, 4 C, 107 D, 5 E, 165 G |
| E23 C (Arm fehlt) | 5 A, 34 B, 1 C, 170 D, 4 E, 325 G |

Zählweisen unterscheiden sich systematisch: E23/E24 fragen „findet **unsere**
Suche den Wert", E25 fragt „ist die Zuordnung aus **irgendeiner** Quelle
nachweisbar" und nimmt dafür XML und Tabellenköpfe dazu. Deshalb wandern Zellen
von D nach A/B/C (38 bzw. 25 Fälle) und umgekehrt von A nach D/G, weil E25
strenger prüft, ob der **Arm** an der Stelle steht.

## 6. Validierung der Klassifikation (Stichprobe)

Gelesen wurden rund 30 Zellen, die beim Bau und beim Debuggen der Regeln
auffielen — **kein kontrolliert gezogener Zufallssample**. Die Befunde sind
damit ein Indiz, keine Messung:

* **B**: von 10 gelesenen Zellen sind nur **3–4** echte Design-Definitionen.
  Deshalb wurde B nachträglich auf Sätze mit Allokationsverb eingeschränkt
  (von 123 auf 83 Zellen). Bleibt die Fehlbesetzung bei 60 %, liegt die
  Realistisch-Obergrenze bei 0,25 statt 0,29.
* **A**: 4 gelesen, 4 plausibel (darunter zwei Fälle mit fehlgeparstem Kopf,
  die trotzdem stimmen).
* **G**: 6 gelesen, 6 korrekt (Wert vorhanden, Arm an der Stelle nicht benannt).
* **D**: 6 gelesen, 6 plausibel (Arm am Wert, kein Zeitpunkt).
* **E**: 4 gelesen, alle bestätigt; in einem Fall existiert eine rechnerische
  Näherung, die die Rekonstruktionsregel nicht erfasst — C ist eine Untergrenze.

Eine kontrollierte Zufallsstichprobe je Kategorie (mindestens 20 Zellen) bleibt
offen und ist der nächste Prüfschritt, bevor die Obergrenzen als Entscheidung
dienen.

## 7. Grenzen

* Die Klassifikation ist selbst regelbasiert. Sie nutzt bewusst andere,
  permissivere Regeln als E23/E24, aber sie ist keine menschliche Begutachtung.
  Die Stichprobe zeigt: A und G sind belastbar, B ist es nicht.
* E ist eine Aussage über zwei Quellen (Markdown, XML). Supplemente oder
  Original-PDFs wurden nicht geprüft; „nicht berichtet" kann in seltenen Fällen
  „in einer anderen Fassung berichtet" heißen.
* F ist mit 1 Zelle eine Untergrenze; Goldfehler ohne inneren Widerspruch sind
  mechanisch nicht auffindbar.
* Die Obergrenzen mit Precision 1 sind idealisiert; die FP-Sockel-Variante ist
  die realistischere Lesart.

## 8. WP5 — Antworten

1. **Realistisch erreichbar:** zwischen **0,33** (mechanisch nachweisbar) und
   **0,89** (alle berichteten Goldwerte perfekt, heutige FP-Zahl). Der
   belastbare Korridor ist damit 0,33 bis 0,89; ein Wert über 0,89 ist auf
   diesem Benchmark nicht erreichbar.
2. **Verlust durch nicht lösbare Goldzellen:** 93 Zellen (6,3 %), rund 0,10 F1
   im günstigsten Fall.
3. **Verlust durch echte Modellfehler:** 0,79 gegen 0,89, also rund 0,10 F1;
   davon 270 FN und 262 FP, überwiegend in D/G.
4. **Verlust durch Gold-/Benchmarkprobleme:** mindestens 1 nachgewiesener
   Goldfehler, 93 nicht berichtete Werte; zusammen bis zu 0,10 F1.
5. **Lohnende Klassen:** die 168 G-FN und 48 D-FN (semantische Zuordnung) sowie
   die Fließtext- und Tabellenfehler aus E24. Nicht lohnend: die 55 E-FN.
6. **Benchmark geeignet?** Für **relative** Fortschrittsmessung ja, für
   absolute F1-Ziele nein: 39 % der Zellen sind mit den vorhandenen Quellen
   nicht mechanisch entscheidbar, und ein F1 über 0,89 ist strukturell
   ausgeschlossen. Vor weiterer Optimierung muss eine menschliche
   Adjudikation der D/G-Stichprobe die echte Lösbarkeit klären.

## 9. Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v38_exp25/e25_loesbarkeit.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v38_exp25/e25_loesbarkeit.py --pruefen
```

`--pruefen`: 1 471 Zellen, jede mit Kategorie und Begründung, Summen stimmen,
keine CJK. Hashes und alle Tabellen in `e25_befunde.json`; je Zelle
`e25_zellen.jsonl` mit Fundstelle und Abgleich zu E23/E24.
