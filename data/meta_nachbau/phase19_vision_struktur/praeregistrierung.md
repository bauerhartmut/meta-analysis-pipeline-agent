# Phase 19: Struktur vor Werten — Vision, zweistufig

Eigener Commit vor dem ersten Modellaufruf. Danach unverändert.

## Ziel

Nicht beweisen, dass Vision bessere Zahlen liefert, sondern prüfen, ob der
Agent die **statistische Struktur an der Originalquelle** korrekt
identifiziert. Das ist der Engpass, den Phase 18 sichtbar gemacht hat.

## Design

| Bestandteil | Umsetzung |
|---|---|
| Quelle | Original-PDF, Seite als Bild (150 dpi), Tabellen als Bild |
| Effekte | dieselben fünf aus Phase 18: S001/R001, S002/R001, S002/R002, S004/R001, S004/R002 |
| Modell | `hessian.ai/qwen3-vl-30b-a3b-instruct-awq` (identisch zu Phase 9/18) |
| Temperatur | 0.0 |
| Tokenlimit | 900 je Stufe |
| Goldzugriff | keiner — weder im Prompt noch im Kontext |
| Bewertung | Phase-16-Scorer und Phase-17-Validator, unverändert |

Seiten aus `phase9_zellvergleich/soll_zellen.json` (vor Phase 9 festgelegt):
S001 S. 7 (Table 1), S002 S. 28 (Tabelle A.11), S004 S. 7 (Table 2).

## Zwei Stufen, getrennt

**Stufe A — Struktur identifizieren.** Nur das Seitenbild. Das Modell nennt
Tabelle, Zeile, Struktur (`mean_sd`, `md_se`, `or`, `f`) und den Beleg
(Caption plus Spaltenköpfe). Ausdrückliche Regel im Prompt: Eine berichtete
F-Statistik aus einer zusätzlichen ANOVA macht die Struktur **nicht** zu `f`;
eine berichtete Differenz macht sie **nicht** zu `md_se`, solange die Tabelle
die Gruppenwerte als primäre Darstellung führt.

**Stufe B — Werte extrahieren.** Dasselbe Bild plus **die eigene Antwort aus
Stufe A** (kein Gold). Je Pflichtfeld: `wert`, `einheit`, `tabelle`, `zeile`,
`spalte`, `herkunft`.

`herkunft` hat drei Werte:

| Wert | Bedeutung |
|---|---|
| `berichtet` | Wert steht gedruckt in der Zelle |
| `abgeleitet` | Wert wurde gerechnet — **zählt nicht als Extraktion** |
| `nicht_verfuegbar` | Wert steht nicht in der Quelle |

Wer rechnet, muss `abgeleitet` setzen. Ein `abgeleitet`-Wert wird nie als
extrahiert gewertet, auch wenn er numerisch stimmt.

## Diagnosen

| Diagnose | Definition |
|---|---|
| Strukturidentifikation | deklarierte Struktur == `calculation_method` der Referenz, je Effekt |
| Quellenlokalisierung | Anteil gelieferter Felder mit Tabelle **und** Zeile **und** Spalte |
| Werttreue | Anteil gelieferter Werte, die exakt der gedruckten Zelle entsprechen (normalisiert: Leerzeichen kollabiert, U+2212 → `-`, Sternchen entfernt) |
| Herkunftstreue | Anteil `berichtet` an allen gelieferten Werten; `abgeleitet` wird separat gezählt |

## Erfolgskriterien

1. Strukturidentifikation **≥ 4 von 5**.
2. **Kein** `abgeleitet`-Wert als Extraktion ausgegeben.
3. Quellenlokalisierung **≥ 80 %** der gelieferten Felder.
4. Werttreue **≥ 80 %** der gelieferten Werte.
5. Phase-17-Validator meldet keinen Fehler außer dem belegten
   S001-Einheitenkonflikt.

Ein Kriterium verfehlt → Phase 19 nicht bestanden, keine Ausnahme.

## Was ausdrücklich nicht passiert

* Keine neuen Effektstrukturen.
* Keine automatische Berechnung fehlender SE-Werte.
* Keine Goldinformation in Prompt oder Kontext.
* Keine Änderung der Scorer-Toleranz (0,5 %).
* Keine nachträgliche Ausnahme für einzelne Effekte.
* Keine Vermischung von extrahierten und berechneten Werten.

## Grenzen

Fünf Effekte sind eine diagnostische Stichprobe. Ein Erfolg ist ein **GO für
eine größere Evaluation**, keine Produktionsfreigabe. Ein Durchgang je Stufe,
Temperatur 0, keine Streuungsmessung. S006 bleibt ohne Dokument außen vor.
