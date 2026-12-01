# Phase 9: Zellgenauer Vergleich Text-LLM / deterministischer Leser / Vision

## Status

Präregistrierung. Diese Datei wird **vor** dem ersten Modellaufruf committet.
Auswahl, Felder, Metriken und Ausschlüsse stehen fest; nach dem Lauf wird
nichts davon geändert. Abweichungen werden im Bericht als Abweichung
ausgewiesen, nicht stillschweigend angepasst.

## Frage

Verbessert ein offener Vision-Leser die **tatsächliche Extraktionsleistung**
gegenüber dem bestehenden Harness — gemessen auf Zellebene, nicht auf Ebene
der fertigen Effektstärke?

## Drei Arme, unabhängig

| Arm | Was er ist | Quelle |
|---|---|---|
| **T: Text-LLM** | der bestehende modellgestützte Pfad | `pipeline_extraktion_phase5.json` (Lauf 29.11.2026, keine neuen Kosten) |
| **D: deterministischer Zellleser** | Layoutleser ohne Modell | `phase3_msd_messung.json` (S001: 20/20 Zellen belegt, 0 Arme) |
| **V: Vision offen** | Qwen3-VL, offener Prompt, JSONL-Ausgabe | neu, Phase 9 |

V arbeitet **ohne** Kenntnis von T und D. Der Prompt enthält keine Sollwerte
und keine Hinweise aus den anderen Armen.

## Fälle (fest, keine Nachwahl)

Alle drei sind belegte Problemfälle aus Phase 5/8:

| Fall | PDF | Seite | Tabelle | Warum problematisch |
|---|---|---|---|---|
| S001_T1 | S001.pdf | 7 | Table 1, Compliance | 20 Zellen belegt, **0 Armzuordnungen** |
| S002_A11 | S002.pdf | 28 | Table A.11, Pooling | Textpfad liest **+0,001**, gedruckt **−0,001** |
| S004_T2 | S004.pdf | 7 | Table 2, Study 1, Message Source | Arme gelesen, **Fallzahl fehlt** |

Nicht im Test, mit Grund:

* **S003, S005, S007** — nur `.txt`/`.xml` im Arbeitsverzeichnis, kein PDF.
  Vision ist dort nicht anwendbar; das ist eine Grenze des Materials, keine
  Bewertung.
* **S006** — kein Dokument vorhanden.
* **S002_A12, S004_T2 Study 2** — nicht als problematisch belegt; bleiben
  außen vor, um die Fallzahl klein und die Auswahl nachvollziehbar zu halten.

## Bewertete Felder (Zellebene)

Das Modell gibt **eine JSON-Zeile pro gedruckter Zelle** aus, flach, ohne
Verschachtelung:

```
{"t":"S001_T1","r":"Overall","c":0,"h":"Claude M (SD)","v":"67.52 (20.21)"}
```

| Feld | Bedeutung |
|---|---|
| `t` | Tabellenkennung |
| `r` | Zeilenlabel, exakt gedruckt |
| `c` | Spaltenindex, 0-basiert über die Datenspalten |
| `h` | Spaltenkopf, exakt gedruckt |
| `v` | Zellinhalt, exakt gedruckt (Vorzeichen, Klammern, Prozent) |

Warum flach: Phase 8 hat gezeigt, dass verschachteltes JSON entartet
(doppelte Schlüssel, fehlende Klammern, Wiederholungsschleifen). Ein Objekt
pro Zeile ist begrenzt validierbar — jede Zeile steht für sich.

**Parsen ist nicht Modellaufgabe.** Aus `v` werden M, SD, Koeffizient, SE, p
deterministisch gelesen. Das Modell transkribiert, der Code interpretiert.

## Metriken (getrennt, nie zu einer Kennzahl verrechnet)

1. **Zellgenauigkeit** — Anteil der Soll-Zellen, deren `v` nach definierter
   Normalisierung (Leerzeichen, `−`/`-`) exakt übereinstimmt.
2. **Vollständigkeit** — Anteil der Soll-Zellen, die überhaupt geliefert
   wurden.
3. **Armzuordnung** — Anteil der Zellen, deren `h` den gedruckten Kopf exakt
   trifft (bei S001 der Kern: „Claude M (SD)" gegen „Human M (SD)").
4. **Fallzahl** — wird `n` geliefert, wo es gedruckt ist? (S001: nur im Text,
   nicht in der Tabelle — dort gilt „nicht druckbar" als korrekt.)
5. **Formatvalidität** — Anteil der Zeilen, die als eigenständiges JSON
   parsebar sind.
6. **Reproduzierbarkeit** — zwei Durchgänge, `temperature 0.0`; verglichen
   wird zeichengleich pro Fall.

Die Effektstärke wird **nicht** bewertet. Eine richtige Effektstärke bei
falsch zugeordneten Armwerten ist im Bericht ein Fehlschlag, kein Erfolg.

## Sollwerte

Aus dem Textlayer gelesen, Datei `soll_zellen.json`, mit Seitenangabe. Bei
S001 zusätzlich am gerenderten Bild geprüft (Phase 8). Sie werden **nicht**
in den Prompt gegeben.

## Ausschluss- und Zählregeln

* Eine Zeile ohne `t/r/c/h/v` zählt als formatinvalid und nicht als Treffer.
* Doppelte Zellen (gleiches `r`, `c`) zählen einmal; die Dublette wird
  protokolliert.
* Zellen außerhalb der drei Tabellen zählen nicht mit.
* Wird eine Tabelle gar nicht geliefert, ist die Vollständigkeit 0 — das ist
  ein Befund, kein Abbruch.

## Kostenrahmen

* 3 Seiten × 2 Durchgänge = **6 Aufrufe**, je ~2.300 Prompt-Tokens.
* Obergrenze completions: 3.000 Tokens je Aufruf.
* Kein weiterer Lauf ohne neue Freigabe. Kein Produktionspfad, kein
  Goldstandard wird verändert.

## Was dieser Test nicht kann

* Drei Tabellen sind eine Probe, keine Fehlerratenmessung.
* Nur ein Vision-Modell, eine Auflösung (150 dpi).
* Text-LLM und deterministischer Leser liefern strukturell andere Dinge
  (Effekte vs. Zellen); der Vergleich ist deshalb **feldweise**, nicht
  gesamtverdichtend.
