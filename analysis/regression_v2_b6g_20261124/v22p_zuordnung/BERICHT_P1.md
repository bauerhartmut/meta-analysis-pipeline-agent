# Auftrag P1: XML-Tabellenstruktur und Kandidatenextraktion

Stand: 26.11.2026. Referenzwertfreie Extraktion, getrenntes Scoring. Kein Netz,
keine Modellaufrufe, keine Aenderung an V2.0 oder am Scorer.

## 1. Was gebaut wurde

| Datei | Inhalt |
|---|---|
| `public_benchmark/extended_benchmark/xmlkandidaten/parser.py` | Toleranter XML-Leser (ElementTree, Rueckfall HTML-Parser), Rasterbau aus `thead`/`tbody`/`tfoot`, `rowspan`/`colspan`, Header-Ketten je Spalte, Abschnitts- und Tabellenzuordnung |
| `public_benchmark/extended_benchmark/xmlkandidaten/kandidaten.py` | Zahlenkandidaten je Rasterzelle mit Strukturherkunft, Parser-Konfidenz, Strukturbericht |
| `public_benchmark/tests/test_xmlkandidaten.py` | 13 Tests (8 Strukturfaelle, Trenner, Konfidenz, Gold-Isolation, P0-Regression) |
| `v22p_01_kandidaten.py` | Extraktionslauf ueber alle XML-Dokumente (referenzwertfrei) |
| `v22p_01_pruefset.py` | **getrenntes** Scoring gegen die 196 Zellen |

Keine pauschale Header-Versatzheuristik: die Header-Kette kommt aus den
tatsaechlichen Kopfzeilen der Spalte, Spans werden im Raster aufgeloest.

## 2. Ergebnisse (Strukturmetriken)

| Groesse | Wert |
|---|---|
| verarbeitete Dokumente | **120** (davon 28 mit Zellen aus O, 26 ohne jede Tabelle) |
| erkannte Tabellen | **334** (325 ok, 9 Warnung, 0 defekt) |
| Tabellen nur als Abbildung (`table-wrap` mit Grafik, ohne `<table>`) | **59** |
| Rasterzellen | 30.271 |
| numerische Kandidaten | **28.977** (86,8 je Tabelle) |
| Kandidaten mit rekonstruierter Header-Kette | **28.147** (97,14 %) |
| Kandidaten mit Statistik-Label (SD/SE/CI/n/%/p) in Kopf oder Zelle | 19.966 (68,9 %) |
| Tabellen mit echten Spans (rowspan/colspan > 1) | 194 |
| Tabellen ohne Kopfzeile | 6 |
| **Header Accuracy** | **0,9714** |
| **Structural Integrity** (Tabellen ohne Warnung) | **0,9731** |
| **Parsing Failure Rate** (Dokumente / Tabellen) | **0,0 / 0,0** |

Warnungen (vollstaendig): 6x "ohne Kopfzeile", 4x "Rasterluecken" (je Tabelle
gezaehlt). Keine XML-Parsefehler: alle 120 Dateien lesen sich mit
ElementTree; der HTML-Rueckfall greift nur im Test (defektes XML).

## 3. Candidate Recall (getrenntes Scoring)

Definition: Goldzahl steht in einer XML-Tabelle des Dokuments als Kandidat.

| Auswahl | Zellen | als Kandidat | Recall |
|---|---:|---:|---:|
| Pruefset (46 `vorhanden_im_text`) | 46 | **1** | **0,022** |
| P0-Anker (20 `derived`, Gold = SD) | 20 | 0 | 0,0 (erwartet, Gold ist abgeleitet) |
| uebrige 130 | 130 | 14 | 0,108 |
| alle 196 | 196 | **15** | **0,077** |

Das deckt sich exakt mit dem XML-Abgleich aus O: **dieselben 15 Zellen**, alle
mit Header-Kette und Statistik-Label. Kein Zufallstreffer darunter.

## 4. Die 46 Pruefdatensaetze: das Set ist strukturell leer

Das wichtigste Ergebnis. Von 46 Zellen steht genau **eine** Zahl in einer
XML-Tabelle. Aufschluesselung der 46:

| Dokument | Zellen | Befund |
|---|---:|---|
| PMC5459456 | 32 | Gold 8 stammt aus einem Literaturverweis `[8]`, nicht aus einer Tabelle - die Zellen sind Zitationsartefakte |
| PMC3214395 | 10 | Dokument hat **keine** XML-Tabelle (3 `table-wrap`, nur Grafik) - Zahl existiert nur im Bild |
| PMC4709985 | 1 | Gold 89 kommt aus dem Satz "89 % indicated ..." - Prosa |
| PMC4987981 | 2 | Gold 37 in Prosa, nicht in Tabellen |
| PMC4574984 | 1 | Gold 231 steht in Tabelle 1 als "231 (70.9%)" - dort aber als **Maenneranteil**, nicht als Gruppengroesse; die Tabelle nennt N = 326 je Arm. Vermutlich ein Goldfehler, kein P1-Fehler |

Konsequenz: **das 46er-Set taugt nicht als Pruefstein fuer die Zuordnung.** Es
misst Zitations- und Prosaartefakte, nicht Tabellenbindung. Fuer P2 braucht es
ein neues Pruefset (Vorschlag unten).

## 5. Der eigentliche Gewinn: die P0-Eingaben sind vollstaendig da

Fuer die 20 Ableitungen aus O wurde geprueft, ob der **SE-Wert** (die Eingabe
der Rechnung, nicht der Goldwert) als Kandidat mit SE-Label im XML steht:

**20 von 20** - jeder SE-Wert ist als Kandidat vorhanden, mit Header-Kette, die
SE nennt (z. B. `pone.0137824.t001`, Spalte "Mean (SE)").

Damit ist die Kette XML -> Kandidat -> Formel ohne Referenzwerte belegbar; was
fehlt, ist allein die Auswahl der richtigen Zeile (P2).

## 6. Tests

```
python -m pytest public_benchmark/tests/test_xmlkandidaten.py -q
13 passed
```

Abgedeckt: einzeiliger Kopf, mehrzeiliger Kopf, verbundene Zellen (rowspan im
Kopf, rowspan in Datenzeilen), fehlender Kopf, verschachtelte Tabelle, defektes
XML (Rueckfall), Sonderzeichen (`&#177;` -> ±, `&#8211;` -> –, Ersatzzeichen als
Warnung), mehrere Kennzahlen je Zelle, Zahlentrenner (1,234.5 / 1.234,5),
Zeilenlabel, Konfidenz, **Gold-Isolation** (Quelltext der Module enthaelt
weder "gold" noch "records/" noch Netz-Bibliotheken) und die Regression der 20
P0-Anker.

## 7. Gold-Isolation (technisch)

- `v22p_01_kandidaten.py` liest nur `raw_data/.../xml/*.xml`; es oeffnet keine
  Record-Datei und keine Zellenliste.
- Die Module unter `xmlkandidaten/` enthalten laut Test keinen Bezug auf
  Referenzwerte oder Record-Pfade.
- Referenzwerte liest ausschliesslich `v22p_01_pruefset.py` (Scoring) - es
  wird von der Extraktion nicht importiert.

## 8. Grenzen und bekannte Fehlerfaelle

1. **Nur Tabellen, keine Prosa.** 89 % der 196 Zellen tauchen in Tabellen gar
   nicht auf; Prosa-Kandidaten sind bewusst nicht Teil von P1.
2. **59 Tabellen liegen nur als Abbildung vor.** Ohne Vision/OCR sind sie nicht
   erreichbar; das ist der harte Rest fuer die Dokumentenverarbeitung.
3. **Zahlen in Zellen sind nicht typisiert.** `231 (70.9%)` liefert zwei
   Kandidaten ohne Aussage, welche die Gruppengroesse ist - das ist P2.
4. **Rasterluecken** (4 Tabellen): Zellen ohne Anker bleiben `None`; sie werden
   als Warnung gefuehrt, nicht stillschweigend gefuellt.
5. **Zitationszahlen** (`[8]`, hochgestellte Referenzen) werden als Kandidaten
   gefuehrt, wenn sie in Tabellenzellen stehen; in Prosa entstehen sie nicht.
   Innerhalb von Zellen ist die Verwechslung mit Messwerten moeglich.
6. **Keine Verschachtelung im Bestand** (0 Faelle) - der Fall ist getestet, aber
   nicht durch Echtdaten belegt.
7. **Kein tfoot im Bestand** - der Zweig ist implementiert, aber ungetestet an
   Echtdaten (nur im Unit-Test ueber thead/tbody abgedeckt).
8. Die 15 Tabellentreffer sind Zahlenvorkommen, keine belegte Zuordnung.

## 9. Vorschlag fuer das P2-Pruefset

Statt der 46 Zellen: die **20 P0-Eingaben** (SE-Werte, nachweislich in Tabellen)
als positiver Anker plus eine Stichprobe aus den 15 Tabellentreffern. Beides ist
strukturell belegt; die 46 bleiben als Negativbefund dokumentiert.

## 10. Reproduktion

```
python analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_01_kandidaten.py
python analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_01_pruefset.py
```

Vollstaendige Kandidaten: `public_benchmark/extended_benchmark/runs/v22p_01_kandidaten.jsonl`
(12,3 MB, gitignoriert). Kompakt im Repo: `v22p_01_struktur.json`,
`v22p_01_kandidaten_stichprobe.json` (400 Kandidaten, Seed 20261126),
`v22p_01_pruefset.json`. Beide Laeufe sind deterministisch (keine Zufallsanteile
ausser der Stichprobe mit festem Seed).
