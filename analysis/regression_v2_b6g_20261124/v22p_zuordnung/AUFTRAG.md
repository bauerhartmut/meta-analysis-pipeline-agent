# Auftrag P: Gold-unabhaengige Evidenz- und Zeilenzuordnung

Stand: 26.11.2026. Anschluss an V2.2-O (`v22o_ableitbarkeit/BERICHT.md`).

## Warum

V2.2-O hat zwei Dinge getrennt, die vorher vermischt waren:

- Das Rechenmodul funktioniert, wo die Eingaben belegt sind: 20 von 20
  Ableitungen liegen innerhalb der Rundung.
- Die 196 nicht woertlichen Zellen sind nicht durch Rechnen zu retten
  (belastbar +0,007 F1 in Dev), und die 46 blosen Zahlentreffer sind keine
  Evidenz.

Der offene Punkt ist die **Zuordnung**: welche SE, welches n, welcher Arm,
welches Outcome und welcher Zeitpunkt gehoeren zusammen. Das N_EXPLICIT-Problem
(326 statt 110) ist der Beleg, dass hier False Positives entstehen.

## Ziel

Ein Verfahren, das aus der Dokumentstruktur allein (XML, Tabellen, Prosa)
Kandidaten findet **und** sie einem Record zuordnet - ohne Gold.

## Nicht-Ziel

- Keine neuen Formeln (Register bleibt eingefroren, nur Fehler beheben).
- Kein Prompt-Tuning, kein Netzlauf ohne Freigabe.
- Keine F1-Optimierung vor P2.

## Gold-Isolation (technisch erzwungen)

1. Kandidatengenerierung und Zuordnung laufen in Modulen, die **kein** Record-
   Gold lesen. Ein Test prueft, dass diese Module `gold` nicht importieren und
   `records/*.jsonl` nicht mit Goldfeldern laden.
2. Das Scoring ist ein **getrenntes** Skript, das die fertige Zuordnungsdatei
   liest. Es darf nicht in den Zuordnungspfad importiert werden.
3. Die 20 Ableitungen aus O dienen als Regressionsanker, nicht als Trainings-
   daten: sie werden nach P0 eingefroren (Hash), spaetere Aenderungen muessen
   sie weiter reproduzieren.

## Arbeitspakete

### P0 - Reproduktion der 20 Ableitungen (erledigt)

Ziel: beweisen, dass die 20 Werte aus ihrer Evidenz deterministisch
nachrechenbar sind.

- `v22p_00_reproduktion.py`: liest `v22o_b_berechenbarkeit.json`, nimmt die
  Evidenzzelle aus der Fundstelle, rechnet mit `derive.leite_ab` nach und
  vergleicht mit dem gespeicherten Wert.
- Artefakt: `v22p_00_reproduktion.json`.
- **Ergebnis (26.11.2026): 20 von 20 reproduziert, 20 von 20 innerhalb der
  Rundung** (Exit 0, keine Abweichung).
- Grenze: `n` kommt in P0 noch aus der Goldzeile. Das ist fuer eine
  Reproduktionspruefung zulaessig, fuer P1 nicht mehr.

### P1 - Kandidaten erfassen (ohne Gold)

Ziel: fuer alle 196 Zellen alle Kandidaten aus dem Dokument sammeln, ohne
Auswahl.

- Quellen: XML-Tabellen (`table-wrap` mit `thead`/`tbody`, Zellkoordinaten),
  Markdown-Tabellen, Prosa mit Statistikmuster (`mean (SD)`, `mean (SE)`,
  `95% CI`, `n =`, `%`).
- Jeder Kandidat traegt: Dokument, Tabelle, Zeilenindex, Spaltenindex,
  Kopfzeilenkette, Zelltext, Zahlen mit Rundungs-Halbbreite.
- Artefakt: `v22p_01_kandidaten.json` (Kandidaten je Record, ohne Bewertung).
- Akzeptanz: fuer jeden der 196 Records mindestens ein Kandidat **oder** ein
  belegtes "keine Zahlen im Dokument".

### P2 - Zuordnung (das Kernstueck)

Ziel: Kandidaten einem Record zuordnen ueber vier Merkmale.

| Merkmal | Regel |
|---|---|
| Arm | Kopfzeile/Zeilenlabel enthaelt Armnamen aus dem Record-Kontext (Intervention/Comparator), sonst Spaltenrolle (erste/letzte Datenspalte) nur mit Kennzeichnung `rolle_unsicher` |
| Outcome | Kopfzeile oder Tabellenunterschrift enthaelt die Outcome-Token; Uebereinstimmung mindestens zwei Token oder ein Token plus Tabelle im Ergebnisteil |
| Zeitpunkt | Zeitpunktangabe in Zeile/Kopf (Baseline, 1 month, 4 months, wk 35); bei fehlender Angabe `zeitpunkt_offen` |
| Statistiktyp | Kopfzeile nennt SD/SE/CI/n/Prozent; ohne Label keine Ableitung |

Regeln:

- Alle vier Merkmale muessen belegt sein, sonst `mehrdeutig` und **kein** Wert.
- Mehrere gleich gute Kandidaten mit verschiedenen Zahlen: `mehrdeutig`, kein
  Wert.
- Ausgabe je Zelle: `zugeordnet` (mit allen vier Belegen) / `mehrdeutig` (mit
  den konkurrierenden Kandidaten) / `kein_kandidat`.
- Artefakt: `v22p_02_zuordnung.json`.

### P3 - Mehrdeutigkeit aussortieren

- Jede `mehrdeutig`-Zelle bekommt eine Kurzbegruendung (welches Merkmal fehlt
  oder kollidiert).
- Kennzahl: Anteil `mehrdeutig` an allen 196; Ziel ist nicht Null, sondern
  ehrlich ausgewiesen.

### P4 - Scoring gegen Gold (erst hier)

- Getrenntes Skript, liest `v22p_02_zuordnung.json` und die Records.
- Kennzahlen: Trefferquote der zugeordneten Werte (innerhalb Rundung),
  Fehlgriffquote (zugeordnet, aber falsch), Abdeckung, Anteil mehrdeutig.
- Zusaetzlich: Wirkung auf F1, wenn die zugeordneten Werte als Zusatzzeilen in
  die Auswertung gehen (mit FP-Zaehlung, nicht als Obergrenze).
- Artefakt: `v22p_04_scoring.md`.

## Metriken (Reihenfolge der Wichtigkeit)

1. **Fehlgriffquote** der zugeordneten Werte (Ziel: unter 5 %; heute bei den 46
   Zifferntreffern nachweislich schlechter).
2. **Abdeckung** (wie viele der 196 Zellen bekommen einen belegten Wert).
3. **Anteil mehrdeutig** (sichtbar, nicht versteckt).
4. F1-Wirkung - zuletzt, weil sie ohne saubere Bindung nur FP erzeugt.

## Risiken

- **Ueberanpassung an die 20 Anker**: P0 darf nicht die Auswahl bestimmen; die
  20 sind nur Regressionstest.
- **Tabellenkoepfe mit Verbundzellen**: Versatz-Heuristik aus O (0..2) ist
  nicht belastbar; P1 muss Kopfketten explizit aus dem XML ableiten.
- **Zeitpunkt**: Yun kennt kein Zeitpunktfeld, die Regel "primaerer Zeitpunkt
  oder letzter berichteter" ist weich; `zeitpunkt_offen` muss erlaubt bleiben.
- **Mehrdeutigkeit wird gern wegoptimiert**: dann steigt die Fehlgriffquote.
  Deshalb ist `mehrdeutig` ein Erfolgsmerkmal, keine Schwaeche.

## Aufwand und Reihenfolge

| Paket | Aufwand | Kosten | Risiko |
|---|---|---|---|
| P0 | erledigt | keins | keins |
| P1 | 1 Skript + Tests | keins (nur lesen) | mittel (XML-Kodierung) |
| P2 | 1 Modul + Tests | keins | hoch (Kernstueck) |
| P3 | Teil von P2 | keins | niedrig |
| P4 | 1 Skript | keins | niedrig |

Kein Netzlauf in P. Alles laeuft auf den lokalen XML/Markdown-Bestaenden.
