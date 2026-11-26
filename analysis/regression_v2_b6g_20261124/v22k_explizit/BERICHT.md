# V2.2-K: Fallback-Diff und N_EXPLICIT-Pilot

Stand: 2026-11-26. Phase 0 umgesetzt, Phase 1 gelaufen (68 Aufrufe), danach
Stopp. Keine Empfehlung.

## Phase 0a: `--fallback-length-low` (Commit `835280b`)

Das Flag liest eine vorhandene Predictions-Datei (`--length-quelle`), waehlt je
Record die **letzte** Zeile und nimmt nur Records auf, deren Zeile
`fehlerklasse = length_ohne_ergebnis` traegt **und** keine Zellen hat. Damit kann
eine Zeile mit Zellen nie ersetzt werden. Der Aufruf laeuft mit
`reasoning_effort = low`; Prompt, `prompt-limit`, `max_tokens`, Zeitpunkt-
Parameter und Temp bleiben unveraendert. Je Zeile steht die Herkunft in
`provenienz` (Quelle, Auswahlregel, `reasoning_effort`, `quelle`).

Dry-Run gegen die V2-Basis (`predictions_nachzug_20261122.jsonl`):

```
FALLBACK-LENGTH-LOW: 14 Zeilen, reasoning_effort=low
14 Records, 14 offene Auftraege
yun2024:63,65,66,130,159,209,213,304,525,556,557,558,582,624
```

Genau die 14 bekannten Records. Tests ohne Netz in
`test_fallback_length_low.py` (3 Tests): Auswahl, Ausschluss einer
Length-Zeile **mit** Zellen, Dry-Run-Zaehlung, `reasoning_effort=low` und
Provenienz in der Zeile. Ohne Flag bleibt der Pfad unveraendert.

Zusatz fuer Phase 1: `--session-tag` (Commit `204b8f5`), damit ON und OFF
denselben Systemprompt tragen. Ohne Flag weiter zufaellig je Lauf (2 Tests).

## Phase 1: Aufbau

34 Records aus `v22i_obergrenze.json` (Kandidaten 10, K1 12, K2 12; Liste in
`ids_34.txt`), je zwei Bedingungen:

| | OFF (`v22k_off`) | ON (`v22k_on`) |
|---|---|---|
| Prompt | V2, unveraendert | V2 + ein Leerzeichen + `N_EXPLIZIT_SATZ` |
| Version | `v2_timepoint_cb` (34/34) | `v2_timepoint_nx_cb` (34/34) |
| Session-Tag | `v22k20261126` | `v22k20261126` (identisch) |
| Parameter | glm, `--split ""`, prompt-limit 70000, max_tokens 32000, T 0,0, kein reasoning_effort, `--no-target-fallback`, workers 2, `--speichere-reasoning`, `--abbruch-nach-fehler 3` | gleich |

Dry-Run vor dem Start: je Bedingung genau 34 Records / 34 Auftraege. Beide
Laeufe: 34 Zeilen, 0 Wiederaufnahmen, kein Abbruch. OFF 33 ok, ON 32 ok und
1× `length_ohne_ergebnis` (`yun2024:100`). Tokens: OFF 80.166 completion
(76.968 reasoning), ON 75.925 completion (72.540 reasoning).

Der Satz ist woertlich unveraendert: `N_EXPLIZIT_SATZ` entspricht dem Auftragstext
(Test `test_satz_ist_woertlich_der_auftragstext`, Commit `a6cf422`).

## Auswertung (Scorer Feld+Arm, TOL 1e-6)

Records ohne numerisches Gold werden wie in `score_cells` uebersprungen, ihre
Zellen zaehlen nicht als FP. `bilanz` liefert TP/FP je Record.

### Gesamt und je Gruppe

| Gruppe | OFF-stored TP/FP | OFF-Wdh TP/FP | ON TP/FP | ΔTP | ΔFP | ΔTP/(ΔTP+ΔFP) |
|---|---|---|---|---|---|---|
| Kandidaten (10) | 30 / 2 | 30 / 4 | 40 / 8 | **+10** | **+6** | 0,625 |
| K1 (12) | 40 / 8 | 40 / 6 | 32 / 6 | **−8** | 0 | – |
| K2 (12) | 32 / 19 | 32 / 18 | 32 / 21 | 0 | +3 | 0,000 |
| **gesamt (34)** | **102 / 29** | **102 / 28** | **104 / 35** | **+2** | **+7** | **0,222** |

ΔTP = TP_ON − max(TP_stored, TP_Wdh), ΔFP = FP_ON − min(FP_stored, FP_Wdh), wie
im Auftrag, auf Gruppenebene gerechnet.

### Getrennt Dev / disjunkt

| Split | Gruppe | OFF-stored | OFF-Wdh | ON | ΔTP | ΔFP |
|---|---|---|---|---|---|---|
| Dev379 | Kandidaten (4) | 12 / 2 | 14 / 2 | 18 / 4 | +4 | +2 |
| Dev379 | K1 (9) | 30 / 8 | 30 / 6 | 22 / 6 | −8 | 0 |
| Dev379 | K2 (5) | 16 / 7 | 16 / 8 | 16 / 9 | 0 | +2 |
| Dev379 | gesamt (18) | 58 / 17 | 60 / 16 | 56 / 19 | −4 | +3 |
| disjunkt320 | Kandidaten (6) | 18 / 0 | 16 / 2 | 22 / 4 | +4 | +4 |
| disjunkt320 | K1 (3) | 10 / 0 | 10 / 0 | 10 / 0 | 0 | 0 |
| disjunkt320 | K2 (7) | 16 / 12 | 16 / 10 | 16 / 12 | 0 | +2 |
| disjunkt320 | gesamt (16) | 44 / 12 | 42 / 12 | 48 / 16 | +4 | +4 |

Der Gesamtverlust in Dev kommt aus K1: `yun2024:100` (6 Gold-Zellen, ON `length`,
0 Zellen) und `yun2024:358` (Gold 4, ON `stop` mit 2 Zellen, TP 2 → 0).

### group_size-Zellen, die nur in ON stehen (Kandidaten)

14 Zellen in 7 Records; 8 davon TP, 6 FP.

| Record | Dokument | intervention_group_size | comparator_group_size | Gold (int/comp) | Status |
|---|---|---|---|---|---|
| 227 | PMC5498715 | 35 | 35 | 35 / 35 | TP / TP |
| 230 | PMC5498715 | 35 | 35 | 35 / 35 | TP / TP |
| 487 | PMC3786549 | 44 | 44 | 44 / 44 | TP / TP |
| 638 | PMC4132222 | 30 | 15 | 30 / 15 | TP / TP |
| 134 | PMC4574984 | 326 | 326 | 110 / 95 | FP / FP |
| 54 | PMC3195393 | 89 | 97 | 562 / 463 | FP / FP |
| 83 | PMC3580751 | 492 | 881 | 940 / 1831 | FP / FP |

Nicht in dieser Liste: `yun2024:135` und `yun2024:489` (group_size schon in OFF),
`yun2024:427` (group_size in OFF mit anderen Werten: 48/55, in ON 44/49 = Gold).

### Tor (nur Zahlen)

1. ΔTP > 0 auf Kandidaten aus mindestens 2 Dokumenten: **3 Dokumente**
   (PMC5498715, PMC3786549, PMC4132222).
2. ΔTP/(ΔTP+ΔFP) über alle Gruppen: **0,222** (2/9).
3. K1: TP_ON **32** gegen min(TP_OFF) **40**.
4. Neue Abbrueche in ON gegenueber beiden OFF: **1** `length`
   (`yun2024:100`), **1** neue Leerzeile (derselbe Record).

### Streuung OFF-stored vs OFF-Wiederholung (Zellmenge)

**7 von 34** Records unterscheiden sich: `yun2024:135`, `yun2024:230`,
`yun2024:427`, `yun2024:489`, `yun2024:461`, `yun2024:626`, `yun2024:514`.
Beispiel `yun2024:230`: OFF-stored 4 TP, OFF-Wiederholung 0 Zellen.

Zusatzrechnung, nicht Teil des Tors: bildet man ΔTP je Record und summiert dann,
steht ON 40 gegen 34 (max je Record) = **+6** statt +10; die Gruppenformel
vergleicht Summen, nicht Records.

### Reasoning

Fuer Kandidaten, bei denen ON `group_size` weiterhin weglaesst: **0 Faelle** —
alle zehn Kandidaten-Records tragen in ON beide `*_group_size`-Zellen (richtig
oder falsch). Damit gibt es hier keinen Denktext zu belegen.

## Nicht geprueft / Grenzen

- Je Bedingung genau ein Lauf. ON ist nicht wiederholt, die Streuung ist nur aus
  OFF-stored gegen OFF-Wdh bekannt (7 Records), nicht fuer ON.
- Prompt-Tokens sind nicht ausgewertet (die Zeile fuehrt sie nicht); genannt sind
  completion- und reasoning-Tokens.
- Die 34 Records sind die deterministische, nicht geschichtete Auswahl aus v22i
  (6 disjunkt / 4 Dev bei den Kandidaten); Aussagen gelten nur fuer diese Liste.
- Ob die 6 FP der Kandidaten aus anderen Tabellenzeilen stammen, ist hier nicht
  zerlegt (Werte in der Tabelle oben, keine Ursachenanalyse).
- Die Formel vergleicht Summen; der Record-Vergleich steht als Zusatzrechnung
  dabei, ist aber nicht das beauftragte Mass.

Keine Empfehlung, gemaess Auftrag. Phase 2 aus V2.2-J bleibt unberuehrt.
