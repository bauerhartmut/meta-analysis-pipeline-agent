# R1 Eigenauftrag – Bericht zur Ausarbeitung (Mean/SD-Bindungsverluste, Block+Arm+Zeit)

Stand: 24.11.2026 · Seed `20261124` · Offline, deterministisch, read-only.
Status: als Ergebnis B geschlossen (negativer Entwicklungsbefund, Abbruch nach Upper Bound).

## 1. Auftrag

Eigenauftrag R1: Klaerung, ob Mean/SD-Bindungsverluste ueber Block+Arm+Zeit behebbar sind.
Vorgaben: offline und deterministisch arbeiten, zuerst eine Upper Bound bestimmen,
bei zu kleiner Bound abbrechen, keine Oracle-Informationen in Produktion verwenden,
keine Gold-/Matching-/Metrikveraenderungen, kein Modellaufruf, kein Netz,
kein Produktionscode-Umbau vor belegter Bound.

Konkret:
- Phase 0: Baseline einfrieren und reproduzierbar nachrechnen.
- Phase 1: strikte read-only Upper-Bound-Analyse der Mean/SD-Bindungsverluste.
- Phase 2: Abschluss als Ergebnis A (Bau) oder Ergebnis B (Abbruch).

## 2. Regeln und Abgrenzung

- B6g bleibt eingefroren; P1/P2/P3 ohne Pipeline-Umbau verworfen; Rang-2 und Rang-1-Outcome-Block negativ verworfen.
- Einziger positiver Vorbeleg: Rang-1-Tripel an `yun2024:24` (read-only, mit Orakel-Anteilen, daher nicht direkt produktionsfaehig).
- Zeitpraeferenz-Sicherheit: weiche Posttreatment-Bevorzugung nur fuer Mean/SD ohne Baseline-Bruch auf Goldzellen (0/601), kein Wirksamkeitsnachweis.
- Stop-Regel R1: Umsetzung nur bei Upper Bound >= Bedarf fuer +0,02 F1.

## 3. Phase 0 – Baseline (abgeschlossen)

Skript: `scripts/r1_phase0_phase1_upperbound.py`.
Eingaben laut Manifest: `yun699_volltext_v2.jsonl` (Dev, 379 Records) gegen
`data/harness_v4/phaseB_b6g_dev379/resolution.json`, Zellregel Feld inklusive Arm plus Wert, Toleranz 1e-6.

Ergebnis Neuberechnung gegen gespeicherte Referenz
`data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json`:

- TP 147, FP 126, FN 1324, Precision 0,538462, Recall 0,099932, F1 0,168578.
- Abweichung: keine, reproduzierbar: ja.
- F1-Ziel +0,02 absolut: 0,188578.
- Bedarf bei konstantem FP=126: exakt 22 zusaetzliche TP (Auftragsschaetzung ~19 ist durch F1-Nichtlinearitaet zu niedrig).
- 0,4613 ist historische B1/Phase-A-Zell-Precision (137/297) als absolute Untergrenze; primaeres Kriterium bleibt marginale Precision >= Referenz-Precision 0,5385.

Artefakte:
`data/harness_v4/r1_phase0/baseline_manifest.json`,
`baseline_metrics.json`,
`baseline_reproducibility.json`,
Bericht `docs/harness_v4/R1_PHASE0_BASELINE.md`.

## 4. Phase 1 – Upper Bound (abgeschlossen, ABBRUCH)

Definition strikt: Gold im Text, Wertkandidat > 0, kein entschiedener Goldkandidat.
Davon 819 Bindungsverluste gesamt, 433 relevante Mean/SD-Verluste.

Verteilung Mean/SD (433) nach Ursache:
`semantik_ohne_hypothese` 193, `goldstatistik_nicht_erkannt` 110,
`goldarm_nicht_erkannt` 51, `feld_anders_gebunden` 19,
`bindung_mehrdeutig_statistik` 18, `hypothese_ohne_goldbezug` 17,
`arm_statistik_getrennt` 13, `bindung_mehrdeutig_arm` 12.

Verteilung nach Pfad: `table` 148, `endpoint|table` 126, `prose` 93,
`prose|table` 35, `endpoint|prose|table` 31.
Tabellennah 274, mit Prose-Anteil 159.

Ebenen (Wertebene):
- L2 Wertkandidat vorhanden: 433.
- L2 feld-plus-wert-gebunden: 0 (per Definition der Bindungsverluste).
- Arm eindeutig 270, Statistik eindeutig 273, Blockhinweis 307.
- L3 (Arm und Statistik je eindeutig, nicht zwingend derselbe Kandidat): 176.
- L4 konservativ realistisch (Wert vorhanden, Arm und Statistik je eindeutig,
  Blockhinweis vorhanden, Ursache auf Entscheidungsebene): 15 Faelle in 8 Dokumenten.

L4 nach Dokument: PMC3786549: 3, PMC5712123: 3, PMC3263860: 2, PMC3475525: 2,
PMC5515881: 2, PMC3751573: 1, PMC5686687: 1, PMC5971365: 1.
L4 nach Ursache: `feld_anders_gebunden` 8, `bindung_mehrdeutig_statistik` 7.
Top-Dokument-Anteil 3/15 = 0,2.

Zeitklassen auf Wertebene (433): `only_unknown` 253, `only_change` 78,
`only_baseline` 42, `other_multi` 42, `only_followup` 17, `both` 1.
Hinweis: 0/601 `only_baseline` gilt auf Feld-plus-Wert-Ebene (alle Mean/SD-Goldzellen);
42 baseline-only auf reiner Wertebene ist andere Ebene, kein Widerspruch.

Entscheidung: Bedarf 22 TP, L4=15 < 22. Stop-Regel greift: ABBRUCH, keine Implementierung.
L3=176 ist keine erreichbare TP-Zahl (prueft nicht gemeinsamen Kandidaten ohne Oracle,
ignoriert Wechselwirkungen und False-Resolved-Risiko).

Produktionsverfuegbarkeit: sichtbare Tabellen-/Blockkoepfe und Spaltenlabels nur nutzbar,
falls strukturell verankert und generisch abgeleitet; Gold-Arm/-Zeit/-Outcome,
harter Baseline-Filter aus yun24 und manuelle Blockfestlegung sind Oracle und verboten;
weiche Posttreatment-Bevorzugung nur als Tie-Break unter sonst gleichen Mean/SD-Kandidaten,
ohne `unknown`-Abwertung und ohne harten Baseline-Ausschluss.

Artefakte:
`data/harness_v4/r1_phase1/upper_bound.json`,
`upper_bound_details.json`,
`upper_bound_stdout.json`, `upper_bound_stderr.txt`,
Bericht `docs/harness_v4/R1_PHASE1_UPPER_BOUND.md`.

## 5. Phase 2 – Abschluss Ergebnis B

R1 wird als negativer Entwicklungsbefund geschlossen:
kein Produktionscode geaendert, keine Kennzahl-Kosmetik,
kein Generalisierungsnachweis in irgendeine Richtung.
Bericht: `docs/harness_v4/R1_PHASE2_ABSCHLUSS_ERGEBNIS_B.md`.
Commits: `874c339` Phase 0, `aed412b` Phase 1, Abschluss danach.

## 6. Reproduktion

```bash
PYTHONIOENCODING=utf-8 python scripts/r1_phase0_phase1_upperbound.py
PYTHONIOENCODING=utf-8 python scripts/pruefe_report_patch.py
PYTHONIOENCODING=utf-8 python -m pytest research_agent/tests/test_harness_v4_semantics.py -q
```

Pruefungen: Report-Patch wirksam, 20/20 Tests gruen, Skript zweimal identisch (L4 beide Male 15).

## 7. Empfehlung

Keine neue R1-Runde ohne neue Hypothesenquelle mit Vorregistrierung.
