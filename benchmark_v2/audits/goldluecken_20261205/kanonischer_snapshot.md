# Kanonischer Snapshot `2026-12-05_2134`

Festlegung: dieser Snapshot ist der **kanonische Stand** des Laufs
`bm_v2_20261205_glm`. Alle veroeffentlichten Kennzahlen beziehen sich auf ihn.
Weitere Zeilen in `runs/<run>/predictions.jsonl` sind kein veroeffentlichter
Stand; ein spaeterer Stand braucht eine eigene Snapshot-ID.

## Rekonstruiert, nicht zeitlich belegt

Der Stand war nicht als Datei gespeichert. Er ist aus einem **eindeutigen
Praefix** rekonstruiert: genau eine Zeilenzahl (153 von 199) reproduziert die
gespeicherten Zaehler exakt. Belegt ist damit der **Datenstand**, nicht der
Entstehungszeitpunkt. Die Uhrzeit 21:34 stammt aus der Metainformation von
`metrics.json` und ist eine Stuetze, kein Beweis.

Fuer eine Praesentation ist deshalb zu schreiben: „rekonstruierter Snapshot,
Zeitangabe aus Dateimetadaten gestuetzt“ — nicht „Snapshot vom 21:34“.

## Was belastbar ist

| Pruefung | Ergebnis |
| --- | --- |
| Eindeutigkeit des Praefixes | 1 Kandidat von 199 |
| Wiederherstellung, Zaehler je Feld | 8/8 identisch |
| SHA-256 der Snapshot-Dateien | 7/7 OK |
| Byte-Gleichheit Git-Blob zu Arbeitsdatei | 7/7 OK |
| Record-Buchhaltung, Integritaet | 11/11 PASS |
| Ungeklaerte Records | 0 |

## Vollstaendige Record-Aufteilung (209)

| Status | Records |
| --- | ---: |
| Vorhersage vorhanden | 95 |
| Ausdrueckliche Abstention | 9 |
| Verarbeitungsfehler | 49 |
| Nicht begonnen | 56 |
| Regelkonform gefiltert | 0 |
| Ungeklaert | 0 |
| **Summe** | **209** |

Von den 114 Records ohne Vorhersage sind nur **9** eine ausdrueckliche
Abstentionsentscheidung. Die uebrigen 105 sind 49 technische Ausfaelle und 56
gar nicht begonnene Aufrufe. Technische Robustheit und Extraktionsqualitaet
sind damit zwei getrennte Groessen.

## Vier Dimensionen, getrennt berichtet

| Dimension | Wert | Zaehler |
| --- | ---: | --- |
| Operational Coverage | 0.569 | 119 / 209 technisch verarbeitet |
| Extraction Coverage | 0.526 | 426 / 810 Goldzellen mit Vorhersage |
| Selective Precision | 0.8005 | 341 TP / 426 Vorhersagen |
| End-to-End Success | 0.455 | 95 / 209 Records mit verwertbarem Ergebnis |
| Erfolg unter den verarbeiteten | 0.798 | 95 / 119 |

Details und Split-Werte in `leistungsdimensionen.md`.

## Verzerrung ueber die Splits

| Split | Records | predicted | abstention | gateway | unparseable | not_started |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 90 | 32 | 5 | 20 | 14 | 19 |
| dev | 63 | 22 | 0 | 8 | 1 | 32 |
| test | 56 | 41 | 4 | 6 | 0 | 5 |

32 der 56 nicht begonnenen Records liegen in `dev`, das nur 30 % des Bestands
ausmacht. Keine Split-Kennzahl ist deshalb als Schaetzung fuer den Gesamtbestand
lesbar. `status.md` nennt 33 statt 32 fuer `dev`; die maschinelle Zaehlung ist
belegt, die Differenz von eins bleibt offen.

## Was dieser Stand nicht sagt

- Nichts ueber Modellqualitaet gegen adjudizierte Wahrheit. Selective Precision
  ist eine Trefferquote gegen das vorhandene Gold.
- Nichts ueber die Ursachen der 66 FP und 94 FN bei `mean` und `standard_deviation`
  (40 FP / 62 FN bzw. 26 FP / 32 FN); dafuer
  braucht es die Klassifikation nach `fehlerursachen_protokoll.md`.
- Nichts ueber den Test-Split als Leistungsmass; er ist nur enthalten, weil der
  Lauf `split=all` war.

## Naechster Meilenstein

Unabhaengige Pruefung, in dieser Reihenfolge: 38 Auditfaelle blind, 20
Kontrollfaelle blind, danach Fehlerursachen. Keine Modelllaeufe, keine
Prompt-Aenderung, keine Gold-Aenderung bis dahin.

## Keine Hochrechnung aus der Audit-Auswahl

Die 38 Auditfaelle sind gezielte Typkonflikte, keine Zufallsstichprobe der 209
Records. Aussagen wie „X von 38 Faellen fehlerhaft, also Y Prozent des Goldes“
sind damit unzulaessig. Zulaessig ist nur: „in dieser gezielten Auswahl sind X
von 38 Faellen so und so beurteilt“. Repraesentative Aussagen ueber den
Goldstandard brauchen eine gezogene Stichprobe mit vorab festgelegtem Rahmen,
Seed und Umfang.
