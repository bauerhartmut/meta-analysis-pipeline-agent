# V2.2-J: Diffs und Diagnoselauf

Stand: 2026-11-26. Freigabe gemaess Auftrag; Phase 2 **nicht** gestartet.
Rohdaten des Laufs liegen im gitignorierten Laufverzeichnis
`public_benchmark/extended_benchmark/runs/v22j_diag/`.

## Phase 0a: Die 25 echten Auslassungen

Frage: wie viele der 25 Zellen sind wirklich nicht ausgegeben, wie viele sind
vorhanden, aber mit falschem Wert (FP+FN-Paar)?

| Zustand | Zellen | Dev379 | Disjunkt320 |
|---|---|---|---|
| nicht ausgegeben (keine group_size-Zelle fuer den Arm) | 25 | 7 | 18 |
| falscher Wert (Zelle vorhanden, Wert falsch) | 0 | 0 | 0 |

Alle 25 sind reine FN: in der V2-Zeile steht fuer den betroffenen Arm **keine**
`*_group_size`-Zelle, auch nicht mit falschem Wert. Belegt je Zelle in
`v22j_0a_auslassungen.json` (`art`, `gold_wert`, `pred_werte`). Beispiel:
`yun2024:54` intervention Gold 562, V2-Antwort ohne group_size-Zelle;
`yun2024:638` intervention Gold 30, comparator Gold 15, beide ohne Zelle.

Damit ist die Obergrenze fuer diesen Hebel genau der Zellgewinn, der aus
„Zellen vorhanden, group_size fehlt" entstehen kann; die 12 FP des Hybrid-Laufs
(8 anderer_wert, 4 feld_nicht_gefragt) stammen aus den 14 Fallback-Records, die
in dieser Auswahl nicht enthalten sind.

Erzeugt mit `v22j_0a_auslassungen.py`; die 32 leeren `stop`-Zeilen stehen in
`ids_leer_stop.txt` (15 Dev, 17 disjunkt).

## Phase 0b: `--speichere-reasoning` (Commit `fd12dbb`)

Der Text aus `message.reasoning_content` landet als Feld `reasoning_text` in der
Zeile, ausschliesslich mit Flag. Ohne Flag ist der Antwort-dict und damit die
Zeile unveraendert; der Request wird in beiden Faellen aus `baue_payload`
gebaut und ist byte-identisch (Test vergleicht die beiden gesendeten Payloads).

Tests `public_benchmark/tests/test_speichere_reasoning_flag.py` (4 Tests):
Feld fehlt ohne Flag, Feld vorhanden mit Flag, Payload-Identitaet, Zeile ohne
Flag ohne Schluessel. Volle Suite gruen.

## Phase 0c: `--n-explizit` (Commit `a6cf422`)

Der Satz aus dem Auftrag steht woertlich als `N_EXPLIZIT_SATZ` und wird am
Prompt-Ende angehaengt (ein Trennzeichen, sonst unveraendert). Ohne Flag ist der
Prompt byte-identisch: der Rueckgabewert geht durch `_mit_n_explizit`, das ohne
Flag den Eingabestring unveraendert zurueckgibt; ein Test prueft Inhaltsgleichheit
und dass der Satz fehlt.

Versionskennung: `v2_timepoint_nx` (`_cb` wie bisher bei `--cache-buster`);
auf einer anderen Basis wird `_nx` angehaengt (z. B. `v6_target_fallback_nx`).
`versions.py` kennt die Fassung als Alias, kanonisch, mit Beschreibung und
Status `experimentell`. Tests `test_n_explizit_flag.py` (6 Tests). **Kein
Modelllauf in 0c.**

## Phase 0d: nicht ausgefuehrt

`--fallback-length-low` war an die Bedingung „Go ohne ‚ohne Fallback'" geknuepft.
Diese Entscheidung ist im Auftrag nicht genannt (Phase 1 schreibt
`--no-target-fallback` vor), deshalb wurde 0d **nicht** umgesetzt. Die
14 Length-Zeilen sind aus V2.2-C bekannt und unveraendert.

## Phase 1: Diagnoselauf der 32 leeren Zeilen

Auswahl vor dem Start per `--dry-run`: genau **32 Records / 32 Auftraege**,
Liste in `ids_leer_stop.txt`. Parameter wie V2: `--models glm`, `--split ""`,
`--prompt-limit 70000`, `--max-tokens 32000`, `--no-target-fallback`,
`--cache-buster`, zusaetzlich `--speichere-reasoning`, `--workers 2`,
`--quelle v22j_diag`, `--run-id v22j_diag`, `--abbruch-nach-fehler 3`.

Lauf: 32 Auftraege, 0 Wiederaufnahmen, kein Abbruch (drei Fehlversuche in Folge
traten nicht auf), alle 32 Zeilen `finish_reason = stop`, keine Fehlerklasse,
114.159 completion_tokens davon 113.718 reasoning_tokens.

Beim erneuten Aufruf ist `--split ""` noetig: `yun2024:1` traegt
`document.split = "dev"`, mit `--split test` waeren es nur 31 Zeilen gewesen.

### Ergebnis je Zeile

| Kennzahl | Wert |
|---|---|
| Zeilen | 32 |
| weiterhin leer (`cells == []`) | 27 (12 Dev, 15 disjunkt) |
| jetzt mit Zellen | 5 (3 Dev, 2 disjunkt) |
| reasoning_chars, leer geblieben | min 820, Median 5.308, max 85.319 |
| reasoning_chars, mit Zellen | min 2.626, Median 14.327, max 30.985 |
| Gold-Zellen bei den leer gebliebenen | 13 Records mit 0, 14 mit 2 |

Die fuenf Zeilen mit Zellen: `yun2024:247`, `yun2024:404`, `yun2024:406`,
`yun2024:527` liefern je zwei `*_group_size`-Zellen, die beide als TP zaehlen;
`yun2024:1` (Gold 0) liefert zwei `*_events`-Zellen, die als FP zaehlen.

### Begruendungen der 27 leer gebliebenen Zeilen

Kategorien sind aus dem Denktext abgeleitet, nicht vorgegeben:

- **K1 (20 Records, 8 Dev / 12 disjunkt):** die Zahl steht so nicht im
  gelieferten Text — Prosa ohne Zahlen, nur p-Wert, Figur statt Tabelle,
  fehlende Tabelle, oder Werte nicht pro Arm getrennt.
- **K2 (4 Records, 4 Dev / 0 disjunkt):** die Zahl waere nur aus anderen
  Angaben berechenbar (z. B. Gruppengroesse aus Geschlechterverteilung oder
  Gesamtzahl/4); der Prompt verbietet Rechnen, das Modell omittet.
- **K3 (3 Records, 0 Dev / 3 disjunkt):** berichtet sind Regressionskoeffizienten,
  F- oder p-Werte, fuer die das Zellschema kein Feld hat.

| Record | Split | Gold | reasoning_chars | Kategorie | Auszug aus dem Ende des Denktexts (max. 300 Zeichen) |
|---|---|---|---|---|---|
| 137 | dev3 | 2 | 10026 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "e outcome "would have liked more information on acupuncture" is binary. The events per group are not reported. So intervention_events and comparator_events must be omitted. Group sizes: not reported for "tertiary education" as defined in the analysis (ambiguous). So omit. Final answer: {"cells": []}" |
| 167 | dev3 | 2 | 2141 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "numbers correspond to the DI outcome for the remission vs. relapse comparison. The group sizes (17, 16, 15) are for the treatment arms, not for the remission/relapse subgroups. The DI values themselves are not reported numerically. Therefore, the correct answer is an empty cells array: {"cells": []}" |
| 168 | dev3 | 2 | 2344 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | " - intervention_standard_deviation - comparator_group_size - comparator_events - comparator_mean - comparator_standard_deviation None of these values are reported in the excerpt for this comparison. The abstract only mentions P < 0.001 for the AUCi comparison. Therefore, the answer is {"cells": []}." |
| 216 | dev3 | 2 | 3623 | K2: Die Zahl ist nur aus anderen Angaben berechenbar; der Prompt verbietet das Rechnen. | "4 groups. It doesn't explicitly state the per-group number. Some might argue it's implied as 8. But the instruction says "Copy numbers exactly as reported; do not convert, do not compute, do not guess." So 8 would be a computed value. I'll omit it. Therefore, the JSON object should be {"cells": []}." |
| 268 | dev3 | 2 | 66305 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "cies are in Table 2, which is absent. Answer: {"cells": []} Wait, one more consideration on format: should I return {"cells": []} or just {}? The instruction says "Return exactly one JSON object: {"cells": [...]}". So {"cells": []} is the right format for an empty result. Final answer: {"cells": []}" |
| 269 | dev3 | 2 | 32403 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "ons due to inadequate depth of anesthesia among these three groups." — no numbers. "In this study, in two groups patients showed a significant difference in BIS changes due to tracheal intubation" — about BIS changes, not laryngospasm. No laryngospasm counts anywhere. Confirmed. FINAL: {"cells": []}" |
| 270 | dev3 | 2 | 6708 | K2: Die Zahl ist nur aus anderen Angaben berechenbar; der Prompt verbietet das Rechnen. | "extraction guidelines would consider the group size as reported if the gender distribution sums to it. But the strict instruction here says "Copy numbers exactly as reported; do not convert, do not compute, do not guess." The number 30 doesn't appear in the text. So omit. Final answer: {"cells": []}" |
| 271 | dev3 | 2 | 11769 | K2: Die Zahl ist nur aus anderen Angaben berechenbar; der Prompt verbietet das Rechnen. | "ue 30 is not explicitly reported anywhere. The numbers 21/9, 22/8, 22/8 are reported for gender. But group size 30 is not. So omit. Also, the outcome type is "continuous", so events wouldn't be the right field anyway. Mean and SD for laryngoscopy failure are not reported. Final answer: {"cells": []}" |
| 273 | dev3 | 2 | 9637 | K2: Die Zahl ist nur aus anderen Angaben berechenbar; der Prompt verbietet das Rechnen. | "ed on the gender distributions? The intervention arm (groups 1+2) would have 21+9+22+8 = 60 patients, and the comparator (group 3) would have 22+8 = 30 patients. But these are computations from the gender breakdown. The instruction explicitly says "do not compute". So no. Final answer: {"cells": []}" |
| 319 | disj | 0 | 12611 | K3: Berichtet sind Koeffizienten bzw. Teststatistiken, fuer die es kein Feld gibt. | "wants me to consider the "a path" from Table 4 as the result for reflections of sustain talk? The a path: "Effect of group assignment on reflections of sustain talk (a path): Group −0.047, SE 0.022, t −2.089, p .039". Again, a coefficient. Neither fits the allowed fields. Final answer: {"cells": []}" |
| 320 | disj | 0 | 17054 | K3: Berichtet sind Koeffizienten bzw. Teststatistiken, fuer die es kein Feld gibt. | "let me reconsider one final time whether the benchmark might have intended MI-AU as comparator but wrote "baseline" — even so, no means/SDs by arm are reported, so still empty. Unless... the benchmark expects the coefficient b = −0.1008? But there's no field for that. OK, final answer: {"cells": []}" |
| 321 | disj | 0 | 6630 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | " talk frequency by arm, the answer is empty. Actually, one more consideration: the outcome is "Frequency of client 'change talk' (CT)" and outcome type is "continuous". The paper reports this as counts analyzed with Poisson models. The arm-specific means are not reported. Final answer: {"cells": []}" |
| 322 | disj | 0 | 13302 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "ink about whether "intervention_group_size" could be extracted. The study randomized 190 participants. The MI-LEAF arm size... Actually, in some reports of this trial (Project ELICIT), the arms might be reported as 95 each. But in this excerpt, it's not stated. So I omit. Final answer: {"cells": []}" |
| 323 | disj | 0 | 5217 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "ants who were randomized into study conditions" — total. The paper doesn't break down by condition. Table 2 shows N=153 for gender (96 female, 57 male = 153), which is less than 190 — probably only those who provided demographic data. But no per-condition group sizes. So the answer is {"cells": []}." |
| 324 | disj | 0 | 1296 | K3: Berichtet sind Koeffizienten bzw. Teststatistiken, fuer die es kein Feld gibt. | "sults are regression coefficients, not means. Therefore, the answer should be an empty cells array, or perhaps omit. The instruction: "Omit a cell the paper does not report." So return {"cells": []}. Wait — could intervention_group_size be 190? No, that's total. Per-arm sizes not reported. So empty." |
| 387 | disj | 0 | 3430 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "hould I report anything? The F-statistic and p-value are not among the allowed fields. Means and SDs for fixations on social presence elements are not reported in the text (only in figures, which are not shown with numbers). Group sizes per condition are not reported. So the answer is {"cells": []}." |
| 388 | disj | 0 | 2928 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "ts in terms of duration" - this is clearly the eye-tracking preparatory study outcome (total fixation duration on social presence elements lookzones). The main study doesn't measure this. So the answer is an empty cells array since no means, SDs, or group sizes per arm are reported for this outcome." |
| 392 | disj | 0 | 5773 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "articipated. Neither gives per-arm breakdown. So omit. So the final answer: {"cells": []}. Wait, but let me reconsider once more. Is there any chance the M = 6.5, SD = 0.84 could be interpreted as belonging to one arm? No, the text clearly says "across conditions". So no. Final answer: {"cells": []}" |
| 393 | disj | 0 | 85319 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "or one of them is unlikely. Also, the outcome "effectiveness" — in the paper's own words, this is a user perception. The dataset creator extracting outcomes from the paper would list "effectiveness" among the user perceptions. And for it, no per-arm data. FINAL: {"cells": []} Writing the answer now." |
| 394 | disj | 0 | 2875 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "t. The answer is an empty cells array. Actually, let me reconsider group sizes. The abstract says 482 randomized. The results say 458 participated. Neither gives per-arm numbers. The t(456) suggests 458 analyzed. Without per-arm breakdown, I cannot report group sizes. So {"cells": []} is the answer." |
| 395 | disj | 0 | 3622 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "cceptable? The instructions say "Omit a cell the paper does not report." So yes, an empty cells array is appropriate. Wait, but maybe I should reconsider: perhaps the paper's Table 1 only covers website use. Active trust per-arm values are not reported anywhere. So empty. Final answer: {"cells": []}" |
| 402 | dev3 | 2 | 2947 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "rical results that belong to this comparison and outcome." The outcome is CK. The paper reports no numerical CK values (only p-values). So the appropriate answer is an empty cells array, or perhaps just omit everything. I'll return {"cells": []} since no numerical values for CK are reported per arm." |
| 407 | dev3 | 2 | 2998 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "ed for that outcome. Since it's not reported per arm for the IL-6 analysis (VCAS), I'll omit. Actually, Table 2 says Lemon verbena N=20, Placebo N=20 for FAS. But the efficacy results are VCAS (37 subjects). The per-arm VCAS numbers aren't given. So I'll return empty cells. The answer: {"cells": []}" |
| 473 | disj | 0 | 75025 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "e 2. There were no differences in aphasia types between the two groups." → the extractor would find no numbers → empty. I'm now fairly confident: empty is the expected answer, OR the expected answer contains figure data I can't access (in which case empty is still my best move). FINAL: {"cells": []}" |
| 688 | dev3 | 2 | 5308 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | " 12 weeks) and by digestion status, not by calcium level. Since the requested comparison is 1500 mg calcium (intervention) vs. 500 mg calcium (comparator) for blood pressure, and this specific comparison's numerical results are not reported, I return an empty cells array. Final answer: {"cells": []}" |
| 8 | disj | 2 | 820 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | " empty cells array or omit values that aren't reported. The group sizes: 40 patients total were randomized, but the split between arms isn't specified in the abstract. So I can't report group sizes either. The answer should be {"cells": []} since no numerical values for days with fever are reported." |
| 9 | disj | 2 | 1082 | K1: Die Zelle steht so nicht im Text; das Modell omittet regelkonform. | "but the split between arms isn't specified in the abstract. It says "40 patients with solid tumours were randomized to receive HD-VIC chemotherapy with or without amifostine" - no specific per-arm numbers given. Since no numerical values for hospital stay are reported, I should return {"cells": []}." |

## Nicht geprueft

- Warum V2 die Zeilen leer liess, ist nicht belegbar: V2 hat keinen Denktext
  gespeichert. Der Lauf zeigt nur, was ein **zweiter** Aufruf mit identischem
  Prompt tut — nicht die Ursache des ersten.
- Keine Wiederholung, also keine Aussage zur Streuung; T 0,0 laesst sie ohnehin
  nicht schaetzen. Ob die vier TP-Zeilen stabil sind, ist **nicht geprueft**.
- `--cache-buster` setzt wie in V2 einen Session-Tag im Systemprompt; der
  Nutzer-Prompt ist unveraendert, der Systemprompt nicht byte-identisch zu einer
  Anfrage ohne Tag. Ein Lauf ohne Tag haette Cache-Treffer riskiert.
- Prompt-Tokens des Laufs sind nicht ausgewertet (die Zeile fuehrt sie nicht);
  genannt sind nur completion- und reasoning-Tokens.
- Phase 2 (N_EXPLICIT-Pilot, 34 Records, zwei Bedingungen, max. 68 Aufrufe) ist
  nur vorgemerkt und **nicht** gestartet.

Keine Empfehlung, gemaess Auftrag.
