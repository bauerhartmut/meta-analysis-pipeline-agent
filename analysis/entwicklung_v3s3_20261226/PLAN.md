# Dritte Fassung von Version 3 mit Skill: nummerierte Spalten und unbelegte Zuordnungen

Festgelegt am 2026-12-26 vor der ersten Codezeile. Anlass: Im [zweiten Testlauf](../validierung_rohdaten2_20261222/ERGEBNIS.md) nannte das Modell in 21 von 25 fehlenden Fällen die richtige Zelle, der Code las sie nicht. Ein falscher Wert kam trotz des Vermerks `unbelegt` durch.

Geändert werden nur `aufbau.py`, `zuordnung.py` und `lader.py` in `v3s/`. Version 2, Version 3, `dokument.py`, Anweisung und Skilltext bleiben gleich, alles bleibt ausgeschaltet. **Kein Modellaufruf.** Verglichen wird mit der eingefrorenen Fassung `d973047`.
Was Version 3 schon liest, wird durch die Änderungen 1 bis 7 nie anders gelesen.

## Ursachen und Änderungen

1. **Zeilennummer an der falschen Stelle gesucht** (9 Fälle: PMC12510578, PMC6372146, PMC5985772, PMC8130914, PMC11142518, PMC12950182, PMC6561589, PMC4564203, PMC5010181). Der Code sieht die Zwischenüberschrift oder eine leere erste Zeile vor jedem Namen und liest deren Nummer.
   Neu: Name und Nummer nur aus den Zellen der Zeile selbst. Zeilen- und Spaltennummern müssen in derselben Richtung steigen.
2. **Bloße Nummern als weitere Beschriftung** (PMC6797200, PMC10032508, PMC11759370, PMC12121734, auch PMC6372146). Neu: ohne sie lesen, aber nur gelten lassen, wenn jede Nummer die gedruckte Nummer der Zeile oder Spalte der gefundenen Zelle ist. Sonst offen.
3. **Doppelte Spaltennummer** (PMC6405105): nur diese Nummer bleibt unbenannt, nicht die ganze Tabelle.
4. **Treppe mit einer Spalte weniger als Zeilen** (PMC10642791): nur bei exakter, lückenloser Form.
5. **Diagonale mit Sternen, `1 ***`** (PMC10302255): zählt als Diagonale.
6. **Koeffizient mit Intervall, `.38 [.30, .46]`** (PMC13127970, PMC8062030): gelesen nur, wenn der Koeffizient im Intervall liegt.
7. **Nachkommastellen** (PMC13869184): Mittelwerte und Streuungen zählen nicht mit.
8. **Fehlalarm „andere Beschriftung passt besser“** (PMC12798192, PMC5549932): zuletzt. Lockert eine Sicherung und wird verworfen, sobald ein echter falscher Griff mehr durchkommt.
9. **Unbelegte Zuordnung:** Hat die Beschriftung kein Wort mit der Frage gemeinsam **und** steht von einer gefragten Variable kein einziges tragendes Wort irgendwo in der Arbeit (Text, Titel, Tabellen, auch nicht über ein erklärtes Kürzel), wird der Wert `offen`.
   Mitgeprüft, aber nur beschrieben: die schärfere Form „weniger als die Hälfte der Wörter“.

Passt eine Regel nur auf eine einzelne Tabelle, bleibt der Fall offen.

## Prüfung und Abbruchregel

- **Alle gespeicherten Antworten** (alle drei Sätze), alt gegen neu: **kein neuer falscher Wert, kein verlorener richtiger.** Sonst wird die Regel verworfen oder enger gefasst.
- **Alle Paare der Matrizen, die Rohdaten bestätigt haben**, aus beiden Testsätzen: Jede Abweichung wird am Original angesehen.
- **Breite Prüfung:** Tabellen, die erst jetzt lesbar sind, gegen den unabhängigen Leser.
- **Absichtlich falsche Griffe** in beiden Testsätzen: nicht mehr durchgelassene als vorher, außer in vorher unlesbaren Tabellen.
- **Fremde Fragen** (zu Änderung 9): In jeder richtig gelesenen Antwort wird eine Variable durch eine aus einer anderen Arbeit ersetzt. Gezählt wird, wie viele vorher und nachher gestoppt werden.
- Tests nur mit erfundenen Tabellen, auch für Fälle, in denen der Code schweigen muss.

**Unberührt bleiben** die 18 Fälle, die v3s noch nie gesehen hat (sie werden aus allen Prüfungen ausgeschlossen), und `validierung_v3_20261221`.

Alle Zahlen daraus sind Entwicklungszahlen. Ob das 5-%-Ziel erreicht ist, zeigt nur ein neuer Satz.
