# V2.2-I: Bereinigte Obergrenze und Pilotlisten

Stand: 2026-11-26. Nur lesend, kein Modellaufruf. Skript `v22i_obergrenze.py`,
Rohdaten `v22i_obergrenze.json`. Basis: 78 A/B-Zellen aus 46 Records
(`v22g_explizit.json`), V2-Zustand aus `predictions_nachzug_20261122.jsonl`,
Hybrid aus `v22d_hybrid/predictions_hybrid_v22d.jsonl`.

## a) Zustand der V2-Zeile je A/B-Zelle

| Zustand | Zellen ges. | Records | Dokumente | Zellen Dev | Zellen disj. |
|---|---|---|---|---|---|
| length | 22 | 11 | 7 | 18 | 4 |
| leere Antwort (`{"cells": []}`) | 22 | 12 | 6 | 16 | 6 |
| **echte Auslassung** (Zellen da, group_size fehlt) | **25** | **14** | **7** | **7** | **18** |
| group_size vorhanden | 9 | 9 | 2 | 3 | 6 |
| Summe | 78 | 46 | – | 44 | 34 |

Nur **25 von 78 Zellen (32,1 %)** sind echte Auslassungen. 44 Zellen (56,4 %)
liegen in Zeilen, die gar keine Zellen geliefert haben (length 22, leer 22); bei
9 Zellen (11,5 %) hat der Record auf dem anderen Arm ein group_size-TP, die Zelle
ist also eine Arm-Asymmetrie.

Verteilung der echten Auslassungen: Dev 7 Zellen in 4 Records/3 Dokumenten,
disjunkt 18 Zellen in 10 Records/4 Dokumenten — der Hebel liegt überwiegend im
disjunkten Split.

**Fallback-Anteil:** 22 der 78 Zellen liegen in den 14 Fallback-Records, alle im
Zustand `length` (11 Records). Nach dem Hybrid-Lauf (V2.2-D) sind davon noch
**4 Zellen FN**: `yun2024:558` (intervention/comparator_group_size) und
`yun2024:582` (intervention/comparator_group_size). Die übrigen 18 sind durch
den Fallback abgedeckt.

## b) Kandidaten gepoolt (nur echte Auslassung)

Pool 14 Records → **10 ausgewählt** (Dokumentlimit 2; Pool reicht nicht für 12).
Regel wie in Auftrag H: nach `record_id` sortiert, max. 2 je Dokument.

| Record | Split | Dokument | Klasse | Arme | Gold | Text-Chars | V2-Zellen | V2 finish |
|---|---|---|---|---|---|---|---|---|
| yun2024:54 | disjunkt | PMC3195393 | A | beide | 4 | 32466 | 2 | stop |
| yun2024:83 | dev | PMC3580751 | B | intervention | 6 | 29438 | 4 | stop |
| yun2024:134 | disjunkt | PMC4574984 | B | comparator | 6 | 43252 | 2 | stop |
| yun2024:135 | disjunkt | PMC4574984 | A | intervention | 6 | 43252 | 2 | stop |
| yun2024:227 | disjunkt | PMC5498715 | A | beide | 6 | 37880 | 4 | stop |
| yun2024:230 | disjunkt | PMC5498715 | A | beide | 6 | 37880 | 4 | stop |
| yun2024:427 | disjunkt | PMC3877023 | A | beide | 6 | 37619 | 4 | stop |
| yun2024:487 | dev | PMC3786549 | A | beide | 6 | 31597 | 4 | stop |
| yun2024:489 | dev | PMC3786549 | A | beide | 6 | 31597 | 4 | stop |
| yun2024:638 | dev | PMC4132222 | A | beide | 2 | 32145 | 2 | stop |

Alle zehn haben eine vollständige V2-Antwort (`stop`, Zellen vorhanden) — der
Zustand ist per Konstruktion „Zellen da, group_size fehlt".

## c) K1 gepoolt (group_size-TP, vollständige Antwort)

Pool 530 Records (TP, `stop`, Zellen vorhanden), nach Ausschluss von b) und der
14 Fallback-Records 530 offen; Schrittweite 44 → **12 ausgewählt**,
12 verschiedene Dokumente.

| Record | Split | Dokument | Gold | Text-Chars | V2-Zellen |
|---|---|---|---|---|---|
| yun2024:15 | disjunkt | PMC2667135 | 4 | 32148 | 4 |
| yun2024:68 | dev | PMC3321528 | 2 | 24893 | 2 |
| yun2024:100 | dev | PMC4183415 | 6 | 37528 | 6 |
| yun2024:197 | disjunkt | PMC5380284 | 2 | 19395 | 2 |
| yun2024:259 | disjunkt | PMC5711682 | 4 | 19357 | 4 |
| yun2024:303 | dev | PMC4357072 | 6 | 18592 | 4 |
| yun2024:358 | dev | PMC5971365 | 4 | 23702 | 4 |
| yun2024:411 | dev | PMC3475525 | 6 | 28506 | 6 |
| yun2024:461 | dev | PMC5726464 | 2 | 18911 | 4 |
| yun2024:517 | dev | PMC5154016 | 6 | 14136 | 6 |
| yun2024:566 | dev | PMC5541727 | 2 | 42822 | 2 |
| yun2024:606 | dev | PMC115849 | 2 | 29181 | 4 |

`yun2024:61` (length mit 310 Zeichen Teil-JSON) ist damit ausgeschlossen, ebenso
alle Length- und Leerzeilen.

## d) K2 gepoolt (Gold ohne group_size, Gold-Zellen > 0)

Pool **25 Records in 8 Dokumenten**, davon **20 mit group_size-FP** in V2.
Auswahl **12** (Schrittweite 2, max. 2 je Dokument).

| Record | Split | Dokument | Gold | Text-Chars | V2-Zellen |
|---|---|---|---|---|---|
| yun2024:385 | disjunkt | PMC3577738 | 4 | 33852 | 4 |
| yun2024:386 | disjunkt | PMC3577738 | 4 | 33852 | 4 |
| yun2024:455 | disjunkt | PMC4483334 | 2 | 22834 | 2 |
| yun2024:457 | disjunkt | PMC4483334 | 2 | 22834 | 2 |
| yun2024:468 | dev | PMC5515881 | 4 | 36508 | 6 |
| yun2024:470 | dev | PMC5515881 | 4 | 36508 | 6 |
| yun2024:514 | dev | PMC4033571 | 2 | 41885 | 2 |
| yun2024:515 | dev | PMC4033571 | 2 | 41885 | 3 |
| yun2024:626 | disjunkt | PMC3493722 | 2 | 19546 | 4 |
| yun2024:636 | dev | PMC5777645 | 4 | 32804 | 6 |
| yun2024:656 | disjunkt | PMC5773985 | 4 | 27936 | 6 |
| yun2024:659 | disjunkt | PMC5773985 | 4 | 27936 | 6 |

**Gold-Zellen = 0, nur zählbar (31 Records, nicht ausgewählt):** `yun2024:1`,
`2`, `17`, `18`, `19`, `319`, `320`, `321`, `322`, `323`, `324`, `387`, `388`,
`392`, `393`, `394`, `395`, `396`, `472`, `473`, `484`, `485`, `648`, `649`,
`650`, `651`, `652`, `653`, `654`, `658`, `660`.

## e) Prompt-Länge (berechnet mit `build_prompt`, kein Aufruf)

Aufruf wie im V2-Lauf: `build_prompt(record, text, limit=…)` ohne
`cell_timepoint`, ohne `target_fallback`, `group_size_mode="aus"`.

| Liste | Records | Prompt-Zeichen (limit 70.000) | Prompt-Zeichen (limit 45.000) |
|---|---|---|---|
| b Kandidaten | 10 | 367.732 | 367.732 |
| c K1 | 12 | 321.391 | 321.391 |
| d K2 | 12 | 390.921 | 390.921 |
| **Summe** | **34** | **1.080.044** | **1.080.044** |

Beide Limits liefern identische Werte, weil **kein ausgewähltes Dokument über
45.000 Zeichen** liegt (Maximum 43.252 in b, 42.822 in c, 41.885 in d). Die
V2-Prompt-Grenze von 70.000 wirkt in diesen Listen nicht.

Token-Schätzung (4 Zeichen je Token, **Schätzung, keine Messung**):

- ein Lauf der drei Listen (34 Aufrufe): **≈ 270.000 Prompt-Tokens**;
- zwei Läufe (68 Aufrufe, z. B. zwei Bedingungen): **≈ 540.000 Prompt-Tokens**.

Eine Bedingung „mit N_EXPLICIT-Zusatz" ist nicht berechenbar, solange der
Zusatztext nicht geschrieben ist — **nicht geprüft**.

## Befund in einem Satz

Der A/B-Hebel ist kleiner als er aussieht: nur 25 der 78 Zellen sind echte
Auslassungen, 44 liegen in Zeilen ohne jede Antwort und 9 sind Arm-Asymmetrien;
der gepoolte Kandidatenpool schrumpft dadurch auf 14 Records (10 nach
Dokumentlimit), und alle Pilotdokumente bleiben unter der 45.000-Zeichen-Grenze.

## Nicht geprüft / Grenzen

- Warum 44 Zellen in length/leer-Zeilen liegen, ist nicht Teil dieser Auswertung
  (V2.2-C hat den Fallback für 14 Records gemessen).
- Die Zustandszuordnung „group_size vorhanden" nutzt TP-Matching (Feld + Arm,
  TOL 1e-6); eine vorhandene, aber falsche group_size-Zelle zählt als
  „echte Auslassung", weil sie kein TP ist.
- Prompt-Länge ist Zeichenzahl des gebauten Prompts, keine Tokenmessung; die
  4-Zeichen-pro-Token-Annahme ist eine Schätzung.
- Ob die 31 Gold-0-Records für einen Pilot sinnvoll sind, ist offen (kein
  numerisches Gold, nur FP-Zählung möglich).
- Die Auswahlregel ist deterministisch, aber nicht geschichtet: b) enthält 6
  disjunkte und 4 Dev-Records, c) 9 Dev und 3 disjunkte, d) 5 Dev und 7 disjunkte.
