# Gold-Adjudikation der Typkonflikt-Zeilen

Lauf `bm_v2_20261205_glm`. Zeilen: **38** (Train/Dev).
Test-Zeilen: 2, nur als `audit_exposed` gefuehrt, nicht bearbeitet.
Keine Gold-, Prompt- oder Test-Aenderung, keine Modellaufrufe.

## Methode

Grundlage sind die Publikationstabellen selbst, nicht Suchfenster im Text.
Fuer jede Zeile wird die Zelle bestimmt, in der der Registry-Wert steht;
aus derselben Zelle kommen die gedruckte Fallzahl `(n)` und die Streuung
hinter `±`, aus dem Tabellenkopf der Statistiktyp. Die Belege stehen
vollstaendig in `adjudikation_belege.md` (Tabellenbloecke im Wortlaut).

Die frueheren A/B-Zuordnungen aus Schritt 16 sind damit ersetzt: jene
Heuristik suchte Zeilen ueber einen Suchwert und griff mehrfach daneben
(Zeichenfenster statt Zeile, Fallzahl am Wert, Goldzahlen als Suchwerte).

> **Ueberholt durch Phase 3:** `phase3_bericht.md` ordnet die zehn
> `B_typ_widerspruch`-Zeilen als **Quellenkonflikt** ein (`D`): die Streuung ist
> dort belegt die gedruckte SD, der Statistiktyp bleibt zwischen Publikation
> (`Mean (SD)`) und Registry (`LS means ... MMRM`) offen. Die Kategorie `B`
> bezeichnet hier also keinen Goldfehler, sondern einen ungeloesten Konflikt.

## Kategorien

| Kategorie | Bedeutung | Zeilen |
| --- | --- | ---: |
| `A_gold_unvollstaendig` | Publikation druckt den Wert eindeutig, Gold haelt nur Gruppengroessen | 28 |
| `B_typ_widerspruch` | Registry und Publikation widersprechen sich im Statistiktyp | 10 |
| `C_extraktion_falsch` | Gold korrekt, Extraktion semantisch falsch | 0 |
| `D_nicht_entscheidbar` | mit den Quellen nicht entscheidbar | 0 |

`C` bleibt hier leer, weil nur Goldzellen ohne Wert geprueft werden; ohne
Vorhersagen gibt es keine Extraktion zu bewerten. Das ist eine Eigenschaft
der Stichprobe, keine Entlastung des Modells.

## Befund je Studie

### NCT00941798 — 5 Zeilen

Tabelle 3 hat eigene Spalten «LS mean» und «SE» je Arm; Tabelle 2 berichtet «Follow-up time, median months (range)». Beide Statistiken sind im Goldschema nicht abbildbar, die Werte stehen aber eindeutig da.

Kategorien: `A_gold_unvollstaendig` 5.

### NCT01648582 — 10 Zeilen

Tabelle 2 ist mit «Mean (SD) vital signs» ueberschrieben, die Zeilen tragen Werte wie «-5.53 (12.037)». Das ist ein arithmetischer Mittelwert mit Standardabweichung, nicht ein LS-Mean — die Registry behauptet das Gegenteil. Der Text nennt MMRM nur fuer die Effektivitaetsendpunkte, Vitalzeichen laufen unter Safety.

Kategorien: `B_typ_widerspruch` 10.

### NCT01855919 — 23 Zeilen

Tabelle 2 fuehrt die Spalten «Baseline Mean ± SD (n)» und «Week 14 LS Mean Change ± SE (n)». Der Registry-Wert steht in der MMRM-Zeile, die gedruckte Fallzahl daneben ist 200 bzw. 209, waehrend das Gold 226/230 fuehrt (Full Analysis Set). Wert und Statistiktyp sind damit belegt, die Gold-Fallzahl gehoert aber zu einer anderen Population.

Kategorien: `A_gold_unvollstaendig` 23.

## Populationshinweis

Bei **23** Zeilen weicht die am Wert
gedruckte Fallzahl von der Gold-Fallzahl ab. Betroffen sind ausschliesslich
Zeilen aus NCT01855919: das Gold fuehrt dort die randomisierte Gruppe
(226/230), die MMRM-Zelle die analysierte (200/209). Beides ist fuer sich
richtig, aber nicht dieselbe Population — genau der Punkt, den das Schema
trennen muss.

## Zeilen

| record_id | Studie | Registry-Wert | Typ | Zelle im Wortlaut | n am Wert | Gold-n | Kategorie |
| --- | --- | --- | --- | --- | ---: | ---: | --- |
| `bmv2:10531c24f730f552` | NCT00941798 | 13.3 / 13.4 | median | 13.3 (0-19.6) | None | 749 | `A_gold_unvollstaendig` |
| `bmv2:36cd40e65c199243` | NCT00941798 | 0.06 / -0.07 | least_squares_mean | 0.31 (0.06 to 1.54) | None | 674 | `A_gold_unvollstaendig` |
| `bmv2:846a886537986d36` | NCT00941798 | 22.3 / 18.4 | least_squares_mean | 22.3 | None | 731 | `A_gold_unvollstaendig` |
| `bmv2:b6a87f96cb7e06e5` | NCT00941798 | 27.1 / 19.5 | least_squares_mean | 27.1 | None | 731 | `A_gold_unvollstaendig` |
| `bmv2:ed1c18d8891f1a2d` | NCT00941798 | -0.55 / -0.32 | least_squares_mean | -0.55 | None | 675 | `A_gold_unvollstaendig` |
| `bmv2:08d962d404b2a772` | NCT01648582 | -0.61 / -0.25 | least_squares_mean | -0.61 (12.081) | None | 257 | `B_typ_widerspruch` |
| `bmv2:0e0be4ea9cabdb79` | NCT01648582 | -2.18 / -0.25 | least_squares_mean | -2.18 (11.134) | None | 258 | `B_typ_widerspruch` |
| `bmv2:334e1977ac7d1136` | NCT01648582 | -0.19 / -1.13 | least_squares_mean | -0.19 (7.542) | None | 258 | `B_typ_widerspruch` |
| `bmv2:69ca6197c0099cf3` | NCT01648582 | -0.92 / -1.61 | least_squares_mean | -0.92 (7.898) | None | 257 | `B_typ_widerspruch` |
| `bmv2:718b4a9599593322` | NCT01648582 | -5.53 / -2.22 | least_squares_mean | -5.53 (12.037) | None | 258 | `B_typ_widerspruch` |
| `bmv2:9134e16d438f6dac` | NCT01648582 | -1.58 / -1.61 | least_squares_mean | -1.58 (7.842) | None | 258 | `B_typ_widerspruch` |
| `bmv2:a02dc00860c85cc4` | NCT01648582 | 3.18 / 0.07 | least_squares_mean | 3.18 (8.917) | None | 257 | `B_typ_widerspruch` |
| `bmv2:bb871190a30ab8e2` | NCT01648582 | 4.18 / 0.07 | least_squares_mean | 4.18 (8.336) | None | 258 | `B_typ_widerspruch` |
| `bmv2:e1203dba3eb468bc` | NCT01648582 | -2.77 / -2.22 | least_squares_mean | -2.77 (11.920) | None | 257 | `B_typ_widerspruch` |
| `bmv2:f5f69359e27fde69` | NCT01648582 | 0.44 / -1.13 | least_squares_mean | 0.44 (7.582) | None | 257 | `B_typ_widerspruch` |
| `bmv2:0e3875453af159ff` | NCT01855919 | -1.41 / -1.4 | least_squares_mean | -1.41 ± 0.11 (209) | 209 | 230 | `A_gold_unvollstaendig` |
| `bmv2:199b4a50d1c5b4ad` | NCT01855919 | 5.63 / 2.42 | least_squares_mean | 5.63 ± 0.81 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:2a7880cca65eb681` | NCT01855919 | 5.56 / 4.41 | least_squares_mean | 5.56 ± 0.97 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:3c7bbcb5a031db27` | NCT01855919 | -2.15 / -1.73 | least_squares_mean | -2.15 ± 0.10 (210) | 210 | 230 | `A_gold_unvollstaendig` |
| `bmv2:3f7ea88798422fe8` | NCT01855919 | 5.78 / 6.18 | least_squares_mean | 5.78 ± 1.13 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:430d5fa7f9568ad3` | NCT01855919 | 6.72 / 3.78 | least_squares_mean | 6.72 ± 0.85 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:5770c34bd8c3e745` | NCT01855919 | -2.25 / -1.91 | least_squares_mean | -2.25 ± 0.12 (210) | 210 | 230 | `A_gold_unvollstaendig` |
| `bmv2:5aa94f6ede9c5218` | NCT01855919 | 2.46 / 2.76 | least_squares_mean | -2.46 ± 0.13 (209) | 209 | 230 | `A_gold_unvollstaendig` |
| `bmv2:5c541f799d9a448d` | NCT01855919 | -0.13 / -0.09 | least_squares_mean | -0.13 ± 0.02 (140) | 140 | 230 | `A_gold_unvollstaendig` |
| `bmv2:740f0e90010a2851` | NCT01855919 | 6.4 / 4.77 | least_squares_mean | 6.40 ± 1.00 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:7ebeb160caa1c976` | NCT01855919 | -1.69 / -1.19 | least_squares_mean | -1.69 ± 0.10 (209) | 209 | 230 | `A_gold_unvollstaendig` |
| `bmv2:836f892be73e6513` | NCT01855919 | -2.43 / -1.96 | least_squares_mean | -2.43 ± 0.11 (209) | 209 | 230 | `A_gold_unvollstaendig` |
| `bmv2:83c6f356dc628902` | NCT01855919 | -0.14 / -0.12 | least_squares_mean | -0.14 ± 0.01 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:a7fa54f63c9cc436` | NCT01855919 | 8.47 / 7.2 | least_squares_mean | 8.47 ± 0.79 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:b1c9a7fe776bab55` | NCT01855919 | 10.58 / 10.0 | least_squares_mean | 10.58 ± 1.15 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:c7d5f013c2cc0e1f` | NCT01855919 | -1.46 / -1.17 | least_squares_mean | -1.46 ± 0.06 (209) | 209 | 230 | `A_gold_unvollstaendig` |
| `bmv2:ccbdbc59a1453963` | NCT01855919 | -2.42 / -2.03 | least_squares_mean | -2.42 ± 0.12 (209) | 209 | 230 | `A_gold_unvollstaendig` |
| `bmv2:cfaa4b16beb7896b` | NCT01855919 | -0.01 / 0.02 | least_squares_mean | -0.01 ± 0.01 (140) | 140 | 230 | `A_gold_unvollstaendig` |
| `bmv2:d5d974512a42bd6f` | NCT01855919 | -0.13 / -0.09 | least_squares_mean | -0.13 ± 0.02 (140) | 140 | 230 | `A_gold_unvollstaendig` |
| `bmv2:e19b4d00dbec8add` | NCT01855919 | -2.15 / -1.83 | least_squares_mean | -2.15 ± 0.10 (210) | 210 | 230 | `A_gold_unvollstaendig` |
| `bmv2:e79fd3f6e32b5ac6` | NCT01855919 | 12.56 / 11.01 | least_squares_mean | 12.56 ± 0.94 (230) | 230 | 230 | `A_gold_unvollstaendig` |
| `bmv2:e833f51c1abdba9a` | NCT01855919 | -2.46 / -2.16 | least_squares_mean | -2.46 ± 0.13 (209) | 209 | 230 | `A_gold_unvollstaendig` |
| `bmv2:eefb37b2c23ad1dc` | NCT01855919 | -2.63 / -2.33 | least_squares_mean | -2.63 ± 0.13 (209) | 209 | 230 | `A_gold_unvollstaendig` |

## Offene Punkte vor einer Gold-Aenderung

1. Die Fallzahl am Wert muss je Zeile entschieden werden: analysierte
   Population (am Wert gedruckt) oder randomisierte Gruppe (Registry).
   Beides zu fuehren ist die einzige Variante ohne Informationsverlust.
2. Fuer NCT01855919 stehen vier Auswertungsmethoden in derselben Tabelle
   (MMRM, LOCF, BOCF, m-BOCF) mit unterschiedlichen Werten. Der Registry-
   Wert entspricht jeweils MMRM; das Gold muss die Methode benennen.
3. Fuer NCT01648582 ist zu entscheiden, ob die Registry-Angabe
   `least_squares_mean` fuer Vitalzeichen uebernommen wird oder die
   Publikation (Mean mit SD). Diese Entscheidung ist inhaltlich, nicht
   technisch.
4. Die zwei Test-Zeilen aus NCT00811395 bleiben `audit_exposed` und werden
   hier nicht bewertet.

## Was daraus fuer die Bewertung folgt

Ein Modell, das bei diesen Zeilen den gedruckten Wert korrekt extrahiert,
kann heute nicht richtig liegen: die Goldzelle existiert nicht, und ein
Ersatzwert waere per Definition falsch. Die Kennzahl ohne diese Zeilen
(F1 0.942) ist deshalb keine gereinigte Leistung, sondern eine Obergrenze
unter den bisherigen Bewertungsannahmen.

