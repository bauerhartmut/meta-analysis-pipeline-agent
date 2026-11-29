# Phase E3: Content-Stream-Modul, Paritaet und Validierung

Stand 2026-11-29. Read-only gegenueber Gold und Scoring: kein Goldstandard
veraendert, kein Scoring, kein Netz, kein Modellaufruf. Der bestehende
Produktionspfad (`msd_zellen`, `msd_zellen_aus_pdf`) bleibt unveraendert; der
neue Pfad ist nicht aktiviert.

Artefakte:

- `research_agent/research/pdf_content.py` (neues Modul, lesend)
- `research_agent/research/table_msd.py` (`GeoZelle` additiv erweitert)
- `research_agent/tests/test_pdf_content.py` (17 Regel-Tests, ohne PDF)
- `scripts/phase3_contentstream_paritaet.py`
- `data/meta_nachbau/arxiv_2512.01431/daten/phase3_contentstream_paritaet.json`
- `data/meta_nachbau/arxiv_2512.01431/phase3_contentstream_paritaet_report.md`

## 1. Architektur

`pdf_content.py` liest denselben PDF-Content-Stream wie die Phase-E2-Probe,
jetzt als Modul:

- Operator-Walker (`BT/ET`, `Tf`, `TL`, `Td/TD/Tm/T*`, `q/Q/cm`, `Tj/TJ`,
  `'`, `"`), Textmatrix je Operation, Breiten aus `/Widths` plus TJ-Kerning.
- Kopfanalyse: Messkopfzeile (`M (SD)`) und Armlabel-Zeile darueber,
  Gruppensegmentierung ueber `Partial`, Stufen als Stuecke vor der `F`-Spalte,
  Faktorlabels per Zentrentest, Slots per x-Naehe (12 pt).
- Zellprojektion ueber `GeoZelle`; Zeilenlabel in einer eigenen Funktion, die
  Faktor und Stufe nicht kennt.
- `GeoZelle` ist additiv erweitert: `faktor`, `level`, `gruppe`,
  `label_residuum`, `label_zweitbester_abstand`, `label_unterzeile_tiefe`,
  `label_regel`, `label_abstention`, `slot_abstand`, `quelle`, `paar_y`.
  Alle Felder haben Defaults; der Visitor-Pfad setzt sie nicht.
- Eindeutigkeitsschluessel: `(zeile, faktor, level)` je Study-Block. Die alte
  Regel `(study, armlabel)` verwarf jeden Arm, der in einem Block mehrfach
  vorkam, obwohl er pro Zeile eindeutig ist.

Keine S004-Sonderregel: die Strukturmerkmale sind `Partial`, `F`, `M (SD)`
und Geometrie. Fehlt eines, entstehen Zellen ohne Faktor/Stufe **mit Grund**,
nicht mit geratenem Wert.

## 2. Paritaet gegen die eingefrorene Phase-D2-Ausgabe

| Groesse | Wert |
|---|---:|
| Zellen Phase D2 | 120 |
| Zellen Content-Stream (Zieltabellen) | 176 |
| wiedergefunden ueber stabilen Schluessel | 120 / 120 |
| fehlend | 0 |
| Zuordnung verloren | 0 |
| Label-Abweichung (ohne Bindestrich verglichen) | 0 |
| doppelte Schluessel (neu / D2) | 0 / 0 |
| zusaetzliche Zellen in Table 2/3 | 56 |

Stabiler Schluessel: `(Tabelle, Study, paar_x auf 0,1 pt, M, SD)`. Alle 120
D2-Zellen sind wiedergefunden, alle tragen jetzt Faktor, Stufe und
Zeilenlabel, keine verliert eine Angabe. Zusaetzlich entstehen drei Zellen auf
Seite 5 (Table 1): dort gibt es eine `Study 1`-Zeile und M(SD)-Werte, aber
keinen ANOVA-Kopf. Sie bleiben offen mit Grund (`kein messslot in reichweite`)
und zaehlen nicht zu den Zieltabellen.

Gesamt-PDF: 179 Zellen, davon 176 in Table 2/3. Die 176 sind 88 distinkte
Zellen in 22 Zeilen, siehe Abschnitt 6.

## 3. Die 56 zusaetzlichen Zellen

Alle 56 sind vollstaendig rekonstruiert: 14 Zeilen (7 je Tabelle) mit je vier
Armen auf vier verschiedenen `(Faktor, Stufe)`-Kombinationen, 0 Konflikte.

| Tabelle | Study | Label | Regel | Zellen |
|---|---|---|---|---:|
| Table 2 | Study 1 | Attitudes towards character (Nimuk) | zweizeilig 5,76/5,76 pt | 4 |
| Table 2 | Study 1 | Attitudes towards character (Noni) | zweizeilig 5,76/5,64 pt | 4 |
| Table 2 | Study 2 | Attribution - Individual Solution | zweizeilig 5,76/5,76 pt | 4 |
| Table 2 | Study 2 | Attribution - Social Solution | zweizeilig 5,76/5,64 pt | 4 |
| Table 2 | Study 2 | Attribution - Individual Cause | zweizeilig 5,76/5,76 pt | 4 |
| Table 2 | Study 2 | Attribution - Social Cause | zweizeilig 5,76/5,76 pt | 4 |
| Table 2 | Study 3 | Attitudes toward Skin Protection | zweizeilig 5,76/5,76 pt | 4 |
| Table 3 | Study 1 | Attitudes towards character (Nimuk) | zweizeilig 5,76/5,76 pt | 4 |
| Table 3 | Study 1 | Attitudes towards character (Noni) | zweizeilig 5,76/5,76 pt | 4 |
| Table 3 | Study 2 | Attribution - Individual Solution | zweizeilig 5,76/5,76 pt | 4 |
| Table 3 | Study 2 | Attribution - Social Solution | zweizeilig 5,76/5,76 pt | 4 |
| Table 3 | Study 2 | Attribution - Individual Cause | zweizeilig 5,76/5,76 pt | 4 |
| Table 3 | Study 2 | Attribution - Social Cause | zweizeilig 5,76/5,76 pt | 4 |
| Table 3 | Study 3 | Attitudes toward Skin Protection | zweizeilig 5,76/5,76 pt | 4 |

Erklaerung: Bei diesen Zellen steht das Label nicht auf der Grundlinie der
Zahlenzeile, sondern als zweizeilige Zelle **symmetrisch** darum: eine Zeile
5,76 pt darueber, eine 5,64-5,76 pt darunter (Zeilenabstand 11,4-11,5 pt).
Der Layouttext des Visitors verschmilzt die Zahlenzeile deshalb zu **einem**
Stueck und verliert die Spaltenzuordnung; der Content-Stream haelt die
einzelnen Operationen.

Die Symmetrie ist der Nachweis, nicht die Naehe: eine einseitige Labelzeile
5,7 pt daneben wird **nicht** uebernommen, weil sie von der Fortsetzung einer
Nachbarzeile nicht zu unterscheiden ist. Das ist als Testfall abgesichert
(`test_einseitige_labelzeile_bleibt_offen`,
`test_asymmetrische_tiefe_bleibt_offen`).

## 4. Outcome-Validierung (unabhaengig von Faktor und Stufe)

`zeilenlabel_bestimmen` kennt weder Faktor noch Slot noch Stufe. Es liest
ausschliesslich die Labelspalte (`x < erste Messspalte`):

1. Text auf der Grundlinie der Zahlenzeile; oder
2. zwei Labelzeilen, je eine halbe Zeilenhoehe ueber und unter der
   Zahlenzeile, mit Symmetrietoleranz 2 pt; sonst
3. leer plus Grund.

Ergebnis: 176/176 Zielzellen mit Outcome, 0 ohne Outcome, 0 offen ohne Grund.
16 distinkte Outcome-Labels. Die Regel greift fuer 120 Zellen ueber die
Grundlinie und 56 ueber die zweizeilige Zelle.

Grenze: Ein einzeilig zentriertes Label (nur oberhalb oder nur unterhalb)
wird bewusst nicht zugeordnet. In S004 kommt dieser Fall nicht vor; die Regel
kostet dort keine Zelle, verhindert aber eine Zuordnung aus blosser Naehe.

## 5. Gold-Abgleich (Rohwerte, unveraendert)

Grundlage: `daten/effects_raw.csv`, die eingefrorene Effekt-Goldtabelle.
S004 hat dort zwei Zeilen. Verglichen wird M/SD als gedruckter Text; welche
Faktorgruppe das Paar traegt, wird **gesucht**, nicht angenommen
(Kontrolle = Human, Behandlung = AI laut Goldtabelle).

| Outcome (Gold) | Kontrolle | Behandlung | Kandidatenzellen | Treffer | Faktor |
|---|---|---|---:|---:|---|
| policy support | 4.21 / 0.51 | 4.17 / 0.62 | 8 | 2 | Message Source |
| behavioral intention | 3.88 / 0.81 | 3.85 / 0.87 | 8 | 2 | Message Source |

- In beiden Tabellen (Table 2 und der Dublette Table 3) stimmen alle vier
  gedruckten Werte exakt: 8 distinkte Zahlen, 16 Vorkommen, 0 Abweichung.
- Die Treffer sind je Tabelle eindeutig: nur die Gruppe `Message Source`
  traegt das Goldpaar; `Message Label` weicht ab (4.22/0.53 bzw. 4.16/0.60,
  3.94/0.85 bzw. 3.79/0.82).
- Damit ist die Faktoridentitaet der Gruppe 1 **unabhaengig vom Zentrentest**
  bestaetigt: das Gold paart sich mit `Message Source`, nicht mit
  `Message Label`.

Grenze: Das Gold deckt 2 von 16 Outcome-Zeilen und 4 von 64 Armen ab
(8 von 352 gedruckten Zahlen). Fuer die uebrigen 168 Zellen gibt es in der
Goldtabelle keinen Armvergleich; ihre Korrektheit ist damit nicht gemessen,
nur ihre geometrische Eindeutigkeit.

## 6. Befund: Table 3 ist eine Dublette von Table 2

| Groesse | Wert |
|---|---:|
| Zellen Table 2 / Table 3 | 88 / 88 |
| gemeinsame Schluessel `(Study, Label, Faktor, Stufe)` | 88 |
| wertegleich | 88 / 88 |
| nur in einer Tabelle | 0 |

Beide Tabellen tragen denselben Caption-Text ("Results of the two-way ANOVA
models examining message source and label's effects on the outcome
variables") und dieselben Zellwerte. Der Fliesstext verweist fuer Table 3 auf
andere Analysen (Satzlaenge, Absaetze). Das ist ein Produktionsfehler der
Quelle, kein Extraktionsfehler.

Konsequenz fuer die Kennzahl: **176 Zellen sind 88 distinkte Zellen in 22
Zeilen** (je Zeile vier Arme). Die Zell-Coverage darf nicht als Verdopplung
gelesen werden, und Zellen sind keine unabhaengigen Beobachtungen.

## 7. Geometrische Kennzahlen (reproduziert aus Phase E2)

| Groesse | Table 2 | Table 3 |
|---|---:|---:|
| Textoperationen / `Do`-Operationen | 702 / 0 | 701 / 0 |
| Armlabel-Zeile y | 494,88 | 490,32 |
| Messkopfzeile y | 470,88 | 466,32 |
| Gruppenmitten | 275,04 / 489,66 / 653,76 | identisch |
| Faktorlabel-Residuen | 1,30 / 1,26 / 2,40 / 3,60 pt | identisch |
| Abstand zur zweitbesten Gruppe | 213,32 / 162,84 / 161,70 / 160,50 pt | identisch |
| Slot-Abstaende | 0,12 / 9,60 / 0,12 / 9,60 pt | identisch |
| Bloecke | 3 (20/36/32 Zellen) | 3 (20/36/32 Zellen) |

Neu in E3: Der Watermark `PREPRINT` (y 565,80, x 244,20, Breite 52,01) liegt
mit 4,83 pt Residuum genau auf der Gruppenmitte von `Message Source` und
passierte den reinen 6-pt-Test. Die Faktorlabelsuche ist deshalb auf den
Kopfbereich **unter der Tabellen-Caption** begrenzt (ohne Caption: 45 pt
Band ueber der Armlabel-Zeile). Die fruehere y-Fensterung 440-540 war eine
stille S004-Annahme, die den Watermark zufaellig ausschloss.

## 8. Regression

| Pruefung | Ergebnis |
|---|---|
| Neue Regel-Tests (`test_pdf_content.py`) | 17 passed |
| Bestehende Tabellen-Tests (`test_table_msd.py`, `test_table_msd_geometrie.py`) | unveraendert, passed |
| Volle Suite | **2417 passed, 2 skipped** (664 s, exit 0) |
| Visitor-Pfad (Phase D2) gegen eingefrorene Ausgabe | 120 Zellen, **0 Feldabweichungen** in `tabelle, zeile, arm, spalte, mittelwert, streuung, study, study_y, paar_x, slot_x, abstention, eindeutig` |
| S001 getrennt | Baseline 20 Zellen, 0 Arme; Content-Stream 0 Zellen, 0 Arme |
| S004 getrennt | Baseline 179 Zellen / 3 Arme; D2-Prototyp 120 / 0; Content-Stream 179 Zellen, davon 176 in den Zieltabellen mit Faktor, Stufe und Outcome |

S001 hat keine ANOVA-Kopfstruktur: der neue Pfad gewinnt dort nichts und
verliert nichts. Die Baseline bleibt unveraendert.

## 9. Qualitaetskennzahlen

| Kennzahl | Wert |
|---|---:|
| Zell-Coverage (Zieltabellen, gegen die im PDF sichtbaren Zellen) | 176 / 176 |
| Faktor-/Stufen-Coverage | 176 / 176 |
| Outcome-Coverage | 176 / 176 (ohne Zweizeilenregel: 120 / 176) |
| Eindeutige Arme | 176 / 176 |
| Zuordnungskonflikte | 0 |
| Abstention Rate (Zieltabellen) | 0 / 176 |
| Offene Zellen ohne Grund (gesamtes PDF) | 0 |
| Reason Coverage | 100 % (3 offene Zellen, alle mit Grund) |
| Gold-Praezision (Rohwerte) | 8 / 8 distinkte Zahlen exakt, 2 / 2 Goldzeilen |
| Gold-Abdeckung der Zellen | 4 von 64 Armen (6,25 %) |

## 10. Grenzen

- Nur S004, nur Table 2/3, ein PDF-Erzeuger ohne Rotation und ohne Text in
  Form-XObjects. Andere Layouts sind nicht abgedeckt.
- Die Struktur ist ANOVA-spezifisch (`F`, `Partial`, `M (SD)`). Andere
  Tabellen erzeugen Zellen ohne Faktor und Stufe mit Grund - das ist
  beabsichtigt, aber es ist keine allgemeine Tabellenlosung.
- Einzeilig zentrierte Zeilenlabels werden abstiniert (in S004 nicht
  vorhanden).
- Slots werden seitenweit vereinigt. Table 3, Study 3 hat drei `M (SD)`-Koepfe
  bei vier Datenspalten; die Zuordnung stuetzt sich dort auf die
  Spaltengleichheit, nicht auf einen blockeigenen Kopf.
- Gold deckt nur 2 Outcome-Zeilen ab; die uebrigen 168 Zellen sind
  geometrisch eindeutig, aber nicht gegen Gold geprueft.
- pypdf meldet beim Lesen von `S001.pdf` defekte Objektverweise
  ("Ignoring wrong pointing object"); die Lesung bleibt stabil und liefert
  keine Zellen. Das ist eine Eigenschaft der Datei, nicht des Moduls.
- Der Pfad ist **nicht** aktiviert. `msd_zellen`/`msd_zellen_aus_pdf` rufen
  ihn nicht auf.

## 11. Entscheidung

Die Faktorenebene ist implementiert, die Paritaet ist vollstaendig
(120/120 wiedergefunden, 0 verlorene Zuordnungen), die 56 zusaetzlichen
Zellen sind einzeln erklaert, und die gedruckten Goldwerte stimmen exakt -
inklusive der Faktoridentitaet `Message Source`. Die 176 Zellen sind 88
distinkte Zellen in 22 Zeilen, weil Table 3 eine Dublette ist.

Die Aktivierung bleibt gesperrt, bis sie separat freigegeben ist. Vor einer
Aktivierung ist zu entscheiden, wie der Doppelpfad (Visitor + Content-Stream)
zusammengefuehrt wird: der Content-Stream liefert die Faktorenebene, der
Visitor bleibt fuer Seiten ohne ANOVA-Kopf die einzige Sicht.
