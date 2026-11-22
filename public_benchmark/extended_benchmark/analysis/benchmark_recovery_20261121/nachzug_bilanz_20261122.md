# Bilanz nach dem Nachzug der 38 Ausfälle

Stand: 2026-11-22T15:40:02 · Lauf `glm_volltext699_v2_20261121` · Quelle: `nachzug_bilanz_20261122.json` (dieses Skript erzeugt beide Dateien).

## 0. Prüfpunkte

| Prüfpunkt | Wert |
|---|---|
| Veroeffentlichte Bilanz nachgerechnet | **True** |
| E2E vorher (Kontrolle 0,7574) | 0.7574 |
| Conditional vorher (Kontrolle 0,7862) | 0.7862 |
| Bewertbare Goldzellen | 2773 |
| Veränderte Records | 19 (alle aus den 38) |
| Zeilen in `predictions.jsonl` | 737 |

Zusammengeführt wurde mit genau einer Regel: **je `record_id` die letzte Zeile mit Zellen, sonst die erste Zeile**. Gold, Toleranz, Schlüsselbildung und Matching sind unverändert; das Skript bricht ab, wenn sich ein Record außerhalb der 38 Ausfälle ändert.

## 1. Alle 699 Records

| Umfang | Stand | TP | FP | FN | P | R | F1 | Records bewertet |
|---|---|---:|---:|---:|---|---|---|---:|
| End-to-End | vorher | 1989 | 490 | 784 | 0.8023 | 0.7173 | **0.7574** | 668 |
| End-to-End | nachher | 2027 | 511 | 746 | 0.7987 | 0.7310 | **0.7633** | 668 |
| Conditional | vorher | 1989 | 490 | 592 | 0.8023 | 0.7706 | **0.7862** | 613 |
| Conditional | nachher | 2027 | 511 | 630 | 0.7987 | 0.7629 | **0.7804** | 631 |

Differenz End-to-End: **+0.0059** (TP +38, FP +21, FN -38).

Differenz Conditional: **-0.0058** (TP +38, FP +21, FN +38). Die Grundgesamtheit wächst von 613 auf 631 Records, weil Records mit neuen Zellen neu in die conditional-Menge kommen. Conditional ist deshalb nicht mit dem Vorher-Wert allein vergleichbar; die belastbare Zahl für den Gesamtvergleich ist End-to-End.

Gegenprobe auf der **unveränderten Grundgesamtheit** von 613 Records, die schon vorher Zellen hatten: conditional liegt vorher wie nachher bei 0.7862 → **0.7862**. Der Rückgang oben ist damit kein Qualitätsverlust der bisher beantworteten Records, sondern Folge der Zusammensetzung: die 18 neu beantworteten Records treffen mit 0.6441 genau, gegenüber 0.8023 im Hauptlauf.

## 2. Nur die 38 Ausfall-Records

| Umfang | Stand | TP | FP | FN | P | R | F1 |
|---|---|---:|---:|---:|---|---|---|
| End-to-End | vorher | 0 | 0 | 156 | n. d. | 0.0000 | **n. d.** |
| End-to-End | nachher | 38 | 21 | 118 | 0.6441 | 0.2436 | **0.3535** |
| Conditional | vorher | 0 | 0 | 0 | n. d. | n. d. | **n. d.** |
| Conditional | nachher | 38 | 21 | 38 | 0.6441 | 0.5000 | **0.5630** |

## 3. Was der Nachzug geliefert hat

| Größe | Wert |
|---|---:|
| Nachzug-Zeilen | 38 |
| davon mit Zellen | **19 von 38** |
| weiter ohne Zellen | 19 |
| Zellen insgesamt | 60 |
| davon als TP gewertet | 38 |
| davon als FP gewertet | 21 |
| davon neu ohne bewertbares Gold | 1 |
| Fehlerklassen | {'ok': 19, 'length_ohne_ergebnis': 9, 'json_kaputt': 10} |
| Antwortpfad | {'standard': 21, 'repair': 17} |
| Ausgabe-Tokens | 230,682 (6070.6 je Record) |
| Modellzeit gesamt | 4327.3 s |

Der Nachzug lief mit demselben Prompt-Version-Label und derselben Record-Datei, aber mit einem Antwortfenster von 8000 Tokens statt 32.000 und dem gedeckelten Reparaturaufruf. Die Textfensterung blieb bei 70.000 Zeichen, weil sie im vollen Lauf nie bindend war (längstes Dokument 68.372 Zeichen); die Ausfälle waren Antwortschleifen, keine Textabschneidungen.

Weiter ohne Zellen: `yun2024:130`, `yun2024:159`, `yun2024:209`, `yun2024:213`, `yun2024:304`, `yun2024:525`, `yun2024:556`, `yun2024:557`, `yun2024:558`, `yun2024:582`, `yun2024:624`, `yun2024:63`, `yun2024:65`, `yun2024:66`, `yun2024:662`, `yun2024:670`, `yun2024:671`, `yun2024:672`, `yun2024:674`

## 4. Lesart und Grenzen

- Die 38 Records waren zuvor vollständig FN. Jede jetzt gelieferte Zelle kann nur TP oder FP werden; FN kann nicht steigen. Genau das zeigen die Differenzen oben.
- Conditional wächst um die neu beantworteten Records. Ein Vergleich der conditional-Zahl vorher/nachher mischt zwei Grundgesamtheiten; für Aussagen über den Lauf gilt End-to-End.
- Der Nachzug hat ein anderes Antwortbudget als der Hauptlauf. Er zeigt, dass diese Records überhaupt extrahierbar sind, ist aber kein Beleg, dass der Hauptlauf mit 32.000 Tokens dasselbe geliefert hätte.
- Weiterhin offen: die 164 Goldwerte, die in keinem Dokument stehen (Recall-Obergrenze 0,9409), und die 32 Records mit gültiger, aber leerer Antwort.
