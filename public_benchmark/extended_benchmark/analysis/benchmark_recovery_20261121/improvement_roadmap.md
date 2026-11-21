# Verbesserungsplan bis F1 > 0,95 (Phase F)

**Stand:** 21.11.2026 · **Art:** Plan auf Basis gemessener Fehlerzahlen, kein
Modelllauf · Quellen: `error_analysis.md`, `coverage_analysis.json`,
`ab_test_results.md`, `analysis/f1_offensive_20261121/`

## 1. Wo die Fehler heute stehen

Hybrid über 699 Records (GLM überall, P5 auf den 103 Ausfall-Records),
Zellbilanz Feld und Arm: **TP 2.014, FP 471, FN 759** (End-to-End, F1 0,7661).

| Fehlerposten | Zellen | Anteil an FN bzw. FP |
|---|---:|---:|
| FN: Wert im Text, falsch gebunden (Zeile/Spalte/Arm/Zeitpunkt) | 295 | 38,9 % der FN |
| FN: leere Modellausgabe (kein Versuch) | 182 | 24,0 % |
| FN: Wert im Dokument nicht vorhanden | 164 | 21,6 % |
| FN: Wert im Prompt, nicht ausgegeben | 118 | 15,6 % |
| FP: falscher Wert an vorhandenem Schlüssel (Bindung) | 270 | 57,3 % der FP |
| FP: falsches Outcome (Wert eines anderen Records derselben Publikation) | 160 | 34,0 % |
| FP: Einheit/Skalierung | 40 | 8,5 % |
| FP: falscher Zeitpunkt | 22 | 4,7 % |
| FP: Zahl nirgends im Dokument / Dublette / falsches Feld | 15 | 3,2 % |

## 2. Was F1 0,95 auf diesem Datensatz bedeutet

Aus `P = R = 0,95` folgt `F1 = 0,95` und damit `FP ≤ TP/19` sowie `FN ≤ TP/19`.
Bei 2.773 Goldzellen heißt das:

| Szenario | TP | erlaubte FP | erlaubte FN |
|---|---:|---:|---:|
| aktueller Stand | 2.014 | 106 | 106 |
| Ist-Werte | 2.014 | **471** | **759** |
| nötige Änderung | — | −365 | −653 |

**Harte Grenze:** 164 Goldwerte stehen nach der gemessenen Klassifikation nicht
im Dokument (Bildtabelle, Abbildung, abgeleiteter Wert). Selbst eine perfekte
Pipeline kann sie nicht lesen. Die Obergrenze der erreichbaren Trefferquote
liegt damit bei `1 − 164/2.773 = 0,9409`. **F1 0,95 ist auf Yun-699 in der
heutigen Annotation nicht erreichbar** — unabhängig vom Modell. Wer das Ziel
hält, muss entweder die Goldannotation prüfen (sind die 164 wirklich nicht
gedruckt?) oder das Ziel anpassen. Das ist eine Entscheidung, keine Codeaufgabe.

## 3. Priorisierung nach gemessenem Hebel

### P1 — Ausgabe erzwingen (182 + 118 = 300 FN)

Die größte Einzelgruppe ist nicht „falsch gelesen", sondern „nichts
ausgegeben": 182 leere Antworten und 118 Zellen, deren Wert im Prompt stand,
aber nicht in der Antwort landete. Gemessen: Der P5-Lauf mit 24.000 statt 8.000
Tokens rettete 24 von 38 Ausfällen und hob den Selbstprüfungs-F1 von 0,381 auf
0,493. Der Hebel ist real, aber er kostet Netzläufe.

Konkret, in dieser Reihenfolge:
1. Budget je Record aus der Komplexität ableiten statt global 8.000/24.000.
   Messgrundlage: 33 der 36 verbliebenen P5-Ausfälle sind
   `length_ohne_ergebnis`, also Reasoning-Umfang, nicht Tabellenkomplexität
   (`sprint48_budgetdiagnose.md`).
2. Zwei-Stufen-Kette etablieren (Stufe 1 lokalisiert die Zeile, Stufe 2 liest).
   Gemessen an Record 30: sechs Zellen, alle mit Fundstelle, F1 1,0 — aber nur
   ein Fall, keine Verallgemeinerung.
3. Wiederaufnahme (503/429/Timeout) ist im Harness vorhanden; 24 gerettete
   Records belegen den Nutzen.

### P2 — Bindung (295 FN + 270 FP = 565 Zellen)

Der zweitgrößte Block und der einzige, der ohne neue Modellaufrufe messbar ist.
Der Fehler sitzt in der Zeilenwahl, nicht im Lesen der Zahl: Alle 12 falschen
Größenzellen des Regelwerks stammen aus Kopfzeilen, keine aus einer Datenzeile.
Gemessene Regelwirkung auf den 295 Fällen: 33 Zellen, 30 richtig, 3 falsch
(91 % Trefferquote); als Lückenfüller in P5 +12 TP und +22 FP.

Konkret:
1. **Hierarchisches Tabellenverständnis**: Blocküberschrift, Spaltengruppe und
   Tabellenunterschrift als Kontext. Gemessen: Wochenspalte (+4 TP), Messwort-
   Block (+4 TP), tabellenlokale Größe (+2 TP) tragen je einzeln; der
   Tabellenart-Ausschluss trägt nichts und kostet 2 richtige Zellen.
2. **Zeitpunkt- und Armkontext** zuerst, nicht zuletzt: 22 FP falscher
   Zeitpunkt, 40 FP Einheit, 160 FP fremdes Outcome derselben Publikation.
3. **Ursachen trennen**: 5 der 12 falschen Größen sind falsche Zeile, 7 eine
   abweichende Definition (randomisiert statt ausgewertet, Unterschrift statt
   Auswertungsgröße). Die zweite Gruppe ist keine Leseschwäche, sondern eine
   Begriffsfrage — sie braucht eine Definition im Prompt oder eine kuratierte
   Regel, keine bessere Tabelle.

### P3 — Rundung und Toleranz (26 FN in P5)

26 Goldzellen stehen nur gerundet im Text. Eine tolerante Vergleichsregel würde
sie zählen, ändert aber die Metrik, nicht die Pipeline. Das ist eine
Berichtsentscheidung und muss vorab festgelegt und getrennt ausgewiesen werden
— nicht nachträglich, um eine Zahl zu heben.

### P4 — Goldfragen (21 FP mit Schlüssel nicht im Gold, 4 in der Referenz 20)

Diese Zellen sind nur scheinbar falsch: Das Gold annotiert den Schlüssel nicht.
Sie brauchen eine Goldentscheidung, keine Pipeline-Änderung. Bekannte Fälle aus
der laufenden Arbeit: `yun2024:196` (Gold aus Subgruppentabelle
`MMSE-J 20 bis 23`), `yun2024:345` (Wert nur als Intervallgrenze).

### Nicht weiter verfolgen

- **Regelarbeit an `fn_nicht_im_dokument`**: Stichprobe 20 von 164 Fällen, kein
  Goldwert exakt im Dokument, 9 nur gerundet. Die Übertragung derselben
  Regelkette auf die übrigen FN-Klassen lieferte 7 Treffer bei 43 FP. Der
  Grenznutzen ist null, der Preis ist Precision.
- **Positionsregel ohne Gate**: mit Gate wirkungslos, ohne Gate schädlich.

## 4. Entwicklungs- und Testtrennung

Der 249er-Testsplit ist laut Projektstatus verbraucht; die 20 Records sind eine
Referenzstichprobe, kein Holdout. Für jede Aussage „besser als v6c" ist ein
neuer, artikeldisjunkter und vorab eingefrorener Holdout nötig. Bis dahin gilt:
Jede Verbesserung wird auf den 20 Referenz-Records und den 103 P5-Records
gemessen und **nur als Kandidat** geführt.

Praktische Regel für die nächsten Schritte: Entwickeln auf den 20 + 103, einmalig
prüfen auf dem neuen Holdout, nie auf dem 249er-Test.

## 5. Reihenfolge mit Aufwand und Risiko

| Schritt | Hebel (gemessen) | Aufwand | Risiko |
|---|---|---|---|
| Goldentscheidung zu den 164 nicht gedruckten Werten | hebt die Obergrenze von 0,941 | Materialarbeit | ändert das Ziel, nicht die Pipeline |
| Budget aus Komplexität ableiten | 182 FN erreichbar | Netzlauf, Freigabe nötig | Kosten, Rate-Limits |
| Bindung: Block-/Zeitpunkt-/Armkontext | 565 Zellen betroffen, 91 % Trefferquote im Regelwerk | offline entwickelbar | Overfitting auf 20 Records |
| Einheitenprüfung deterministisch | 40 FP | klein, offline | wenige Fälle |
| Toleranzregel für Rundung | 26 FN | klein | ändert die Metrik, muss deklariert werden |

## 6. Was dieser Plan nicht behauptet

- Kein Schritt ist auf einem unabhängigen Holdout geprüft.
- Die Hebel sind Zellzahlen aus dem Ist-Bestand, keine garantierte Wirkung.
- Der Regelwerk-Anteil ist auf 20 Records gemessen; die 91 % Trefferquote gilt
  für die 295 `fn_wert_ersetzt`-Fälle, nicht für den ganzen Datensatz.
- Ein F1 von 0,95 bleibt ohne Goldprüfung außerhalb des Erreichbaren
  (Abschnitt 2).
