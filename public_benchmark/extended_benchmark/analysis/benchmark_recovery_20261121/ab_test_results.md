# A/B-Test auf identischen 20 Records (21.11.2026)

Offline, ohne Netzaufruf, ohne Gold im Prompt. Grundlage sind dieselben
20 Records wie im Referenzlauf `yun20_8000_glm_cb_20261116`
(78 Goldzellen), Modell `gwdg/glm-5.3`,
Prompt `v2_timepoint_cb`, `max_tokens` 8000, Temperatur 0,0.

Bewertung: Feld-und-Arm-Schluessel, 1:1-Verbrauch, Toleranz 1e-6. Alle drei
Varianten haben fuer alle 20 Records eine Vorhersagezeile; die Zahl der
Records mit mindestens einer Zelle steigt von 17 (A) auf 18 (B und C), weil
das Regelwerk einen bisher zellenlosen Record fuellt. Deshalb ist der
Conditional-F1 zwischen den Varianten **nicht** vergleichbar; die
End-to-End-Zahl mit allen 20 Records ist die Vergleichsbasis.

## Ergebnis: End-to-End (Vergleichsbasis, alle 20 Records)

| Variante | TP | FP | FN | Precision | Recall | F1 | Zellen | vollstaendig |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| A urspruenglich | 59 | 8 | 19 | 0.8806 | 0.7564 | 0.8138 | 67 | 14/20 |
| B + Regelwerk (Ersatz) | 61 | 9 | 17 | 0.8714 | 0.7821 | 0.8243 | 70 | 15/20 |
| C + Regelwerk (Luecken, ohne Mittel) | 61 | 9 | 17 | 0.8714 | 0.7821 | 0.8243 | 70 | 15/20 |

## Ergebnis: Conditional (nur Records mit Zellen)

| Variante | TP | FP | FN | Precision | Recall | F1 | Zellen | vollstaendig |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| A urspruenglich | 59 | 8 | 11 | 0.8806 | 0.8429 | 0.8613 | 67 | 14/20 |
| B + Regelwerk (Ersatz) | 61 | 9 | 15 | 0.8714 | 0.8026 | 0.8356 | 70 | 15/20 |
| C + Regelwerk (Luecken, ohne Mittel) | 61 | 9 | 15 | 0.8714 | 0.8026 | 0.8356 | 70 | 15/20 |

Der Conditional-F1 von B und C (0,8356) liegt unter dem von A (0,8613), obwohl
zwei Zellen richtig hinzukommen: B und C bewerten einen Record mehr. Genau
dieser Effekt ist der Grund, warum Variantenvergleiche auf End-to-End laufen.

## Warum B und C hier gleich ausfallen

C fuellt nur Schluessel ohne numerische Vorhersage und laesst Mittelwerte aus.
Auf diesen 20 Records liegen alle Regelzellen, die C zulaesst, bereits auf
leeren Schluesseln; keine Regelzelle ist ein Mittelwert ohne Vorhersage.
Deshalb ist C hier zellgleich mit B. Der Unterschied zwischen beiden
Varianten wird erst dort sichtbar, wo die Regel Mittelwerte auf leere Arme
schreibt (in der 699er-Messung: 178/112 statt 178/118 TP/FP).

Historische Yun-Logik zum Vergleich (andere Zaehlweise, siehe
`evaluation_audit.md`):

| Variante | richtig | falsch | fehlend | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| A | 59 | 4 | 15 | 0.9365 | 0.7564 | 0.8369 |
| B | 61 | 5 | 12 | 0.9242 | 0.7821 | 0.8472 |
| C | 61 | 5 | 12 | 0.9242 | 0.7821 | 0.8472 |

## Zelluebergaenge

| Uebergang | beide richtig | richtig ueberschrieben | neu richtig | beide falsch | neu falsch | bleibt leer |
|---|---:|---:|---:|---:|---:|---:|
| A nach B | 59 | 0 | 2 | 4 | 1 | 12 |
| A nach C | 59 | 0 | 2 | 4 | 1 | 12 |

Das Regelwerk liefert auf diesen 20 Records 17 Zellen
(6 Records mit Regelwert). Als Ersatz kostet es
0 richtige Vorhersagen und bringt
2 neu richtige Zellen; als Lueckenfueller kostet es
0 (strukturell 0, weil C nie ueberschreibt) und bringt
2 neu richtige Zellen bei 1 neu falschen.

Damit sind 14 der 17 Regelzellen redundant: Sie treffen denselben Wert, den die
Pipeline an diesem Schluessel schon richtig hatte. Neu ist nur wenig, falsch
kostet das Regelwerk hier nichts, weil es keine richtige Vorhersage
ueberschreibt.

## Grenzen dieses Tests

- 20 Records sind die alte Referenzstichprobe, kein neuer Holdout; die
  Konfidenzintervalle sind breit (78 Goldzellen).
- Das Regelwerk ist eine Textheuristik; es liest nur Markdown-Tabellen,
  keine Bildtabellen und keinen freien Fliesstext.
- Die Regelzellen sind nicht unabhaengig annotiert; sie sind gegen dasselbe
  Gold geprueft, gegen das auch die Pipeline laeuft.
- Kein Modellaufruf: Variante A ist die gespeicherte Antwort, nicht eine
  neue Generierung. Reproduzierbarkeit der Generierung ist damit nicht
  geprueft.
