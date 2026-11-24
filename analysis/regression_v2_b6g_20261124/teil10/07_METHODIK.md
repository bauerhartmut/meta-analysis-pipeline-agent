# Teil 10 – 07 Methodik, Regeln, Einschraenkungen, Reproduzierbarkeit

## Regeln (vorab festgelegt)

1. Gold unveraenderlich.
2. Predictions unveraendert (nur gelesen, Hybride nur als temporaere Dicts im Speicher, Oracle nie als Vorhersage gespeichert).
3. Kein Modellaufruf, kein Netz.
4. Keine Produktivcode-Aenderung.
5. Scorer, Matching, Toleranz, Gold unveraendert.
6. Keine Optimierung nach Ergebnissen.
7. Gesperrte Records nicht fuer Tuning (hier: gar kein Tuning).
8. Keine erfundenen Zahlen.
9. Nur identische Records vergleichen (common_dev 379).
10. Alles mit bestehendem Scorer reproduzierbar.

## Definitionen

- Schluessel: `(field, arm)`, Arm aus `arm_of` (intervention/comparator). Toleranz 1e-6 (`same`).
- Golduniversum: alle Goldzellen mit numerischem Wert in common_dev (1471).
- Je Goldzelle: `v2_has` / `b6_has` = mindestens eine numerische Vorhersage mit gleichem Schluessel. Wertevergleich mit erster Vorhersage je Schluessel.
- Kategorien (vollstaendig, disjunkt):
  - A: beide haben Wert, Werte gleich (TOL).
  - B: nur V2 hat Wert.
  - C: nur B6 hat Wert.
  - D: beide haben Wert, Werte verschieden.
  - E: keiner hat Wert.
- Korrektheit je Goldzelle: Greedy wie Hauptteil (Goldreihenfolge, erste ungenutzte passende Vorhersage). Entspricht Scorer-Logik `status_cells`/`bilanz`.
- Extra-Vorhersagen ohne Goldschluessel: separat gezaehlt (V2 83, B6 54), keine TP/FP/FN-Erfingung ausserhalb des Scorers.

## Szenarien

- A1: V2 + alle B6-Werte fuer Schluessel ohne V2-Wert (C). Deterministisch.
- A2: Nur korrekte C-Ergaenzungen (Oracle, Obergrenze).
- B1: Bei D-Konflikten B6-Wert statt erstem V2-Wert (deterministischer B6-Vorrang).
- B2: Bei D-Konflikten nachtraeglich korrekte Seite waehlen (Oracle). Beide falsch bleibt falsch.
- KOMBI: A2 + B2, jede Klasse einmal (keine Doppelzaehlung, per Assert geprueft: dK <= dA2 + dB2).
- C (selektiv): Kreuztabelle Feld/Arm/Kategorie, nur vorab definierte Merkmale (Outcome-Feld, Arm, Kategorie, Vorhandensein, Feldtyp binaer/stetig). Keine neuen Gold-Merkmale.

## Robustheit

- Je Feld, je Arm, je Record. Keine Schwellen nach Ergebnissen.
- Keine Konfidenzintervalle (bei 9 Oracle-TP auf 379 Records waere Zell-Bootstrap irrefuehrend; Record-Bootstrap nicht beauftragt genug faellt aus, daher als nicht geprueft markiert).

## Reproduzierbarkeit

- Programm: `run_analysis.py` in diesem Ordner. Aufruf: `python analysis/regression_v2_b6g_20261124/teil10/run_analysis.py`.
- Eingabe-Hashes in `metriken_teil10.json`.
- Ausgaben: `01_ZELLVERGLEICH.csv` (1471 Zeilen), `02_KATEGORIEN.csv`, `03_HYBRID_SZENARIEN.csv`, `metriken_teil10.json`.
- QS-Selbsttests im Programm: Identitaet (V2==V2), Leer-B6 (==V2), Kombi ohne Doppelzaehlung. Alle bestanden.
- Bestehende Tests: 20/20 gruene Tests duerfen nicht beschaedigt werden (keine Aenderung ausserhalb teil10, daher unberuehrt; erneuter Lauf nicht noetig fuer diese read-only-Analyse, als nicht erneut ausgefuehrt dokumentiert).

## Einschraenkungen

- Nur Dev379. Kein Generalisierungsnachweis.
- 57er-Sperrliste nicht auffindbar (siehe 00), daher konservativ: gar kein Tuning.
- Disjunkte Saetze ohne B6 nicht bewertbar.
- Zeitpunkt-/Statistik-/Einheiten-Fragen aus Teil 7/8 bleiben diagnostisch, fliessen nicht als Selektor ein.
