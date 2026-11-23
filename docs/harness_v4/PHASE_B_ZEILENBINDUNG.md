# Phase B — Zeilenbindung, Endpunkt und Arm-Aliase (v4)

Stand: 23.11.2026 · Dev-Split: 379 Records, 67 Dokumente, 1 471 Goldzellen
· kein Modellaufruf, kein Netzzugang · Gold, Matching, Metrikdefinitionen,
Splits, v3 sowie Validation/Holdout unverändert.

Auftrag: B1 Zeilenidentität und Segmentbezug, B2 Endpunktvergleich auf
Zeilenebene, B3 Arm-Aliase aus dem Record-Kontext. Nach jedem Schritt eine
Messung auf Dev; Leitplanken: Key-Recall ≥ 0,3460, Cell-Precision ≥ 0,4613.

## 1. Ergebnisse nach jedem Schritt

| Schritt | Key-Recall | Kandidaten-Precision | Zell-Recall | Zell-Precision | entschieden / offen / nicht gefunden |
|---|---:|---:|---:|---:|---|
| Ausgang (Phase A) | 0,3460 (509) | 0,4854 | 0,0931 (137) | 0,4613 (137/297) | 297 / 1 290 / 1 445 |
| **B1** Zeilen-/Segment-IDs | 0,3460 (509) | 0,4854 | 0,0931 (137) | 0,4613 (137/297) | 297 / 1 290 / 1 445 |
| **B2** Endpunkt lokal | 0,3460 (509) | 0,4854 | 0,0931 (137) | **0,5093** (137/269) | 269 / 1 318 / 1 445 |
| **B3** Arm-Aliase | **0,3467** (510) | 0,4623 | **0,0986** (145) | **0,5216** (145/278) | 278 / 1 258 / 1 496 |
| **B3b** Aliasse nur bei klarer Beschriftung | 0,3467 (510) | 0,4623 | 0,0986 (145) | **0,5273** (145/275) | 275 / 1 261 / 1 496 |
| **B4** Zeitpunkt/Baseline | 0,3467 (510) | 0,4623 | 0,0986 (145) | **0,5273** (145/275) | 275 / 1 261 / 1 496 |
| **B5** Ereignisformate (binär begrenzt) | **0,3521** (518) | 0,4406 | **0,0999** (147) | **0,5385** (147/273) | 273 / 1 178 / 1 581 |
| **B5b** Prosa-Gruppengröße nur an der Zahl | 0,3481 (512) | 0,4407 | 0,0999 (147) | **0,5385** (147/273) | 273 / 1 161 / 1 598 |
| **B6** n/N-Arm aus Caption/Kopfzeile | 0,3487 (513) | 0,4409 | 0,0999 (147) | **0,5385** (147/273) | 273 / 1 161 / 1 598 |

Beide Leitplanken sind nach jedem Schritt eingehalten: Key-Recall sinkt nie
unter 0,3460, Cell-Precision nie unter 0,4613. Die Cell-Precision steigt über
alle drei Schritte von 0,4613 auf 0,5216, der Zell-Recall von 0,0931 auf
0,0986.

**B1** ist bewusst verhaltensneutral: Zeilen- und Segment-IDs strukturieren,
entscheiden aber nichts. **B2** senkt die Zahl falscher Entscheidungen um 28
(297 → 269) bei gleichem Recall — die Precision steigt dadurch auf 0,5093.
**B3** gewinnt 8 korrekte Zellen (137 → 145), verliert aber Kandidaten-
Precision (0,4854 → 0,4623), weil mehr Kandidaten einen Arm bekommen und
dadurch auch falsch gebunden werden können. **B3b** schärft die Aliasse auf
kurze, benennende Kopf-/Zeilenbeschriftungen und senkt die falschen
Entscheidungen um drei (278 → 275), ohne Recall zu kosten. **B4** weist die
Zeitpunktart aus, verändert die Auswahl aber nicht (Begründung in §4).

## 2. Was umgesetzt wurde

### B1 — Zeilenidentität und Segmentbezug

- `models.py`: `SourceKind.TABLE_SEGMENT`; `CellModel.row_id` und
  `CellModel.segment_id`.
- `document/build.py`: jede Datenzeile behält ihre `row_id`
  (`#table:01/row:03`), jedes Segment bekommt eine auflösbare Source-ID
  (`#table:01/segment:02`) mit Zeilenbereich. Segmente decken alle Zeilen ab,
  auch Vor- und Nachlauf einer Fortsetzung; explizite Fortsetzungssegmente
  behalten ihre Grenzen.
- `candidates/generators.py`: Tabellenkandidaten tragen `row_id` und
  `segment_id` im Kontext.
- Tests: `test_zeilen_und_segmente_haben_eigene_source_ids`,
  `test_tabellenkandidat_traegt_zeilen_und_segment_id`.

### B2 — Endpunktvergleich auf Zeilenebene

- `semantics/binder.py`: `_endpoint_texts` liefert für Tabellen Zeile,
  Caption und spaltenspezifischen Kopfpfad. Die Abschnittsüberschrift zählt
  nur, wenn keine Zeilenbezeichnung existiert — sie kann eine lokale Zeile
  nicht überschreiben. Für Prosa zählt der Satz, ersatzweise der Abschnitt.
- `_outcome_overlap` zählt nur lokale Tabellenbegriffe; Prosa bleibt beim
  satzinternen Nachweis. Dadurch öffnet die Belegschwelle keine
  Prosa-Entscheidungen, die vorher bewusst offen blieben.
- Tests: `test_endpunkt_kommt_aus_zeile_und_caption_nicht_aus_der_sektion`,
  `test_prosa_endpunkt_nur_im_satz_nicht_in_der_sektion`.

### B3b — Aliasse nur bei eindeutiger Beschriftung

- `semantics/binder.py`: `_is_arm_label` akzeptiert nur kurze Beschriftungen
  (höchstens sechs Inhaltswörter, höchstens 80 Zeichen, keine Satzzeichen).
  Aliasse greifen ausschließlich in Kopf und Zeile und nur, wenn die
  Beschriftung wie eine Armbezeichnung aussieht; lange Beschreibungen bleiben
  beim allgemeinen Lexikon.
- Wirkung: Zell-Precision 0,5216 → **0,5273** (drei falsche Entscheidungen
  weniger), Recall und Key unverändert.
- **Armfehler sinken nicht:** 117 vor und nach der Schärfung. Die acht neuen
  Armfehler gegenüber dem Stand ohne Aliasse stammen aus studienspezifischen
  Labels (`C group`, `LP group`, `DP group`), die der Record-Kontext nicht
  nennt, sowie aus identischen Gruppengrößen, bei denen Gold den Arm nicht
  eindeutig macht. Ein Alias kann das ohne Goldwissen nicht lösen.

### B3 — Arm-Aliase aus dem Record-Kontext

- `semantics/binder.py`: `_build_arm_aliases` leitet aus
  `record.context.intervention` und `.comparator` unterscheidende Begriffe ab
  (Wörter ≥ 4 Zeichen, ohne generische Wörter wie `intervention`, `control`,
  `group`, `plus`). Gemeinsame Begriffe beider Arme werden entfernt.
- Aliasse gelten nur für Kopf und Zeile, nicht für Fließtext: Beschreibungen
  nennen mehrere Gruppen. Ein Alias schlägt das allgemeine Lexikon — dadurch
  ist `Mild-cooling` Comparator, obwohl `cooling` allein als Intervention
  gelistet ist.
- Tests: `test_arm_alias_aus_record_kontext_schlaegt_lexikon`,
  `test_arm_alias_beide_arme_bleiben_ambig`.

### B5 — Ereignisse und Prozentwerte

- `candidates/generators.py`: `n/N` wird als Zähler-Kandidat typisiert
  (`value_type=n_over_N`, Nenner und Rechenweg im Kontext), der Prozentwert in
  Klammern separat als `percentage` — nie als Zähler. Prozentwert allein mit
  sicherem Nenner aus dem Spaltenkopf ergibt einen `derived_count` mit Rohwert,
  Nenner und Rechnung; ohne Nenner bleibt der Zähler offen.
- `semantics/binder.py`: `value_type` entscheidet vor der Kopfheuristik;
  `percentage` bleibt `unresolved` (`prozent_ist_keine_zielgroesse`).
- **Binär-Grenze:** Ereignisse werden nur bei `outcome_type=binary` gelöst.
  Ohne diese Grenze stieg die Zell-Precision nicht, sondern fiel auf 0,4565
  (322 entschiedene Zellen, viele Prozentwerte aus kontinuierlichen Studien).
- Ereignisstände (142 Goldfelder): 125 mit Goldwert als Kandidat, 20 mit
  entschiedenem Goldkandidaten, **2 final korrekt** (vorher 0). 33 Kandidaten
  sind `n_over_N`, 4 `percentage`, 0 abgeleitete Zähler in den Goldfällen;
  10 Ereignisfelder entschieden, 67 offen, 65 nicht gefunden.
- Warum nur 2: Die meisten n/N-Tabellen nennen den Arm nur in der Caption oder
  in einer separaten Kopfzeile, nicht im spaltenspezifischen Kopfpfad. Ohne
  Arm bleibt das Feld offen.

### B5b — Erster Konflikt-Schritt

- `candidates/generators.py`: Eine Prosa-Zahl ist nur dann Gruppengröße, wenn
  sie selbst als solche dasteht (`n=456`, `456 participants`), nicht weil
  irgendwo im Satz ein `n` vorkommt. Studientotalen (`total`, `overall`) sind
  ausgeschlossen.
- Wirkung: Konflikte 345 → 339, Bindungsfälle 528 → 552, Key-Recall 518 → 512
  (0,3481, weiter über der Leitplanke), Zellmetriken unverändert. Die
  verbleibenden Gruppengrößen-Konflikte (278) entstehen durch mehrere Arme im
  selben Satz und studienspezifische Labels, nicht durch Satzstreuung.

### B6 — Satz- und Arm-Paarung: gemessen, Vorwärtsregel verworfen

- `evidence/repair.py`: `pair_arm_in_sentence` kann optional nur Arme **vor**
  der Zahl im 60-Zeichen-Fenster nehmen (`preceding_only`). Aktiv bleibt die
  beidseitige Nähepaarung; die Vorwärtsregel ist als Option getestet, aber
  nicht im Lauf.
- `semantics/binder.py`: Bei `n/N`-Kandidaten ohne Arm im spaltenspezifischen
  Kopfpfad werden Caption und alle Kopfzeilen geprüft. Nennt genau eine Quelle
  einen Arm, gilt er als lokale Armquelle (`arm_aus_tabellenkontext`); nennen
  sie beide Arme, bleibt das Feld offen.

Gemessene Varianten auf Dev 379 (Ziel: Konflikte und Armfehler senken, Key
≥ 0,3460, Cell-Precision ≥ 0,4613):

| Variante | Key-Recall | Konflikte | Armfehler | Zell-Precision |
|---|---:|---:|---:|---:|
| Vorwärtsregel für alle Statistiken | 0,2828 (416) | **258** | 111 | 0,5401 |
| + Einzelarm-Rückfall (folgender Arm) | 0,2828 (416) | 258 | 111 | 0,5401 |
| + folgender Arm bis 120 Zeichen | 0,3052 (449) | 290 | 111 | 0,5385 |
| Vorangehenden Arm bevorzugen, sonst Nähe | 0,3216 (473) | 308 | 111 | 0,5385 |
| Vorwärtsregel nur für Gruppengrößen | 0,2842 (418) | 260 | 111 | 0,5401 |
| **Nur n/N-Armquelle (aktiv)** | **0,3487** (513) | 340 | **111** | **0,5385** |

- Die Vorwärtsregel senkt die Konflikte stark (339 → 258), aber sie zerstört
  Key-Recall: Zahlen wie „12.4 in the intervention group“ haben den Arm nach
  der Zahl, und bei mehreren Zahlen im Satz bleibt die zweite Zahl ohne
  vorangehenden Arm. Das ist keine Präzisions-, sondern eine Bindungsfrage:
  647 statt 551 Fälle bleiben unzureichend gebunden. Die Leitplanke Key
  ≥ 0,3460 ist damit verletzt; **die Regel ist verworfen**, nicht nur
  abgeschwächt.
- Der n/N-Hebel hält beide Leitplanken: Key 0,3487, Cell-Precision 0,5385,
  Armfehler 117 → 111, Zell-Recall 147. Die Konflikte steigen um 1 auf 340,
  weil eine zusätzliche Armzuordnung einen Gleichstand erzeugt. Das ist ein
  kleiner, belegter Netto-Gewinn bei den Armfehlern, kein Konfliktgewinn.

### B4 — Zeitpunkt, Baseline und Change

- `semantics/binder.py`: `timepoint_kind` trennt `baseline`, `follow_up` und
  `change` aus Zeile, Kopf, Caption und Satz; `Assignment` und `ResolvedCell`
  tragen die Art, der Ausgabegrund nennt sie (`zeitpunkt_follow_up`).
- `resolution/resolve.py`: Bei gleicher Evidenz und unterschiedlichen Werten
  bleiben Baseline und Follow-up offen (Gleichstand); es gibt **keine**
  stille Umschreibung von Baseline zu Follow-up.
- Zwei verworfene Varianten, beide gemessen: (a) pauschaler Konflikt bei
  mehreren Zeitpunkten kostete 44 Zellen (145 → 101); (b) eine Präferenz
  Follow-up vor Baseline ließ den Zell-Recall unverändert und senkte die
  Zeilenbindung von 0,5977 auf 0,4943. Beide sind nicht übernommen.
- Ergebnis: Metriken unverändert gegenüber B3b. Ohne Zeitpunktannotation im
  Gold ist eine Rangfolge nicht belegbar; deshalb nur getrennte Ausweisung,
  keine erfundene Priorität.

## 3. Zeilenbindung und Fehlerbild nach Phase B

Row-binding accuracy (Definition unverändert): **0,6474** (112/173) gegenüber
0,6000 (96/160) vor Phase B. Die absolute Zahl richtiger Zeilenbindungen
steigt um 8, der Anteil bleibt praktisch gleich, weil mehr Fälle entschieden
sind und dadurch mehr Fälle messbar werden. B3b und B4 verändern sie nicht.

| Fehlerklasse | vor Phase B | nach Phase B |
|---|---:|---:|
| `unzureichende_bindung` | 533 | 552 |
| `konflikt` | 349 | 339 |
| `falsche_statistik` | 184 | 160 |
| `fehlender_kandidat` | 135 | 136 |
| `falscher_arm` | 110 | 117 |
| `falscher_zeitpunkt` | 18 | 18 |
| `falscher_wert` | 5 | 7 |
| `falscher_endpunkt` | 0 | 1 |

Die 8 zusätzlichen Zellen kommen gegen 6 zusätzliche falsche Werte und 7
zusätzliche Armfehler: Der Alias-Mechanismus hilft, ist aber nicht präzise
genug, um die Armfehler insgesamt zu senken. Das ist der Preis der
Recall-Steigerung und bleibt als offene Baustelle dokumentiert.

## 4. Grenzen

- **Ziel 0,20 Zell-Recall nicht erreicht** (0,0999). B1–B6 adressieren die
  Bindung, nicht die 340 verbleibenden Konflikte und 551 Bindungsfälle.
- **Vorwärtsregel verworfen:** Nur Arme vor der Zahl zu paaren kostet 96
  Key-Treffer (0,2828). Die beidseitige Nähepaarung bleibt aktiv; sie ist
  semantisch schwächer, aber recall-erhaltend.
- **Zeilenbindung verbessert** (0,6474 statt 0,6000), vor allem durch die
  typisierten Ereigniszeilen. Der nächste Hebel sind Arm- und Satzpaarung,
  nicht die Zeilenidentität allein.
- **Zeitpunkt ohne Goldannotation.** B4 trennt Baseline, Follow-up und Change
  und weist die Art aus, kann die Auswahl aber nicht belegbar verbessern; 18
  Zeitpunktfehler bleiben.
- **Aliasse nur aus Kopf/Zeile.** Für Arme, die nur im Fließtext beschrieben
  sind (`Basic`, `Plus`), bleibt die Zuordnung offen — bewusst, weil der
  Record-Kontext diese Labels nicht wörtlich nennt.
- **97 Goldwerte stehen nicht im Text** (Dach 0,9341); 38 weitere stehen im
  Text, werden aber nicht als Kandidat erzeugt.
- **Ereignisse bleiben schwach:** 2 von 142 korrekt; Arm nur in Caption oder
  separater Kopfzeile. 340 Konflikte und 551 Bindungsfälle bleiben offen.
- **n/N-Armquelle greift selten:** Sie hilft nur, wenn Caption oder Kopfzeile
  genau einen Arm nennen. Zeitpunktkodierte Spalten wie `SD48W`/`SD24W`
  bleiben offen, weil die Dauer kein Lexikon-Arm ist.

## 5. Geänderte Dateien, Tests, Reproduktion

Geändert: `research_agent/harness_v4/models.py`,
`document/build.py`, `candidates/generators.py`, `semantics/binder.py`,
`tests/test_harness_v4_document.py`, `test_harness_v4_candidates.py`,
`test_harness_v4_semantics.py`; Artefakte unter
`data/harness_v4/phaseB_b1_dev379`, `phaseB_b2_dev379`, `phaseB_b3_dev379`,
`phaseA_diagnose_nach_phaseB`; Dokumentmodell neu erzeugt.

Tests: **205 passed** (v4 und v3). Commits: B1 `30f7003`, B2 `b4bc4dc`,
B3 `a152a4f`, B3b/B4 `d848e8b`, B5/B5b siehe `git log`.

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli evidence \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseB_b3_dev379

PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli resolve \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseB_b3_dev379

PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseA_fehlerdiagnose.py \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseA_diagnose_nach_phaseB

PYTHONIOENCODING=utf-8 .venv/bin/python -m pytest \
  research_agent/tests/test_harness_v4_*.py research_agent/tests/test_harness_v3_*.py -q
```

## 6. Empfehlung

Weiter mit der **Satz- und Arm-Paarung** in Prosa, ohne Netzlauf:

1. **Mehrere Arme im selben Satz:** Jede Zahl bekommt den Arm, der direkt vor
   ihr steht (Fenster 40–60 Zeichen), nicht irgendeinen Arm des Satzes. Das
   adressiert die 278 Gruppengrößen-Konflikte und einen Teil der 117 Armfehler.
2. **Arm aus Caption und separater Kopfzeile:** Bei n/N-Tabellen steht der Arm
   oft nur dort; er muss als lokale, aber dokumentierte Quelle gelten. Das ist
   der einzige Weg zu den 140 offenen Ereignisfeldern.
3. **Studienspezifische Labels** (`C/LP/DP`) nur über eine belegte
   Caption-/Kopfzeilen-Zuordnung, nie über geratene Abkürzungen.

Risiko: Eine Arm-Paarung kann bei mehreren Zahlen im Satz falsch greifen;
deshalb bleibt sie offen, wenn zwei Arme gleich nah stehen. Die Leitplanken
(Key ≥ 0,3460, Cell-Precision ≥ 0,4613) gelten weiter.
