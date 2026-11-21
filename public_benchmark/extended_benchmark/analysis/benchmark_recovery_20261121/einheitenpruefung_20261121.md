# Feste Einheitenprüfung: Messung über alle 699 Records

Stand: 21.11.2026 · Grundlage: Hybrid-Lauf (`glm_auswertung_20261117` + P5 auf den 103 ausgewählten Records) · Skript: `einheitenpruefung_20261121.py` · Rohdaten: `einheitenpruefung_20261121.json`

## Antwort

**17 der 40 Einheiten-/Skalierungs-FP stellt eine feste Prüfung richtig — und sie kostet dabei keine einzige richtige Zelle.** Null Zellen, die vorher richtig waren, werden falsch. Die Wirkung auf F1 beträgt +0,0064 (End-to-End 0,7661 → 0,7725).

Diese 17 sind allerdings nur 4 % der 471 FP und 3 % des Abstands zu F1 0,95. Der Befund ist ein sauberer, risikofreier Gewinn, kein Hebel.

## Die 40 Fälle sind zwei verschiedene Klassen

| Klasse | Zellen | Records | über feste Regel erreichbar |
|---|---:|---|---|
| Ereigniszahl als Anteil/Prozent ausgegeben | 31 | 15 | ja, wenn Gruppengröße vorliegt |
| Mittelwert/Streuung um Faktor 100 skaliert | 9 | 3 (`244`, `246`, `150`) | **nein** |

Die neun Mittelwert-Zellen (`82,0` statt `0,82`, `74,0` statt `0,74`) beruhen auf g/l gegen mg/dl. Der Record trägt **kein Einheitenfeld** — `context` enthält nur Intervention, Comparator, Outcome und Outcome-Typ. Der Outcome-Text nennt keine Einheit, das Dokument führt mehrere. Ohne Ziel-Einheit im Record ist die Umrechnungsrichtung nicht entscheidbar; eine feste Regel müsste raten. Diese neun bleiben ausdrücklich ungelöst.

## Die Regel

Nur Felder `*_events`, nur wenn der ausgegebene Wert **keine ganze Zahl** ist:

- `0 < v ≤ 1` → Anteil: `k = floor(v · n + 0,5)`
- `1 < v ≤ 100` → Prozent: `k = floor(v/100 · n + 0,5)`

`n` ist die vorhergesagte Gruppengröße desselben Arms im selben Record. Übernommen wird nur, wenn `n` ganzzahlig ist, das Produkt zur Stellenzahl passt (`|roh − k| ≤ 0,05·n` bzw. `0,0005·n`) und `0 ≤ k ≤ n` gilt.

Zwei Eigenschaften machen die Regel sicher:

1. **Ganzzahlige Zählungen werden nie angefasst.** Eine korrekte Ereigniszahl kann die Regel daher nicht verändern — das ist der Grund für die Null in der Spalte „gebrochen".
2. **Kaufmännische Rundung.** `round()` zieht halbe Werte zur geraden Zahl: `0,1 × 6885 = 688,5` ergäbe 688, der Bericht nennt 689. Mit Aufrunden wird dieser Fall richtig.

## Bilanz über alle 699 Records

| Größe | Wert |
|---|---:|
| Ereigniszellen insgesamt | 298 |
| davon ganzzahlig, unberührt | 265 |
| davon nicht ganzzahlig | 33 |
| ohne Gruppengröße, nicht prüfbar | 7 |
| **Korrekturen** | **26** |
| davon FP → TP | **17** |
| davon bleibt falsch | 2 |
| davon ohne Goldschlüssel | 1 |
| davon in Records ohne Goldannotation | 6 |
| **richtige Zellen gebrochen** | **0** |

### Die 17 Korrekturen

| Record | Feld | alt | neu | n | Gold |
|---|---|---:|---:|---:|---:|
| `yun2024:153` | intervention_events | 42,5 | 17 | 40 | 17 |
| `yun2024:153` | comparator_events | 17,5 | 7 | 40 | 7 |
| `yun2024:305` | intervention_events | 6,7 | 1 | 15 | 1 |
| `yun2024:305` | comparator_events | 33,3 | 5 | 15 | 5 |
| `yun2024:587` | intervention_events | 12,5 | 44 | 353 | 44 |
| `yun2024:587` | comparator_events | 25,2 | 90 | 357 | 90 |
| `yun2024:588` | intervention_events | 10,5 | 19 | 181 | 19 |
| `yun2024:588` | comparator_events | 25,2 | 90 | 357 | 90 |
| `yun2024:62` | comparator_events | 47,4 | 9 | 19 | 9 |
| `yun2024:63` | comparator_events | 26,3 | 5 | 19 | 5 |
| `yun2024:64` | comparator_events | 21,1 | 4 | 19 | 4 |
| `yun2024:65` | comparator_events | 16,7 | 3 | 18 | 3 |
| `yun2024:66` | comparator_events | 21,1 | 4 | 19 | 4 |
| `yun2024:84` | intervention_events | 2,3 | 178 | 7.726 | 178 |
| `yun2024:84` | comparator_events | 1,8 | 124 | 6.885 | 124 |
| `yun2024:86` | intervention_events | 0,1 | 773 | 7.726 | 773 |
| `yun2024:86` | comparator_events | 0,1 | 689 | 6.885 | 689 |

### Die zwei Fehlschläge

`yun2024:361` (19,4 % → 178, Gold 140; 24,8 % → 229, Gold 169). Die Gruppengröße 919 ist die randomisierte Gesamtzahl, nicht die analysierte Population (19,4 % von 722 = 140). Die Regel vertraut dem vorhergesagten Nenner; ist der falsche Nenner gewählt, hilft keine Einheitenprüfung. Der ganzzahlige Test fängt das nicht, weil das Produkt sauber aufgeht.

### Warum 7 Zellen nicht erreichbar sind

`yun2024:1`, `yun2024:2`, `yun2024:358`, `yun2024:626` haben für den betroffenen Arm **keine vorhergesagte Gruppengröße**. Ohne Nenner ist der Anteil nicht in eine Anzahl umrechenbar.

## Wirkung auf die Bewertung

| Umfang | F1 vorher | F1 nachher | TP | FP |
|---|---:|---:|---:|---:|
| End-to-End | 0,7661 | **0,7725** | 2.014 → 2.031 | 471 → 454 |
| Conditional | 0,7935 | **0,8002** | 2.014 → 2.031 | 471 → 454 |

FN bleibt bei 759 — die Regel repariert Fehlzuordnungen, sie erzeugt keine neuen Treffer.

## Grenzen dieses Befunds

- **Sechs Korrekturen sind unbelegt.** In `yun2024:651`, `:653`, `:654` gibt es keine Goldannotation; die Regel ändert dort sechs Werte, ohne dass jemand prüfen kann, ob das Ergebnis stimmt. Sie ist konsistent (Prozent × Gruppengröße), aber unbewiesen. Wer absolut keine ungeprüften Änderungen will, muss diese Records ausnehmen.
- **Eine Korrektur ohne Goldschlüssel** (`yun2024:154`: 2,5 → 1) betrifft einen Schlüssel, den die Annotation nicht führt.
- **Die Regel ist keine Einheitenprüfung im engeren Sinn.** Sie erkennt das *Muster* „Anteil statt Anzahl" an der Nachkommastelle, nicht eine Einheit im Text. Echte Einheitenumrechnung (g/l ↔ mg/dl, mg ↔ g) bleibt offen, solange der Record keine Einheit trägt.
- **Der Nutzen ist klein.** 17 von 471 FP; der Abstand zu F1 0,95 beträgt 365 FP und 653 FN.

## Empfehlung

Die Regel ist billig, deterministisch und nachweislich ohne Kollateralschaden — sie kann als Nachbearbeitungsschritt übernommen werden. Sie ändert aber nichts an der Lage: Der nächste sinnvolle Schritt bleibt die **Einheit im Record** (Annotation von Ziel-Einheit je Outcome), denn erst damit werden die neun ×100-Fälle und jede künftige Einheitenverwechslung prüfbar. Ohne dieses Feld ist die Regel eine Reparatur am Symptom.
