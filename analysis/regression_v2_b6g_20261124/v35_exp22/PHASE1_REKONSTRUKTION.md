# E22 Phase 1 — Rekonstruktion des unveränderten Harness

Datum: 2026-11-27 · Strang: `v35_exp22` · keine Änderung an der Pipeline

Grundlage: Code `research_agent/harness_v3/` (unverändert, Stand `bcdbf9c`) und der
Zensus über alle 379 Dev-Records (`e22_phase1.json`, `e22_phase1_dokumente.jsonl`).
Der Zensus ruft ausschließlich bestehende Harness-Funktionen auf; er instrumentiert
sie, ohne ihr Verhalten zu ändern.

## 1. Datenfluss

| Stufe | Funktion | Datei:Zeile | Eingabe → Ausgabe |
| --- | --- | --- | --- |
| 0 Dokumentpfad | `load_document` | `pipeline.py:45` | Record-Pfad → Text, Parser (`jats` bei `.xml`, sonst `markdown`) |
| 1 Ingestion | `document_id_for` | `pipeline.py:48` | Record → Dokument-ID |
| 2 Parsing | `parse_document` | `pipeline.py:96` | Text → `ParsedDocument` (Abschnitte, Tabellen, Fußnoten) |
| 3 Evidenzindex | `EvidenceIndex.from_parsed` | `pipeline.py:97` | Abschnitte/Tabellen → Einheiten mit ID, Position, Hash |
| 4 Retrieval | `retrieve_record` | `pipeline.py:104` | Record-Merkmale → Fundstellen je Feld |
| 5 Kandidaten | `extract_candidates` | `pipeline.py:108` | Tabellen (+ optionaler Extraktor) → `Candidate` je (Feld, Arm) |
| 6 Verifikation | `verify_all` | `pipeline.py:112` | Kandidat + Einheit → `VerificationResult` (vier schaltbare Prüfungen) |
| 7 Konflikte | `resolve_all` | `pipeline.py:117` | Kandidaten + Verifikationen → `Resolution` (FOUND nur bei einer Auflösung) |
| 8 Regeln | `validate_candidates` / `apply_rules` | `pipeline.py:118–119` | Befunde → blockierte Kandidaten |
| 9 Semantik | `detect_design` / `semantic_findings` | `pipeline.py:121, 144` | Design, Statistik, Einheit → Befunde |
| 10 Ausgabe | `FinalCell`, `RecordResult` | `pipeline.py:127–171` | Zellen mit Zustand, Beleg, Befunden |
| 11 Bewertung | `score_cells` | `evaluation.py` | Predictions + Records → TP/FP/FN, F1 |

## 2. Wo Information verloren geht (gemessen)

Zensus über 379 Records, 67 verschiedene Dokumente:

| Messpunkt | Wert |
| --- | --- |
| Dokumente ohne geparste Tabelle | 29 von 67 (43,3 %) |
| Numerische Tabellenzellen (ohne Spalte 0) | 41 706 |
| davon als P-Wert/CI/Total-Spalte verworfen | 2 230 |
| davon ohne erkennbaren Arm verworfen | 23 884 |
| … davon trotz eines Armnamens im Kopf/Zeile | 1 741 |
| Kandidatenpfad erreicht | 15 592 |
| davon ohne Größe im Spaltenkopf (Rückfall über Zellform) | 7 866 |
| davon Arm aus dem E18-Lexikon statt aus dem Kopf | 5 022 |
| erzeugte Kandidaten mit Wert | 15 335 |
| Endzellen (8 Felder × 379 Records) | 3 032 |
| `FOUND` | 101 (3,3 %) |
| `CONFLICTING_EVIDENCE` | 369 |
| `INSUFFICIENT_EVIDENCE` | 378 |
| `NOT_FOUND` | 2 182 |
| `AMBIGUOUS` | 2 |

Vier Verluststellen mit konkreter Ursache:

1. **Parsing (`parsing.py:201`, `PIPE_ROW_RE` Zeile 55):** eine Tabelle existiert nur,
   wenn eine Pipe-Zeile mit führender und schließender `|` folgt. 43 % der Dokumente
   liefern so keine Tabelle; ihre Zahlen bleiben Fließtext.
2. **Armbindung (`candidates.py:268`):** `arm_from_header` verlangt den Armnamen im
   Kopf oder Zeilenschild. 23 884 Zahlzellen fallen hier heraus, 1 741 davon, obwohl
   ein Armname im Text steht (dann greift die Wortfilterung `_name_in` nicht).
3. **Größenart (`candidates.py:276, 282`):** fehlt die Größe im Kopf, entscheidet die
   Zellform (`events` bei binärem, sonst `mean`). 7 866 Kandidaten entstehen so; die
   Größe ist damit geraten, nicht gelesen.
4. **Auflösung (`conflicts.py:127–149`):** mehrere belegte Kandidaten für dasselbe
   (Feld, Arm) ergeben `CONFLICTING_EVIDENCE` (369 Zellen), nicht den besten. Diese
   Zellen sind bewusst nicht `FOUND`.

## 3. Zeitpunkt

`Candidate.timepoint` entsteht in `candidates.py:_timepoint_from` ausschließlich aus
einem Token im Spaltenkopf oder in der Tabellen-Caption (`TIMEPOINT_TOKEN`). Es gibt
keine geordnete Zeitpunktliste je Dokument und keine Prüfung gegen die Yun-Regel
„primärer Zeitpunkt, sonst der zuletzt berichtete“. Der Zensus zeigt: für die meisten
Tabellen trägt weder Kopf noch Caption ein solches Token.

## 4. Goldkonvention gegen Harness-Ausgabe

Der Harness liest `markdown_v2`-Volltexte. Die Experimente E17–E20 lesen zusätzlich
JATS-XML (`v25_recovery.xml_laden`) als Diagnosekanal; das ist **nicht** der
Produktionspfad. Zwei Konventionsunterschiede sind belegt:

* Gold notiert Werte gerundet (`2.5`), die Quelle ausführlicher (`2.50`). Jeder
  Zeichenkettenvergleich scheitert daran; E22 vergleicht numerisch.
* Gold führt `raw`-Werte, die im Dokument nicht vorkommen (rückgerechnete
  Standardabweichungen, aus Prozenten berechnete Ereigniszahlen). In der
  repräsentativen Stichprobe betrifft das 4 von 50 Fällen.

## 5. Invarianten, die E22 nicht verändert

Gold, Scorer, Matching, Toleranz (`1e-6`), Baseline und alle Ergebnisdateien aus
E17–E20 bleiben unverändert. E22 schreibt ausschließlich in `v35_exp22/`.
