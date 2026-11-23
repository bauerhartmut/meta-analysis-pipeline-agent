# Phase III – Rang-1 Zeitpraeferenz: Baseline-gegen-Posttreatment Sicherheitspruefung (offline)

Stand: 23.11.2026 · Basis B6g unveraendert · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung, kein Code geaendert (nur dieses
Dokument neu).

## 1. Auftrag

Pruefe offline, bei wie vielen Goldzellen die Baseline statt Posttreatment
gewinnt, damit eine weiche Posttreatment-Bevorzugung nichts bricht.

Kontext: Rang-1-Tripel (`PHASE_III_RANG1_TRIPEL_YUN24.md`) nutzt einen harten
Baseline-Ausschluss fuer Mean-/SD-Felder. Vor einem Bau als weiche
Bevorzugung (Posttreatment staerker gewichten statt Baseline hart filtern)
muss belegt sein, dass kein Goldfall exklusiv an Baseline haengt.

## 2. Methode (nur lesend plus in-memory Binder, danach verworfen)

- Split: Dev (379 Records, 67 Dokumente, 1471 Goldzellen).
- Records: `public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`.
- Pipeline: Dokument aus lokalem Markdown (`build_document`), Kandidaten via
  `_candidates_for` (Tabelle plus Prosa plus Zielspalte), Bindung via
  `bind_candidates` (B6g-Stand). Keine Datei geschrieben, kein Netz.
- Matching: Feld plus Wert mit Toleranz 1e-6 (identisch zu
  `v4_phaseB_dokumentreferenz.py`). Nur Zuordnungen mit `field == Goldfeld`
  und `|Wert - Gold| <= max(TOL, |Gold| * TOL)` zaehlen als Treffer.
- Zeitklasse: `Assignment.timepoint_kind` aus Binder (`change`, `baseline`,
  `follow_up`, sonst `unknown`). Leere Klasse zaehlt als `unknown`.
- Zaeh quasl pro Goldzelle die Menge der Zeitklassen aller Feld-plus-Wert-Treffer:
  `only_baseline`, `only_followup`, `only_change`, `only_unknown`,
  `both` (Baseline plus Follow-up), `other_multi`, `no_match`.

## 3. Befund

Gesamt (1471 Goldzellen):

- Feld-plus-Wert-Treffer: 384. Ohne Treffer: 1087 (dort entscheidet keine
  Zeitpraeferenz, weil der Goldwert gar nicht feldbindend vorliegt).
- `only_baseline`: 19. `only_followup`: 11. `only_change`: 24.
  `only_unknown`: 285. `both` (Baseline plus Follow-up): 16.
  `other_multi`: 29.

Nach Feld:

- `comparator_group_size`: `only_unknown` 135, `no_match` 177,
  `only_baseline` 10, `only_followup` 2, `only_change` 9, `both` 8,
  `other_multi` 23.
- `intervention_group_size`: `only_unknown` 102, `no_match` 231,
  `only_baseline` 9, `only_followup` 2, `only_change` 6, `both` 8,
  `other_multi` 6.
- `comparator_mean`: `only_unknown` 7, `only_change` 4, `no_match` 152,
  `only_followup` 1, `only_baseline` 0.
- `comparator_standard_deviation`: `only_unknown` 9, `no_match` 125,
  `only_followup` 1, `only_change` 2, `only_baseline` 0.
- `intervention_mean`: `only_unknown` 7, `no_match` 156,
  `only_baseline` 0, `only_followup` 0.
- `intervention_standard_deviation`: `only_unknown` 11, `no_match` 125,
  `only_change` 1, `only_baseline` 0, `only_followup` 0.
- `comparator_events` / `intervention_events`: kein `only_baseline`
  (Details: Comparator `only_unknown` 8, `only_followup` 3, `only_change` 1,
  `no_match` 59; Intervention `only_unknown` 6, `only_followup` 2,
  `only_change` 1, `no_match` 62).

Das heisst:

- Alle 19 `only_baseline`-Faelle sind `group_size` (10 Comparator, 9
  Intervention). Beispiele: `yun2024:110/111/112/114` Comparator 434,0;
  `yun2024:337-340/343/344` Comparator 637,0; `yun2024:267` Intervention
  102,0; `yun2024:453/454/461-466` Intervention 79,0. Jeweils genau ein
  Kandidat, Zeitklasse `baseline` (Kopf `N = ...`, Baseline-Tabelle).
- Alle 16 `both`-Faelle sind ebenfalls `group_size` (`yun2024:677-684`,
  16,0 Intervention und 15,0 Comparator, je 3-4 Kandidaten mit
  Baseline plus Follow-up plus teils `unknown`).
- Fuer alle Mean-/SD-Felder (601 Goldzellen) gilt `only_baseline = 0`.
  Kein einziger Mean-/SD-Goldwert haengt exklusiv an Baseline.

## 4. Entscheidung

**Weiche Posttreatment-Bevorzugung nur fuer Mean-/SD-Felder bricht offline
0 von 1471 Goldzellen (0 von 601 Mean-/SD-Goldzellen).**

- Scope-Bedingung: Praeferenz darf nur `mean` und `standard_deviation`
  betreffen, nicht `group_size`. Bei `group_size` wuerden 19 exklusive
  Baseline-Goldzellen verlieren; dort ist Baseline oft der korrekte N-Wert.
- `both`-Faelle (16, alle `group_size`) bleiben unberuehrt, solange der Scope
  eingehalten wird.
- 1087 Goldzellen ohne Feld-plus-Wert-Treffer sind von der Praeferenz
  unabhaengig; 285 `only_unknown`-Faelle behalten ihren Rang, weil keine
  Zeitklasse vorliegt (weiche Bevorzugung darf `unknown` nicht abwerten,
  sonst droht Rauschen).
- Dies ist eine Sicherheitspruefung, kein Wirksamkeitsnachweis: Sie erlaubt
  den Bau, ersetzt aber nicht die gepaarte Dokumentmessung gegen
  `dokumentreferenz.json` mit Leitplanke Precision >= 0,4613.

## 5. Reproduktion (read-only, ohne Netz)

```bash
PYTHONIOENCODING=utf-8 python -c "from research_agent.harness_v3.evaluation import load_jsonl; print(len(load_jsonl('public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl')))"
pytest research_agent/tests/test_harness_v4_semantics.py -q
python scripts/pruefe_report_patch.py
```

Vollstaendige In-memory-Auswertung: Dokument cachen, `_candidates_for` plus
`bind_candidates` je Dev-Record, Goldzellen mit Toleranz 1e-6 matchen,
`timepoint_kind`-Mengen pro Goldzelle zaehlen (siehe Abschnitt 2). Laufzeit
offline wenige Minuten, keine Ausgabe ausser diesem Dokument.

Quellen: `research_agent/harness_v4/cli.py` (`_select`, `_candidates_for`),
`research_agent/harness_v4/document/build.py`, `research_agent/harness_v4/
semantics/binder.py` (`_timepoint_kind`, `timepoint_kind`), `research_agent/
harness_v3/evaluation.py` (`TOLERANCE`, `zahl`), Records
`yun699_volltext_v2.jsonl`, `docs/harness_v4/PHASE_III_RANG1_TRIPEL_YUN24.md`.
