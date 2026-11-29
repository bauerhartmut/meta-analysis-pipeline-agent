# Phase D2: geometrischer Visitor-Prototyp (deaktiviert)

Kein Goldzugriff, kein Netz, kein Modellaufruf. Baseline ist der
bestehende Layouttext-Pfad, unveraendert.

## Study-Bloecke in S004

| Seite | Tabelle | Bloecke | Study-Labels | y |
|---:|---|---:|---|---|
| 7 | Table 2 | 3 | Study 1, Study 2, Study 3 | 482.9, 377.9, 203.9 |
| 11 | Table 3 | 3 | Study 1, Study 2, Study 3 | 478.3, 373.3, 199.3 |

## Baseline gegen Prototyp

| Studie | Zellen | belegt | Arm (Basis) | Arm (Geo) | offen+G | offen-G |
|---|---:|---:|---:|---:|---:|---:|
| S001 | 0 | 0 | 0 | 0 | 0 | 0 |
| S002 | 0 | 0 | 0 | 0 | 0 | 0 |
| S004 | 120 | 120 | 3 | 0 | 120 | 0 |

## Abstentionsgruende des Prototyps

- **S004**: arm: 120

## Beispiele

**S004**

- `Transportation` | (offen) | x = 174.8 (Slot 182.0) | 3.49 | 0.62 | arm Human kommt in Study 1 6x vor
- `Transportation` | (offen) | x = 230.3 (Slot 237.5) | 3.47 | 0.66 | arm AI kommt in Study 1 6x vor
- `Transportation` | (offen) | x = 389.4 (Slot 396.6) | 3.54 | 0.63 | arm Human kommt in Study 1 6x vor
- `Transportation` | (offen) | x = 444.8 (Slot 452.0) | 3.41 | 0.65 | arm AI kommt in Study 1 6x vor

## Grenze

Der Study-Block ist belegt (eigene Zeile, y-Position). Die
Faktorenebene ueber Human/AI ist im Visitor teilweise verschmolzen
(`Message Source Message Label` als ein Stueck) und wird deshalb
nicht aufgeloest. Wo derselbe Arm im selben Block mehrfach
vorkommt, bleibt die Zelle offen - mit Grund.
