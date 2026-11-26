# V2.2-E: Restliche FN verstehen

Stand: 2026-11-26. Nur lesend, kein Modellaufruf, kein Diff an Pipeline, Gold oder
Records. Skript: `v22e_audit.py`, Rohdaten: `v22e_audit.json`. Volltextsuche mit
denselben Wortgrenzen-Mustern wie `audit_truncation.py` (`fundstelle`,
`kontext_art`), Texte aus `document.path` (Markdown-Volltexte).

## a) Die 28 FN der 14 Fallback-Records

Bezugsgroesse: Hybrid-Zeilen aus V2.2-D (`predictions_hybrid_v22d.jsonl`) gegen
Gold, Feld + Arm, TOL 1e-6. 66 Goldzellen, 38 TP, 12 FP, **28 FN**.

| Feldart | FN | Gold im Volltext | Gold nicht im Volltext |
|---|---|---|---|
| events | 10 | 8 | 2 |
| standard_deviation | 10 | 2 | 8 |
| mean | 4 | 2 | 2 |
| **group_size** | **4** | **4** | **0** |
| Summe | 28 | 16 | 12 |

- **group_size-Anteil: 4 von 28** (14 %). Es sind `yun2024:558` (intervention 12.0,
  comparator 16.0) und `yun2024:582` (intervention 16.0, comparator 16.0).
- Arme ausgeglichen: intervention 14, comparator 14.
- Fundstelle der 16 belegten Goldwerte: Prosa 12, Tabelle 3, Abstract 1.

Einzelfaelle:

| Record | Feld | Arm | Gold | im Volltext | Fundstelle |
|---|---|---|---|---|---|
| 65 | intervention_events | intervention | 14.0 | ja | Prosa |
| 65 | comparator_events | comparator | 3.0 | ja | Abstract |
| 66 | intervention_events | intervention | 14.0 | ja | Prosa |
| 66 | comparator_events | comparator | 4.0 | ja | Prosa |
| 130 | intervention_events | intervention | 11.0 | ja | Prosa |
| 130 | comparator_events | comparator | 10.0 | ja | Prosa |
| 159 | intervention_standard_deviation | intervention | 6.39 | nein | - |
| 159 | comparator_standard_deviation | comparator | 5.9 | nein | - |
| 213 | intervention_mean | intervention | 5.8 | ja | Tabelle |
| 213 | intervention_standard_deviation | intervention | 0.5 | ja | Prosa |
| 213 | comparator_mean | comparator | 5.9 | ja | Tabelle |
| 213 | comparator_standard_deviation | comparator | 0.7 | ja | Tabelle |
| 304 | intervention_events | intervention | 14.0 | ja | Prosa |
| 304 | comparator_events | comparator | 10.0 | ja | Prosa |
| 556 | intervention_mean | intervention | -17.1 | nein | - |
| 556 | intervention_standard_deviation | intervention | 68.08 | nein | - |
| 556 | comparator_mean | comparator | -19.57 | nein | - |
| 556 | comparator_standard_deviation | comparator | 93.53 | nein | - |
| 557 | intervention_standard_deviation | intervention | 68.08 | nein | - |
| 557 | comparator_standard_deviation | comparator | 93.53 | nein | - |
| 558 | intervention_group_size | intervention | 12.0 | ja | Prosa |
| 558 | intervention_standard_deviation | intervention | 12.35 | nein | - |
| 558 | comparator_group_size | comparator | 16.0 | ja | Prosa |
| 558 | comparator_standard_deviation | comparator | 65.41 | nein | - |
| 582 | intervention_group_size | intervention | 16.0 | ja | Prosa |
| 582 | comparator_group_size | comparator | 16.0 | ja | Prosa |
| 624 | intervention_events | intervention | 74.0 | nein | - |
| 624 | comparator_events | comparator | 74.0 | nein | - |

Hinweise: `556` und `557` liegen im selben Dokument (21.688 Zeichen) und teilen
die Goldwerte; `159` (37.655 Zeichen) und `624` (19.546 Zeichen) haben ihre
Goldwerte nicht im Volltext. `582` lieferte `{"cells": []}`, obwohl beide
`group_size`-Werte (16.0/16.0) in der Prosa stehen.

## b) Die 125 group_size-FN aus Phase 1b

Quelle: `missing_field_audit_phase1/audit_truncation_zeilen.csv`, Zeilen mit
`status = im_prompt_trotzdem_fn` (240 gesamt) und Feldart `group_size`.

| Fundstelle | gesamt | Anteil | Dev379 | disjunkt320 |
|---|---|---|---|---|
| Prosa | 100 | 80,0 % | 77 | 23 |
| Tabelle | 20 | 16,0 % | 6 | 14 |
| Abstract | 5 | 4,0 % | 5 | 0 |
| Summe | 125 | 100 % | 88 | 37 |

- **80 % der group_size-FN stehen in Prosa** (Vergleich: alle 240 Im-Prompt-FN
  zusammen 71 % Prosa).
- Arm: comparator 68, intervention 57.
- `gold_im_volltext = ja` bei allen 125 Zeilen; der Wert steht also im
  Prompt-Fenster, das Modell hat ihn nur nicht als Zelle ausgegeben.
- Split-Unterschied: Dev fast ausschliesslich Prosa (77 von 88), disjunkt
  deutlich tabellenlastiger (14 von 37).

## c) Auswahlvorschlag N_EXPLICIT-Pilot (nur Liste)

**Kandidaten (17):** Dev-Records, bei denen `group_size` als FN fehlt, waehrend
mean/SD/events desselben Records extrahiert wurden (Methode wie Phase 1b,
Check C; V2-Basis `predictions_nachzug_20261122.jsonl`). Reproduziert exakt die
17 aus Phase 1b.

| Record | Dokument | Goldzellen | Text-Chars | finish_reason (V2) |
|---|---|---|---|---|
| yun2024:208 | PMC5459456 | 6 | 47414 | stop |
| yun2024:210 | PMC5459456 | 6 | 47414 | stop |
| yun2024:211 | PMC5459456 | 6 | 47414 | stop |
| yun2024:212 | PMC5459456 | 6 | 47414 | stop |
| yun2024:214 | PMC5459456 | 6 | 47414 | stop |
| yun2024:215 | PMC5459456 | 6 | 47414 | stop |
| yun2024:217 | PMC5459456 | 6 | 47414 | stop |
| yun2024:218 | PMC5459456 | 6 | 47414 | stop |
| yun2024:219 | PMC5459456 | 6 | 47414 | stop |
| yun2024:220 | PMC5459456 | 6 | 47414 | stop |
| yun2024:221 | PMC5459456 | 6 | 47414 | stop |
| yun2024:222 | PMC5459456 | 6 | 47414 | stop |
| yun2024:223 | PMC5459456 | 6 | 47414 | stop |
| yun2024:487 | PMC3786549 | 6 | 31597 | stop |
| yun2024:489 | PMC3786549 | 6 | 31597 | stop |
| yun2024:638 | PMC4132222 | 2 | 32145 | stop |
| yun2024:83 | PMC3580751 | 6 | 29438 | stop |

Alle 17 sind `continuous`, keiner davon ist einer der 14 Fallback-Records.

**Kontrolle (17):** Dev-Records mit mindestens einem `group_size`-TP in V2.
Auswahl deterministisch: Pool (293 Records) nach `record_id` sortiert, jeder
17. Eintrag, erste 17.

| Record | Dokument | Goldzellen | Text-Chars | finish_reason (V2) |
|---|---|---|---|---|
| yun2024:100 | PMC4183415 | 6 | 37528 | stop |
| yun2024:129 | PMC4493951 | 2 | 21830 | stop |
| yun2024:172 | PMC5079604 | 2 | 2025 | stop |
| yun2024:263 | PMC5771543 | 4 | 45483 | stop |
| yun2024:283 | PMC3654355 | 6 | 35681 | stop |
| yun2024:299 | PMC4355974 | 4 | 31783 | stop |
| yun2024:341 | PMC5655920 | 2 | 32709 | stop |
| yun2024:38 | PMC3169777 | 4 | 28521 | stop |
| yun2024:408 | PMC3475525 | 6 | 28506 | stop |
| yun2024:430 | PMC3475525 | 6 | 28506 | stop |
| yun2024:463 | PMC5726464 | 2 | 18911 | stop |
| yun2024:518 | PMC5154016 | 6 | 14136 | stop |
| yun2024:570 | PMC5541727 | 2 | 42822 | stop |
| yun2024:591 | PMC115849 | 2 | 29181 | stop |
| yun2024:606 | PMC115849 | 2 | 29181 | stop |
| yun2024:642 | PMC5830087 | 4 | 39624 | stop |
| yun2024:691 | PMC4210722 | 4 | 33205 | stop |

Struktur der Mengen: Kandidaten stammen aus **4 Dokumenten** (13 aus
PMC5459456 = 76 %, 2 aus PMC3786549, je 1 aus PMC4132222 und PMC3580751);
die Kontrolle aus 15 Dokumenten. `PMC5459456` hat 47.414 Zeichen und liegt damit
ueber dem 45.000-Limit, die Goldwerte liegen laut Phase 1b aber innerhalb des
Prompt-Fensters.

## Nicht geprüft

- Ob der Goldwert im Volltext an der *richtigen* Stelle steht (Tabelle/Zeile
  des Records) — die Suche ist dokumentweit, nicht recordlokal.
- Warum das Modell die belegten Werte nicht ausgibt (Prompt-, Reasoning- oder
  Sampling-Anteil) — dazu waere ein Lauf noetig.
- Die 12 FN ohne Volltextfund koennen auch in der PDF-Vorlage fehlen; die
  Markdown-Konvertierung wurde nicht gegen das PDF geprueft.
- Wirkung eines N_EXPLICIT-Prompts: nicht gemessen, kein Lauf gestartet.
