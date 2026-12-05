# Integritaet der Validierungsstichprobe

Lauf `bm_v2_20261205_glm`, Stichprobe `validierung_20.csv` (20 Zeilen).

| Pruefung | Ergebnis | Beleg |
| --- | --- | --- |
| Reproduzierbarkeit (Seed 20261205) | PASS | Rahmen 115, gezogen 20, Ueberschneidung 20/20 |
| Kein Test-Split | PASS | Testfaelle: 0 |
| Keine Ueberschneidung mit den 40 Audit-Zeilen | PASS | Treffer: 0 |
| Goldwerte verborgen | PASS | Wertspalte: nein, gefundene Zahlen: 0 |
| Unveraendert seit Commit | PASS | Commit: 7419221 Phase 4: Coverage, Stichprobenintegritaet, Abstention, Arbeitsbaum: sauber |

Alle Pruefungen laufen gegen die committete Datei und den Lauf, nicht gegen
eine Kopie im Speicher. Ein FAIL heisst: die Stichprobe ist nicht mehr die
vorab festgelegte, und jede Auswertung darauf waere nicht reproduzierbar.

