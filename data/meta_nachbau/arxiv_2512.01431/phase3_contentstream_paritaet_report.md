# Phase E3: Content-Stream-Paritaet und Validierung

Read-only. Kein Goldstandard veraendert, kein Scoring, kein Netz,
kein Modellaufruf. Erzeugt von
`scripts/phase3_contentstream_paritaet.py`.

## 1. Extraktion (Content-Stream)

| Tabelle | Zellen | Faktor+Stufe | Outcome | eindeutig | offen mit Grund | offen ohne Grund |
|---|---:|---:|---:|---:|---:|---:|
| Table 2 | 88 | 88 | 88 | 88 | 0 | 0 |
| Table 3 | 88 | 88 | 88 | 88 | 0 | 0 |
| **Summe Zieltabellen** | 176 | 176 | 176 | 176 | 0 | 0 |
| Table 1 | 3 | 0 | 3 | 0 | 3 | 0 |
| **Gesamt PDF** | 179 | 176 | 179 | 176 | 3 | 0 |

Abstentionsgruende: kein messslot in reichweite: 3

Zeilenlabel-Regeln: label auf der grundlinie: 123, zweiszeilig symmetrisch: 56

## 2. Paritaet gegen die eingefrorene Phase-D2-Ausgabe

| Groesse | Wert |
|---|---:|
| Zellen Phase D2 | 120 |
| Zellen Content-Stream | 179 |
| wiedergefunden (stabiler Schluessel) | 120 |
| fehlend | 0 |
| Zuordnung verloren | 0 |
| Label-Abweichung | 0 |
| zusaetzliche Zellen | 59 |
| davon in Table 2/Table 3 | 56 |
| davon ausserhalb (ohne ANOVA-Kopf, mit Grund) | 3 |
| doppelte Schluessel (neu) | 0 |
| doppelte Schluessel (D2) | 0 |


## 3. Die zusaetzlichen Zellen (einzeln)

| Tabelle | Study | Label | Regel | Tiefe | Zellen | vier Kombinationen |
|---|---|---|---|---:|---:|---|
| Table 2 | Study 1 | Attitudes towards character (Nimuk) | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 2 | Study 1 | Attitudes towards character (Noni) | zweiszeilig symmetrisch (5.76/5.64 pt) | 5.64 | 4 | ja |
| Table 2 | Study 2 | Attribution - Individual Solution | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 2 | Study 2 | Attribution - Social Solution | zweiszeilig symmetrisch (5.76/5.64 pt) | 5.64 | 4 | ja |
| Table 2 | Study 2 | Attribution - Individual Cause | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 2 | Study 2 | Attribution - Social Cause | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 2 | Study 3 | Attitudes toward Skin Protection | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 3 | Study 1 | Attitudes towards character (Nimuk) | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 3 | Study 1 | Attitudes towards character (Noni) | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 3 | Study 2 | Attribution - Individual Solution | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 3 | Study 2 | Attribution - Social Solution | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 3 | Study 2 | Attribution - Individual Cause | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 3 | Study 2 | Attribution - Social Cause | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |
| Table 3 | Study 3 | Attitudes toward Skin Protection | zweiszeilig symmetrisch (5.76/5.76 pt) | 5.76 | 4 | ja |

Je Zeile die vier Arme:

- **Table 2 / Study 1 / Attitudes towards character (Nimuk)**: Human 4.38 (0.65), AI 4.56 (0.57), Human 4.57 (0.54), AI 4.38 (0.67)
- **Table 2 / Study 1 / Attitudes towards character (Noni)**: Human 4.00 (0.74), AI 4.24 (0.61), Human 4.22 (0.59), AI 4.03 (0.76)
- **Table 2 / Study 2 / Attribution - Individual Solution**: Human 3.02 (0.87), AI 2.97 (0.88), Human 2.96 (0.9), AI 3.03 (0.85)
- **Table 2 / Study 2 / Attribution - Social Solution**: Human 4.21 (0.86), AI 3.98 (1.07), Human 4.11 (1), AI 4.09 (0.95)
- **Table 2 / Study 2 / Attribution - Individual Cause**: Human 3.19 (0.92), AI 3.12 (0.99), Human 3.11 (0.96), AI 3.21 (0.95)
- **Table 2 / Study 2 / Attribution - Social Cause**: Human 3.99 (0.72), AI 3.97 (0.8), Human 4.04 (0.72), AI 3.92 (0.8)
- **Table 2 / Study 3 / Attitudes toward Skin Protection**: Human 4.55 (0.59), AI 4.62 (0.56), Human 4.64 (0.53), AI 4.53 (0.61)
- **Table 3 / Study 1 / Attitudes towards character (Nimuk)**: Human 4.38 (0.65), AI 4.56 (0.57), Human 4.57 (0.54), AI 4.38 (0.67)
- **Table 3 / Study 1 / Attitudes towards character (Noni)**: Human 4.00 (0.74), AI 4.24 (0.61), Human 4.22 (0.59), AI 4.03 (0.76)
- **Table 3 / Study 2 / Attribution - Individual Solution**: Human 3.02 (0.87), AI 2.97 (0.88), Human 2.96 (0.9), AI 3.03 (0.85)
- **Table 3 / Study 2 / Attribution - Social Solution**: Human 4.21 (0.86), AI 3.98 (1.07), Human 4.11 (1), AI 4.09 (0.95)
- **Table 3 / Study 2 / Attribution - Individual Cause**: Human 3.19 (0.92), AI 3.12 (0.99), Human 3.11 (0.96), AI 3.21 (0.95)
- **Table 3 / Study 2 / Attribution - Social Cause**: Human 3.99 (0.72), AI 3.97 (0.8), Human 4.04 (0.72), AI 3.92 (0.8)
- **Table 3 / Study 3 / Attitudes toward Skin Protection**: Human 4.55 (0.59), AI 4.62 (0.56), Human 4.64 (0.53), AI 4.53 (0.61)

Ausserhalb der Zieltabellen kommen 3 Zellen hinzu; sie tragen keinen ANOVA-Kopf und sind deshalb offen mit Grund:

- Table 1 / Study 1 / Age

## 4. Outcome-Validierung (unabhaengig von Faktor und Stufe)

Zeilenlabels entstehen ausschliesslich aus der Labelspalte:
Grundlinie oder zweizeilige Zelle mit Symmetrie um die Zahlenzeile.
Faktor und Stufe gehen in die Labelbildung nicht ein.

| Kriterium | Wert |
|---|---:|
| Zellen mit Outcome (Zieltabellen) | 176 von 176 |
| Zellen ohne Outcome (Zieltabellen) | 0 |
| davon mit dokumentiertem Grund | 0 |
| davon ohne Grund | 0 |

Distinkte Outcome-Labels (Zieltabellen): 16.

## 5. Gold-Abgleich (Rohwerte, unveraendert)

Verglichen werden nur gedruckte M/SD-Paare. Die Faktorgruppe wird
gesucht, nicht angenommen (Kontrolle = Human, Behandlung = AI laut
Goldtabelle).

| Outcome (Gold) | Kontrolle | Behandlung | Kandidatenzellen | Treffer | Faktor |
|---|---|---|---:|---:|---|
| policy support | 4.21/0.51 | 4.17/0.62 | 8 | 2 | Message Source |
| behavioral intention | 3.88/0.81 | 3.85/0.87 | 8 | 2 | Message Source |

Trefferzahl (Vorkommen, inkl. Dublettentabelle): 4; distinkte Goldzeilen mit eindeutigem Treffer: 2 von 2.

## 6. Befund: Table 3 ist eine Dublette von Table 2

| Groesse | Wert |
|---|---:|
| Zellen Table 2 | 88 |
| Zellen Table 3 | 88 |
| gemeinsame Schluessel | 88 |
| wertegleich | 88 |
| nur Table 2 | 0 |
| nur Table 3 | 0 |

Beide Tabellen tragen denselben Caption-Text und dieselben
Zellwerte; der Fliesstext verweist fuer Table 3 auf andere
Analysen (Satzlaenge, Absaetze). Das ist ein Produktionsfehler der
Quelle, kein Extraktionsfehler - und der Grund, warum 176 Zellen
nur 88 distinkte Zellen in 22 Zeilen sind (je Zeile vier Arme).

## 7. S001 getrennt: Baseline und Content-Stream

| Groesse | Wert |
|---|---:|
| Zellen Baseline (Layouttext) | 20 |
| davon mit Arm | 0 |
| Zellen Content-Stream | 0 |
| davon mit Faktor+Stufe | 0 |
| davon mit Outcome | 0 |
| davon mit Arm | 0 |

Abstentionsgruende: keine

S001 hat keine ANOVA-Kopfstruktur; der neue Pfad gewinnt dort
nichts und verliert nichts - die Baseline bleibt unveraendert.
