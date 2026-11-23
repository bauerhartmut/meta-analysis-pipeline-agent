# v4 — Spezifikation und Datenverträge

Stand: 23.11.2026 · Phase 0, Schritt 3 · Grundlage: `PHASE0_AUDIT.md`

Verbindlich für alle weiteren Phasen. Änderungen an diesem Dokument sind
versionierte Architekturentscheidungen, keine stillen Anpassungen.

## 1. Architektur

Sieben Stufen mit klarer Verantwortung. Jede Stufe ist einzeln ausführbar und
gibt ein eigenes Artefakt aus; keine Stufe liest Gold.

| Stufe | Verantwortung | Modul (neu) | Ausgabe |
|---|---|---|---|
| 1 Dokumentverständnis | Volltext, Tabellen, Fußnoten, Supplemente als Struktur erhalten | `harness_v4/document/` | `Document` mit stabilen Source-IDs |
| 2 Multi-Channel-Retrieval | Kanäle A–E getrennt suchen und vereinigen | `retrieval/` | `RetrievalHit` je Kanal mit Score und Source-ID |
| 3 Kandidatengenerierung | vier unabhängige Pfade, Vereinigung ohne stilles Überschreiben | `candidates/` | `Candidate` inkl. mehrdeutiger Hypothesen |
| 4 Semantische Rekonstruktion | Endpunkt, Arm, Zeitpunkt, Population, Statistik, Einheit | `semantics/` | typisierte Kandidaten mit Zuordnungsstatus |
| 5 Evidenzprüfung | E1/E2/E3, Reparaturleiter, Audit-Trail | `evidence/` | `EvidenceVerdict` |
| 6 Konfliktauflösung | Widersprüche belegen, auflösen oder offen ausgeben | `resolution/` | `Conflict` mit Ursache |
| 7 Ausgabe | finale Zellen plus Diagnoseartefakte | `orchestration/`, `cli/` | `FinalExtraction`, `RunManifest` |

**Wiederverwendung statt Kopie:** Phase 1 baut auf dem Parser und dem
Evidenzindex aus `harness_v3` auf (Import, keine Änderung). v3 bleibt
eingefroren; v4 schreibt nie in v3-Artefakte. Ein eigener PDF-/XML-Pfad kommt
erst, wenn ein Korpus es verlangt (Phase 2/3), nicht vorab.

Was v4 ausdrücklich **nicht** ist: eine weitere Filterkette auf v3-Zellen.
Die 55 Verluste ohne Kandidaten sind mit Filtern nicht erreichbar.

## 2. Datenverträge

Schema-Version: `v4-models/1`. Alle Objekte sind dataclasses mit
`to_dict()`/`from_dict()`; jedes persistierte Artefakt trägt die Version.

### 2.1 Objekte

| Objekt | Pflichtfelder |
|---|---|
| `SourceRef` | `source_id`, `document_id`, `kind`, `locator`, `text`, `char_start`, `char_end`, `parser_version` |
| `Document` | `document_id`, `title`, `pmcid`, `doi`, `path`, `sha256`, `sections`, `tables`, `footnotes`, `supplements`, `parser_version` |
| `Section` | `section_id`, `heading`, `text`, `page`, `char_start`, `char_end` |
| `Table` | `table_id`, `label`, `caption`, `header_rows`, `rows`, `footnotes`, `page`, `continued_from`, `continued_in` |
| `Cell` | `cell_id`, `text`, `row`, `col`, `row_span`, `col_span`, `header_path`, `row_path`, `footnote_ids` |
| `Candidate` | `candidate_id`, `document_id`, `value_raw`, `value_normalized`, `unit_raw`, `unit_normalized`, `field`, `arm`, `timepoint`, `statistic`, `population`, `endpoint`, `generation_path`, `source_refs`, `status`, `hypotheses` |
| `SemanticHypothesis` | `hypothesis_id`, `endpoint`, `arm`, `timepoint`, `statistic`, `population`, `unit`, `confidence_rule`, `source_refs` |
| `EvidenceVerdict` | `candidate_id`, `evidence_class` (E1/E2/E3), `status`, `checks`, `repair_actions`, `source_refs` |
| `RepairAction` | `step` (1–8), `query`, `found`, `source_refs`, `semantic_ok`, `reason` |
| `Conflict` | `conflict_id`, `field`, `arm`, `cause`, `competing`, `resolved`, `reason` |
| `FinalExtraction` | `record_id`, `cells`, `status`, `provenance`, `diagnostics` |
| `RunManifest` | `run_id`, `config_hash`, `model`, `prompt_sha`, `parser_version`, `schema_version`, `records`, `split_manifest_sha`, `oracle`, `started`, `finished` |

### 2.2 ID-Regeln

- **Source-ID** ist stabil und auflösbar:
  `{document_id}#table:{table_no}/row:{r:02d}/col:{c:02d}` bzw.
  `{document_id}#section:{slug}/{para:03d}`. Sie ändert sich nicht, wenn eine
  andere Stufe neu läuft; nur ein anderer Parserstand ändert `parser_version`.
- **Candidate-ID** ist global eindeutig:
  `{document_id}|{generation_path}|{seq:05d}` mit einem Zähler über den
  gesamten Lauf. `assert_unique_candidate_ids()` bricht bei Duplikat ab
  (`DuplicateCandidateId`), bevor eine Metrik berechnet wird.
- **Run-ID** = UTC-Zeitstempel + Config-Hash. Sie verbindet Manifest,
  Antworten und Metrikbericht.

### 2.3 Invarianten

1. Goldwerte erreichen keinen Produktivpfad; nur `evaluation/` liest Gold.
2. Keine stillen Dict-Überschreibungen: Vereinigungen sind listenbasiert, jede
   Kollision wird protokolliert oder bricht ab.
3. Rohdaten und Originalantworten sind unveränderlich archiviert.
4. Jede Ablehnung, Reparatur und Konfliktentscheidung hat einen
   maschinenlesbaren Grund.
5. Unvollständige Modellantworten sind `incomplete`, nie „leere Extraktion“.
6. Läufe sind fortsetzbar; abgeschlossene Records werden nicht unbemerkt
   verändert (Checkpoint mit Config-Fingerabdruck).
7. Jede Transformation trägt `version` und `parser_version`.

## 3. Status- und Evidenzmodell

### 3.1 Status (§5.3)

| Status | Bedeutung | Ausgabe |
|---|---|---|
| `verified` | direkter, ausreichender Beleg | akzeptieren |
| `verified_with_context` | Beleg über mehrere Stellen/Kontext | akzeptieren, Provenienz vollständig |
| `ambiguous` | mehrere plausible Zuordnungen | nicht als eindeutig ausgeben; Hypothesen erhalten |
| `conflicting` | Quellen/Kandidaten widersprechen | Konfliktauflösung, sonst offen ausgeben |
| `unsupported` | keine ausreichende Evidenz nach Reparatur | nicht ausgeben, Grund speichern |
| `not_found` | nach dokumentierter Suche keine Quelle | als fehlend mit Suchprotokoll ausweisen |

### 3.2 Evidenzklassen

- **E1** Zellbeleg: Wert in identifizierter Zelle, Kontext über Struktur
  (Zeilenschild, Header-Pfad).
- **E2** Kontextbeleg: Wert in Prosa, Satz nennt Endpunkt, Arm und Zeitpunkt.
- **E3** Zusammengesetzt: Wert in einer Stelle, Zuordnung aus anderer
  (Kopfzeile, Fußnote, Armdefinition) — beide Source-IDs bleiben erhalten.

### 3.3 Reparaturleiter (§5.2, verbindliche Reihenfolge)

1. Originalfundstelle erneut prüfen (Position und Text).
2. Benachbarte Zellen, Zeilen, Kopfzeilen, Tabellenfortsetzungen.
3. Fußnoten und Referenzen der Zelle.
4. Wert im gesamten Dokument suchen, **alle** Fundstellen sammeln.
5. Passende Prosaabschnitte und Tabellenverweise.
6. Supplemente/verknüpfte Dokumente, sofern vorhanden.
7. Semantik erneut prüfen (Endpunkt, Arm, Zeitpunkt, Population, Statistik,
   Einheit), Konflikte dokumentieren.
8. Erst danach Status setzen.

Ein Vorkommen desselben Zahlenstrings allein ist **kein** Beleg. Jede Stufe
schreibt eine `RepairAction`; ohne Protokoll kein `verified_with_context`.

## 4. Metriken

Zähler, Nenner und Filter sind Teil des Vertrags. `G` = Goldzellen des
Auswertungsumfangs (numerisch, `field`+`arm`), Toleranz `1e-6`.

| Metrik | Zähler | Nenner | Filter |
|---|---|---|---|
| Document Coverage | vollständig verarbeitete Dokumente | alle Dokumente im Lauf | `status ∈ {ok, partial}` getrennt gezählt |
| Retrieval Recall | Goldzellen mit mindestens einer Fundstelle im passenden Kanal, deren Text den Wert enthält | `|G|` | je Kanal separat; Diagnose, nie Produktivsignal |
| Candidate Recall | Goldzellen mit mindestens einem Kandidaten gleichen Schlüssels und Werts | `|G|` | je `generation_path` separat |
| Semantic Accuracy | Kandidaten mit richtigem Endpunkt/Arm/Zeitpunkt/Population/Statistik | Kandidaten mit treffendem Wert | nur Merkmale, die Gold annotiert; sonst `nicht messbar` |
| Value Accuracy | Kandidaten mit richtigem normalisiertem Wert und Einheit | Kandidaten mit richtigem Schlüssel | Einheitenvergleich dokumentiert |
| Evidence Accuracy | akzeptierte Kandidaten mit korrektem Wert- **und** Kontextbeleg | akzeptierte Kandidaten | E1/E2/E3 getrennt |
| Verification Recall | akzeptierte korrekte Kandidaten | alle korrekten Kandidaten | enthält fälschlich verworfene |
| Verification Precision | korrekte akzeptierte Kandidaten | alle akzeptierten | — |
| Final Precision/Recall/F1 | unverändert | unverändert | Zellmetrik des Ports (Greedy, Goldreihenfolge) |

Zusätzlich: `E2E` und `conditional` getrennt, Fehlerklassen nach §15 des
Auftrags, Aufschlüsselung nach Dokument, Endpunkt, Quelltyp, Pfad.

**Wichtig:** `yun699` annotiert nur `field`, `arm`, `value`. Semantic Accuracy
für Zeitpunkt/Population/Statistik ist dort **nicht** messbar und wird als
`nicht messbar` ausgewiesen, nicht geschätzt.

## 5. Oracle-Experimente

Vier Oracles, ausschließlich Diagnose, `RunManifest.oracle = true`, getrennt
von Produktivmetriken berichtet: `oracle_retrieval`, `oracle_candidates`,
`oracle_semantics`, `oracle_evidence`. Jedes ersetzt genau eine Stufe durch
Gold und beantwortet die im Auftrag §9 genannte Frage. Oracle-Zahlen dürfen
nie als v4-Leistung zitiert werden.

## 6. Ablationen

| Variante | Retrieval | Kandidaten | Semantik | Evidenz |
|---|---|---|---|---|
| A Referenz | v2-artig | v2-artig | einfach | aus |
| B | Multi-Channel | v2-artig | einfach | aus |
| C | Multi-Channel | v4 | erweitert | aus |
| D | Multi-Channel | v4 | erweitert | aktiv |
| E | Multi-Channel | v4 | erweitert | aktiv + Reparatur |

Alle Varianten auf identischen Records, identischem Gold und identischen
Matchingregeln; keine nachträgliche Record-Auswahl.

## 7. Splits und Schutz

- v3-Validation (195, F1 0,3898) und der bisherige Holdout werden **nicht**
  für v4-Entwicklung oder -Auswahl benutzt. Sie bleiben als historische
  Messungen unverändert.
- v4 braucht einen neuen Korpus mit eigenem Dev-/Validation-/Test-Split auf
  Dokumentebene, Manifest und Hashes versioniert. Der Test wird erst nach
  Abschluss der Entwicklung freigegeben.
- Gold, Matching und Metrikdefinition bleiben unverändert. Vor und nach jeder
  Phase werden die Hashes aus `data/harness_v4/phase0/inventar.json` geprüft.

## 8. Phasenplan

| Phase | Umfang | Abnahme | Messgröße |
|---|---|---|---|
| 0 | Audit, Einzelfälle, Spezifikation | `PHASE0_AUDIT.md`, dieses Dokument | 167 Fälle belegt, 199/101/265 reproduziert |
| 1 | Dokumentmodell, Tabellenhierarchie, Source-IDs | Tests für mehrstufige Köpfe, Fortsetzungen, Fußnoten; stabile IDs über zwei Parseläufe | 0 Strukturverluste auf Fixtures |
| 2 | Multi-Channel-Retrieval, Query Expansion | Kanalmetriken, Recall-Audit | Retrieval Recall je Kanal |
| 3 | vier Kandidatengeneratoren | pfadweise Ablation, Candidate Recall | Anteil der 55 Fälle, die einen Kandidaten bekommen |
| 4 | semantische Rekonstruktion | Tests für Kopfhierarchie, Arm, Zeitpunkt, Statistik, Population | Semantic Accuracy |
| 5 | Evidenz, Reparatur, Konflikte | Tests E1/E2/E3, falsche Stelle, gleiche Zahl an falscher Stelle | Evidence Accuracy, Repair-Erfolg |
| 6 | Harness, Oracle, neuer Korpus, Bericht | Metrikreproduktion, Ablationen, unabhängiger Test | Final P/R/F1 |

Kein Phasensprung bei nicht erfüllter Abnahme.

## 9. Testmatrix (Auftrag §12)

| Testfall | Erwartung | Phase | Testdatei (geplant) |
|---|---|---|---|
| Mehrstufiger Spaltenkopf | Wert dem übergeordneten Arm/Zeitpunkt zugeordnet | 1/4 | `test_v4_document.py`, `test_v4_semantics.py` |
| Tabellenfortsetzung Folgeseite | Kopf-/Zeilenkontext verknüpft | 1 | `test_v4_document.py` |
| Wert nur in Prosa | E2-Kandidat mit Satzkontext | 3/5 | `test_v4_candidates_prose.py` |
| Wert in Tabelle, Kontext in Fußnote | E3 mit beiden Source-IDs | 5 | `test_v4_evidence.py` |
| Gleiche Zahl an falscher Stelle | kein Beleg allein durch Zahlenmatch | 5 | `test_v4_evidence.py` |
| Wert nicht an erster Fundstelle | Reparatur findet Alternative, prüft Semantik | 5 | `test_v4_repair.py` |
| Zwei plausible Arme | `ambiguous` oder mehrere Hypothesen | 4 | `test_v4_semantics.py` |
| Baseline vs. Follow-up | explizit unterschieden | 4 | `test_v4_semantics.py` |
| Change from baseline negativ | nicht pauschal verworfen | 4 | `test_v4_semantics.py` |
| Prozent vs. Mittelwert | Statistiktyp entscheidet | 4 | `test_v4_semantics.py` |
| Doppelte Candidate-ID | harter Fehler vor Metrik | 3 | `test_v4_candidates.py` |
| Timeout/429/503 | getrennte Fehlerklasse, Retry, Resume | 6 | `test_v4_orchestration.py` |
| Abgeschnittenes JSON | `incomplete`, kein Nulltreffer | 6 | `test_v4_orchestration.py` |
| Gold-Leakage | Produktivmodule ohne Goldzugriff | 6 | `test_v4_leakage.py` |

Zusätzlich Regressionstests je dokumentierter Fehlerklasse aus
`PHASE0_AUDIT.md` §4, mit Fixtures aus den echten Fällen (`yun2024:194`,
`yun2024:550`–`555`, `PMC4574984`).

## 10. Offene Fragen (im Bericht markiert, nicht stillschweigend entschieden)

1. **Neuer Korpus:** Woher (Datenbanken, Lizenz, Volltexte)? Ohne ihn sind die
   Zielwerte nicht auf unabhängigen Daten belegbar. Beschaffung braucht
   Freigabe (Netz, Kosten).
2. **Supplemente:** Im 699er-Korpus nicht vorhanden. Kanal E bleibt
   `not_available`; ein neuer Korpus müsste sie mitbringen, sonst ist §4.2 E
   nicht prüfbar.
3. **Modell für Semantik/Konflikte:** konfigurierbar; welches Modell, welches
   Budget je Record? Eskalationsregeln (§6) entscheiden, wann überhaupt
   aufgerufen wird.
4. **Population/Zeitpunkt-Gold:** im Yun-Gold nicht annotiert; Semantic
   Accuracy dafür ist erst mit neuem Korpus oder manueller Annotation messbar.

## 11. Empfehlung

Phase 1 jetzt bauen, aber auf die zwei belegten Schwachstellen zugeschnitten:
hierarchische Kopfzeilen (17 Fälle) und Tabellenfortsetzungen (14 Fälle ohne
Kandidat trotz Zellwert). Der Prosa-Kanal (Phase 3) bleibt der größte Hebel
(55 Fälle), braucht aber das Dokumentmodell als Grundlage.
