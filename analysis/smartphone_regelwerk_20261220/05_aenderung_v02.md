# Regelwerk 0.2: was nach dem ersten Schattenlauf geändert wird (2026-12-20)

Geschrieben vor der Änderung am Code. Version 0.1 ist in `lauf_v01/`
festgehalten und bleibt so stehen.

## Befund zu Version 0.1

- Prüfsatz (20 Studien): 16 richtig, 1 zurückhaltend, 3 übersehen. Das Ziel
  "keine falsche Aufnahme" ist dort erfüllt. Drei Studien mit Korrelation
  stehen aber ohne Warnung unter `kein_kandidat`.
- Die übrigen 59 Studien habe ich danach von Hand gelesen
  (`handurteile_rest.csv`). Das Lesen geschah vor dem Blick auf die
  Einzelurteile, das Aufschreiben danach. Es ist also kein blinder Test.
- Dort fand sich ein zu sicheres Urteil: PMC12373386 nennt einen
  "estimated r".

## Änderungen

1. **Kein stilles Übersehen.** `kein_kandidat` gilt nur noch, wenn weder eine
   Tabelle noch ein Satz auf eine Korrelation des Paares hindeutet. Sonst
   lautet das Urteil `unsicher` mit der Stelle.
2. **Geschätzte Werte** ("estimated r") führen zu `unsicher`.

Die Regeln, die einen Wert als eindeutig annehmen, werden nicht gelockert.

## Was das für die Aussagekraft heißt

Der Prüfsatz ist mit dieser Änderung verbraucht. Zahlen für Version 0.2 zeigen
nur, dass die Regeln zu den gelesenen Texten passen. Sie sagen nicht, wie gut
sie auf neuen Texten arbeiten. Dafür braucht es neue Volltexte.
