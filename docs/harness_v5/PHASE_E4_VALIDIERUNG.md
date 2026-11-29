# Phase E4: Unabhaengige Arm-Level-Validierung

Stand 2026-11-29. Read-only: keine Parser-, Gold- oder Scoring-Aenderung, keine
produktive Aktivierung. Geprueft wird die Content-Stream-Extraktion aus Phase
E3 gegen eine **visuell gelesene** Referenz.

## 1. Zaehlung vorab korrigiert

Phase E3 hat 176 Zellen als "88 distinkte Tabellenzeilen" bezeichnet. Das war
falsch: Table 2 hat **22 Zeilen mit je vier Armen = 88 distinkte Zellen**;
Table 3 ist die wertegleiche Dublette und liefert dieselben 88 Zellen noch
einmal. Die Korrektur steht in `PHASE_E3_CONTENTSTREAM.md`, im generierten
Paritaetsbericht und in `AGENTS.md`.

Konsequenz fuer die Stichprobe: der Rahmen sind **88 Arme in 22 Zeilen**, nicht
88 Zeilen.

## 2. Vorabfestlegung (Commit `d0e99d1`)

Die Stichprobe wurde festgelegt und committet, **bevor** ein Messwert gelesen
wurde. Das Auswahlskript liest `mittelwert` und `streuung` nicht, gibt sie
nicht aus und sortiert nicht danach.

| Merkmal | Wert |
|---|---|
| Rahmen | 88 Arme in 22 Zeilen, Table 2 (S. 7) |
| Table 3 | ausgeschlossen (wertegleiche Dublette) |
| Umfang | 20 Arme (23 % der Arme) |
| Seed | 20261129 |
| Schichtung | `(study, layout, faktor, level)` |
| Zuteilung | zweistufig: Layout proportional, dann Schicht nach groesstem Rest |
| Zusatzregel | hoechstens zwei Arme je Zeile, bevorzugt ein neues Outcome |

Deckung der Stichprobe:

| Merkmal | Verteilung |
|---|---|
| Study | Study 1: 6, Study 2: 8, Study 3: 6 |
| Layout | inline: 14, zweizeilig: 6 (Grundgesamtheit 60/28) |
| Faktor | Message Source: 9, Message Label: 11 |
| Stufe | Human: 10, AI: 10 |
| Outcomes | 15 distinkte Labels |
| Zeilen | 16 der 22 |
| schwierige Faelle | 1 Arm mit getrennten M/(SD)-Stuecken, 8 Arme mit hochgestellten Zeichen |

## 3. Referenz: gerendertes Bild, nicht der Textlayer

Die Referenz stammt aus `pypdfium2`-Renderings der Seite 7 (Skala 5, ca.
360 dpi), also aus der gerenderten Seite und nicht aus dem Textlayer oder der
Extraktion. Die Bilder enthalten **keine** Extraktionswerte und **keine**
Stichproben-IDs; vier duenne Leitlinien liegen an den x-Positionen der
`M (SD)`-Kopfstuecke (182,04 / 237,48 / 396,60 / 452,04), damit die
Spaltenzuordnung am Kopf selbst ablesbar ist.

Gelesen wurden: Study-Block, Zeilenlabel, Faktorkopf, Stufe, M und SD. Die
Originalwerte stehen in `daten/phase4_originalwerte.json` (20 Eintraege, mit
den gedruckten Labelformen, z. B. `Self-Referencing`, `Story- Consistent
Beliefs`).

Bilder (nicht versioniert, reproduzierbar):
`data/test_runs/phase4_bilder/` - erzeugt von `scripts/phase4_bilder.py`.

## 4. Ergebnis

| Kennzahl | Wert | 95 %-Intervall (Wilson) |
|---|---:|---|
| Faktor-Precision | 20 / 20 (100 %) | 83,9-100 % |
| Outcome-Precision | 20 / 20 (100 %) | 83,9-100 % |
| Arm-Precision | 20 / 20 (100 %) | 83,9-100 % |
| Zahlen-Precision (M und SD exakt) | 20 / 20 (100 %) | 83,9-100 % |

- Vollstaendig richtig (Study, Faktor, Stufe, Outcome, Arm, M, SD): **20 / 20**.
- Verwechslungen (Wert existiert an einem anderen Arm derselben Zeile): **0**.
- Nicht gefundene Zellen: **0**.
- Beide Layouttypen fehlerfrei: inline 14/14, zweizeilig 6/6.

Einzelpruefung: `phase4_validierung_report.md`, Abschnitt 3; Maschinendaten:
`daten/phase4_validierung.json`.

## 5. Abstinierte Faelle

Die drei offenen Zellen aus Table 1 sind visuell geprueft und **korrekt**
abstiniert: die Kopfzeile lautet `M (SD) or n (%)` je Study, es gibt weder
`F`- noch `Partial eta`-Spalten. Die Zeile `Study 1` auf Seite 5 ist eine
Abschnittsueberschrift im Fliesstext (Method/Sample), kein
Tabellenblock-Trenner. Ohne ANOVA-Kopf ist keine Faktor-/Stufenzuordnung
moeglich - die Abstention ist die richtige Antwort.

## 6. Zusammen mit dem Gold-Abgleich aus E3

Die Goldtabelle deckt vier Arme ab: Policy Support (Message Source / Human und
/AI) und Behavioral Intention (Message Source / Human und /AI), alle vier
exakt. E4-07 (Policy Support / Message Source / AI) ueberschneidet sich damit.

Distinkte Arme mit mindestens einer unabhaengigen Wertpruefung: **22 von 88
(25 %)**, alle fehlerfrei. Die Faktoridentitaet `Message Source` ist sowohl
ueber das Gold als auch ueber das Bild bestaetigt.

## 7. Grenzen

- 20 Arme sind 23 % des Rahmens; das Wilson-Intervall reicht bei 20/20 nur bis
  83,9 % nach unten.
- Die Referenz ist **eine** visuelle Lesung durch den Agenten. Ein
  unabhaengiger Zweitleser fehlt; damit ist eine systematische Lesebias nicht
  ausgeschlossen, auch wenn die Zahlen gross und eindeutig gedruckt sind.
- Sechs der 22 Zeilen wurden nicht geprueft.
- Geprueft ist die Spaltenidentitaet (gedruckter Faktor/Stufe). Die Semantik
  "AI = Behandlung" stammt aus der Goldtabelle, nicht aus dem Bild.
- Nur ein PDF-Erzeuger, keine Rotation, kein Text in Form-XObjects.

## 8. Entscheidung: GO unter drei Bedingungen

Die Extraktion ist auf der geprueften Stichprobe fehlerfrei, inklusive der
vorher verlorenen zweizeiligen Zeilen. Systematische Fehler sind nicht
aufgetreten; ein Teil-GO wegen layoutabhaengiger Fehler ist nicht begruendet,
weil beide Layouttypen fehlerfrei sind.

Empfehlung: **GO fuer die Aktivierung**, aber nur mit diesen Auflagen:

1. **Zweitleser vor dem produktiven Einsatz.** Eine zweite Person liest
   dieselben 20 Arme am Bild, ohne die Extraktionswerte zu sehen. Erst wenn
   beide Lesungen uebereinstimmen, gilt die Precision als belegt.
2. **Strukturgate beibehalten.** Aktivierung nur bei erkanntem ANOVA-Kopf
   (`Partial`, `F`, `M (SD)`), mindestens zwei Gruppen, Faktorlabel mit
   Residuum <= 6 pt und >= 20 pt Trennschaerfe, Slot <= 12 pt. Alles andere
   bleibt Abstention mit Grund - insbesondere Tabellen ohne `Partial`.
3. **Provenienz je Zelle protokollieren.** `quelle`, `label_residuum`,
   `label_zweitbester_abstand`, `slot_abstand`, `label_regel` und der
   Abstentionsgrund bleiben im Datensatz; Konflikte werden gezaehlt, nicht
   stillschweigend verworfen.

Ohne Bedingung 1 bleibt der Status "technisch validiert, wissenschaftlich noch
nicht abgesichert".
