# Phase B: Fehler- und Strategiematrix

Stand 2026-11-29. Grundlage: `daten/schema_diagnose.json` (Lauf Phase 2D),
`daten/phase3_msd_messung.json`, `phase2d_layout_report.md`.

Legende Stand: **behoben** = im Code, mit Test; **teilweise** = Mechanismus da,
Wirkung nicht belegt; **offen** = nicht gebaut.

## Matrix

| Fall | Fehler des Research Agent | Strategie des Coding-Agent | Übertragen? | Stand |
|---|---|---|---|---|
| S001 | 22 Zeilen, Abweichung zum gespeicherten Goldwert | Goldwert ist falsch (Einheitenfehler); gegen den berichteten 0,3834 beträgt die Abweichung 1,0 % | Kennzahl getrennt ausweisen (Goldfehler nicht im Nenner) | **behoben** in `phase2d_kennzahlen.py` |
| S002 | 8 Zeilen, keine belastbare Zuordnung | Endpunkt und Arme semantisch bestimmen, nicht über Wertnähe | nein | **offen** |
| S003 | Prozentangabe als OR gelesen | Rohwert + Einheit aus dem Text, Regel `OR = 1 + p/100` | `scales.py` + `raw_unit` im Schema | **behoben**, beide Effekte rekonstruiert |
| S004 | Spaltenzuordnung im Textlayer zerstört | pypdf-Layout + x-Zuordnung + Beleg am Zahlenpaar | `table_msd.py` | **teilweise**: 179 Zellen belegt, Arme 0 |
| S005 | 0 Zeilen | — | nein | **offen** |
| S006 | Studie nicht im Lauf | — | nein (keine freie Kopie) | **offen**, Quelle fehlt |
| S007 | JSON-Abbruch bei 8192 Token | Ausgabe begrenzen, Fehlschlag markieren, Wiederaufnahme | Fehlschlagmarkierung im Artefakt | **teilweise**: Ursache sichtbar, Effekte weiter verloren |

## Was aus S004 tatsächlich übertragbar war

Drei Regeln, alle studienunabhängig und ohne Modell:

1. **Caption ohne Titel zulassen.** "Table 2" allein ist eine Caption; der
   Titel darf auf der Folgezeile stehen. Vorher: 0 Blöcke, danach: 1.
2. **Zweiter Textlayer.** `pypdf` im Layoutmodus liefert die Spalten, die
   `pdftotext` verliert. Kein Modellaufruf nötig.
3. **Zitat am Zahlenpaar.** Die Layoutzeile ist im gespeicherten Text nur
   6 von 27 Mal belegbar, das Zahlenpaar 14 von 22 Mal. Beleg granularer
   ansetzen, nicht die Prüfung lockern.

## Was aus S004 *nicht* übertragbar war

Die Armzuordnung. Auf synthetischen Köpfen funktioniert sie (Tests grün), auf
den echten PDFs nicht (0 von 179). Ursache: Gruppenlabels stehen zentriert
über Spaltenblöcken, nicht über der einzelnen Messspalte. Eine gelockerte
Überlappungsschwelle erzeugte Fragmente wie "2 / Study 12" — deshalb wurde
sie verschärft, nicht gelockert. Nächster Schritt ist ein Gruppenspalten-
Modell, kein Tuning.

## Reihenfolge für die nächsten Schritte

1. **S007**: Limit 16384 und ein einzelner Wiederholungslauf. Ein Aufruf,
   geringes Risiko, zwei Effekte zurück. Setzt die Freigabe für einen
   Netzlauf voraus.
2. **S004-Arme**: Gruppenspalten-Modell, ohne Modellaufruf, mit Tests gegen
   die echten drei Tabellen.
3. **S002/S005**: semantische Zuordnung (Studien-ID, Outcome, Zeitpunkt,
   Arme, Effektmaß) — Voraussetzung dafür, dass die Reproduktionsrate
   belastbar wird.
4. **Blindvergleich (Phase D)**: erst danach, mit eingefrorenen Ausgaben.
