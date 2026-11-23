# Tagesbericht 22.11.2026 — v2 abgeschlossen, Harness v3 aufgebaut und gemessen

**28 Commits**, zwei Stränge: vormittags den v2-Volltextlauf zu Ende geführt und
ausgewertet, nachmittags/abends den Harness v3 von der Bestandsaufnahme bis zur
eingefrorenen Validierungszahl gebaut. Gold und Matchingregeln wurden an keinem
Punkt geändert; alle Zahlen stammen aus Artefakten unter `data/harness_v3/`
bzw. `public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/`.
Geschätzt ist nur, was ausdrücklich als Schätzung markiert ist.

## 1. Kurzfassung

| Was | Ergebnis |
|---|---|
| v2-Volltextlauf auf 699 Records | F1 **0,7633** gegen Baseline **0,7389** (+0,0244) |
| Nachzug der 38 Ausfälle | 19 Records gerettet, 60 Zellen, F1 0,7574 → 0,7633 |
| v3-Harness als eigenes Paket | Phase-0-Audit, Metrik-Port (v2 bitgenau reproduziert), Splits, Evidenzschicht |
| v3-Hartfilter auf 699 (goldfrei) | F1 **0,7655**: 15 FP entfernt, kein TP verloren |
| v3-Modellpfad Dev 40 | F1 0,5314 → **0,5789** durch vier Prüfungen, Precision 0,9483 |
| v3 auf Holdout 125 | 0,5066 → 0,5204 (Arm-Fix) → **0,5209** (ID-Fix) |
| v3 auf Validation 195 (unabhängig) | **0,3898** — eingefroren; v2 0,7435, Baseline 0,7190 |
| Ursachenanalyse des Rückstands | 172 verlorene Holdout-Zellen, nur 13 durch Prüfungen |
| Tests | **135 grün** (`pytest research_agent/tests/test_harness_v3_*.py`) |

## 2. Teil 1 — v2-Volltextlauf abgeschlossen (Vormittag)

Der am Vorabend gestartete Lauf `glm_volltext699_v2_20261121` wurde zu Ende
gefahren und in fünf Schritten ausgewertet.

### 2.1 Lauf und Bereinigung

| Größe | Wert |
|---|---:|
| Records | 699 / 699 abgeschlossen |
| Fehlerklassen | `ok` 661, `length_ohne_ergebnis` 33, `json_kaputt` 5 |
| Ausgabe-Tokens | 2 663 786 |
| Modellzeit | 17 097,6 s = 24,46 s je Record |
| Zeilenmenge | 737 roh → **699 zusammengeführt** (je Record letzte Zeile mit Zellen) |
| Records mit Zellen | 648 / 699 |

Der Korpus unterschied sich vom Baseline-Lauf nur durch **Textzugang und
Prompt-Länge** (Tabellen aus `<floats-group>`/`<back>`), nicht durch das Modell;
der Gold-Hash war identisch (`e46fb5a1…c67b`).

### 2.2 Endbilanz

| Quelle | TP | FP | FN | Precision | Recall | F1 E2E | F1 conditional |
|---|---:|---:|---:|---|---|---|---|
| **v2 (zusammengeführt)** | 2 027 | 511 | 746 | 0,7987 | 0,7310 | **0,7633** | 0,7804 |
| Baseline (Abstracts) | 1 844 | 374 | 929 | 0,8314 | 0,6650 | 0,7389 | 0,8152 |
| v1-Vorlauf (abgebrochen) | 782 | 154 | 1 991 | 0,8355 | 0,2820 | 0,4217 | 0,7241 |

Der Gewinn ist **Abdeckung**: v2 beantwortet 648 Records, die Baseline 559. Der
Conditional-Rückgang (0,8152 → 0,7804) ist ein Zusammensetzungs-Effekt — auf der
fixen Menge der 629 Erstlauf-Records blieb die Kennzahl exakt bei 0,7862.

### 2.3 Nachzug der 38 Ausfälle

38 Records ohne Zellen wurden mit kleinerem Budget (8 000 statt 32 000
Antwort-Tokens) wiederholt: 19 lieferten Zellen, 60 Zellen (38 TP, 21 FP),
230 682 Tokens. End-to-End stieg dadurch von 0,7574 auf 0,7633; conditional
sank von 0,7862 auf 0,7804, weil die neuen Records schlechter treffen.
19 Records bleiben ohne Zelle (9 Antwortschleifen, 10 Timeouts mit 429/503).

### 2.4 Woher die FP kommen

| Größe | Wert |
|---|---:|
| FP v2 / FP Baseline | 511 / 374 |
| Differenz | +137 |
| zusätzliche FP gesamt | 194 |
| davon auf nur-v2-Records | **126** |

Auf den gemeinsam beantworteten Records (68 Zusatz-FP): `schluessel_ohne_gold`
38, `wert_im_dokument` 23, `skalierung` 4, `wert_nicht_im_dokument` 2,
`wert_anderer_record` 1.

### 2.5 Die 38 Zellen mit Goldlücke

38 Zellen auf 20 Records, deren Schlüssel im Gold nicht als numerische Zelle
existiert: **23 legitim, 15 Fehler**. Ein reiner Konsistenzfilter fängt 4 der 15
ohne TP-Verlust und hebt conditional um +0,0030 — bewusst nur als
Machbarkeitsmaßnahme gemessen, nicht als Produktivfilter.
Ergebnisdokument: `uebersicht_v2_20261122.md`.

## 3. Teil 2 — Harness v3 (Nachmittag bis Nacht)

### 3.1 Phase 0 und eigenständiges Paket

Repository-Audit und Implementierungsplan als Phase 0 festgehalten
(`PHASE0_AUDIT.md`, `IMPLEMENTIERUNGSPLAN.md`), danach `research_agent/harness_v3/`
als eigenes Paket mit Evidenzschicht angelegt. Der Metrik-Port reproduzierte die
veröffentlichte v2-Bilanz **bitgenau** (TP 2 027 / FP 511 / FN 746;
conditional FN 630) — Voraussetzung dafür, dass jede weitere Zahl auf derselben
Basis messbar ist. Splits auf Dokumentebene: dev 379, validation 195,
holdout 125 Records; `assert_development()` sperrt Holdout-Dokumente in der
Entwicklung.

### 3.2 Messung auf 699: Varianten A/B und Regel-Sweep

| Variante | Umfang | TP | FP | F1 |
|---|---|---:|---:|---|
| A v2 unverändert | End-to-End | 2 027 | 511 | 0,7633 |
| B v3-Hartfilter (goldfrei) | End-to-End | 2 027 | 496 | **0,7655** |
| B | Conditional | 2 027 | 496 | 0,7826 |

Der Regel-Sweep zeigte zugleich die Grenze des Offline-Pfads: die Evidenzregel
ist auf v2-Zeilen nicht anwendbar (Evidenzabdeckung 0,0), nur Ereignis- und
SD-Regel greifen (13 + 2 FP).

### 3.3 Kandidaten-Korrekturen

Regionales Zeilenschild und Paarwert wurden nicht mehr als Arm bzw. Größe
gelesen (ein gemeldeter Wertkonflikt für eine nicht existierende Gruppengröße
verschwand). Zusätzlich: Endpunktprüfung und replaybarer Modellpfad.

### 3.4 Modellpfad auf dem Dev-Slice

Zwei Läufe mit GLM 5.3 (`reasoning_effort low`, Temperatur 0), gleiche 40
Records:

| Lauf | TP | FP | FN | F1 | Evidenz | Tokens/Record |
|---|---:|---:|---:|---:|---:|---:|
| R1 Prosa-lastiger Prompt | 48 | 19 | 84 | 0,4824 | 1,0 | 2 272,5 |
| **R2 Zellen zuerst** | **55** | **20** | **77** | **0,5314** | **1,0** | **2 422,3** |

R1 hatte 214 von 360 Belegstellen als ganze Prosa-Abschnitte und nur 92 Zellen
bei 420 numerischen Zellen im Dokument; R2 ordnet Zellen vor Zeilen vor Prosa.
Auf denselben Records: v2 0,6250. v3 war präziser (0,7333 gegen 0,6944), aber
unvollständiger (75 Antwortzellen für 132 Goldzellen).

### 3.5 Vier Prüfungen, additiv auf denselben Antworten gemessen

| Prüfung | Dev-Wirkung | Holdout-Wirkung (isoliert) |
|---|---|---|
| Armplatz (`arm_swap.py`) | −8 FP | 0 TP / 0 FP |
| Prozent statt Mittelwert (`percent_mean.py`) | −5 FP | −3 FP |
| Baseline-Zeile (`baseline_row.py`) | −4 FP | +2 TP / −3 FP |
| Endpunkt (`endpoints.py`) | 392 Verwerfe, **metrikneutral** | 1 655 Verwerfe, **metrikneutral** |

Dev-Reihe nach der ID-Bereinigung (E = alle Prüfungen):

| Pfad | TP | FP | F1 | Conditional F1 |
|---|---:|---:|---:|---:|
| E alle Prüfungen | 55 | 3 | **0,5789** | 0,7432 |
| E3 ohne Baseline | 55 | 15 | 0,5446 | — |
| E2 ohne Prozent | 55 | 8 | 0,5641 | — |
| E1 nur Endpunkt | 55 | 28 | 0,5116 | — |
| E0 ohne Prüfungen | 55 | 28 | 0,5116 | 0,6215 |

### 3.6 Holdout: drei Messstände

| Stand | TP | FP | F1 | Ursache der Änderung |
|---|---:|---:|---:|---|
| Erstmessung | 191 | 99 | 0,5066 | Armplatzprüfung verwarf 7 Goldtreffer |
| nach Arm-Reparatur | 198 | 99 | 0,5204 | 2 Bindungskollisionen behoben |
| nach ID-Bereinigung | 199 | 101 | **0,5209** | 407 doppelte IDs beseitigt |

Der FP-Anstieg 99 → 101 ist kein Rückschritt: vorher wurden Zellen durch
ID-Kollisionen unterdrückt und dadurch nicht gezählt.

### 3.7 Guards

1. **Holdout-Freigabe:** `model-run`/`model-eval` brechen bei `--split holdout`
   und `all` ohne `--holdout-freigabe` mit `Holdout-Sperre: …` und Exitcode 2 ab,
   **vor** jedem Datei- und Netzzugriff; die Freigabe steht im Laufartefakt.
2. **Eindeutige IDs:** `assert_unique_candidate_ids()` bricht die Extraktion mit
   `DuplicateCandidateId` ab, statt still falsch zu rechnen.

### 3.8 Validierungslauf (195 nie gemessene Records)

195/195 Antworten `ok`, 475 269 Prompt- und 32 045 Antwort-Tokens
(2 437 je Record). Einmalig gemessen, danach eingefroren:

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---|---|---|
| **E alle Prüfungen** | **238** | **145** | **600** | **0,6214** | **0,2840** | **0,3898** |
| E3 ohne Baseline | 238 | 151 | 600 | 0,6118 | 0,2840 | 0,3879 |
| E2 ohne Prozent | 246 | 160 | 592 | 0,6059 | 0,2936 | 0,3955 |
| E1 nur Endpunkt | 248 | 166 | 590 | 0,5990 | 0,2959 | 0,3962 |
| E0 ohne Prüfungen | 257 | 170 | 581 | 0,6019 | 0,3067 | 0,4063 |

Auf denselben Records: Baseline 527/101 F1 **0,7190**, v2 587/154 F1 **0,7435**.
Die Prüfungen kosten hier netto 0,0165 F1 (Prozent −8 TP/−15 FP, Armplatz −2 TP,
Baseline −6 FP).

### 3.9 Ursachenanalyse des Rückstands

Auf identischen Holdout-Records: v3 0,5209, v2 0,7746, Baseline 0,7410. v3 gibt
**300 bewertbare Zellen** aus, v2 **450** (bei 464 Goldzellen). Zerlegung:

| Kategorie | Zellen |
|---|---:|
| v3 und v2 richtig | 182 |
| v3 richtig, v2 nicht | 12 |
| **v2 richtig, v3 falsch** | **172** |
| beide falsch | 98 |

Die 172 verlorenen Zellen: 73 keine Zelle trotz Kandidaten (mehrdeutig),
38 falscher Wert, 31 Wert nicht wörtlich in der Belegstelle, 17 Spaltenkopf
gehört zum anderen Arm, 4 anderer Endpunkt, 4 Baseline-Eigenschaft, 3
Gruppengröße widerspricht der Prosa, 2 Prozent statt Mittelwert. Nur **13 der
172** gehen auf die inhaltlichen Prüfungen.

Rechnerisch: selbst mit perfekter Precision läge der Recall bei 0,647 und F1
bei 0,786 — v2 (0,775) wäre knapp geschlagen. Der Abstand ist also beides:
zu wenige Zellen und zu viele falsche unter den ausgegebenen.

## 4. Fehler, Irrwege und was sie gekostet haben

| # | Fehler | Symptom | Ursache | Behebung | Wirkung |
|---|---|---|---|---|---|
| 1 | HTTP 503 im ersten Holdout-Lauf | `No instance available for service 'glm-5.3'` | Modellinstanz fehlte | 150 s Wartezeit, Wiederholung; Fehlversuch archiviert | Lauf 125/125 `ok` |
| 2 | Prosa-lastiger Prompt (R1) | 214 von 360 Belegstellen Prosa, nur 92 Zellen | Retrieval-Rangfolge ohne Strukturvorrang | R2: Zellen vor Zeilen vor Prosa | +0,049 F1 (0,4824 → 0,5314) |
| 3 | `reasoning_effort: none` | leerer `content` bei 1 500–6 000 Reasoning-Tokens | GLM 5.3 denkt bis zum Deckel | `low` im v3-Pfad, Engine unberührt | lauffähiger Modellpfad |
| 4 | Armplatzprüfung verwarf 7 Goldtreffer | Holdout 191/99 statt 198/99 | „PE“ band an Methodenfragment; beide Arme auf dasselbe Schild | `MIN_LABEL_TOKEN = 4`, Gleichstand → `stumm` | +7 TP, 19 → 12 Verwerfe |
| 5 | Doppelte `candidate_id`s | 407 IDs mit Doppelgänger, 646 überzählige Einträge | Zähler begann je Tabelle bei 001; Dicts überschrieben sich | Zähler über alle Tabellen + harter Abbruch | 3 002 Kandidaten, 0 Duplikate; Ablationen ehrlich |
| 6 | Ablationsreihe war zu gut | Dev E3 55/7 statt 55/15, E1 55/20 statt 55/28 | Folge von #5 | Nachmessung nach ID-Fix | E3 55/15, E1 55/28 |
| 7 | Erste Fassung der Negativregel | traf 45 **korrekte** Goldzellen | Mittelwerte dürfen negativ sein (Change from baseline) | Regel nur für Gruppengröße, Ereigniszahl, Streuung | 0 TP-Verlust |
| 8 | Fehlender Holdout-Schutz | Holdout-Messungen waren nur per Konvention geschützt | Guard lag nur in der CLI-Absicht, nicht im Code | `assert_holdout_clearance` + Flag, Exit 2 | real geprüft (Exit 2) |
| 9 | Latenzblocker im Validierungslauf | 95–209 s/Record für ~50 Records, dann 1–4 s | Endpunktüberlastung; SYNC-Kommando auf 295 s gedeckelt | Lauf bei 12/195 gestoppt, neu gestartet, Blocker in `STATUS.md` | 195/195 `ok` |
| 10 | PMC3648394-Heuristik | 12 Armplatz-Verwerfe ohne Metrikwirkung | `classify_column_kind` macht Berufszeile zur Größenzeile, sobald der Kopf `n =` nennt | **bewusst nicht umgesetzt** (keine Metrikwirkung, Holdout verbraucht) | dokumentiert |
| 11 | Dev-Slice als Beleg gelesen | „v3 ist auf Dev vergleichbar“ | Dev-Baseline fällt dort selbst auf 0,5688 (über 699: 0,7389) | Vergleich auf Holdout/Validation | Lesart korrigiert |

## 5. Ergebnisse in einem Bild

| Split | Records | v3 (E) | v2 | Baseline |
|---|---:|---|---|---|
| 699 (v2-Lauf, v3-Hartfilter) | 699 | 0,7655 (Filter) | 0,7633 | 0,7389 |
| Dev-Slice | 40 | 55/3 → **0,5789** | 0,6250 | 0,5688 |
| Holdout | 125 | 199/101 → **0,5209** | 0,7746 | 0,7410 |
| Validation (unabhängig) | 195 | 238/145 → **0,3898** | 0,7435 | 0,7190 |

Muster: Auf Dev ist v3 präzise (0,9483) und knapp vor der Baseline; auf Holdout
und Validation bricht der Recall ein. Die Prüfungen sind nicht die Ursache —
sie erklären maximal 13 der 172 verlorenen Zellen und sind auf dem
Validierungs-Split netto sogar leicht negativ.

## 6. Was offen blieb

- **Evidenz-Reparatur** (Wert im Dokument suchen statt `REJECTED`): 31 der 172
  Zellen, offline auf vorhandenen Antworten messbar, kein Netzlauf.
- **Kopfzeilen-/Arm-Parser** (`classify_column_kind`, PMC4574984-Typ): 17 Zellen.
- **Modell-Wertfehler**: 81 von 90 falschen Zellen mit Goldschlüssel stammen aus
  Modellkandidaten; braucht neue Dokumente, weil Holdout und Validation
  verbraucht sind.
- **Push**: alle 28 Commits liegen lokal auf `master`, nicht gepusht (Branch
  hinter `origin/master`; ein Push würde fremden Altbestand mitnehmen).
- **Pre-existing, nicht Teil dieser Arbeit**: modifizierte `data/bench/sol/*.json`,
  `konsistenzfilter_20261121.*`, `iterativ/ergebnisse/*`, ungetrackte
  `data/bench/fixt/`, `data/reviews/*`, `export_clean_20261117_review/`.

## 7. Commits des Tages (28)

| Gruppe | Commits |
|---|---|
| v2-Volltextlauf auswerten | `6cff58c`, `fab15b9`, `dc3af09`, `3fb12d5`, `282f7a8`, `ba37fbc`, `4357ccf`, `3a333d8`, `b51ad86` |
| v3-Paket und Messungen | `ccf1d22`, `0f20c49`, `a6d0b5b`, `0b0e3ee`, `7ba9ef0`, `a73dc2f`, `70788db`, `b235657`, `3118f99`, `d8aee2b` |
| Guards und Reparaturen | `3eaa45c`, `5080aa6`, `e7d3543`, `85f3f5e`, `17ea370` |
| Validierung und Analyse | `c85a916`, `3597f67`, `7ecad92`, `cba9b9b` |

Dokumentation nachgezogen: `BENCHMARK.md` §9.9–§9.15,
`IMPLEMENTIERUNGSPLAN.md`, `ZUSAMMENFASSUNG.md`, `ANALYSE_V3_VS_V2.md`,
`IMPLEMENTATION_LOG.md`.

## 8. Empfehlung

Zuerst die **Evidenz-Reparatur** bauen: 31 Zellen, reine Regel, offline auf den
vorhandenen Holdout-Antworten messbar, kein Netzlauf. Danach den
Kopfzeilen-Parser (17 Zellen). Beides zusammen adressiert 48 der 172 verlorenen
Zellen, ohne das Modell anzufassen. Die Modell-Wertfehler (81 FP) erst mit neuen
Dokumenten angehen — und die eingefrorene Validierungszahl 0,3898 nicht mehr
antasten.
