# Vier Leistungsdimensionen — kanonischer Snapshot

Snapshot `2026-12-05_2134`. Rekonstruiert aus einem eindeutigen Praefix,
zeitlich durch Dateimetadaten gestuetzt — nicht durch einen Zeitstempel im Datensatz.

## Gesamt (209 Records, 810 Goldzellen)

| Dimension | Wert | Zaehler |
| --- | ---: | --- |
| Operational Coverage | 0.569 | 119 / 209 technisch verarbeitet |
| Extraction Coverage | 0.526 | 426 / 810 Goldzellen mit Vorhersage |
| Selective Precision | 0.8005 | 341 TP / 426 Vorhersagen |
| End-to-End Success | 0.455 | 95 / 209 mit verwertbarem Ergebnis |
| Erfolg unter den verarbeiteten | 0.798 | 95 / 119 |

Die vier Zahlen sind nicht austauschbar: Operational Coverage misst das
Gateway, Extraction Coverage die Zellabdeckung, Selective Precision die
Qualitaet des Ausgegebenen, End-to-End den Durchstich bis zum Ergebnis.

## Statusverteilung

| Status | Records |
| --- | ---: |
| `abstention` | 9 |
| `gateway` | 34 |
| `not_started` | 56 |
| `predicted` | 95 |
| `unparseable` | 15 |
| **Summe** | **209** |

## Je Split

| Split | Records | predicted | abstention | gateway | unparseable | not_started | Operational | Extraction (Zellen) | Selective P | End-to-End |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 90 | 32 | 5 | 20 | 14 | 19 | 0.567 | 0.503 | 0.5904 | 0.356 |
| dev | 63 | 22 | 0 | 8 | 1 | 32 | 0.365 | 0.359 | 1.0000 | 0.349 |
| test | 56 | 41 | 4 | 6 | 0 | 5 | 0.804 | 0.750 | 0.8988 | 0.732 |

Die Spalte `not_started` ist ungleich verteilt; jede Split-Kennzahl ist
deshalb nur fuer ihren Split gueltig, nicht als Schaetzung fuer den
Gesamtbestand.

## Nicht enthalten

Keine Modellkennzahl ohne unabhaengige Pruefung: Selective Precision ist
Trefferquote gegen das vorhandene Gold, nicht gegen adjudizierte Wahrheit.

## Abweichung zu `status.md`

`status.md` (Stand 22:00) nennt 33 nie aufgerufene Zeilen in `dev`; die
maschinelle Zaehlung gegen den Snapshot ergibt 32 (train 19, dev 32, test 5,
Summe 56). Die Summe stimmt, die Verteilung nicht. Belegt ist die Zaehlung aus
`records.jsonl` und `predictions.jsonl`; `status.md` ist eine Handnotiz aus einem
anderen Moment. Die Differenz von eins ist offen und wird nicht geglaettet.
