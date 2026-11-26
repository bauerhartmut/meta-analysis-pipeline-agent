# V2.2-F: Warum fehlt group_size?

Stand: 2026-11-26. Nur lesend, kein Modellaufruf, kein Diff. Skript
`v22f_audit.py`, Rohdaten `v22f_audit.json`.

## a) Werden Reasoning-Texte gespeichert? Nein — nicht prüfbar

Beleg im Code: `run_extended_extraction.py`, Zeile 617 speichert
`"reasoning_chars": len((choice.get("message") or {}).get("reasoning_content") or "")`
— also nur die Laenge. Zeile 1029/1030 schreibt `reasoning_chars` und
`reasoning_tokens` in die Ausgabezeile. Der Text selbst wird verworfen.

Weitere Belege:

- Die V2-Zeilen (`predictions_nachzug_20261122.jsonl`) haben keinen Schlüssel
  mit Reasoning-Text; reasoning-artige Felder sind nur `reasoning_chars`,
  `content`, `content_chars`, `content_len`, `*_finish_reason`.
- `reasoning_tokens` fehlt in den V2-Zeilen (Feld kam erst mit V2.2-C).
- `runs/glm_volltext699_v2_20261121/` enthält nur `predictions.jsonl`; das
  zugehörige Log enthält 0 Treffer für `reasoning_content`.
- Rohe Antwortkörper mit `reasoning_content` liegen nur in
  `public_benchmark/evaluation/multi_model_cross_validation/diagnostics/glm_20261113/raw/`
  für die Records 120 und 233 (aeltere Prompt-Version, andere Parameter) —
  keiner der vier gesuchten Records.

Messbar sind nur die Laengen:

| Record | reasoning_chars | reasoning_tokens | content_chars |
|---|---|---|---|
| yun2024:83 | 2447 | nicht vorhanden | 308 |
| yun2024:208 | 20213 | nicht vorhanden | 307 |
| yun2024:487 | 3806 | nicht vorhanden | 313 |
| yun2024:638 | 5059 | nicht vorhanden | 145 |

**Befund: nicht prüfbar.** Warum das Modell group_size ausliess, laesst sich aus
den gespeicherten Daten nicht belegen; es wird hier nichts geraten.

## b) Gold-Konvention bei den vier Records

Alle vier Goldwerte liegen laut Phase 1b im Prompt-Fenster
(`status = im_prompt_trotzdem_fn`).

### yun2024:208 (PMC5459456, 47.414 Zeichen, 8/8)

- Gold: `intervention_group_size 8.0`, `comparator_group_size 8.0`.
- Text: „Thirty-two adult Chinease White goats … were randomly divided into
  4groups. This included: a control group (Group A), an ACVC group (Group B), an
  ACVC-HA group (Group C), and an ACCF group (Group D)." (Abschnitt „Internal
  instruments and animal grouping"); im Abstract zusätzlich „Thirty-two goats
  were randomly divided into four groups".
- Die Zahl **8 steht nirgends im Text**; sie ist 32/4. Die Fundstellensuche nach
  „8" trifft nur Zufallszahlen (z. B. „Fig 1A-7 and 1A-8").
- Konvention hier: randomisiertes n je Gruppe, **abgeleitet** aus Gesamtzahl und
  Gruppenzahl.

### yun2024:487 (PMC3786549, 31.597 Zeichen, 44/44)

- Gold: `intervention_group_size 44.0`, `comparator_group_size 44.0`.
- Text: Tabellenkopf im Abschnitt „Controlled phase":
  `| Estriol lactobacilli (n = 44) | Placebo (n = 44) | … | Placebo (n = 43) |`.
- Form: **`n = 44`** im Tabellenkopf, nicht in Prosa.
- Konvention hier: zugeordnetes/randomisiertes n je Arm; die 43 in der letzten
  Spalte ist die analysierte Teilmenge eines späteren Zeitpunkts und nicht Gold.

### yun2024:83 (PMC3580751, 29.438 Zeichen, 940/1831)

- Gold: `intervention_group_size 940.0`, `comparator_group_size 1831.0`.
- Text: „Totally, 2,771 patients, accounting for 37,330 hospitalisation days,
  26,768 intubation-days and 19,848 intubation-days at risk, were analysed. Among
  them, 940 (34%) were hospitalised in unit A, and 1,831 (66%) in unit B."
  (Abschnitt „Study participants").
- Form: **Satz mit Zahl und Prozent**, kein `n =`.
- Konvention hier: analysierte Patientenzahl je Einheit (Intervention = Unit A,
  Comparator = Unit B).

### yun2024:638 (PMC4132222, 32.145 Zeichen, 30/15)

- Gold: `intervention_group_size 30.0`, `comparator_group_size 15.0`.
- Text: „Forty-five subjects (30 CPA and 15 placebo), aged 45–85 years … were
  enrolled." (Abschnitt „Patients and methods"); zusätzlich Tabelle
  `| Characteristic | Placebo (N=15) | CPA (N=30) | P-value |` (Abschnitt
  „Tabellen").
- Form: Satz mit Klammerzahl und Tabellenkopf mit **`N=15` / `N=30`**.
- Konvention hier: eingeschlossenes/randomisiertes n; später steht für die
  Läsionsfläche `N=27` (analysierte Teilmenge) — nicht Gold.

**Gemeinsamer Befund der vier Fälle:** Gold nimmt das Zuordnungs-n je Arm
(randomisiert/eingeschlossen), nicht das per Outcome analysierte n; bei 208 ist
es aus 32/4 abgeleitet und im Text nicht als Zahl vorhanden. Ob das für den
gesamten Datensatz gilt, ist **nicht geprüft** (nur diese vier Fälle belegt).

## c) Pools für einen Pilot

Basis: 125 group_size-FN (`status = im_prompt_trotzdem_fn`) in **68 Records**;
Kontrollpool: Records mit mindestens einem group_size-TP in V2 (**535**).

| Pool | Split | Records | Dokumente | Median Records/Dokument |
|---|---|---|---|---|
| FN | Dev379 | 46 | 15 | 2 |
| FN | disjunkt320 | 22 | 10 | 1 |
| Kontrolle (TP) | Dev379 | 293 | 59 | 3 |
| Kontrolle (TP) | disjunkt320 | 242 | 44 | 5 |

Top 5 Dokumente, FN-Pool Dev379: PMC5459456 16, PMC3214395 5, PMC5781260 4,
PMC3136370 3, PMC3309311 3 (zusammen 31 von 46).

Top 5 Dokumente, FN-Pool disjunkt320: PMC5086025 6, PMC5498715 6, PMC4574984 2,
PMC4987981 2, PMC3195393 1 (zusammen 17 von 22).

Top 5 Dokumente, Kontrollpool Dev379: PMC115849 29, PMC3475525 24, PMC3169777 15,
PMC2972614 10, PMC3654355 10 (zusammen 88 von 293).

Top 5 Dokumente, Kontrollpool disjunkt320: PMC5419060 16, PMC1475568 15,
PMC3508963 11, PMC3546023 10, PMC4188762 9 (zusammen 61 von 242).

Auffaellig: Der FN-Pool ist stark dokumentkonzentriert (Dev: 16 von 46 Records
allein aus PMC5459456, dem Goat-Dokument aus (b)), der Kontrollpool ist breiter
verteilt (Median 3 bzw. 5 Records je Dokument).

## Nicht geprüft / nicht prüfbar

- Reasoning-Inhalte: **nicht prüfbar**, nicht gespeichert (a).
- Ob die vier Goldwerte den Projekt-Gold-Regeln fuer alle 699 Records
  entsprechen — nur diese vier Fälle belegt.
- Ob die abgeleitete 8 bei 208 die vorgesehene Gold-Konvention ist oder eine
  Annotationsentscheidung — die Gold-Herkunft (Annotation) wurde nicht gelesen.
- Wirkung eines N_EXPLICIT-Prompts: kein Lauf, keine Messung.
