# Phase 10: Zweistufiger Benchmark — Bericht

Design: `praeregistrierung.md` (committet vor dem ersten Aufruf).
Rohdaten: `A_*.txt`, `B_*.txt`. Auswertung: `auswertung.json`, `benchmark.json`.

## Zwei Abweichungen, offen ausgewiesen

1. **Spaltenindex ist nicht einheitlich.** S001 und S002 zählen die
   Labelspalte als `c=0` mit, S004 nicht. Statt eines pauschalen Offsets
   erkennt die Auswertung die Labelspalte strukturell (Zelle `(r,0)` mit
   `v == r`, oder Kopf aus `Category`/`Condition`/`Outcome`).
   `labelspalte_erkannt`: S001 ja, S002 ja, S004 nein.
2. **Zweite Kennzahl neben der strikten.** Strikt (präregistriert: exakter
   Pfadvergleich) ergibt fast überall 0, weil das Modell die Caption als
   oberste Pfadebene mitschreibt und Kopfstrings zusammenzieht. Die
   äquivalente Auswertung verlangt die Soll-Komponenten nur noch **in
   Reihenfolge als Teilketten**. Beide Zahlen stehen nebeneinander; die
   zweite ersetzt die erste nicht.

## Stufe B: Arm-Mapping aus dem Paper-Text — 7 von 8

| Studie | Bedingung | Soll | Ist | Modell-Label | |
|---|---|---|---|---|---|
| S001 | Claude | intervention | intervention | LLM Persuasion | ok |
| S001 | Human | comparator | comparator | Human Persuasion | ok |
| S002 | Chatbot | intervention | intervention | AI chatbot (as human) | ok |
| S002 | Human | comparator | comparator | Human persuasion | ok |
| S002 | Placebo | **none** | **comparator** | Placebo condition | **Fehler** |
| S004 | AI | intervention | intervention | ChatGPT | ok |
| S004 | Human | comparator | comparator | human | ok |

Der Placebo-Fehler ist inhaltlich, nicht formal: Der Beleg lautet „Participants
watched a video unrelated to immigration" — das Modell erkennt die
Unabhängigkeit, klassifiziert die Bedingung aber trotzdem als Comparator.
Nebenbefund: S001 liefert zusätzlich „Solo Quiz" → `none`, das ist korrekt.

## Stufe A: Tabellenstruktur

| Fall | Header strikt | Header äquivalent | Zellen | Arm | Umkehr | Abstention |
|---|---:|---:|---:|---:|---:|---:|
| S001_T1 | 0/5 | **5/5** | 14/15 | 0/2 | 0 | 3/3 |
| S002_A11 | 0/3 | **1/3** | 6/6 | – | – | 3/3 |
| S004_T2 | 2/4 | **4/4** | 15/20 | 1/2 | 0 | 2/2 |

**S002 ist der inhaltlich interessanteste Fall.** Das Modell setzt den
Oberschlüssel korrekt, aber nur bei der **ersten** Spalte:
`["Chatbot vs. Human Coefficient"]`, dann nur noch `["SE"]`, `["p-value"]`.
Die Hierarchie wird also erkannt und dann nicht durchgezogen — genau der
Bruch, den die Hypothese vermutet hat, jetzt messbar getrennt von den Zahlen
(6/6 Zellen richtig).

## Der eigentliche Befund: Die Brücke fehlt

Die Armzuordnung über beide Stufen gelingt nur **1 von 4**. Das ist **kein**
Fehler einer Stufe:

* Stufe A liest in der Tabelle `Claude` / `AI`.
* Stufe B nennt im Paper `LLM Persuasion` / `ChatGPT`.
* Der Validator verbindet nur bei **exakter Labelgleichheit** — und findet
  für `claude` und `ai` keinen Eintrag.

Genau dort sitzt die Lücke, die der Vorschlag als „Arm-Mapping studienweit"
beschreibt: Es fehlt ein Alias-Abgleich zwischen Tabellenlabel und
Paper-Bedingung (Claude ↔ LLM ↔ Chatbot ↔ AI), mit Beleg. Ohne ihn bleibt die
beste Stufe A nutzlos für die Armzuordnung.

**Abstention dagegen ist perfekt: 8 von 8.** Alle Kontrast- und
Metrikspalten (S002 alle drei, S001 c2–c4, S004 c2–c3) bekommen korrekt
**keinen** Arm. Das System behauptet dort nichts — die Regel „lieber
abstain als falsch" ist auf Zellebene erfüllt.

## Gegen Phase 9

| Kennzahl | Phase 9 | Phase 10 |
|---|---|---|
| Zellen gesamt | 41/41 Werte im Output | 35/41 zugeordnet (S001 14, S002 6, S004 15) |
| Header bei S002 | 0/6 (Format entartet) | 1/3 äquivalent, Zahlen 6/6 |
| Abstention | nicht gemessen | 8/8 |

Die hierarchische Ausgabe hat S002 von „0/6, entartete Ausgabe" auf „6/6
Zahlen, 1/3 Header" gebracht. Der Fortschritt ist echt, aber die Kopfzeile
ist noch nicht durchgezogen.

## Grenzen

* Drei Studien, ein Modell, eine Auflösung, je ein Durchgang (bewusst, um im
  Kostenrahmen zu bleiben). Reproduzierbarkeit wurde nicht erneut geprüft.
* S004 erreichte das Completion-Limit (1.500); 5 Zellen der letzten Zeile
  fehlen. Das ist ein Abbruch, kein Lesefehler.
* Stufe B sah nur die ersten 30.000 Zeichen je Paper.
* Keine konstruierten Negativkontrollen; Abstention wurde an gedruckten
  Metrikspalten gemessen.
* Fallzahlen bleiben ungetestet.
* Kein Produktionspfad, kein Goldstandard verändert.

## Kosten

| Stufe | Prompt | Completion | Gesamt |
|---|---:|---:|---:|
| B (S001/S002/S004) | 20.295 | 536 | 20.831 |
| A (3 Seiten) | 6.802 | 2.701 | 9.503 |
| **Summe** | | | **30.334** |

Reproduzierbar mit `python scripts/phase10_armbenchmark.py` und
`python scripts/phase10_auswertung.py`.
