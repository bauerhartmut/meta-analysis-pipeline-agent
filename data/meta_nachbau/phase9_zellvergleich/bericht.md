# Phase 9: Zellgenauer Vergleich — Bericht

Design: `praeregistrierung.md` (committet **vor** dem ersten Aufruf).
Rohdaten: `S001_T1_lauf*.txt`, `S002_A11_lauf*.txt`, `S004_T2_lauf*.txt`,
Auswertung: `auswertung.json`, `zellvergleich.json`.

## Abweichung vom Protokoll (offen ausgewiesen)

Die Präregistrierung verlangt `c` als 0-basierten Index über die
**Datenspalten**. Das Modell zählte in allen drei Fällen die Labelspalte mit
(`c=1` für die erste Datenspalte). Deshalb stehen zwei Kennzahlen nebeneinander:

* **strikt** — wie präregistriert (0 Treffer überall, weil der Index um 1 liegt)
* **offset** — `c-1`, weil das Modell die Labelspalte mitzählt

Das ist ein Konventionsunterschied, kein Lesefehler: Die Werte und die
Spaltenköpfe selbst sind inhaltlich richtig. Die strikte Zahl wird nicht
weggelassen, sie zeigt aber vor allem, dass die Indexkonvention im Schema
erzwungen werden muss.

## Ergebnis pro Fall

| Fall | Zellen | gültige Zeilen | Vollständigkeit | Zellgenauigkeit (offset) | M/SD-Paare | Armkopf richtig | reproduzierbar |
|---|---:|---:|---:|---:|---:|---:|---|
| S001_T1 | 15 | 18/18 | 15/15 | **15/15 (100 %)** | 9/9 | **15/15** | ja |
| S002_A11 | 6 | 12/12 | 0/6 | **0/6** | – | 0 | ja |
| S004_T2 | 20 | 91/92 | 20/20 | **20/20 (100 %)** | 10/10 | 0/20 | ja |

Zusätzlich, unabhängig von der Zuordnung: **41 von 41 Soll-Werten** stehen
wörtlich im Output (15 + 6 + 20), geprüft als Zeichenkette im normierten Text.

## Feldweise, drei Arme

| Feld | T: Text-LLM | D: deterministischer Leser | V: Vision offen |
|---|---|---|---|
| S001 Armwerte (M/SD) | nur `mean_diff` 7,61, keine Arme | 20/20 Zellen belegt, **0 Arme** | **9/9 M/SD-Paare, 15/15 Köpfe** |
| S002 Vorzeichen | **+0,001 / +0,059 (falsch)** | nicht zuständig | **−0,001 / −0,059 (richtig)**, aber nicht zugeordnet |
| S004 Armwerte | 0 Zeilen | 20/20 Arme, **kein n** | 20/20 Werte, 10/10 M/SD-Paare, Kopf nur „Message Source" |
| Fallzahl (n) | teils geraten/fehlend | fehlt | **nicht geprüft** (in keiner der drei Tabellen gedruckt) |
| Ausgabeformat | strukturiert (DB-Schema) | strukturiert (Zellen) | 121 von 122 Zeilen gültig, aber Indexkonvention eigen |

## Was das zeigt

1. **Zahlen lesen: Vision ist stark.** 41/41 Soll-Werte korrekt transkribiert,
   inklusive der Vorzeichen, die der Textpfad bei S002 verdreht, und inklusive
   `27.79`, das in Phase 8 noch als `27.93` gelesen wurde. Das strikte
   Zeilenformat hat die Entartung aus Phase 8 vollständig beseitigt
   (91/92 statt achtfacher Wiederholung).
2. **Tabellenstruktur: Vision gewinnt dort, wo der Parser scheitert.**
   S001: 15/15 Zellen samt Armkopf, wo der deterministische Leser 0 von 20
   Zellen einem Arm zuordnet. Das ist der Kern der Ausgangshypothese, und er
   bestätigt sich auf Zellebene.
3. **Verschmolzene Kopfzeilen bleiben der Bruch.** S002: Das Modell versucht,
   mehrere `c`/`h`-Paare in **ein** Objekt zu schreiben (`"c":1,"h":"Chatbot
   vs. Human","c":2,"h":"Coefficient",…`). Flach erzwungen, aber mehrfach
   belegt — `json.loads` nimmt den letzten Wert, die Zuordnung fällt aus.
   S004: Der Kopf „Message Source" steht über zwei Subspalten; das Modell
   wiederholt den Oberschlüssel statt der Subköpfe. Die **Werte** sind über
   den Index trotzdem richtig zugeordnet (20/20), der **Kopftext** nicht.
4. **Reproduzierbarkeit ist gegeben.** Alle drei Fälle liefern in beiden
   Durchgängen zeichengleiche Antworten, auch bei `completion_tokens`
   (677/717/3000 identisch). Das ist mehr, als der Textpfad in Phase 8 zeigte.
5. **Die Effektstärke bleibt außen vor.** Kein Fall wurde über die fertige
   Effektgröße bewertet — nur über Zellen. Das war die Vorgabe und ist
   eingehalten.

## Grenzen

* Drei Tabellen, 41 Zellen, ein Modell, eine Auflösung (150 dpi). Das sind
  Hinweise, keine Fehlerraten.
* **Fallzahlen sind nicht getestet.** In keiner der drei Tabellen steht ein
  `n` je Arm; S004 druckt nur `F(1,290)`. Der Test, den der Auftrag vorsah,
  ist mit diesem Material nicht durchführbar. Für einen echten n-Test braucht
  es Tabellen, die `N` je Zelle drucken (oder Textpassagen, die zuzuordnen
  sind) — das ist ein eigener Fall.
* S004 erreichte das Tokenlimit (3.000), eine von 92 Zeilen fehlt; die 20
  Soll-Zellen waren vollständig.
* Der Spaltenindex muss im Prompt erzwungen werden (Labelspalte nicht
  mitzählen); das ist mit einem einzigen zusätzlichen Satz möglich, wurde aber
  nach dem präregistrierten Lauf **nicht** mehr geändert.
* Kein Produktionspfad, kein Goldstandard verändert.

## Kosten

| Fall | Prompt | Completion | Gesamt (2 Läufe) |
|---|---:|---:|---:|
| S001_T1 | 2 × 2.231 | 2 × 677 | 5.816 |
| S002_A11 | 2 × 2.228 | 2 × 717 | 5.890 |
| S004_T2 | 2 × 2.254 | 2 × 3.000 | 10.508 |
| **Summe** | | | **22.214** |

Reproduzierbar mit `python scripts/phase9_zellvergleich.py --durchgaenge 2`
und `python scripts/phase9_auswertung.py`.
