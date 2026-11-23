# Phase III – Rang-1-Vorpruefung: Outcome-Block-Parsing (read-only, verworfen)

Stand: 24.11.2026 · Basis B6g unveraendert · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung, kein Code-Commit, keine Datei
geaendert (nur dieses Dokument neu).

## 1. Fragestellung

Rang 1 (aus `PHASE_III_ABSCHLUSS.md`, Abschnitt 5.2): Outcome-Block-Parsing –
welche Tabellenzeilen gehoeren zu welchem Endpunkt – nur dann angehen, wenn
vorab ein konkretes Beispiel belegt, dass Blockwissen final durch Binder,
Evidenz und Resolution bis `resolved` auf dem Goldfeld kommt. Sonst verwerfen
statt ausbauen. Dieselbe Vorbedingungslogik wie P1/P2/P3 und Rang 2
(`PHASE_III_RANG2_ARTEFAKTFILTER.md`: Messung nur bei belegtem Beispiel,
kein Pool-F1-Erfolg ohne gepaarte Dokumentwirkung).

## 2. Methode (nur lesend plus in-memory-Orakel, danach verworfen)

- Strukturbeleg read-only: `build_document` auf
  `public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2/PMC2972614.md`
  (Tabelle 2, Records 21–29). Blockkoepfe (`VAS`, `Shoulder flexion`,
  `Shoulder extension`, `Shoulder abduction`, `Shoulder adduction`,
  `Shoulder internal rotation`, `Shoulder external rotation`, `SPADIpain`,
  `SPADIdisability`, `SPADItotal`) sind eigene Ein-Zellen-Zeilen (Zeilen 0,
  4, 8, 12, 16, 20, 24, 28, 32, 36); Datenzeilen (`Baseline`,
  `Posttreatment`, `p`) tragen nur `Posttreatment (mean±SD)` als
  `row_path`, der Blockkopf geht verloren (geprueft an Zeilen 0/1/2/4/5/6).
  `_endpoint_texts` (`binder.py`) kennt fuer Tabellen nur Zeile, Caption
  und Kopfpfad – der Blockkopf fliesst nicht ein.
- Tiefenbeispiel: `yun2024:24` (`Motion range - Shoulder flexion`,
  `comparator_mean` Gold 174.31). Outcome-Terme via `expand_query`:
  `{flexion, motion, range, shoulder}`. Der Blockkopf `Shoulder flexion`
  traegt davon 2 (`shoulder`, `flexion`), Nachbarbloecke 0–1. Das ist der
  lexikalisch beste Fall im Dokument (ohne Domaenenalias machbar,
  anders als `VAS` gegen `Severity of pain`).
- Orakeltest in-memory (Monkeypatch `Binder._arm` plus blockbewusste
  `_endpoint_texts`, danach zurueckgesetzt; Kandidatenkontext per Kopie um
  `Block / Zeile` ergaenzt; `resolve_record` mit leeren Verdicts, also
  E3-Rang fuer alle): Gruppenlabel-Orakel (`Group I` → intervention,
  `Group II` → comparator) plus Blockkopf-Orakel. Keine Datei geaendert.

## 3. Befund

### 3.1 Strukturverlust belegt, aber kein Durchkommen bis `resolved`

- Goldkandidat `PMC2972614|table|00053` (174.31, `Shoulder flexion /
  Posttreatment`, Kopf `Group II`) bindet mit Doppel-Orakel korrekt:
  `resolved comparator_mean`, `endpoint_match True`, `outcome_overlap 2`,
  Regel `arm_aus_kopf_gruppenlabel_orakel+mittelwert_mit_streuung`.
- Die Resolution meldet trotzdem `conflicting gleichstand_gleicher_evidenz`
  fuer `comparator_mean` (Alternativen `[15.27, 167.5, 174.31]`) und fuer
  `intervention_mean` (`[11.66, 156.0, 168.0]`). Der Restgleichstand liegt
  innerhalb desselben Blocks (Baseline 167.5 gegen Posttreatment 174.31)
  sowie tabellenuebergreifend (Werte aus Tabelle 1 wie 15.27/11.66). Das
  heisst: Blockwissen plus Armwissen loesen die Zeilen-Zuordnung nicht auf,
  weil Baseline gegen Posttreatment denselben Block-Score traegt und der
  Zeitpunkt im Gold keinen Abgleich findet (Yun kennt kein Zeitpunktfeld).
- Zusatzprobe mit Zeitfilter (nur Posttreatment-Zeilen fuer Mean-Felder,
  vereinfachte tabellenweite Blockzuordnung): weiterhin `conflicting`
  (`comparator_mean [15.27, 174.31]`), weil ein Fremdtabellenwert
  (Tabelle-1-Anamnese) denselben Rang haelt. Ein reiner Zeilenfilter
  genuegt nicht; noetig waere eine Rang-/Schwellenlogik (Caption
  abwerten, Block aufwerten, Zeitpunkt bevorzugen) – das ist ein
  Resolution-Umbau, kein minimaler Fallback.

### 3.2 Der P3-Leitfall (`yun2024:21`) scheitert schon frueher

- Outcome `Severity of pain` → Terme `{pain, severity}`. Der Blockkopf
  `VAS` traegt 0 davon; die Caption nennt `pain severity` fuer alle Bloecke
  (Schmerz, ROM, SPADI), daher tragen ohne Block-Umbau alle 22
  Kandidaten denselben Endpunktscore. Block-Parsing hilft dort nur mit
  Domaenenalias (`VAS` = Schmerzskala) – kein minimaler lexikalischer Weg.

### 3.3 Kein Beispiel mit Durchkommen bis `resolved`

- Bester lexikalischer Fall (Flexion) endet mit Doppel-Orakel in
  `conflicting` aus Zeit- und Tabellen-Gruenden, nicht aus Block-Gruenden.
- Leitfall (Schmerz/VAS) braucht zusaetzlich einen Domaenenalias.
- Jede Aufweichung dort (erste passende Zeile gewinnt, Baseline
  ignorieren, Caption ignorieren, VAS raten) verstoesst gegen Regel 7
  (`Gleichstand wird nicht aufgeloest`) oder verschiebt Rauschen ueber
  Tabellen hinweg. Das ist Tabellenstruktur- plus Resolution-Arbeit mit
  FP-Risiko, kein kleiner Fallback.

## 4. Entscheidung

**Rang 1 ohne Struktur- und Resolution-Umbau verwerfen.**

Begruendung:

- Kein einziges Beispiel fliesst mit Blockwissen (selbst plus Arm-Orakel)
  bis `resolved`; der beste Fall endet in `conflicting` aus
  Zeit-/Tabellen-Gruenden.
- Der verbleibende Weg (Blockkoepfe propagieren, Caption-Gewicht senken,
  Zeitpunkt bevorzugen, VAS-Alias pflegen) ist eine Architektur- und
  Scoring-Aenderung und faellt unter „keine neue Gesamtarchitektur ohne
  Fehlerhypothese“ – die Hypothese „Block fehlt“ ist belegt, der
  Loesungsweg ist es nicht.
- B6g-Code und B6-Referenz (`dokumentreferenz.json`, 67 Docs) bleiben
  eingefroren. Diese Vorpruefung aendert keine Quelle und misst nichts neu.

## 5. Reproduktion (read-only, ohne Netz)

```bash
PYTHONIOENCODING=utf-8 python -c "from pathlib import Path; from research_agent.harness_v4.document.build import build_document; md=Path('public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2/PMC2972614.md').read_text(encoding='utf-8',errors='ignore'); doc=build_document(md,'PMC2972614'); t=doc.tables[1]; print([c.text for c in t.rows[0]]); print([c.text for c in t.rows[6]])"
PYTHONIOENCODING=utf-8 python -c "from research_agent.harness_v4.retrieval.expansion import expand_query; print(sorted(expand_query('Motion range - Shoulder flexion').terms)); print(sorted(expand_query('Severity of pain').terms))"
pytest research_agent/tests/test_harness_v4_semantics.py -q
python scripts/pruefe_report_patch.py
```

Quellen: `research_agent/harness_v4/document/build.py` (`build_document`,
`row_path`/`header_path`), `research_agent/harness_v4/semantics/binder.py`
(`_endpoint_texts`, `_outcome_overlap`, `_arm`), `research_agent/harness_v4/
resolution/resolve.py` (Regeln 3/6/7, `_score`/`_key`), `research_agent/
harness_v4/retrieval/expansion.py` (`expand_query`), Record `yun2024:24`
(Gold `comparator_mean` 174.31) und `yun2024:21` (Outcome `Severity of
pain`), `docs/harness_v4/PHASE_III_ABSCHLUSS.md` (Rang-1-Vorbehalt),
`docs/harness_v4/PHASE_III_P3_VORPRUEFUNG.md` (22 gleiche Schluessel),
`docs/harness_v4/PHASE_III_RANG2_ARTEFAKTFILTER.md` (Vorbedingungslogik).
