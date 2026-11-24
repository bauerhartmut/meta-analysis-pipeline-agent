# Phase 2 – 08 Regression und Fehleranalyse

Scorer unveraendert (Feld+Arm, TOL 1e-6, identische Records). Originale unveraendert (Hashes in 09).

## Entfernte Zellen (46)

- Gesamt 46: 36x mean bei binary, 10x events bei continuous. Dev 20, disjunkt 26.
- Alle 46 ohne Gold im gleichen Feld (`07_removed_cells_analysis.csv`, 0x `gold_im_feld=ja`).
- Dev: 20 gestrichen, Scorer-FP -18, Rest 2 auf goldlosen Records (`zellen_ohne_gold` 7 auf 5). Disjunkt: 26 gestrichen, FP -26.
- TP-Verlust: 0 Dev, 0 disjunkt (Diff je 0). FN unveraendert (385 Dev, 361 disjunkt auf Teil6-Basis mit 320 Records).

## Verbleibende FP

- Dev: 243 FP uebrig (261-18). Disjunkt (Scorer-Basis): 224 uebrig (250-26).
- Von 76 Feld-nicht-gefragt-FP erfasst die Regel 18 (kein group_size), 58 bleiben. Kein neuer Fehler entstanden (FP-Diff negativ, FN-Diff 0).

## Unklare Faelle

- Outcome-Zuordnung: keine unklaren (alle Records binary/continuous). Mehrdeutige/ueberlappende Outcomes oder indirekter Kontext: in den 46 kein Fall mit Gold im Feld, daher kein manueller Eingriff noetig.
- Risiko: 6 Gold-Ausnahmen (`455-460` continuous mit events-Gold). Wuerde das Modell dort korrekt events liefern, wuerde der Filter sie streichen. In Dev/disjunkt nicht aufgetreten (0 TP-Verlust), aber Implementierung braucht Ausnahmeregel oder Monitoring.
- FP-Basis: Hauptteil 261 vs Teil6 268 (7 goldlose Zellen). Phase 2 nutzt Hauptteil-Scorer (261 auf 243). Teil6-Reproduktion separat: 268 auf 248 (-20 gestrichen, -20 FP im manuellen Zaehlmodus). Richtung identisch, Hoehe haengt von goldlosen Zellen ab.
