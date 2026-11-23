# Phase 1 — Dokument- und Quellenmodell (v4)

Stand: 23.11.2026 · Auftrag §11 Phase 1 · Abnahme: Unit-/Integrationstests,
stabile Referenzen, keine Strukturverluste.

## 1. Was gebaut wurde

| Baustein | Datei | Aufgabe |
|---|---|---|
| Datenverträge | `research_agent/harness_v4/models.py` | `v4-models/1`: `SourceRef`, `SectionSpan`, `CellModel`, `TableModel`, `DocumentModel` |
| Dokumentaufbau | `research_agent/harness_v4/document/build.py` | Text → Struktur, Source-IDs, Kopfhierarchie, Fortsetzungen, Fußnoten |
| CLI | `research_agent/harness_v4/cli.py` | `inspect` baut und prüft ein Dokument, schreibt JSON |
| Tests | `research_agent/tests/test_harness_v4_document.py` | 7 Tests auf Fixtures und echtem Korpus |
| Korpusbericht | `scripts/v4_phase1_dokumentbericht.py` | baut alle 120 Dokumente, prüft sie, schreibt `data/harness_v4/phase1/dokumentmodell.json` |

v3 wird **importiert, nicht verändert**: `parse_markdown`/`parse_jats` und die
Zelltypen kommen aus `harness_v3`. v4 schreibt nie in v3-Artefakte.

## 2. Was v4 gegenüber v3 ergänzt

### 2.1 Spanner-Kopfzeilen

Eine Zeile wie

```
| | Intervention | | | Comparator | | |
| | n | Mean | SD | n | Mean | SD |
```

war für den v3-Parser keine Kopfzeile: `_is_header_row` verlangt eine belegte
Zelle für jede Wertspalte, und die Lücken dazwischen sind leer. Damit wurde der
Spanner zur **Datenzeile** und die Armzuordnung verlor ihre oberste Ebene.

v4 befördert höchstens zwei führende Textzeilen zur Kopfzeile, wenn sie
mindestens zwei belegte Zellen, eine Lücke und keine Zahl enthalten, und
vererbt jede belegte Kopfzelle nach rechts bis zur nächsten belegten Zelle.
Ergebnis: `header_path` je Zelle, z. B. `["Intervention", "Mean"]` — genau die
Information, die in den 17 Armfällen aus Phase 0 fehlte.

### 2.2 Fortsetzungssegmente

v3 führt `Table 2 (continued)` bereits zusammen und verliert dabei die Grenze.
v4 rekonstruiert sie aus der `(continued)`-Caption innerhalb der Tabelle
(Zeichenposition → erste Zeile danach) und aus einer im Datenblock wiederholten
Kopfzeile. Die Segmente stehen als `segments` mit `row_start`, `rows` und
Quellen-ID in der Tabelle; die Zeilen bleiben vollständig erhalten.

### 2.3 Fußnotenbindung

v3 verwirft bei `* Adjusted for age.` den Marker, bevor er geprüft wird
(`_footnote_marker` entfernt führende `*`), und erkennt die Zeile deshalb
nicht. v4 liest den Block direkt unter dem Tabellenende (max. 800 Zeichen,
Abbruch bei zwei Leerzeilen, Überschrift oder neuer Tabelle) und bindet
Marker, die in einer Zelle stehen, an genau diese Zelle.

### 2.4 Stabile, prüfbare Source-IDs

```
{document_id}#section:{slug}/{nr}
{document_id}#table:{nr}
{document_id}#table:{nr}/header
{document_id}#table:{nr}/row:{r}/col:{c}
{document_id}#table:{nr}/footnote:{nr}
```

`DocumentModel.verify()` prüft für jede Quelle: ID auflösbar, Text an
`char_start:char_end` wörtlich identisch (bei Zellen und Abschnitten), keine
doppelte ID. Zeilen tragen bewusst **keine** Offsets: eine Zeile ist ein
zusammengesetzter Text aus Zellen und Trennzeichen, keine zusammenhängende
Stelle. Die Wörtlichkeit trägt die Zelle.

## 3. Testergebnis

```
pytest research_agent/tests/test_harness_v4_document.py \
       research_agent/tests/test_harness_v3_*.py -q
→ 142 passed
```

Die sieben v4-Tests decken ab: Spanner-Vererbung, Vererbung nur zwischen
belegten Zellen, Fortsetzung, Fußnotenbindung, stabile/auflösbare IDs, keine
Strukturverluste, Wörtlichkeit auf einem echten Korpusdokument.

## 4. Korpuslauf (120 Dokumente)

| Größe | Wert |
|---|---:|
| Dokumente | 120 |
| `verify()` ok | **120 / 120** |
| Tabellen | 243 |
| Zellen | **20 611** |
| Tabellen mit mehrstufigem Kopf | 117 |
| Tabellen mit Fortsetzungssegment | 1 |
| Fußnoten | 48 |
| Zellen ohne Kopfpfad (Spalte vor erster belegter Kopfzelle) | 98 |

Alle 20 611 Zellen liegen wörtlich an ihrer gespeicherten Position; kein
Dokument hat ein Problem gemeldet. Die 98 Zellen ohne Kopfpfad werden nicht
erfunden: eine Spalte links der ersten belegten Kopfzelle hat keine belegte
Ebene.

## 5. Grenzen

- **Nur Markdown getestet.** Der JATS-Pfad ist angebunden, aber im Korpus
  nicht vorhanden; ein XML-Fixture fehlt noch.
- **Keine Seitenzahlen.** Der Yun-Korpus ist Markdown ohne Seitenmarker;
  `page` bleibt `None`. PDF-Seiten kommen erst mit einem PDF-Korpus.
- **Supplemente fehlen.** 213 Records erwähnen sie, im Korpus liegen nur 120
  Hauptdokumente. `supplements_status = "not_available"` ist ehrlich, Kanal E
  bleibt in Phase 2 leer und wird nicht simuliert.
- **Fortsetzungen sind selten.** Nur eine im Korpus; der Mechanismus ist
  getestet, aber nicht breit belegt.
- **Kopfpfad-Heuristik.** Spanner-Vererbung ist eine Strukturregel, keine
  Layout-Analyse; bei falsch gesetzten Lücken kann sie zu weit vererben. Sie
  ist deshalb deterministisch und je Zelle im JSON nachprüfbar.

## 6. Abnahmekriterien Phase 1

| Kriterium | Beleg | Status |
|---|---|---|
| Unit-/Integrationstests | 142 grün (7 neu) | erfüllt |
| Stabile Referenzen über zwei Parseläufe | `test_source_ids_sind_stabil_und_aufloesbar` | erfüllt |
| Keine Strukturverluste | `StructureLoss`-Guard; 20 611 Zellen, 120/120 ok | erfüllt |
| Datenverträge versioniert | `v4-models/1`, `v4-document/1` | erfüllt |
| Gold/Holdout/Validation unverändert | kein Schreibpfad, Hashes aus Phase 0 | erfüllt |

## 7. Empfehlung

Phase 2 (Multi-Channel-Retrieval) beginnen, aber zuerst den **Prosa-Kanal** als
eigenständigen Kanal messen: 55 der 167 Verluste aus Phase 0 haben keinen
Kandidaten, obwohl der Wert im Text steht. Der Tabellenkanal kann dabei auf dem
jetzt vorhandenen `header_path` aufsetzen, statt Spalten erneut zu raten.
