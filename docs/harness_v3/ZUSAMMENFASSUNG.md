# Harness v3 — Gesamtergebnis (Stand 22.11.2026)

Diese Zusammenfassung bündelt alle Messungen und Befunde der v3-Arbeit,
einschließlich des laufenden Validierungslaufs. Jede Zahl stammt aus einem
Artefakt unter `data/harness_v3/`; geschätzt ist nur, was ausdrücklich als
Schätzung markiert ist.

## 1. Was gemessen wurde

| Split | Records | Modelllauf | Status |
|---|---:|---|---|
| dev | 40 von 379 | `model_run_dev40b_20261122` (GLM 5.3, `low`) | gemessen |
| holdout | 125 | `model_run_holdout125_20261122` (GLM 5.3, `low`) | gemessen |
| validation | 195 | `model_run_validation195_20261122` | **abgebrochen bei 12/195**, Endpunkt-Latenz |

Split auf Dokumentebene (Hash), Dev/Validation/Holdout sind dokumentdisjunkt.
Gold und Matchingregeln blieben unverändert; v2 reproduziert weiter exakt
(Selbsttest 2 027 / 511 / 746, conditional 630).

## 2. Aktuelle Ergebnisse (nach ID-Bereinigung)

Vollvariante E = Armplatz- + Prozent- + Baseline- + Endpunktprüfung.

| Pfad | Dev TP/FP/F1 | Holdout TP/FP/F1 |
|---|---|---|
| E alle Prüfungen | **55 / 3 / 0,5789** | **199 / 101 / 0,5209** |
| E3 ohne Baseline | 55 / 15 / 0,5446 | 197 / 104 / 0,5150 |
| E2 ohne Prozent | 55 / 8 / 0,5641 | 199 / 104 / 0,5189 |
| E1 nur Endpunkt | 55 / 28 / 0,5116 | 197 / 107 / 0,5130 |
| E0 ohne Prüfungen | 55 / 28 / 0,5116 | 197 / 107 / 0,5130 |

Conditional F1 (nur Records mit gefundener Zelle): Dev 0,7432, Holdout 0,5606.

**Isoliert je Prüfung** (jeweils Endpunktpfad plus diese eine):

| Zusatz | Dev Wirkung | Holdout Wirkung |
|---|---|---|
| Baseline | −12 FP | **+2 TP, −3 FP** |
| Prozent | −5 FP | **−3 FP** |
| Armplatz | −8 FP | 0 TP, 0 FP |

**Endpunktprüfung:** sie verwirft sehr viele Zellen (Dev 392, Holdout 1 655),
ändert aber **keine** Endmetrik — E0 und E1 sind auf beiden Splits identisch.
Ihr Nutzen liegt in der Kandidatenpräzision, nicht in TP/FP.

## 3. Entwicklung der Holdout-Zahl

| Stand | TP | FP | F1 | Ursache der Änderung |
|---|---:|---:|---:|---|
| Erstmessung | 191 | 99 | 0,5066 | Armplatzprüfung verwarf 7 Goldtreffer |
| nach Arm-Reparatur | 198 | 99 | 0,5204 | 2 Bindungskollisionen behoben (§4) |
| nach ID-Bereinigung | 199 | 101 | 0,5209 | 407 doppelte IDs beseitigt (§5) |

Der FP-Anstieg 99 → 101 ist kein Rückschritt: vorher wurden Zellen durch
ID-Kollisionen unterdrückt und damit nicht gezählt.

## 4. Armplatzprüfung: zwei Bindungskollisionen behoben

Die Prüfung fragt, ob eine Gruppengröße im Dokument beim eigenen Arm steht.
Sie verwarf 7 echte Goldtreffer aus zwei Ursachen:

- **`PMC5056957` (459/425):** Der Vergleichsarm „Usual **PE** and sport
  programmes“ wurde über das zweistellige Wort „PE“ an ein Methodenfragment
  gebunden (`… group PE teachers (n=35)`). → Wortüberlappung jetzt erst ab
  `MIN_LABEL_TOKEN = 4` Zeichen; exakter Kurzschild-Vergleich bleibt.
- **`PMC5976949` (25):** Vergleichsarm „normal **glucose** tolerance“ traf
  dieselbe GDM1-Bindung wie die Intervention; 25 galt als „dritter Arm“. →
  Lösen beide Arme auf dasselbe Schild auf, bleibt die Prüfung `stumm`.

Ergebnis: 19 → 12 Verwerfungen, davon 0 Gold. Dev blieb unverändert.

## 5. Doppelte `candidate_id`s

`table_candidates` begann je Tabelle bei `001`; auf dem Holdout trugen **407
IDs** einen Doppelgänger (646 überzählige Einträge, 17 Records,
`yun2024:474`–`482`). Weil `pipeline` und `conflicts` Dicts über die ID führen,
überschrieb eine Verifikation die andere — die Ablationsreihe war dadurch zu
gut (Dev E3 55/7 statt 55/15, E1 55/20 statt 55/28).

Behoben: der Zähler läuft über alle Tabellen eines Records
(`table_candidates(counter_start=…)`). Zusätzlich bricht
`assert_unique_candidate_ids()` die Extraktion ab, wenn eine ID doppelt
vergeben ist (`DuplicateCandidateId`), statt still falsch zu rechnen.
Ergebnis: 3 002 Kandidaten, **0 doppelte IDs**.

## 6. PMC3648394: die 12 verbleibenden Armplatz-Verwerfungen

`PMC3648394_table_01` ist eine zusammengefasste Baseline-Tabelle. Der
Kopfstring `Control group (n = 19) / 39 ± 13 / …` trägt das `n =`, die
Körperzeilen sind Berufsgruppen (`• Administrative staff`, `• Technical
support`, …) mit Häufigkeiten je Arm:

| Zeilenschild | Total | Yoga | Control |
|---|---:|---:|---:|
| Administrative staff | 13 | 7 | **6** |
| Post-graduate student | 8 | 3 | **5** |
| Academic staff | 5 | 3 | **2** |
| Research staff | 1 | 1 | **0** |

Die Heuristik hält diese Zahlen für Gruppengrößen. Die Armplatzprüfung
verwirft 6/2/0 als `widerspruch` (gebunden: control = 19) und 5 als
`dritter_arm` (Prosa `hypertension = 5`) — sachlich richtig, aber **ohne
Metrikwirkung**: nur Endpunkt 197/107, Endpunkt + Armplatz 197/107. Ohne
gültigen 19er-Kandidaten bleibt das Feld mehrdeutig und wird nie `FOUND`.

Der eigentliche Fehler sitzt früher: `classify_column_kind` macht aus einer
Berufszeile eine Gruppengrößen-Zeile, sobald der zusammengefasste Kopf `n =`
nennt. **Nicht umgesetzt** (Verhaltensänderung der Heuristik, keine
Metrikwirkung versprochen; auf dem verbrauchten Holdout nicht mehr prüfbar).

## 7. Guards

1. **Holdout-Freigabe:** `model-run`/`model-eval` brechen bei `--split holdout`
   und `all` ohne `--holdout-freigabe` mit Exitcode 2 ab, vor jedem Datei- und
   Netzzugriff. Die Freigabe steht im Laufartefakt.
2. **Eindeutige IDs:** siehe §5.

**135 Tests grün** (`pytest research_agent/tests/test_harness_v3_*.py -q`).

## 8. Validierungslauf (unabhängige Endzahl) — abgeschlossen

195 nie gemessene Validation-Records, einmalig, danach kein Nachjustieren.
195/195 Antworten `ok`, `finish_reason stop`; 475 269 Prompt- und 32 045
Antwort-Tokens; 2 437 Prompt-Tokens je Record.

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---|---|---|
| **E alle Prüfungen** | **238** | **145** | **600** | **0,6214** | **0,2840** | **0,3898** |
| E3 ohne Baseline | 238 | 151 | 600 | 0,6118 | 0,2840 | 0,3879 |
| E2 ohne Prozent | 246 | 160 | 592 | 0,6059 | 0,2936 | 0,3955 |
| E1 nur Endpunkt | 248 | 166 | 590 | 0,5990 | 0,2959 | 0,3962 |
| E0 ohne Prüfungen | 257 | 170 | 581 | 0,6019 | 0,3067 | 0,4063 |

Auf denselben Records: Baseline 527/101 F1 **0,7190**, v2 587/154 F1 **0,7435**.
Die Prüfungen kosten hier netto F1 (−0,0165): Baselineprüfung −6 FP, Prozent
−8 TP/−15 FP, Armplatz −2 TP. Details:
`data/harness_v3/model_eval_validation195_20261122/ERGEBNIS.md`.

**Das ist die unabhängige Endzahl und bleibt eingefroren.**

## 9. Kosten

| Lauf | Records | Prompt-Tokens | Antwort-Tokens | Request-Zeit |
|---|---:|---:|---:|---:|
| dev40b | 40 | 92 687 | 4 204 | 33 s |
| holdout125 | 125 | 295 767 | 21 527 | 154 s |
| validation195 (Teil) | 12 | 28 521 | 1 560 | 1 185 s |

Alle Auswertungen danach liefen offline auf denselben Antworten, ohne weitere
Netzaufrufe.

## 10. Grenzen

- **Holdout ist verbraucht:** die Arm-Reparatur entstand nach seiner Messung
  (aus der Dokumentstruktur, nicht aus Goldwerten). 0,5209 ist keine
  unabhängige Schätzung.
- **Validierung ist jetzt verbraucht:** die einmalige Endzahl (0,3898) wurde
  gemessen; jede weitere Anpassung, die sie kennt, macht sie als unabhängige
  Zahl unbrauchbar. Der Abstand zu v2 (0,7435) ist auf diesem Split größer als
  auf dem Holdout.
- **Dev ist ein 40-Record-Slice** aller Dev-Records, alle aus `yun2024`; keine
  Signifikanzaussage.
- **Yun-Gold ist nicht fehlerfrei**; ein Teil der FN ist Gold-Rauschen, der
  Anteil ist ohne manuelle Sichtung nicht bezifferbar.
- **Endpoint-Prüfung** ist auf beiden Splits metrikneutral (§2).

## 11. Artefakte und Commits

| Artefakt | Inhalt |
|---|---|
| `data/harness_v3/model_run_dev40b_20261122/` | 40 Dev-Antworten |
| `data/harness_v3/model_run_holdout125_20261122/` | 125 Holdout-Antworten |
| `data/harness_v3/model_run_validation195_20261122/` | laufender Lauf + `STATUS.md` |
| `data/harness_v3/model_eval_dev40h_20261122/` | aktuelle Dev-Reihe |
| `data/harness_v3/model_eval_holdout125{,b,c}_20261122/` | Holdout-Reihe (Erstmessung → Arm-Fix → ID-Fix) |
| `data/harness_v3/arm_holdout_analyse_20261122/` | 7 Gold-Verwerfungen, Ursachen |
| `data/harness_v3/arm_pmc3648394_analyse_20261122/` | 12 Verwerfungen, Ursachen |
| `docs/harness_v3/BENCHMARK.md` §9.9–§9.15 | Messreihen und Befunde im Detail |

Commits (lokal, nicht gepusht): `3eaa45c` Holdout-Guard, `5080aa6`
Armplatz-Reparatur, `e7d3543` eindeutige IDs, `17ea370` ID-Abbruch,
`c85a916` Validierungslauf/Latenzblocker; davor `3118f99` und `d8aee2b`
(Baselineprüfung, Synonyme, Erstmessung Holdout).

## 12. Empfehlung

1. **Evidenz-Reparatur** bauen (31 von 172 verlorenen Zellen, reine Regel,
   offline auf den vorhandenen Antworten messbar, kein Netzaufruf) und danach
   den Kopfzeilen-Parser aus §6. Das adressiert zusammen 48 der 172 Zellen.
2. Erst dann über den Modellpfad reden: 81 der 90 falschen Zellen mit
   Goldschlüssel stammen aus Modellkandidaten (falsche Zeile/Zeitpunkt). Ein
   neuer Prompt-Lauf braucht neue Dokumente, weil Holdout und Validation
   verbraucht sind.
3. Kein weiteres Tuning auf Validation: die Endzahl 0,3898 ist eingefroren.
