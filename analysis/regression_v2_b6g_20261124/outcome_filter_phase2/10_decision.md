# Phase 2 – 10 Entscheidung: CONDITIONAL GO

## Pruefung gegen GO-Kriterien

- Befund reproduziert: ja (Dev -18 FP / 0 TP, disjunkt -26 FP / 0 TP, F1 jeweils hoch).
- Dev-F1 steigt: ja (0,770759 auf 0,775714).
- Disjunkt-F1 steigt: ja (Scorer-Basis 0,754914 auf 0,76287; Teil6-Basis 0,7442 auf 0,7519).
- TP erhalten: ja (1086 Dev, 941 disjunkt).
- Keine unklaren automatisch entfernt: ja in den Daten (alle Outcomes klar, 0 Streichungen mit Gold im Feld). Aber 6 Gold-Ausnahmen bekannt.
- Deterministisch: ja (zwei identische Laeufe).
- Originale unveraendert: ja.
- Nachvollziehbar: ja (46/46 protokolliert).

## Warum nur CONDITIONAL GO

Die 6 Gold-Verletzungen (`yun2024:455-460` continuous mit events-Gold) zeigen, dass die Regel ohne Ausnahmeregel einen kuenftigen korrekten Events-Wert in stetigen Records streichen wuerde. In Dev/disjunkt kein Schaden, aber Uebertragung nicht ohne Schutz.

## Freigabe

CONDITIONAL GO ausschliesslich fuer einen separaten Implementierungsauftrag mit: Ausnahmeregel/Monitoring fuer events-bei-continuous, Regressionstor (TP-Verlust = Stopp), getrennte Dev/disjunkt-Messung mit Hauptteil-Basis (261, nicht 268). Keine direkte Pipeline-Integration.
