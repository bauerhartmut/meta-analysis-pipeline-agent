# Phase III – P1-Vorpruefung (read-only, keine Pipeline-Aenderung)

Stand: 24.11.2026 · Basis B6g unveraendert · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung, kein Code-Commit.

## 1. Fragestellung

P1 (Satz-Statistik als Fallback) nur dann angehen, wenn vorab ein konkretes
Beispiel belegt, dass eine minimale Satzregel (Rollen-/Klammer-Heuristik nur
fuer Prosa, hinter Kopf-/Zeilenregeln) final durch Binder und Resolution bis
`resolved` kommt. Sonst verwerfen statt ausbauen. Dieselbe Vorbedingungslogik
wie bei P2 (`PHASE_III_P2_VORPRUEFUNG.md`).

## 2. Methode (nur lesend)

- `erstursachen.jsonl`: `cause == goldstatistik_nicht_erkannt`, gesamt 160
  (Phase II nannte 158; Differenz 2 wird in Phase II nicht nachtraeglich
  korrigiert, sondern hier als Zaehldifferenz ausgewiesen).
- Davon Prosa-pur (`generation_paths == ["prose"]`): **41 Zellen**.
- Je Goldwert-Kandidat: Satz auf Statistikwoerter (`STATISTIC_RE`) geprueft,
  Binder (`bind_candidates`) nur zur Diagnose ausgefuehrt, keine Regel
  geaendert, keine Datei geschrieben.
- Tiefenbeispiele: `yun2024:138` / `PMC4830045` (Events 32.0/22.0),
  `yun2024:36` / `PMC3169777` (Events 3.0, einzige `arm-ok-statistik-fehlt`-
  Instanz, 7 Records teilen denselben Kandidaten).

## 3. Befund

### 3.1 Hypothesen sind nicht leer, sondern falsch belegt

Alle 160 Faelle tragen Hypothesen-Statistik (haeufig `group_size` 82,
`mean` 38, gemischt 15+7+3+3+1+1+1). Kein einziger Fall hat
`statistiken_erkannt == []`. Die P1-Ausgangshypothese („Saetze mit
impliziter Statistik bleiben leer") trifft auf Hypothesenebene nicht zu:
Die Kette scheitert nicht an fehlenden, sondern an falsch zugeordneten
Statistikarten.

### 3.2 Am Goldwert-Kandidaten selbst: 25 ohne, 15 mit genau einem Wort

Fuer die 41 Prosa-Goldwertkandidaten enthaelt der Trägersatz:

- 0 Statistikarten: 25 (implizite Faelle, aber siehe 3.3/3.4),
- genau 1 Statistikart: 15,
- 2+ Arten: 1 (`yun2024:635`: `Mean BMI change ... (SD = 2.5; ...)`).

Binder-Verteilung ueber dieselben 41 Kandidaten: 9-mal `arm_fehlt`,
23-mal `statistik_fehlt`, 5-mal bereits `resolved` (auf falschem Feld),
4-mal mehrdeutig.

### 3.3 Tiefenbeispiel `yun2024:138` (gepaarter Arm+Statistik-Ausfall)

- Satz: „A total of 134 patients received embryo transfers (...), and there
  were 54 live births (32 in the 3 h group and 22 in the 20 h group)."
- Bester Kandidat `prose|00021` (32.0): Hypothesen leer, Binder
  `unresolved arm_fehlt` (Armnamen `3h`/`20h` beginnen mit Ziffer, fallen aus
  `_build_arm_aliases`; Lexikon kennt sie nicht), Statistik wuerde auf
  `group_size` (`patients`) statt `events` (Gold) zeigen.
- Eine reine P1-Statistikregel (Klammer/Rolle) behebt den Arm nicht; eine
  reine P3-Armregel behebt die Statistik nicht. Der Fall braucht beides
  plus Rollenzuordnung (welche Zahl gehoert zu `patients`, welche zu
  `live births`). Das ist ein Parser-Umbau, kein minimaler Fallback.
- Wuerde man nur das Lexikon um `birth(s)` erweitern, enthielte der Satz
  zwei Arten (`patients` + `births`) und faellt in `mehrere_arten_im_satz`
  (ambiguous), nicht `resolved`.

### 3.4 Tiefenbeispiel `yun2024:36` (einzige arm-ok-Instanz ist Artefakt)

- Alle 7 `arm-ok-statistik-fehlt`-Zeilen (`yun2024:36,45-50`,
  `comparator_events 3.0`) teilen denselben Kandidaten
  `PMC3169777|prose|00041`. Es ist keine Klasse, sondern ein Klumpen.
- Traegersatz: „... antagonists such as bosentan have only been approved
  ... whereas ... [2, 3]." Die 3.0 stammt aus der Zitationsmarke `[2, 3]`.
- Binder: `unresolved statistik_fehlt`, Arm `intervention` (Gold braucht
  `comparator`). Jede Regel, die diesen Kandidaten zu `events` schliesst,
  erzeugt FP aus einer Quellenangabe, keinen TP. Zusaetzlich falscher Arm.

### 3.5 Kein Beispiel mit Durchkommen bis `resolved`

- 5 der 41 Kandidaten sind bereits `resolved`, aber auf falschem Feld
  (FP-Risiko bei jeder Statistik-Aufweichung, kein Gewinn).
- Die 23 `statistik_fehlt`-Faelle mit 0-Wort-Saetzen bieten keinen belegten
  Anker (kein `Mean`-, kein `SD`-, kein `n`-Signal); `1/2→mean`-Raten waere
  Vermutung ohne Kopfbeleg (dasselbe Verdikt wie P2).
- Ergebnis: Es gibt kein einziges Beispiel, in dem eine minimale
  P1-Satzregel belegbar bis `resolved` auf dem Goldfeld durchkaeme.

## 4. Entscheidung

**P1 ohne Pipeline-Umbau verwerfen.**

Begruendung:

- Hypothesenebene widerlegt die Ausgangsannahme (falsch statt leer).
- Gepaarte Ausfaelle (Arm+Statistik, Zahl-zu-Nomen-Rolle) brauchen einen
  Parser-Umbau ausserhalb des Minimal-Scope; Satzebene allein kann dort
  prinzipiell nicht auf `resolved` kommen (Nachweis an `yun2024:138`).
- Die einzige isolierte `arm-ok`-Instanz ist ein Zitations-Artefakt mit
  falschem Arm; Schliessen dort erzeugt FP (`yun2024:36`).
- 5 bereits falsch gebundene Faelle mahnen FP-Leitplanke an.

## 5. Naechster Schritt

P1 und P2 sind nach Vorpruefung verworfen. Verbleibt P3 (Caption-/Kopf-Arm,
Teil von `goldarm_nicht_erkannt`, 111, davon Tabellen 17): gleiche
Vorpruefung (ein belegtes Kopf-/Caption-Beispiel bis `resolved` zeigen,
sonst verwerfen), danach Phase-III-Runde mit Negativ-Ergebnis schliessen.
Kein Netzlauf noetig.

## 6. Reproduktion (read-only)

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_dokumentreferenz.py
# plus read-only Kandidaten-/Binder-Inspektion wie in §2 beschrieben
pytest research_agent/tests/test_harness_v4_semantics.py -q
python scripts/pruefe_report_patch.py
```

Quellen: `erstursachen.jsonl` (160 `goldstatistik_nicht_erkannt`, 41 Prosa),
`phaseB_b6g_dev379/resolution.json`,
`research_agent/harness_v4/semantics/binder.py` (`_statistic`, `_arm`,
`STATISTIC_RE`), `docs/harness_v4/PHASE_III_DOKUMENTREFERENZ_B6.md` §5.
