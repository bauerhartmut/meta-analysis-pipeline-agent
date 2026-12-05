# Anleitung zur Blindpruefung

## Reihenfolge

1. `paket.md` lesen, Fall fuer Fall. Nur diese Datei und die Publikation.
2. `bogen.csv` ausfuellen: `vollstaendig` (ja/nein), `korrekt` (ja/nein/teilweise),
   `statistiktyp_eindeutig` (ja/nein), `begruendung` (ein bis drei Saetze),
   `korrekturwert` nur wenn `korrekt` = nein.
3. Erst danach die Auswertung starten. Es gibt hier kein `versiegelt/`:
   Vorhersagen und Registry bleiben ausserhalb dieses Ordners und werden
   erst nach dem Ausfuellen zusammengefuehrt.

## Was bewusst fehlt

- **Modellvorhersagen.** Die Beurteilung darf nicht wissen, was das Modell
  geliefert hat, sonst wird Gold gegen Modell statt gegen Publikation geprueft.
- **Registry-Werte.** Sie sind eine zweite Quelle, kein Beleg. Wer sie vorher
  sieht, adjudiziert den Konflikt zwischen Quelle A und B, nicht das Gold.

## Nicht vorher oeffnen

`adjudikation_belege.json` (enthaelt Registry-Werte),
`phase3_zweitpruefung.csv` (enthaelt frueheres Urteil),
`runs/*/predictions.jsonl` (Modellausgaben).

## Warum das zaehlt

Ohne diese Pruefung ist nicht entscheidbar, ob die 66 FP und 94 FN bei
`mean`/`standard_deviation` Modellfehler oder Goldfehler sind. Jede
Verbesserung vorher optimiert gegen eine unbekannte Zielgroesse.

