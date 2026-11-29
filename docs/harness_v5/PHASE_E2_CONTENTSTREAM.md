# Phase E2: Content-Stream-Diagnose S004

Stand 2026-11-29. Read-only: kein Goldzugriff, kein Scoring, kein Netz, kein
Modellaufruf, keine Änderung am produktiven Parser. Artefakte:

- `scripts/phase3_contentstream_probe.py` (Diagnose, nur lesend)
- `data/meta_nachbau/arxiv_2512.01431/daten/phase3_contentstream.json`
- `data/meta_nachbau/arxiv_2512.01431/phase3_contentstream_report.md`

## 1. Frage

Phase D2 hat gezeigt: Study-Blöcke und Spaltengeometrie sind belegt, aber
`Message Source` und `Message Label` kommen im Layouttext als **ein** Stück
(`Message Source Message Label` @112). Damit bleibt `Human`/`AI` mehrdeutig.
Phase E2 prüft, ob der PDF-Content-Stream diese Ebene trennt und ob die
Zuordnung geometrisch eindeutig ist.

## 2. Antworten auf die fünf Fragen

| Frage | Antwort | Evidenz |
|---|---|---|
| Getrennte Textoperationen? | **Ja** | `Message Source` und `Message Label` sind zwei eigene `TJ`-Operationen derselben Zeile: y = 512,64, x = 243,84 und 460,92 (Table 2); y = 508,08, x identisch (Table 3). |
| Getrennte TJ-Array-Elemente? | **Nein, nicht im selben Array** | Jedes Label ist ein eigenes `TJ`-Array; dessen Elemente sind nur Glyphenläufe eines Wortes (`M`, `es`, `s`, …). Die Trennung liegt auf Operationsebene. |
| x-Koordinaten und Abstände rekonstruierbar? | **Ja** | Position aus der Textmatrix `[9,96 0 0 9,96 x y]` (keine Rotation), Breite aus `/Widths` plus TJ-Kerning: 65,00 pt (`Message Source`), 60,01 pt (`Message Label`). |
| Faktorenebene eindeutig? | **Ja, über den Zentrentest** | Labelmitte gegen Gruppenmitte: Residuen 1,30 pt und 1,26 pt; Abstand zur zweitbesten Gruppe 213,32 pt bzw. 162,84 pt. |
| Über alle sechs Study-Blöcke konsistent? | **Ja** | Alle Datenzeilen beider Tabellen nutzen dieselben vier Messslot-x (182,04 / 237,48 / 396,60 / 452,04); die Kopfzeile steht einmal je Tabelle. |

Auf beiden Seiten gibt es **0 `Do`-Operationen**, also keinen Text in
Form-XObjects: alles Relevante steht im Seiten-Content-Stream
(702 bzw. 701 Textoperationen).

## 3. Geometrische Evidenz

### 3.1 Spaltengruppen (aus der Armlabel-Zeile)

| Gruppe | Spalten | von x | bis x | Mitte | Faktor |
|---:|---|---:|---:|---:|---|
| 1 | Human, AI, F, Partial, η² | 182,16 | 367,92 | 275,04 | Message Source |
| 2 | Human, AI, F, Partial, η² | 396,72 | 582,60 | 489,66 | Message Label |
| 3 | F, Partial, η² | 621,24 | 686,28 | 653,76 | Message Source × Message Label |

Gruppengrenze ist das Stück nach `Partial`. Das η²-Symbol selbst ist in der
Type0-Schrift als `\x02` kodiert und als Textmerkmal unbrauchbar; `Partial`
ist lesbar. Die Gruppenbildung ist damit ein **Textmerkmal**, keine
Reihenfolgeannahme.

### 3.2 Faktorlabels und Residualtest

Labelmitte = x + gemessene Breite / 2.

| Text | y | x | Breite | Mitte | Gruppe | Residuum | zweitbeste Gruppe | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Message Source | 512,64 | 243,84 | 65,00 | 276,34 | 1 | **1,30** | 213,32 | zugeordnet |
| Message Label | 512,64 | 460,92 | 60,01 | 490,92 | 2 | **1,26** | 162,84 | zugeordnet |
| Message Source × | 518,40 | 613,56 | 75,60 | 651,36 | 3 | **2,40** | 161,70 | zugeordnet |
| Message Label | 506,88 | 620,16 | 60,01 | 650,16 | 3 | **3,60** | 160,50 | zugeordnet |

Die Interaktion steht **zweizeilig** (y 518,40 und 506,88), nicht rotiert.
Alle übrigen Textstücke oberhalb der Armlabel-Zeile (Fließtext, Tabellentitel)
werden verworfen: Residuen 46,15 bis 358,13 pt.

Schwelle: 6 pt. Sie ist bewusst großzügig – die richtige Zuordnung liegt bei
1,26–3,60 pt, die nächstbeste falsche bei über 160 pt.

### 3.3 Messslot → Stufe

| Slot x | Level | Level x | Abstand | Gruppe | Faktor |
|---:|---|---:|---:|---:|---|
| 182,04 | Human | 182,16 | 0,16 | 1 | Message Source |
| 237,48 | AI | 247,08 | 9,58 | 1 | Message Source |
| 396,60 | Human | 396,72 | 0,12 | 2 | Message Label |
| 452,04 | AI | 461,64 | 9,64 | 2 | Message Label |

Nächste falsche Stufe: 55,32 pt (Slot 237,48 gegen `Human` @182,16) bzw.
65,04 pt. Die 9,6-pt-Versätze bei `AI` sind systematisch (beide Tabellen
identisch), nicht zufällig.

## 4. Semantische Evidenz (getrennt von der Geometrie)

- Der Text oberhalb der Tabellen nennt „two-way ANOVA models examining
  message source and label's effects"; die Spaltenköpfe nennen `Human`/`AI`.
  Das bestätigt **zwei Faktoren mit je zwei Stufen** – es bestätigt *nicht*,
  welche Spaltengruppe zu welchem Faktor gehört.
- Diese Zuordnung stammt ausschließlich aus dem Zentrentest (Abschnitt 3.2).
  Reihenfolge allein wäre kein Nachweis.

## 5. Zellprojektion (keine Goldprüfung)

| Tabelle | Zellen | Slot belegt | Konflikte | mit Zeilenlabel | Label nur auf Unterzeile |
|---|---:|---:|---:|---:|---:|
| Table 2 | 88 | 88 | 0 | 60 | 28 |
| Table 3 | 88 | 88 | 0 | 60 | 28 |
| **Summe** | **176** | **176** | **0** | **120** | **56** |

„Konflikt" heißt: zwei Paare derselben Zahlenzeile fallen auf dieselbe
(Faktor, Stufe)-Kombination. Das tritt nicht auf: jede Zeile hat vier Paare
auf vier verschiedenen Slots.

Wichtig: Das ist eine **Projektion aus dem PDF**, keine Präzisionsmessung.
Ob die so gebildeten Arme mit dem Goldstandard übereinstimmen, ist hier
bewusst nicht geprüft.

## 6. Neuer Befund: der Layouttext verliert ganze Zeilen

Sieben Zahlenzeilen je Tabelle haben kein Label auf derselben Grundlinie. Der
Visitor verschmilzt sie zu **einem** Textstück:

```
y = 418,6:  "4.00 (0.74) 4.24 (0.61) 9.15** 0.031 4.22 (0.59) 4.03 (0.76) 5.27* 0.018 0.02 0.000"
```

`_geo_paare` findet darauf kein Paar, weil `ist_paar` auf dem Gesamtstück
scheitert. Folge: Der Prototyp aus Phase D2 erzeugt 120 Zellen, der
Content-Stream 176 – die Differenz sind exakt 7 Zeilen × 4 Paare je Tabelle.
Der Prototyp hat diese Zeilen also **still verworfen**, nicht abstiniert.

Das zugehörige Zeilenlabel steht 5,64 bzw. 5,76 pt tiefer („Attitudes
towards" / „character (Noni)") – eine umgebrochene Zelle. Aus der Geometrie
allein ist nicht entscheidbar, ob diese Zeile das Label der Zahlenzeile oder
die zweite Hälfte eines Spannenlabels ist. Deshalb bleibt sie hier leer;
die Tiefe ist als Evidenz erfasst (`label_unterzeile_tiefe`).

## 7. Allgemeingültige Erkenntnisse

1. **Der Visitor ist keine verlustfreie Sicht.** pypdf fasst Text zu Chunks
   zusammen; die Chunk-Grenze hängt vom Layout ab. Fehlt ein Zeilenlabel,
   wird die ganze Zahlenzeile ein Stück – samt Verlust der Spaltenzuordnung.
   Zellzahlen aus dem Visitor sind deshalb eine Untergrenze.
2. **Der Content-Stream erhält Position und Kerning.** Jede `Tj`/`TJ`-
   Operation hat ihre Textmatrix; Breiten kommen aus `/Widths`, nicht aus
   einer Schätzung. Damit sind Abstände nachrechenbar statt geraten.
3. **Getrennte Textoperationen sind noch keine getrennten Spalten.** Die
   Trennung ist nur ein Indiz. Der Beweis ist ein Residualtest: Labelmitte
   gegen Gruppemitte, plus Abstand zur zweitbesten Gruppe.
4. **Gruppenköpfe werden über Zentrierung zugeordnet, nicht über Reihenfolge.**
   Ohne klaren Abstand zur zweitbesten Gruppe wird nicht zugeordnet.
5. **Zeilengleichheit ist kein Labelkriterium.** Zeilenlabels können auf
   einer eigenen Grundlinie stehen (hier 5,6–5,8 pt tiefer) und umgebrochen
   sein. Ohne belastbaren Nachweis bleibt das Label leer.
6. **Erst die Quelle prüfen, dann extrahieren.** Die Frage „enthält die
   Quelle die Information eindeutig?" ist vor der Extraktion zu beantworten;
   die Antwort ist hier: ja für die Faktorenebene, nein für die Zeilenlabels
   ohne Umbruch-Heuristik.

## 8. Implementierungsplan (Faktorenebene ist rekonstruierbar)

Keine Umsetzung in dieser Phase. Vorschlag in vier Schritten:

1. **Lesendes Modul** `research_agent/research/pdf_content.py`: Operator-
   Walker (`BT/ET`, `Tf`, `Td/TD/Tm/T*`, `q/Q/cm`, `Tj/TJ`), Breiten aus
   `/Widths`, keine Schätzung. Rückgabe: Textoperationen mit x, y, Breite.
2. **Kopfanalyse**: Armlabel-Zeile, Gruppensegmentierung über `Partial`,
   Faktorlabels per Zentrentest (Schwelle 6 pt), Slots per x-Nähe
   (Schwelle 12 pt). Jede Stufe trägt ihr Residuum.
3. **Erweiterung von `GeoZelle`** um `faktor`, `level`, `gruppe`,
   `label_residuum`, `label_unterzeile_tiefe`. `arm = "<faktor> / <level>"`.
   Eindeutigkeitsschlüssel wird `(zeile, faktor, level)` statt
   `(study, armlabel)` – die alte Regel verwarf jeden Arm, der in einem Block
   mehrfach vorkam, obwohl er pro Zeile eindeutig ist.
4. **Gate vor Aktivierung**: read-only Vergleich gegen die eingefrorene
   Ausgabe aus Phase D2. Erwartung: 176 Zellen statt 120, 176 mit Faktor und
   Stufe, 0 Konflikte, keine Zelle verliert eine bereits vorhandene
   Zuordnung. Danach separat freigeben.

Aufwand: etwa ein Arbeitstag, keine Netz- oder Modellkosten. Risiko: mittel –
der neue Pfad liest eine zweite PDF-Sicht und muss dieselben Abstentionsregeln
erben.

## 9. Grenzen

- Nur S004, nur Table 2 und Table 3, ein PDF-Erzeuger (keine Rotation,
  keine Form-XObjects). Andere Layouts sind nicht abgedeckt.
- Die Gruppensegmentierung nutzt `Partial` als Textmerkmal; sie ist auf
  ANOVA-Tabellen mit F/η²-Spalten zugeschnitten.
- Die Slots werden seitenweit vereinigt. Table 3, Study 3 hat nur drei
  `M (SD)`-Köpfe, die Datenzeilen aber vier Paare an denselben x – die
  Zuordnung stützt sich dort auf die Spaltengleichheit, nicht auf einen
  blockeigenen Kopf.
- Die Zeilenlabel-Umbruch-Heuristik ist **nicht** gebaut; 56 Zellen haben
  deshalb kein Zeilenlabel.
- Keine Goldprüfung: 0 Konflikte belegt Eindeutigkeit, nicht Korrektheit.

## 10. Entscheidung

Die Faktorenebene ist aus dem Content-Stream **eindeutig rekonstruierbar**:
zwei Faktorlabels mit 1,3 pt Residuum, vier Slots mit höchstens 9,7 pt
Abstand und über 55 pt Abstand zur nächsten falschen Stufe, 176 Zellen ohne
Konflikt. Damit ist der Implementierungsplan gerechtfertigt; die Aktivierung
bleibt bis zur separaten Freigabe und bis zum Vergleich gegen die
eingefrorene Phase-D2-Ausgabe gesperrt.
