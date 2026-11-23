# Phase III – Rang 2 Artefakt-Filter (umgesetzt, gemessen, revertiert)

Stand: 24.11.2026 · Basis B6g · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung, ein lokaler Pipeline-Lauf
(Evidence plus Resolve, Dev 379) nur zur gepaarten Messung.

## 1. Fehlerhypothese

Prosa-Kandidaten enthalten Zahlen, die keine Messwerte sind:

- Zitations-Artefakte: Zahlen in reinen Quellenklammern (`[1]`, `[2, 3]`,
  `[4]`), belegt an `yun2024:36` (`PMC3169777|prose|00041`, Wert 3.0 aus
  `[2, 3]`, falscher Arm, Binder `statistik_fehlt`).
- Layout-Artefakte: Nummern in Tabellen-/Abbildungs-Verweisen
  (`Table 12`, `Figure 2`) sowie Saetze aus Referenz-Abschnitten
  oder mit DOI/URL-Markern.

Hypothese: Entfernen dieser Kandidaten ist precision-neutral (kein TP
enthaelt sie) und reduziert die Rauschflaeche vor Binder und Resolution.

## 2. Minimaler Filter (getestet, danach revertiert)

Ort: `research_agent/harness_v4/candidates/generators.py`,
nur `generate_prose`, neue Hilfsfunktion `_prose_artefakt_grund`.

- Zitation: Zahl liegt innerhalb `[...]` (maximal 60 Zeichen), deren
  Inneres nur Ziffern, Leerzeichen, `,;-/` und Punkte enthaelt.
  `et al.`-Saetze bleiben erhalten.
- Layout-Label: Zahl liegt innerhalb `Table/Figure/Fig./Section/
  Appendix/Supplementary + Zahl` im selben Satz.
- Referenzen: Ueberschrift enthaelt `references/bibliography/literatur/
  acknowledg/funding/conflict/supplement`, oder Satz enthaelt
  `http(s)://`, `doi:` oder `pmid`.

Pruefung in-memory: `[2, 3]` und `[4]` werden als `zitationsklammer`,
`Table 12` und `Figure 2` als `layout_label`, Referenzsaetze als
`referenzabschnitt` beziehungsweise `referenzsatz_doi_url` erkannt;
`12.4 (SD 3.1)` bleibt ungefiltert.

## 3. Gepaarte Messung gegen B6-Referenz

Referenz: `docs/harness_v4/PHASE_III_DOKUMENTREFERENZ_B6.md`,
`data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json`
(67 Dokumente, global TP 147, FP 126, FN 1324).

Versuchslauf: `data/harness_v4/phaseB_rang2_artefakt_dev379`
(Evidence plus Resolve, Dev 379, danach aus Arbeitskopie entfernt).

Gleiche Zellregel (Feld inklusive Arm plus Wert, Toleranz 1e-6):

- Global neu: TP 147, FP 126, FN 1324 · Precision 0,5385 ·
  Recall 0,0999 · F1 0,1686. Identisch zu B6.
- Gepaart je Dokument: 67 von 67 unveraendert in TP, 0 verbessert,
  0 verschlechtert, 0 Dokumente mit FP- oder Resolved-Differenz.
- Binder-Ebene (Rauschreduktion ohne Endpunkt-Gewinn):
  B6 `resolved` 61810 gegen neu 61285 (minus 525),
  `ambiguous` 34794 gegen 34502 (minus 292),
  `unresolved` 109227 gegen 102474 (minus 6753).
- Key-Recall unveraendert: 513 von 1471 (0,3487).
- Resolution-Zaehler: neu `resolved` 273, `conflicting` 1160,
  `not_found` 1599; B6 `resolved` 273, `conflicting` 1161,
  `not_found` 1598 (eine Zelle wechselt zwischen `conflicting`
  und `not_found`, keine entschiedene Zelle aendert sich).

Befund: Der Filter entfernt nur Rauschen unterhalb der
Entscheidungsschwelle. Kein einziges Dokument gewinnt oder verliert
einen Treffer.

## 4. Entscheidung

**Revertiert, kein Pipeline-Umbau behalten.**

Begruendung:

- Keine gepaarte Verbesserung auf denselben 67 Dokumenten;
  Erfolg nur aus Pool-F1 zaehlt nicht (Regel aus
  `PHASE_III_DOKUMENTREFERENZ_B6.md`, Abschnitt 5).
- Precision-neutral bestaetigt: keine FP entfernt, die eine
  Entscheidung trug, und kein TP gefaehrdet.
- Die Spezifikation in Abschnitt 2 bleibt als archivierte
  Hygiene-Option erhalten und kann ohne neue Hypothese
  wiederverwendet werden.
- B6g-Code und B6-Referenz bleiben eingefroren.

## 5. Reproduktion (read-only, ohne Netz)

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli evidence --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl --split dev --limit 0 --out data/harness_v4/phaseB_rang2_artefakt_dev379
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli resolve --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl --split dev --limit 0 --out data/harness_v4/phaseB_rang2_artefakt_dev379
pytest research_agent/tests/test_harness_v4_semantics.py -q
python scripts/pruefe_report_patch.py
```

Quellen: `research_agent/harness_v4/candidates/generators.py`
(`generate_prose`, neu `_prose_artefakt_grund`, revertiert),
`data/harness_v4/phaseB_b6g_dev379/resolution.json`,
`data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json`,
`docs/harness_v4/PHASE_III_P1_VORPRUEFUNG.md` (Abschnitt 3.4,
Zitations-Artefakt `yun2024:36`).
