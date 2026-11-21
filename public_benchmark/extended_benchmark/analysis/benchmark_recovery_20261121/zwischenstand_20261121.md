# Zwischenstand Volltextlauf (GLM-5.3, 699 Records)

Stand: 208 von 699 Records abgeschlossen (29,8 %), Lauf `glm_volltext699_20261121`
läuft weiter. ETA bei 6,5 Records/min rund 75 Minuten.

**Wichtig:** Das ist kein Endergebnis. Gemessen wird hier nur auf den bereits
fertigen Records, und die Baseline wird auf **genau derselben Teilmenge** neu
bewertet. Ein Vergleich der Gesamtzahlen wäre irreführend, weil dem neuen Lauf
491 Records fehlen und die damit als FN gezählt würden.

## Zahlen auf den 208 fertigen Records

| Umfang | Lauf | TP | FP | FN | P | R | F1 |
|---|---|---|---|---|---|---|---|
| end_to_end | Volltext, neu | 473 | 91 | 357 | 0,8387 | 0,5699 | 0,6786 |
| end_to_end | Baseline, gleiche Records | 496 | 87 | 334 | 0,8508 | 0,5976 | 0,7021 |
| conditional | Volltext, neu | 473 | 91 | 234 | 0,8387 | 0,6690 | 0,7443 |
| conditional | Baseline, gleiche Records | 496 | 87 | 149 | 0,8508 | 0,7690 | 0,8078 |

Referenz: Baseline über alle 699 Records (end_to_end) P 0,8314 / R 0,6650 / F1 0,7389.

## Zerlegung des Abstands (TP neu − TP Baseline = −23)

| Topf | Records | Goldzellen | TP neu | TP Baseline | Beitrag |
|---|---|---|---|---|---|
| Neue technische Ausfälle | 14 | 56 | 0 | 35 | −35 |
| Beide antworten | 148 | 589 | 412 | 461 | −49 |
| Beide ohne Antwort | 15 | 67 | 0 | 0 | 0 |
| Baseline ohne Antwort | 31 | 118 | 61 | 0 | +61 |

Drei Aussagen, die daraus folgen:

1. **Der Volltext hilft dort, wo die Baseline gar nichts lieferte.** Auf 31
   Records ohne Baseline-Zelle holt der Lauf 61 richtige Zellen. Das ist der
   einzige positive Beitrag und spricht dafür, den Lauf nicht abzubrechen.
2. **Auf Records, die beide beantworten, verliert der Volltext 49 TP** bei
   gleicher Zellzahl. Der längere Text verändert also das Extraktionsverhalten,
   nicht nur die Abdeckung. Das ist der eigentliche Befund und der Punkt, an
   dem ein Prompt- oder Zeitpunktproblem steckt — nicht die Ausfallquote.
3. **Die 17 `length_ohne_ergebnis` kosten 35 TP**, weil das Budget von 24.000
   Tokens bei langen Volltexten für Reasoning plus JSON nicht reicht. Das ist
   ein Parameterproblem, kein Modellproblem, und mit größerem Budget oder
   zweistufiger Extraktion behebbar.

Die Precision bleibt praktisch unverändert (0,8387 gegen 0,8508), die Zellzahl
je Antwort ist vergleichbar. Der Verlust ist fast vollständig Recall.

## Offen

- Lauf zu Ende laufen lassen, dann `bewerte` über alle 699 und Vergleich auf
  den 20 Referenz- und 103 P5-Records.
- Für die 17 Length-Ausfälle die betroffenen Dokumentlängen protokollieren.
- Die 49 verlorenen TP aus dem Topf "beide antworten" einzeln ansehen: falscher
  Zeitpunkt, falscher Arm oder tatsächlich andere Zahl im Volltext.

Reproduktion: `../../.venv/bin/python zwischenstand_20261121.py`
(schreibt `zwischenstand_20261121.json`).
