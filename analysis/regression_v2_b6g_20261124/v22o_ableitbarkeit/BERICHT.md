# V2.2-O: Ableitbarkeit und Quellverlust (nur lesend)

Stand: 26.11.2026. Keine Modellaufrufe, kein Netz, keine Aenderung an der
Pipeline. Alle Zahlen stammen aus den hier liegenden Skripten und JSON-Dateien.

## Abgrenzung

Untersucht werden die Zellen, deren Goldwert **nicht woertlich** im gelieferten
Volltext steht: die 149 Audit-Zellen (`gold_nicht_im_volltext` 138 +
`abgeschnitten` 11) und die 47 v22g-Zellen der Klassen C/D/E. Frage: welche
davon sind aus dem Text **ableitbar**, und was bringt die Ableitung fuer F1?

## Schritt 0: eingefrorene Liste

`v22o_00_liste.py` -> `zellen_liste.json` (SHA-256
`2e44a6b03968a1ef17d74d50a7679909eee3403cc7869d49fbcaee2a5b206eb0`).
Ohne `--neu` weigert sich das Skript, die Liste zu ueberschreiben.

| Groesse | Wert |
|---|---|
| Zellen | 196 |
| aus Audit-CSV | 149 (Dev 68, disjunkt 81) |
| aus v22g C/D/E | 47 (Dev 44, disjunkt 3) |
| Ueberschneidung Audit/v22g | 0 |
| Dokumente | 28 |
| Felder | SD 85, group_size 63, mean 24, events 24 |

Die Null-Ueberschneidung ist kein Fehler: das Audit hat nur die 59
untersuchten Records geprueft, v22g einen anderen Zuschnitt (explizite
Nennung) ueber alle 699.

## Teil a: Quellverlust, XML-first

`v22o_a_quellverlust.py` sucht den Goldwert mit tolerantem Zahlmuster
(Dezimaltrenner Punkt/Komma) im lokalen JATS-XML und im Markdown.

| | Zellen | im XML | im Markdown | nur im XML | weder noch |
|---|---|---|---|---|---|
| gesamt | 196 | 61 | 46 | **15** | 135 |
| Dev | 112 | 50 | 44 | 6 | 62 |
| disjunkt | 84 | 11 | 2 | 9 | 73 |

Je Feld:

| Feld | Zellen | im XML | im Markdown | weder noch |
|---|---|---|---|---|
| standard_deviation | 85 | **0** | 0 | 85 |
| mean | 24 | **0** | 0 | 24 |
| events | 24 | 6 | 1 | 18 |
| group_size | 63 | 55 | 45 | 8 |

Befunde:

1. **Kein einziger SD- und kein Mean-Wert steht im XML.** Fuer diese 109 Zellen
   gibt es keinen Konvertierungsverlust zu reparieren; die Zahl ist in der
   Quelle nicht als Zahl vorhanden.
2. Der Konvertierungsverlust ist real, aber klein: **15 Zellen** (6 Dev, 9
   disjunkt) stehen im XML und nicht im Markdown. Alle 15 betreffen
   group_size/events.
3. 55 der 63 group_size-Werte stehen im XML. Damit ist der groesste Einzelposten
   der Liste **kein Quell-, sondern ein Bindungsproblem**: die Zahl steht im
   Dokument, das Modell gibt sie nicht aus (v22g C/D/E: "8 pro Gruppe",
   "32 Tiere in 4 Gruppen" usw.).

Korrektur zu meiner letzten Einschaetzung: die dort genannten "30 Zellen in
Dokumenten mit Tabellenverlust" waren eine **Dokument-**Schaetzung (Dokumente
ohne jede Pipe-Tabelle). Auf Zellebene und mit Wertsuche bleiben davon 15
Zellen uebrig; die uebrigen liegen auch im XML nicht vor.

## Teil b: das Rechenmodul und sein Probelauf

### Modul

`public_benchmark/extended_benchmark/derive/` (neu, opt-in, von der Pipeline
nicht importiert):

| Datei | Inhalt |
|---|---|
| `evidenz.py` | `Fundstelle` (Dokument, Art, Detail, Kontext), `Zahl` (Wert, Fundstelle, Rundungs-Halbbreite), `Statistik` je Arm, `halbbreite_aus_text` |
| `formeln.py` | Formelregister: `sd_aus_se`, `sd_aus_ki95`, `sd_aus_t`, `sd_aus_p`, `sd_aus_range_wan` (Schaetzung), `sd_aus_iqr_wan` (Schaetzung), `n_aus_gesamt`, `events_aus_prozent` |
| `ableitung.py` | `leite_ab(ziel, stat)`: Ueberschreibschutz, Vorrang exakter Formeln, Intervall aus den Eingabe-Rundungen, Status `vorhanden`/`derived`/`ambiguous`/`not_derivable`, `innerhalb()` |

Regeln: eine vorhandene Zelle wird nie ueberschrieben; liefern mehrere exakte
Formeln verschiedene Werte, lautet der Status `ambiguous` und es wird nichts
gesetzt; jede Ableitung traegt Formel, Eingaben und Quellen.

Tests: `public_benchmark/tests/test_derive.py`, **8 passed** (SE->SD, KI->SD,
Ueberschreibschutz, fehlende Eingaben, Mehrdeutigkeit, n = N/k, events =
Prozent*n, Halbbreite aus Stellenzahl).

### Probelauf

`v22o_b_berechenbarkeit.py`: Anker ist die Tabellenzelle, deren Zahl dem
vorhandenen Gold-Mittel des gleichen Arms entspricht; das Spaltenlabel
("Mean (SE)") bestimmt, ob die Klammerzahl eine SE ist; `n` kommt aus der
Goldzeile. Ergebnis:

| Status | Zellen |
|---|---|
| `derived` | **20** (Dev 11, disjunkt 9) |
| davon innerhalb der Rundung | **20 von 20** |
| `sd_woertlich_gerundet` (Spalte ist als SD ausgewiesen) | 7 (5 passend, 2 nicht) |
| `vorhanden_im_text` (Zahl irgendwo im Text) | 46 |
| `not_derivable` | 123 |

Beispiele (alle aus `Mean (SE)`-Tabellen):

| Record | Feld | Gold | abgeleitet | Intervall | Formel |
|---|---|---|---|---|---|
| yun2024:110 | comparator SD | 2,71 | 2,708 | 2,603-2,814 | 0,13 * sqrt(434) |
| yun2024:110 | intervention SD | 2,79 | 2,785 | 2,677-2,894 | 0,13 * sqrt(459) |
| yun2024:112 | intervention SD | 83,71 | 83,708 | 83,56-83,86 | 3,92 * sqrt(456) |
| yun2024:207 | intervention SD | 1890,16 | 1890,157 | 1878,3-1902,0 | SE * sqrt(n) |

Damit ist die SE->SD-Kette **exakt reproduzierbar**: die Abweichung liegt
durchgaengig in der Rundung der berichteten SE (0,13 auf zwei Stellen).

Die 20 Zellen stammen ausnahmslos aus Dokumenten, die "Mean (SE)" ausweisen.
Wo die Tabelle "Mean (SD)" druckt, ist nichts abzuleiten (7 Zellen, davon 5
wertgleich mit Gold - dort ist es eine Rundungs-, keine Ableitungsfrage).

## Teil c: die 123 nicht ableitbaren Zellen

`v22o_c_rest.py`, regelbasiert. Nach der Stichprobenpruefung
(`STICHPROBEN_PRUEFUNG.md`) gilt: **die Einordnung ist dokumentweit, nicht
zellgebunden** - sie sagt, warum eine Zahl fehlen koennte, nicht wo sie steht.
Von 54 als "nur in einer Abbildung" gefuehrten Zellen hat genau 1 einen
Zahlentreffer im Text, von 17 "supplement"-Zellen keine.

| Einordnung | Zellen |
|---|---|
| nur in einer Abbildung | 54 |
| keine Spur | 46 |
| Verweis auf Zusatzmaterial (S1 Table, Additional file) | 17 |
| Gold gerundet/anders formatiert im Text | 6 |

## Teil d: beide F1-Zahlen und die Obergrenzen

`v22o_d_obergrenzen.py`. **Drei Groessen, die nicht vermischt werden duerfen:**

1. **Realisierter Gewinn: 0.** Es gab keinen Modelllauf. Keine Zahl in diesem
   Abschnitt ist eine gemessene Modellleistung.
2. **Nenner-Korrektur** (Zeilen 2 und 3 der Tabelle): dieselben TP/FP, nur der
   Gold-Nenner ohne Zellen, deren Goldwert nicht woertlich im Text steht. Das
   aendert die Metrik, nicht das Koennen des Modells.
3. **Obergrenzen** (Zeilen 4 und 5): hypothetisch - jede gerettete Zelle wird
   als TP angenommen, ohne neue FP. Sie zeigen die Grenze des Verfahrens, nicht
   ein Ergebnis.

TP und FP bleiben wie in V2.0; gekuerzt wird nur der Gold-Nenner, und zwar um
Zellen, die im Audit als FN belegt sind.

| Variante | Dev TP/FP/FN | Dev F1 | disjunkt TP/FP/FN | disjunkt F1 |
|---|---|---|---|---|
| gesamt (V2.0) | 1086/261/385 | **0,7708** | 941/250/361 | **0,7549** |
| nur woertlich belegte Zellen (-149) | 1086/261/317 | **0,7898** | 941/250/280 | **0,7803** |
| woertlich + v22g (-196) | 1086/261/273 | 0,8027 | 941/250/277 | 0,7812 |
| Obergrenze streng, hypothetisch (+35: 15 nur-XML + 20 abgeleitet) | 1103/261/368 | 0,7781 | 959/250/343 | 0,7638 |
| Obergrenze weit, hypothetisch (+81: zusaetzlich 46 Ziffernfunde) | 1190/261/281 | 0,8145 | 964/250/338 | 0,7663 |

Die beiden geforderten Zahlen: **F1 gesamt 0,7708 / 0,7549**, **F1 nur
woertlich belegte Zellen 0,7898 / 0,7803** (Dev/disjunkt).

Belastbarer, aber noch nicht realisierter Gewinn gegenueber V2.0: Dev **+0,007**
(0,7708 -> 0,7781), disjunkt **+0,009** (0,7549 -> 0,7638). Wer den Gewinn als
+0,000 fuer disjunkt notiert, verwechselt ihn mit dem Nenner-Effekt der
Zeilen 2/3.

Die strenge Obergrenze setzt voraus, dass alle 15 XML-only-Zellen und alle 20
abgeleiteten SD-Zellen fehlerfrei zu TP werden - ohne einen einzigen neuen FP.
Sie ist damit eine Grenze des Verfahrens, kein Plan. Die weite Variante
enthaelt zusaetzlich 46 blosse Ziffernfunde ohne Arm-, Outcome- oder
Zeitpunktbezug; nach der Stichprobenpruefung (`STICHPROBEN_PRUEFUNG.md`) sind
davon mehrere nachweislich falsch gebunden. Sie ist nur als Decke zu lesen
(Dev 0,8145) und darf nicht als Modellleistung zitiert werden.

## Teil e: Stichprobe

`v22o_e_stichprobe.py`, Seed 20261126, bis zu 15 Zellen je Klasse mit
Kontextauszug und Fundstelle (`v22o_e_stichprobe.json`). Klassen:
`derived` 20, `sd_woertlich_gerundet` 7, `vorhanden_im_text` 46,
`nur_abbildung` 54, `keine_spur` 46, `supplement` 17,
`andere_formatierung` 6.

Die Stichprobe wurde am 26.11. nachtraeglich geprueft; Ergebnis und konkrete
Fehlbindungen in `STICHPROBEN_PRUEFUNG.md`. Kurzfassung: `derived` haelt
(20/20), `sd_woertlich_gerundet` haelt 5/7, die uebrigen Klassen sind
Dokument-Spuren und als Zellbeleg unbrauchbar.

## Grenzen

1. **Anker aus Gold**: die Zeile wird ueber das vorhandene Gold-Mittel
   gefunden. Das ist eine Obergrenze der Ableitbarkeit, kein lauffaehiges
   Verfahren; ohne Gold-Anker muesste die Zeile ueber den Kontext gewaehlt
   werden (ungeloest, im Modul nicht enthalten).
2. **n aus der Goldzeile**: `n` wird uebernommen. Fehlt n, ist SE->SD nicht
   berechenbar (dann `not_derivable`).
3. **Nur "Mean (SE)"-Tabellen**: Median/IQR/Range-Formeln stehen im Register,
   wurden aber in diesem Probelauf nicht getroffen; Spaltenkoepfe mit
   Mehrzeilen-Layout werden ueber Versatz 0..2 geheueristisch gebunden.
4. **Ziffernsuche ist schwach**: `vorhanden_im_text` (46) und die weite
   Obergrenze beruhen auf einer reinen Zahlensuche ohne Arm-/Zeilenbezug.
   Ein Teil davon sind wahrscheinlich Fehlbindungen.
5. **Kein PDF**: die 28 Dokumente liegen nur als XML/Markdown vor; Aussagen
   ueber "steht nur im PDF" sind nicht geprueft.
6. **XML-Kodierung**: das XML wurde mit `errors="replace"` gelesen; einzelne
   Sonderzeichen (z. B. das Plus-Minus in `12±6`) erscheinen als Ersatzzeichen.
   Zahlenwerte sind davon nicht betroffen, Spaltenkoepfe koennen unlesbar sein.
7. Die Einordnung in Teil c ist eine Spur ueber Schluesselwoerter
   (Abbildungsreferenz, Zusatzmaterial, gerundeter Wert), kein Nachweis.

## Folgen

- Das Modul ist gebaut, getestet und liefert fuer SE-basierte Tabellen exakte,
  belegte Werte. Es ist bereit fuer einen opt-in-Lauf in der Pipeline
  (`--derive`, Default aus), sobald die Zeilenwahl ohne Gold-Anker geloest ist.
- Fuer die 196 Zellen ist der Hebel klein: +0,007 F1 (Dev) im belastbaren
  Fall, +0,044 nur mit den schwachen Ziffernfunden. Der groessere Posten bleibt die Bindung vorhandener Zahlen
  (55 group_size-Werte stehen im XML) und die Bewertung der 149 Zellen ohne
  woertlichen Goldbeleg (+0,019 F1 allein durch den geklaerten Nenner).
- Die 0,97-Diskussion kann sich nicht auf Ableitung stuetzen: 85 SD- und 24
  Mean-Zellen haben weder im XML noch im Markdown eine Zahl.
