# Phase III – Rang-1-Tripel an yun2024:24 (positiv, read-only)

Stand: 23.11.2026 · Basis B6g unveraendert · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung, kein Code geändert (nur dieses
Dokument neu).

## 1. Auftrag

Pruefung des Rang-1-Tripels (Arm-Orakel + Block-Orakel + Zeit-Orakel) an
`yun2024:24` (`Motion range - Shoulder flexion`, Gold `comparator_mean`
174.31, `intervention_mean` 168.0) bis `resolved`, sonst verwerfen.

## 2. Methode (nur lesend plus in-memory-Orakel, danach zurueckgesetzt)

- Dokument: `public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2/PMC2972614.md`,
  Tabelle 2 (`Comparison of mean values ...`), Record `yun2024:24`
  (`PMC2972614`, Test-Split).
- Kandidaten: volle Pipeline-Vereinigung (`generate_table` + `generate_prose`
  + `generate_endpoint`, `merge_paths`): 241 Kandidaten
  (153 Tabelle, 110 Prosa, 0 Zielspalte).
- Blockkarte: Blockzeilen sind ein-zellige, zahlenlose Label-Zeilen
  (`VAS`, `Shoulder flexion`, ...); jede Datenzeile erbt den letzten
  Blockkopf derselben Tabelle (10 Bloecke gefunden).
- Arm-Orakel: Spaltenkopf `Group I` (ohne `Group II`) → `intervention`,
  `Group II` → `comparator`.
- Block-Orakel: `Binder._endpoint_texts` plus `('block', Blockkopf)`,
  `_outcome_overlap` ueber Zeile + Caption + Kopf + Block.
- Zeit-Orakel (hart, nur als Vorbedingung): fuer `_mean`- und
  `_standard_deviation`-Felder Baseline-Zuordnungen verwerfen
  (`timepoint_kind == 'baseline'` raus), Posttreatment behalten.
- Resolution: `resolve_record` mit leeren Verdicts (alle E3).
- Kein Datei-Schreibzugriff ausser diesem Dokument; alle Patches nach dem
  Test zurueckgesetzt (`git status` zeigt keine Code-Aenderung).

## 3. Befund: Tripel erreicht `resolved` auf allen vier Gold-Feldern

Stufe A (Doppel-Orakel Arm + Block, ohne Zeit):

- `comparator_mean`: `conflicting [167.5, 174.31]`
  (Baseline gegen Posttreatment im selben Block `Shoulder flexion`).
- `intervention_mean`: `conflicting [156.0, 168.0]` (analog).

Stufe B (Tripel: plus Baseline-Hartfilter fuer Mean/SD):

- `intervention_mean`: `resolved 168.0` — TREFFER (Gold 168.0).
- `comparator_mean`: `resolved 174.31` — TREFFER (Gold 174.31).
- `intervention_standard_deviation`: `resolved 22.65` — TREFFER.
- `comparator_standard_deviation`: `resolved 14.98` — TREFFER.
- `*_group_size`: `conflicting` (andere Problemklasse, N-Quellen),
  `*_events`: `not_found` (kein Gold). Kein einziges FALSCH.

Mechanismus (belegt, keine Deutung):

- Goldkandidat 174.31 bindet `resolved comparator_mean`, `overlap 2`,
  `match True`, `timepoint_kind follow_up`, Regel
  `arm_orakel_gruppe2+mittelwert_mit_streuung`, Zeile
  `Posttreatment (mean±SD)`, Block `Shoulder flexion`.
- Fremdtabellenwert 15.27 (Tabelle 1, `Disease duration`, Kopf
  `Group II (n, %)`) bindet zwar `resolved comparator_mean`, traegt aber
  `overlap 0`, `match False` — Score `(1,0,0,0,1,·)` gegen Gold
  `(1,0,2,1,1,3)`, daher kein Gleichstand.
- Baseline 167.5 (derselbe Block, `overlap 2`) wird allein durch den
  Zeit-Hartfilter entfernt; ohne ihn bleibt sie der einzige Gleichstand.
- Verbleibende Posttreatment-Konkurrenten anderer Bloecke
  (42.95, 172.72, 42.04, ...) tragen `overlap 1` gegen Gold `overlap 2`
  und verlieren strikt denselben Evidenzrang.

## 4. Abgrenzung zum Rang-1-Dokument (977065e)

Dort meldete die Zusatzprobe mit Zeitfilter weiterhin
`conflicting [15.27, 174.31]`. Unterschied: jene Probe nutzte eine
vereinfachte tabellenweite Blockzuordnung; hier traegt der Fremdwert
durch die praezise Blockkarte `overlap 0` und faellt aus dem Gleichstand.
Das Doppel-Orakel-Ergebnis (Restgleichstand Baseline/Posttreatment) ist
in beiden Faellen identisch; neu ist nur, dass der praezise
Block plus Hartfilter den Fremdtabellenrest ebenfalls aufloest.
Kein Widerspruch in den Daten, sondern schaerfere Orakel-Aufloesung.

## 5. Entscheidung

**Tripel-Vorbedingung positiv — nicht verwerfen.** Erster Fall in
Phase III, in dem Arm- plus Block- plus Zeit-Wissen gemeinsam bis
`resolved` auf Gold durchkommen (4/4 Treffer, 0 falsch).

Folgerungen (ohne Bau in diesem Schritt):

- Naechster zulässiger Bau: genau diese drei Bausteine als eine
  Hypothese (Blockkopf-Propagation + Arm-Label `Group I/II` +
  Posttreatment-Bevorzugung), gepaart je Dokument gegen
  `dokumentreferenz.json` gemessen, Leitplanke Precision ≥ 0,4613.
- Offene Risiken vor jedem Bau: Hartfilter nutzt Gold-Wissen
  (Posttreatment gewinnt); Produktion braucht eine weiche
  Bevorzugung, die Baseline-Gold-Faelle nicht bricht. `group_size`
  bleibt unberuehrt. VAS-Alias (`yun2024:21`) bleibt offen.
- B6g-Code und B6-Referenz bleiben eingefroren; diese Pruefung misst
  nichts neu und aendert keine Quelle.

## 6. Reproduktion (read-only, ohne Netz)

```bash
PYTHONIOENCODING=utf-8 python -c "from pathlib import Path; from research_agent.harness_v4.document.build import build_document; md=Path('public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2/PMC2972614.md').read_text(encoding='utf-8',errors='ignore'); doc=build_document(md,'PMC2972614'); print(len(doc.tables))"
pytest research_agent/tests/test_harness_v4_semantics.py -q
python scripts/pruefe_report_patch.py
```

Quellen: `research_agent/harness_v4/document/build.py`,
`research_agent/harness_v4/candidates/generators.py` und `union.py`,
`research_agent/harness_v4/semantics/binder.py`
(`_endpoint_texts`, `_outcome_overlap`, `_arm`),
`research_agent/harness_v4/resolution/resolve.py` (Regeln 3/6/7),
Record `yun2024:24` (Gold 168.0 / 174.31 / 22.65 / 14.98),
`docs/harness_v4/PHASE_III_RANG1_OUTCOMEBLOCK.md`,
`docs/harness_v4/PHASE_III_DOKUMENTREFERENZ_B6.md`.
