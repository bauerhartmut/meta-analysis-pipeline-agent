# Protokolländerung v2

- Datum der Änderung: 2026-12-20
- Betrifft: Lauf `20261219_231601`, Smartphone-Abhängigkeit und Schlafqualität
- **Keine prospektive Registrierung.** Die Änderung entstand, nachdem alle
  bisherigen Ergebnisse bekannt waren (r = 0,364, k = 12) und nach einem
  externen Review. Sie darf nirgends als Vorabregistrierung bezeichnet werden.
- Das ursprüngliche Protokoll (`berichte/00_protokoll.md` im Lauf) und das
  Audit-Protokoll (`analysis/smartphone_audit_20261220/00_protokoll.md`)
  bleiben unverändert.

## Änderungen

| Nr. | Bisher | Neu | Begründung |
|---|---|---|---|
| A1 | Rückzüge nicht geprüft | Status jeder Studie aus dem Artikelkopf und aus PubMed, mit Quelle und Zeitpunkt | S03 war zurückgezogen und im Pool |
| A2 | Population nur im Suchstring | Nur Studierende an Hochschulen, Einstufung je Studie | 10 Schüler- oder Jugendstudien galten als eingeschlossen |
| A3 | Pearson und Spearman gemeinsam | getrennt; Pearson primär; ungenannt heißt unsicher | verschiedene Effektmaße |
| A4 | n aus dem Zitat | n der Korrelation oder der ausgewerteten Stichprobe, nie der angesprochenen | S11: 719 statt 527 |
| A5 | Überschneidung nicht geprüft | Paare mit gleichen Autoren, Ort oder Zeitraum werden gemeldet | gleiche Teilnehmer dürfen nicht doppelt zählen |
| A6 | Zuordnung über das Zitat | Zeile und Spalte der Tabelle oder ein Satz mit beiden Größen; nur Gesamtwerte | Zitatprüfung belegt keine Zuordnung |
| A7 | höchstens 30 Studien gelesen | alle vorhandenen Volltexte | Auswahlfehler |

## Regeln

Jede Regel liefert ein Urteil, eine Fundstelle und einen Grund. Ohne klaren
Nachweis lautet das Urteil `unsicher`.

1. **Status.** Nur Vermerke über den Artikel selbst zählen, nicht solche im
   Literaturverzeichnis. Rückzug: Ausschluss. Expression of Concern und
   Korrektur: unsicher, bis ein Mensch den Hinweis gelesen hat.
2. **Population.** `studierende` gilt. `schueler`, `jugendliche`,
   `erwachsene`, `andere`: Ausschluss. `gemischt` und `unklar`: unsicher.
3. **Korrelation.** Problemnutzung (Skalen-Gesamtwert) mit Schlafqualität
   (Skalen-Gesamtwert). Komponenten, Nutzungsdauer und Internetabhängigkeit
   zählen nicht. Mehrere verschiedene Werte: unsicher.
4. **Korrelationsart.** Pearson, Spearman oder unklar.
5. **Fallzahl.** Reihenfolge: N an der Tabelle, dann ausgewertete Stichprobe.
   Widerspruch: unsicher.
6. **Überschneidung.** Nur Meldung, nie automatischer Ausschluss.
7. **Skalengrenzen.** Mittelwerte außerhalb der Skala werden gemeldet.

## Schattenbetrieb

Das Regelwerk schreibt nur in eigene Ausgabedateien. Es ist an keiner Stelle
in den Ablauf eingebunden, ändert keine Lauf-Datenbank und gibt nichts frei.
Prüfsummen des Originallaufs werden vor und nach jedem Schritt verglichen.

## Testplan (vor dem Code festgelegt)

- **Entwicklungssatz:** die 30 im Audit geprüften Studien. Trefferquoten
  darauf sind kein unabhängiger Nachweis.
- **Prüfsatz:** 20 der übrigen 79 Volltexte, gezogen mit
  `random.Random(20261220).sample(sorted(...), 20)`. Population, Status,
  Korrelation, Art und n werden von Hand aus dem Text bestimmt und committet,
  **bevor** das Regelwerk auf diesen 79 Texten läuft.
- **Vollständige Handprüfung** aller Studien, die das Regelwerk neu
  vorschlägt, unabhängig vom Prüfsatz.
- **Zielwerte auf dem Prüfsatz:** kein falscher Einschluss und kein falscher
  Wert bei eindeutigem Urteil. `unsicher` ist kein Fehler, wird aber gezählt.
  Falsche Ausschlüsse werden einzeln genannt.
- Werden die Regeln nach dem ersten Lauf auf dem Prüfsatz geändert, gilt er
  als verbraucht, und das steht im Bericht.
