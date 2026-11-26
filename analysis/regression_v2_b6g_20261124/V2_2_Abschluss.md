# V2.2 — Abschluss

Stand: 2026-11-26. Dokumentation only: kein Code, kein Modellaufruf, kein
Pipeline-Default geaendert. Das bisherige Stand-Dokument
(`analysis/regression_v2_b6g_20261124/uebergabe_fuer_ki_agent_20261124.md`) bleibt
unveraendert; dieses Dokument liegt daneben.

Alle Zahlen sind aus den genannten Berichten/JSONs ablesbar; Schaetzungen sind
als solche markiert, Ungeprueftes steht als „nicht geprüft".

## 1) Ergebnis je Ansatz

| Ansatz | Status | Kernzahl | Beleg (Pfad, Commit) |
|---|---|---|---|
| Kontext-Umbau (Kontext-Priorisierung) | **verworfen**, nicht umgesetzt | keine Zahl dokumentiert | `missing_field_audit_phase1/PHASE1B.md` Z. 4; `c2b8cd2` |
| PRAEGNANZ („nur JSON") | **nicht umgesetzt**, nicht geprüft | Ziel: 66 Goldzellen der 14 Length-Records | `missing_field_audit_phase1/PHASE1B.md`; `c2b8cd2` |
| N_EXPLIZIT | **opt-in** (`--n-explizit`), kein Default | Kandidaten ΔTP +10 / ΔFP +6; gesamt ΔTP +2 / ΔFP +7 | `v22k_explizit/BERICHT.md`; `a6cf422`, `62582e2` |
| Fallback length→`reasoning_effort low` | **opt-in** (`--fallback-length-low`) | 14 Records: Lauf 1 38/12/28, Lauf 2 36/14/30 | `v22d_hybrid/BERICHT.md`, `v22l_fallback/BERICHT.md`; `5ea838d`, `b9648dd`, `835280b`, `8f558ba` |
| Retry bei Leerzeilen | **verworfen** (T=0,3); Diagnose-Wiederholung nur als Werkzeug | 0 verwertbare Zellen bei 19 Records; 5 von 32 Leerzeilen liefern Zellen | `teil9/zusammenfassung_teil9.md` (`92d9816`); `v22j_diag/BERICHT.md` (`fd12dbb`, `3fb39d2`, `61315c5`) |

### Kontext-Umbau (Kontext-Priorisierung)

Im Missing-Field-Audit als Option gefuehrt und in `PHASE1B.md` Zeile 4 mit
„Entscheidung Kontext-Priorisierung: verworfen" geschlossen. Im Repo sind weder
Zahlen noch eine Begruendung dazu dokumentiert; es gibt keinen Lauf, kein Flag
und keinen Diff. **Nicht geprüft** — die Entscheidung ist belegt, die Wirkung
nicht gemessen.

### PRAEGNANZ

Vorschlag aus `PHASE1B.md`: Zusatz „Gib ausschliesslich das JSON-Objekt aus,
ohne Zwischenschritte oder Begruendung", Ziel waren die 66 Goldzellen der 14
Length-Records (Dev 11 Records/56 Zellen, disjunkt 3/10, belegt in
`PHASE1B.md`, Check A). Es gibt **keinen** Flag und keinen Lauf dazu; im Runner
existiert kein `praegnant`-Parameter. **Nicht geprüft, nicht umgesetzt.** Der
spaetere Weg ueber `reasoning_effort low` (Abschnitt Fallback) hat dieselbe
Zielgruppe erreicht, aber mit anderem Mittel.

### N_EXPLICIT

Umgesetzt als `--n-explizit` (Commit `a6cf422`): der Satz aus dem Auftrag steht
woertlich als `N_EXPLIZIT_SATZ` und wird am Prompt-Ende angehaengt; ohne Flag ist
der Prompt byte-identisch (Test `test_n_explizit_flag.py`). Versionslabel
`v2_timepoint_nx` (`_cb` mit Cache-Buster), Alias in `versions.py`.

Pilot (V2.2-K, 34 Records aus `v22i_obergrenze.json`, je Bedingung ein Lauf,
68 Aufrufe, Sessions-Tag identisch `v22k20261126`):

| Gruppe | OFF-stored TP/FP | OFF-Wdh TP/FP | ON TP/FP | ΔTP | ΔFP |
|---|---|---|---|---|---|
| Kandidaten (10) | 30 / 2 | 30 / 4 | 40 / 8 | +10 | +6 |
| K1 (12) | 40 / 8 | 40 / 6 | 32 / 6 | −8 | 0 |
| K2 (12) | 32 / 19 | 32 / 18 | 32 / 21 | 0 | +3 |
| gesamt (34) | 102 / 29 | 102 / 28 | 104 / 35 | +2 | +7 |

Tor-Zahlen: TP-Gewinn auf Kandidaten aus **3 Dokumenten** (PMC5498715,
PMC3786549, PMC4132222); Praezision gesamt **0,222** (2/9); K1 TP_ON **32**
gegen min(OFF) **40**; **1** neuer `length` und **1** neue Leerzeile
(`yun2024:100`). Entscheidung: **opt-in, kein Default** (Bericht
`v22k_explizit/BERICHT.md`, Commit `62582e2`).

### Fallback length → `reasoning_effort low`

Flag `--reasoning-effort` (Commit `5ea838d`, ohne Flag kein Payload-Feld, Test)
und Werkzeug `--fallback-length-low` (Commit `835280b`: nur Zeilen mit
`fehlerklasse = length_ohne_ergebnis` ohne Zellen, Herkunft je Zeile in
`provenienz`). Dry-Run listet genau die 14 bekannten Records.

| Lauf | Dev TP/FP | disj TP/FP | V2.0+FB Dev F1 | V2.0+FB disj F1 |
|---|---|---|---|---|
| Lauf 1 (`v22c_pilot` + `v22c_canary2`) | +34 / +8 | +4 / +4 | 0,783217 | 0,755698 |
| Lauf 2 (`v22l_fallback`, eigener Tag) | +32 / +12 | +4 / +2 | 0,781272 | 0,756303 |

Die 14 Records: Lauf 1 **38 TP / 12 FP / 28 FN**, Lauf 2 **36 TP / 14 FP / 30 FN**
(Gold 66). Merge jeweils 14 von 699 Zeilen ersetzt, 685 unveraendert, keine
doppelten IDs (`v22d_hybrid/merge_check.json`, `v22l_fallback/merge_check.json`).
Entscheidung: **opt-in**, Substitution von 14 Zeilen, kein Default. Lauf 2 ist
schwaecher als Lauf 1 (Dev −0,001952 F1 auf V2.1-Basis).

### Retry bei Leerzeilen

Zwei getrennte Ergebnisse:

1. **Retry mit T=0,3** (Teil 9, Commit `92d9816`): 19 Records, 38 Versuche,
   15.321 Tokens, 45,5 s, 2× HTTP 429, **0 verwertbare Zellen, Delta 0**.
   Entscheidung: **verworfen**.
2. **Diagnose-Wiederholung der 32 leeren `stop`-Zeilen** mit identischem
   Prompt und gespeichertem Denktext (V2.2-J, `61315c5`): **5 von 32** liefern
   Zellen (`yun2024:247/404/406/527` je zwei `group_size`-TP; `yun2024:1` zwei
   `events`-FP, Gold 0), **27 bleiben leer**. Werkzeuge daraus:
   `--speichere-reasoning` (`fd12dbb`) und `--abbruch-nach-fehler`
   (`3fb39d2`), beide Default aus. Keine Pipeline-Aenderung.

## 2) F1-Tabelle

Scorer `research_agent/harness_v3/evaluation.py::score_cells` (Feld+Arm,
TOL 1e-6); Zahlen aus `v22l_fallback/eval_v22l.json`, Kontrollen gegen
`outcome_filter_phase2/12_minimal_evaluation.json` exakt gleich.

| Variante | Split | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| V2.0 | Dev379 | 1086 | 261 | 385 | 0,806236 | 0,738273 | 0,770759 |
| V2.0 | disjunkt320 | 941 | 250 | 361 | 0,790092 | 0,722734 | 0,754914 |
| V2.1 | Dev379 | 1086 | 253 | 385 | 0,811053 | 0,738273 | 0,772954 |
| V2.1 | disjunkt320 | 941 | 224 | 361 | 0,807725 | 0,722734 | 0,762870 |
| V2.1 + Fallback Lauf 1 | Dev379 | 1120 | 261 | 351 | 0,811007 | 0,761387 | **0,785414** |
| V2.1 + Fallback Lauf 1 | disjunkt320 | 945 | 226 | 357 | 0,807003 | 0,725806 | **0,764254** |
| V2.1 + Fallback Lauf 2 | Dev379 | 1118 | 265 | 353 | 0,808388 | 0,760027 | **0,783462** |
| V2.1 + Fallback Lauf 2 | disjunkt320 | 945 | 226 | 357 | 0,807003 | 0,725806 | **0,764254** |

V2.1 = V2.0 plus Minimalfilter (mean-bei-binary), Flag
`--filter-outcome-minimal` (`f2b4da3`, `50a5164`); der Filter streicht 10 Zellen
in Dev379 und 26 in disjunkt320.

## 3) Befunde

### `reasoning_effort` — Parameter und Wirkung

- Ohne Flag enthaelt der Payload kein `reasoning_effort`-Feld (byte-identisch,
  Test in `test_reasoning_effort_flag.py`); mit Flag genau ein Zusatzfeld, Prompt
  unveraendert (`5ea838d`).
- Wirkung: die 14 Records, die in V2 mit `finish_reason length` und 0 Zellen
  abbrachen, liefern unter `low` 38 TP / 12 FP / 28 FN (F1 0,6552 auf den 14);
  als Substitution V2.1+FB1 Dev 0,785414 statt 0,772954 (`v22c_pilot/BERICHT.md`,
  `347b46e`).
- Grenze der Wirkung: `yun2024:582` bleibt leer, `yun2024:624` liefert 4 FP;
  Lauf 2 derselben 14 Records ergibt 36/14/30 statt 38/12/28.
- Reasoning dominiert die Ausgabe: im 32-Zeilen-Diagnoselauf 113.718 von
  114.159 completion_tokens; im N_EXPLICIT-Pilot ON 72.540 von 75.925
  (`v22j_diag/BERICHT.md`, `v22k_explizit/BERICHT.md`).

### Streuung

- 34er-Pilot (V2.2-K): **7 von 34** Records haben zwischen OFF-stored und
  OFF-Wiederholung eine andere Zellmenge (`yun2024:135, 230, 427, 489, 461, 626,
  514`); Beispiel `yun2024:230`: 4 TP gespeichert, in der Wiederholung 0 Zellen.
- Fallback (V2.2-L): **5 von 14** Records unterscheiden sich zwischen Lauf 1 und
  Lauf 2 in der Zellmenge (63, 65, 66, 558, 624), 6 auch in den Werten (zusaetzlich
  209: 6/0/0 → 2/4/4).
- Beide Zahlen sind Differenzen zweier Laeufe, keine Verteilung; ein dritter Lauf
  fehlt.

### Gold-Konvention (zugeordnetes n)

Vier belegte Faelle (`v22f_group_size/BERICHT.md`, `975f6c8`):

- `yun2024:208`: Gold 8/8, im Text steht „Thirty-two … goats … divided into
  4 groups" — die 8 ist **32/4**, abgeleitet, nirgends als Zahl gedruckt.
- `yun2024:487`: Gold 44/44 aus dem Tabellenkopf `n = 44`; die 43 der letzten
  Spalte ist die analysierte Teilmenge eines spaeteren Zeitpunkts, nicht Gold.
- `yun2024:83`: Gold 940/1831 aus „940 (34%) … 1,831 (66%)" — Satz mit Zahl und
  Prozent, kein `n =`.
- `yun2024:638`: Gold 30/15 aus „45 subjects (30 CPA and 15 placebo)" und
  Tabellenkopf `N=15`/`N=30`; die spaetere `N=27` (Laesionsflaeche) ist nicht Gold.

Gemeinsam: Gold nimmt das Zuordnungs-/Randomisierungs-n je Arm, nicht das je
Outcome analysierte n. Fuer den gesamten Datensatz ist das **nicht geprüft**
(nur diese vier Faelle).

### 29,6 % abgeleitetes Gold

Von den 125 group_size-Zellen im Explizit-Check (`v22g_explizit/BERICHT.md`,
`4e4ebea`) sind 37 = **29,6 %** nur durch Teilen einer genannten Zahl zu
gewinnen (Klasse C), 26 davon allein im Dokument PMC5459456. Klassen gesamt:
A 49, B 29, C 37, D 10, E 0; A+B = 78 (62,4 %).

### Leerantworten

32 `stop`-Zeilen mit `cells == []` in V2 (15 Dev, 17 disjunkt, Tabelle in
`v22j_diag/BERICHT.md`). Bei identischem Prompt bleiben **27 von 32** leer; die
Denktexte zeigen drei Typen: **K1 20** Records (Zahl steht so nicht im Text:
Prosa ohne Zahlen, nur p-Wert, Figur, fehlende Tabelle, nicht pro Arm getrennt),
**K2 4** (nur berechenbar, Rechnen verboten), **K3 3** (Koeffizienten/F/p passen
nicht ins Zellschema). 13 der 27 haben Gold 0, dort ist die Leerantwort kein
Zellverlust.

## 4) Offene Punkte und Grenzen

- **In-sample:** alle Bewertungen laufen auf Dev379 (und dem disjunkten
  Rest 320), das sind die Splits, auf denen entwickelt wurde. Kein unabhaengiger
  Test, keine Konfidenzintervalle.
- **disjunkt nur 3 Records:** der Fallback beruehrt im disjunkten Split genau
  drei Records (`yun2024:159`, `582`, `624`); im N_EXPLICIT-Pilot hat K1 dort
  3 Records. Aussagen zum disjunkten Split ruhen damit auf sehr wenigen Faellen.
- **Holdout** ist nur mit `--holdout-freigabe` zugaenglich
  (`research_agent/harness_v3/evaluation.py:821`, `harness_v3/cli.py:419`,
  `harness_v4/cli.py:843`); die Freigabe ist eine Entscheidung von Tyler und
  wurde in V2.2 nicht erteilt. Kein Holdout-Lauf.
- **Restposten ohne neuen Lauf nicht erreichbar:** nach dem Hybrid bleiben
  Dev 351 FN (Lauf 1) bzw. 353 (Lauf 2) und disjunkt 357 FN; 27 der 32
  Leerzeilen bleiben auch bei identischem Prompt leer; von den 125
  group_size-FN sind nur 25 echte Auslassungen (14 Records), 44 Zellen liegen in
  Zeilen ohne Antwort und 9 sind Arm-Asymmetrien (`v22i_obergrenze/BERICHT.md`,
  `0f17062`). Neue TP sind ohne weiteren Lauf nicht zu erwarten.
- **Nicht geprüft:** Streuung als Verteilung (nur Zweiervergleiche), Wirkung von
  `reasoning_effort medium/high`, Kosten eines Volllaufs mit `low`, ob die
  Gold-Konvention datensatzweit gilt, Anteil des Session-Tags an den
  Laufunterschieden.

## 5) Reproduktion

Alle Flags sind opt-in; ohne sie bleibt Prompt und Payload unveraendert.

| Flag | Default | Zweck / Wirkung | Ort |
|---|---|---|---|
| `--filter-outcome-minimal` | aus | Minimalfilter mean-bei-binary vor der Pruefung (V2.1) | `public_benchmark/extended_benchmark/yun_full/validator.py:156` |
| `--reasoning-effort {low,medium,high}` | `None` (kein Feld) | setzt `reasoning_effort` im Payload, Prompt unveraendert | `run_extended_extraction.py` (`baue_payload`) |
| `--fallback-length-low` | aus | nur Zeilen mit `length_ohne_ergebnis` ohne Zellen erneut, mit `low`, Herkunft in `provenienz`; braucht `--length-quelle` | `run_extended_extraction.py` (`length_zeilen`) |
| `--session-tag <wert>` | `""` → Zufall je Lauf | fester Session-Tag fuer `--cache-buster`, damit ON/OFF denselben Systemprompt haben | `run_extended_extraction.py` |
| `--speichere-reasoning` | aus | schreibt `reasoning_text` in die Zeile, Request unveraendert | `run_extended_extraction.py` (`_call_once`) |
| `--n-explizit` | aus | haengt `N_EXPLIZIT_SATZ` ans Prompt-Ende, Label `v2_timepoint_nx` | `run_extended_extraction.py`, `versions.py` |
| `--abbruch-nach-fehler N` | `0` (aus) | bricht nach N aufeinanderfolgenden 429/Verbindungsfehlern ab (Exit 3) | `run_extended_extraction.py` |
| `--holdout-freigabe` | aus (gesperrt) | gibt Holdout-Splits frei, Entscheidung Tyler | `harness_v3/cli.py:419`, `harness_v4/cli.py:843` |

Beispielaufruf Fallback (aus der Repo-Wurzel, sonst fehlt der API-Schluessel):

```
python public_benchmark/extended_benchmark/run_extended_extraction.py \
  --models glm --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split "" --fallback-length-low \
  --length-quelle public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl \
  --prompt-limit 70000 --max-tokens 32000 --no-target-fallback --cache-buster \
  --session-tag v22l20261126 --workers 2 --abbruch-nach-fehler 3 --speichere-reasoning \
  --quelle v22l_fallback --run-id v22l_fallback
```

Tests: `python -m pytest public_benchmark/tests -q` (470 gruen nach V2.2-K),
`python scripts/pruefe_report_patch.py` Exit 0.
