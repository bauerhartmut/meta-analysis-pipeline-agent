# Harness-Uebersicht V4/B6g und V2 – fuer externes Modell (Stand 24.11.2026)

Quelle fuer den Leser: Statusdokument ist `docs/harness_v4/R1_AUSARBEITUNG_BERICHT.md`
(Stand 24.11.2026, Seed 20261124). Diese Uebersicht ergaenzt es ohne Repo-Zugriff.
Regel: nur gelesen, nichts geaendert, kein neuer Lauf, kein Modellaufruf, kein Netz.

## 1. Ueberblick

1. Der Harness extrahiert aus RCT-Volltexten pro Record acht Zielzellen (4 Feldarten mal 2 Arme).
2. Eingabe ist ein Record mit Volltext, Record-Kontext (Intervention/Comparator) und Outcome/Endpunkt.
3. Ausgabe ist pro Record je Feld eine Zelle mit Status `resolved`, `conflicting` oder `not_found`.
4. Zielzelle ist definiert durch Feld inklusive Arm plus numerischen Wert.
5. Gold-Format sind Goldzellen je Record mit Feld, Arm und Wert (Quelle: `annotated_rct_dataset.json`, Version siehe `docs/harness_v4/stufe0_experiment_config_v1.json`).
6. V2 ist der Modellpfad (LLM gibt Zellen direkt aus), B6g ist der V4-Regelpfad ohne Modellpfad.
7. V4/B6g erzeugt Kandidaten aus Tabellen/Prosa/Endpunkten, bindet sie semantisch und loest Konflikte.
8. Gescort wird mit Schluessel Feld+Arm und Werttoleranz 1e-6.
9. Dev 379 hat 67 Dokumente und 1471 Goldzellen (Quelle: `data/harness_v4/phaseA_diagnose_b6g/zusammenfassung.json`).
10. Regression: V2 findet auf dem 40er-Slice deutlich mehr als B6g (Werte siehe Abschnitt 7, jeweils mit Quelle).

Repo-Struktur (je ein Satz Zweck):

- `research_agent/harness_v4/document/`: baut das Dokumentmodell mit Zeilen-, Segment- und Tabellenstruktur.
- `research_agent/harness_v4/retrieval/`: Multi-Channel-Retrieval mit Lexikon `v4-lexicon/1`.
- `research_agent/harness_v4/candidates/`: erzeugt Tabellen-, Prosa- und Endpunkt-Kandidaten (`generators.py`).
- `research_agent/harness_v4/semantics/`: bindet Kandidaten an Arm/Statistik/Outcome/Zeit (`binder.py`).
- `research_agent/harness_v4/evidence/`: prueft Belege und vergibt Evidenzklassen E1/E2/E3 (`repair.py`).
- `research_agent/harness_v4/resolution/`: waehlt genau eine Zelle je Feld oder laesst offen (`resolve.py`).
- `research_agent/harness_v3/`: V3-Paket mit Schema, Retrieval, Kandidaten, Verifikation und Scorer (`evaluation.py`).
- `research_agent/harness_v3/evaluation.py`: einziger belegter Scorer mit `TOLERANCE = 1e-6`, `score_cells`, `bilanz`.
- `public_benchmark/extended_benchmark/records/`: Eingabedatensaetze (`yun699_volltext_v2.jsonl` u.a.).
- `data/harness_v4/`: gespeicherte V4-Artefakte je Phase und Variante (phaseA/B, r1_phase0/1).
- `data/harness_v3/`: gespeicherte Modellantworten (`model_run_25_20261123`, `model_run_dev40b_20261122` u.a.).
- `docs/harness_v4/`: Status-, Phasen- und Pruefberichte (lesbar ohne Code).
- `scripts/`: reproduzierbare Auswertungen (`v4_phaseB_erstursache_vergleich.py`, `r1_phase0_phase1_upperbound.py`, `pruefe_report_patch.py`).

Kein vollstaendiger Baum. Pfade oben sind die Einstiegspunkte.

## 2. Pipeline-Stufen von V4/B6g

Aktiver Stand: B6 mit n/N-Arm aus Caption/Kopfzeile (Quelle: `docs/harness_v4/PHASE_I_AUSGANGSPUNKT_PERFORMANCE.md`).
CLI: `research_agent/harness_v4/cli.py` mit `evidence`, `resolve`, `semantics`, `candidates`, `retrieve`, `inspect`.

### 2.1 Dokumentmodell

- Datei: `research_agent/harness_v4/document/build.py`.
- Hauptfunktion: `build_document` (Name nicht geprueft, siehe CLI-Doku im Phasenbericht).
- Eingabe: Volltext je Record. Ausgabe: Zeilen mit `row_id` (`#table:01/row:03`), Segmente mit Source-ID, Tabellen mit Kopfzeilen und Caption.
- Logik: Zeilen- und Segment-IDs strukturieren, entscheiden nichts (B1 verhaltensneutral, Quelle: `docs/harness_v4/PHASE_B_ZEILENBINDUNG.md` Abschnitt 2).

### 2.2 Retrieval

- Dateien: `research_agent/harness_v4/retrieval/expansion.py`, `index.py`.
- Version: `LEXICON_VERSION = "v4-lexicon/1"` (Quelle: `expansion.py:18`).
- Funktionen: `retrieve_field`, `retrieve_record` (Quelle: `index.py:317,342`, Signaturen nicht geprueft).
- Ein-/Ausgabe: Record plus Abfrageplan hinein, Index-Treffer hinaus. Details nicht geprueft.

### 2.3 Kandidatenerzeugung

- Datei: `research_agent/harness_v4/candidates/generators.py`.
- Funktionen: `generate_table` (Zeile 182), `generate_prose` (Zeile 457), `generate_endpoint` (Zeile 505); Vereinigung ueber `merge_paths` und `union.PATHS` (Quelle: Phasenbericht, Zeilennummern der Funktionsdefinitionen per `grep` geprueft).
- Eingabe: Dokumentmodell plus Retrieval-Treffer. Ausgabe: Kandidaten mit Kontext (`header`, `row_label`, `sentence`, `section`, `caption`, `value_type`, `cell_number`, `declared`).
- Typisierung: `n/N` als Zaehler-Kandidat (`value_type=n_over_N`), Prozent in Klammern separat als `percentage`, Prozent allein mit sicherem Nenner als `derived_count`, ohne Nenner bleibt Zaehler offen (Quelle: `PHASE_B_ZEILENBINDUNG.md` B5).
- Prosa-Gruppengroesse nur an der Zahl (`n=456`, `456 participants`), Studientotale (`total`, `overall`) ausgeschlossen (Quelle: B5b).

### 2.4 Statistische Klassifikation (Teil von `binder.py::_statistic`)

- Datei: `research_agent/harness_v4/semantics/binder.py`, Funktion `_statistic` ab Zeile 248.
- Eingabe: ein Kandidat mit Kopf, Zeile, Satz, `value_type`, `declared`, `cell_number`.
- Ausgabe: Statistikart plus Regelname (z.B. `kopfangabe_gruppengroesse`, `werttyp_zaehler`, `mehrere_arten_im_kopf`, `satz_nennt_genau_eine_art`, `statistik_fehlt`).
- Entscheidungslogik in Stichpunkten: `declared == group_size` gewinnt sofort; dann `value_type`; dann p-Wert-Ausschluss; dann Zellrolle (`68.3 (23.4)` in SD-Spalte); dann Zeile mit genau einer Art; dann Kopf mit genau einer Art; dann Satz mit genau einer Art; dann Hypothesen-Statistik; sonst offen. Mehrdeutigkeit (mehrere Arten) fuehrt zu leerer Statistik mit Alternativenliste.

### 2.5 Hypothesenbildung

- Datei: Kandidaten tragen `hypotheses` mit Arm/Statistik/Zeitpunkt (Verwendung in `binder.py`, Erzeugung nicht geprueft).
- Zweck: Rueckfall, wenn Kopf/Zeile/Satz keine eindeutige Aussage tragen.
- Regel: Hypothesen-Arm bzw. -Statistik zaehlt nur bei genau einer Variante, sonst Mehrdeutigkeit (siehe 2.8).

### 2.6 Arm-Zuordnung (`binder.py::_arm`, ab Zeile 200)

- Reihenfolge: Kopf, Zeile, Satz, Abschnitt, Caption je mit Lexikon oder Alias; dann `_n_over_n_arm` aus Caption/allen Kopfzeilen; dann Hypothesen-Arm; sonst offen.
- Alias-Regel: `_build_arm_aliases` aus Record-Kontext (Intervention/Comparator, Woerter ab 4 Zeichen ohne generische Woerter, gemeinsame Begriffe entfernt); Aliasse gelten nur in Kopf/Zeile und nur bei kurzer benennender Beschriftung (Quelle: `PHASE_B_ZEILENBINDUNG.md` B3/B3b).
- Schwelle `_is_arm_label` (`binder.py:149-167`): hoechstens 80 Zeichen, keine Satzzeichen `[.;:!?]`, hoechstens sechs Inhaltswoerter (ohne Stoppwoerter, Laenge > 2). Laengere Beschreibungen bleiben beim allgemeinen Lexikon.

Auszug (`binder.py:149-167`, gekuerzt):

```python
def _is_arm_label(self, text: str) -> bool:
    lowered = (text or "").lower()
    if not lowered.strip() or len(lowered) > 80:
        return False
    if re.search(r"[.;:!?]", lowered):
        return False
    words = [...]
    return 0 < len(words) <= 6
```

### 2.7 Outcome-/Endpunkt-Zuordnung

- Funktionen: `_endpoint_texts` (Zeile 385), `_endpoint_match` (Zeile 418), `_outcome_overlap` (Zeile 420).
- Quellen je Pfad: Tabelle Zeile plus Caption plus spaltenspezifischer Kopfpfad; Abschnitt nur ohne Zeilenbezeichnung; Prosa nur satzinterner Nachweis (Quelle: B2).
- Belegschwelle in Resolution: ohne Endpunktzeile (mindestens Haelfte der Endpunktbegriffe) keine Entscheidung, ausser Kopfangabe mit E1-Beleg (siehe 2.9).

### 2.8 Zeitpraeferenz und Zeitpunkt

- Funktionen: `_timepoint` (Zeile 347), `_timepoint_kind` (Zeile 355) mit Arten `baseline`, `follow_up`, `change`.
- Regel: Arten werden getrennt ausgewiesen, keine stille Umschreibung von Baseline zu Follow-up; bei gleicher Evidenz und verschiedenen Werten bleibt Baseline-vs-Follow-up offen (Quelle: B4).
- Zwei verworfene Varianten (beide gemessen, nicht uebernommen): pauschaler Konflikt bei mehreren Zeitpunkten; Follow-up-Praeferenz (Quelle: B4).
- Sicherheitsbeleg: weiche Posttreatment-Bevorzugung nur fuer Mean/SD ohne Baseline-Bruch auf Gold (0/601), kein Wirksamkeitsnachweis (Quelle: `PHASE_III_RANG1_ZEITPRAEFERENZ_SICHERHEIT.md`).

### 2.9 Konfliktaufloesung (`resolution/resolve.py`)

- Regelreihenfolge laut Modul-Docstring (`resolve.py:1-22`): Evidenzklasse (E1 vor E2 vor E3), Kopfangabe schlaegt Zeilen, Endpunktzeile schlaegt zeilenlose, Unterstuetzung bei gleichem Rang, Plausibilitaet, Belegschwelle, Gleichstand bleibt offen.
- Rangtupel `_key` (`resolve.py:70-75`): `(rank, declared, row, endpoint, table, support)`.
- Plausibilitaet (`_plausible`): Ganzzahlen fuer `group_size`/`events`, SD nicht negativ.
- Ausgabe: genau eine `ResolvedCell` je Feld mit Status `resolved`, sonst `conflicting` (Gleichstand oder zu schwach belegt) oder `not_found` (keine entschiedene Zuordnung).

Auszug Belegschwelle und Gleichstand (`resolve.py`, gekuerzt, Zeilen ca. 133-175):

```python
terms_count = int(getattr(top["assignment"], "outcome_terms_count", 0) or 0)
required = max(1, (terms_count + 1) // 2) if terms_count else 1
header_declared = top["declared"] == 1 and top["evidence_class"] == "E1"
weak_evidence = (top["row"] < required and not header_declared ...)
if not tied and weak_evidence:
    ... status="conflicting", reason="zu_schwach_belegt" ...
if tied:
    ... status="conflicting", reason="gleichstand_gleicher_evidenz" ...
```

Exakte Zeilennummern nicht geprueft (Datei hat 223 Zeilen, Auszug aus Abschnitt 120-222).

### 2.10 Filterung (inkl. Rank-Filter) und Ausgabe

- Rank-Filter: nicht als eigene V4-Stufe belegt. Belegt ist nur der V2-Kontext (harte Konsistenzfilter-Variante B in `evaluation.py`, siehe Abschnitt 5) sowie der revertierte Rang-2-Artefaktfilter in `candidates/generators.py::generate_prose` (Zitation, Layout, Referenzen; gepaart ohne Gewinn, revertiert, Quelle: Commit `491b86b`).
- Ausgabe/Serialisierung: `resolution.json` je Variante (z.B. `data/harness_v4/phaseB_b6g_dev379/resolution.json`), `evidence.json` mit Belegen. Formatdetails nicht geprueft.

### 2.11 Wo wird ein Kandidat „entschieden gebunden“?

- Bedingung in `binder.py` (Zeilen 444-511): `Assignment.field = arm_statistik` und `status = resolved` nur wenn Statistik nicht leer und nicht `percentage`/`p_value`, Arm nicht leer, und bei `events` zusaetzlich `outcome_type == binary`. Sonst `ambiguous` (mit Alternativen) oder `unresolved` (ohne Alternativen).
- Alle Schwellen: `_is_arm_label` (80 Zeichen, 6 Inhaltswoerter, Satzzeichen-Verbot); `_n_over_n_arm` (genau ein Arm in Caption/Kopfzeilen); Statistik-Eindeutigkeit (genau eine Art je Ebene); Resolution-Rang und Belegschwelle (siehe 2.9). Datei- und Funktionsnamen mit Quelle, exakte Zeilennummern der Schwellen ausser `_is_arm_label`, `_arm`, `_statistic` nicht geprueft.
- Verworfen statt mit niedriger Konfidenz: Mehrdeutigkeit (mehrere Arme/Statistiken), fehlende Hypothese, fehlender Arm, Prozent/p-Wert, Ereignis ohne binaeren Endpunkt, schwacher Endpunktbezug, Gleichstand in Resolution. Es gibt keinen belegten Fallback-Pfad mit niedriger Konfidenz; Rueckfall ist `ambiguous`/`unresolved`/`conflicting`/`not_found`.

## 3. Pipeline von V2

- V2 ist der Modellpfad: LLM gibt Zellen direkt aus, danach Filterpipeline. Belegt: Prompt `v2_timepoint_cb`, Schema `v6_percell_timepoint`, `max_tokens` 32000, `temperature` 0.0 (Quelle: erste Zeilen von `predictions_nachzug_20261122.jsonl`, z.B. Record `yun2024:1`).
- V3/neu zum Vergleich: `SYSTEM_PROMPT` plus `build_messages`, 2k-Token-Rahmen (Quelle: `GESAMTARBEIT_STAND_ERGEBNISSE.md` Abschnitt 4).
- V2-Code im Repo: `research_agent/harness_v3/` mit `model_run.py`, `pipeline.py`, `candidates.py`, `semantic.py`, `verification.py`, `rules.py`, `conflicts.py`, `graph.py`, `evaluation.py`. Ob V2 exakt diesen Dateien entspricht, ist nicht geprueft.
- Commit/Tag von V2: nicht geprueft (kein V2-Tag im gelesenen Log; V2 liegt als Nachzugsdatei `predictions_nachzug_20261122.jsonl` vom 22.11.2026 vor, nicht als Commit).
- Commit der B6g-Baseline: Kette B1 `30f7003`, B2 `b4bc4dc`, B3 `a152a4f`, B3b/B4 `d848e8b`, B5 `4ab64c2`, B6 `c5c8f96` (Quelle: `git log -- research_agent/harness_v4/`); eingefrorener Stand laut Phasenbericht HEAD `7ef137c`, spaeter B6g-Referenz `9c0a1b7`, R1-Baseline `874c339`.
- Reproduzierbarkeit V2: roh exakt reproduziert fuer 25er (55/15/21) laut Forensik; V3/neu nur Filterpipeline belegt, Rohwerte abweichend, erzeugendes Filter-/Replay-Skript nicht committet; Drift V3-vs-neu 6/25 trotz unveraendertem Prompt, Seed/Version nicht gepinnt (Quelle: `GESAMTARBEIT_STAND_ERGEBNISSE.md` Abschnitt 6). Fuer den 40er-Slice ist die V2-Reproduktion in dieser Uebersicht nicht geprueft.

## 4. Unterschiede V2 ↔ B6g

| Stufe | V2 (belegt) | B6g (belegt) | Absicht oder Nebeneffekt |
|---|---|---|---|
| Eingabe | LLM liest Volltext direkt, Prompt `v2_timepoint_cb` | Dokumentmodell plus Retrieval plus Kandidaten | Absicht laut V4-Phasen (B1-B6), Beleg: Phasenberichte |
| Kandidaten | Modell gibt Zellen aus (mit `rows`) | `generate_table/prose/endpoint` plus Typisierung | Absicht, Beleg: `generators.py`, B5/B5b |
| Statistik | implizit im Modell | explizite `_statistic`-Regeln mit Eindeutigkeit | Absicht, Beleg: B2-B5 |
| Arm | implizit im Modell (inkl. ETVR, BMI-Subgruppen, H1/H2 laut Stufe 1) | Lexikon plus Aliasse nur aus Kopf/Zeile, kurze Labels | Absicht mit Luecke, Beleg: B3/B3b plus Stufe-1-Muster |
| Outcome/Zeit | implizit im Modell | Endpunktzeile plus getrennte Zeitarten, keine Prioritaet | Absicht, Beleg: B2/B4 |
| Entscheidung | Filterpipeline (Details nicht geprueft) | Binder-`resolved` plus Resolution-Rang, Gleichstand offen | Absicht, Beleg: `binder.py`, `resolve.py` |
| Ausgabe | `predicted.cells` plus `rows` | `resolution.json` mit `resolved/conflicting/not_found` | Absicht, Formataequivalenz nicht geprueft |

Commits zwischen V2-nahem Stand und B6g (Auswahl, nur lesend aus `git log`):

- `0f20c49` v3 als Paket mit Evidenzschicht; `7ba9ef0` Endpunktpruefung und replaybarer Modellpfad; `70788db` vertauschte Gruppengroessen verwerfen; `b235657` Prozent nicht als Mittelwert; `3118f99` Baseline-Zeilen verwerfen; `d8aee2b` Baseline-Synonyme und Holdout-Messung (alle 22.11.2026, V3-Linie).
- `d04593d` Phase 1 Dokumentmodell; `ea34b94` Phase 2 Retrieval; `eb0e3f3` Phase 3 Kandidatenpfade; `ab27a98` Phase 4 Bindung; `e055935` Phase 5 Evidenz; `bca2fa4` Stufe 6 Konflikte.
- `30f7003` B1 Zeilen-IDs; `b4bc4dc` B2 Endpunkt; `a152a4f` B3 Aliasse; `d848e8b` B3b/B4; `4ab64c2` B5; `c5c8f96` B6 n/N-Arm, Vorwaertsregel verworfen.
- Danach Phase-III-Pruefungen und R1 (siehe Statusbericht Kette `c443234` bis `eac694d`).

Ob die Liste lueckenlos zwischen V2 und B6g liegt, ist nicht geprueft.

## 5. Evaluation und Vergleichbarkeit

### 5.1 Scorer

- Datei: `research_agent/harness_v3/evaluation.py`.
- Schluessel: `(field, arm)` via `cell_key`, Arm aus Zelle oder Feldpraefix (`arm_of`).
- Matching: Feld+Arm gleich und `abs(wert - gold) <= 1e-6` (`TOLERANCE = 1e-6`, Zeile 43; `status_cells` und `bilanz` Zeilen ca. 120-193).
- Normalisierung: `zahl()` wandelt Zahlen/Strings mit Komma-Punkt-Tausch um, `None`/Bool ausgenommen.
- Duplikate: jede Vorhersagezelle hoechstens einmal verbraucht (erster Treffer in Goldreihenfolge); `merge_predictions` nimmt je Record die letzte Zeile mit Zellen, sonst die erste.
- Scopes: End-to-End (alle Records mit Gold) und Conditional (nur Records mit Vorhersage in Referenz). Leere Gold-Records zaehlen Vorhersagen nicht als FP.
- Kennzahlen: `kennzahlen()` mit Precision/Recall/F1, gerundet auf 6 Stellen.

Auszug (`evaluation.py:43`, `status_cells`-Kern):

```python
TOLERANCE = 1e-6
...
for key, expected in gold:
    for entry in cells:
        if entry["status"] == "fp" and entry["key"] == key and abs(entry["value"] - expected) <= TOLERANCE:
            entry["status"] = "tp"
            break
```

### 5.2 Gleicher Scorer, gleiche Gold-Dateien, gleiches Format?

- Scorer: V2-Bilanz nutzt laut Stufe-0-Config dieselbe Regel (Feld inklusive Arm plus Wert, Toleranz 1e-6, Umsetzung `evaluation.py`). Ob jede berichtete V2-Zahl exakt mit dieser Datei erzeugt wurde, ist nicht geprueft.
- Gold: Quelle `yun_llm_meta_analysis/evaluation/data/annotated_rct_dataset.json` (Version in Stufe-0-Config), Records `yun699_volltext_v2.jsonl`. Ob V2- und B6g-Laeufe dieselbe Gold-Version nutzten, ist nicht geprueft.
- Format: V2 nutzt `predicted.cells` (plus `rows`), V3-Antworten nutzen `answer.cells` mit `raw_value`/`evidence_id`/`statistic`/`timepoint`, B6g nutzt `resolution.json`. Adapter `candidates_from_prediction` ist bewusst verlustfrei ohne Belegstelle/Statistik/Zeitpunkt. Feld-/Arm-Namen-Aequivalenz nicht geprueft.

### 5.3 Datensaetze

- Dev 379: 379 Records, 67 Dokumente, 1471 Goldzellen (Quelle: `zusammenfassung.json`). Pfad Records: `public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`. Split-Feld im Record: nicht geprueft (eigene Zaehllogik fand dort kein `split == dev`; die 379er-Abgrenzung stammt aus den Berichten, nicht aus eigener Nachpruefung).
- 40er-Direktvergleich: Record-IDs siehe Stufe-0-Config `sets.dev40_voll_40` (40 IDs von `yun2024:1` bis `yun2024:169`, Liste in Abschnitt 7). Goldzellen laut Referenz 132 (Quelle: `stufe0_experiment_config_v1.json`).
- Bereinigte 25er-Menge: 25 IDs in `sets.bereinigt_25`, 76 Goldzellen (Quelle: dieselbe Config plus Stufe-1-Bericht).
- Weitere Dateien: `yun.jsonl`, `yun_dev.jsonl`, `yun_test186.jsonl`, `yun_test76_*.jsonl`, `yun_kandidaten.jsonl` vorhanden (Quelle: Verzeichnisliste), Verwendung hier nicht geprueft.

## 6. Gespeicherte Artefakte

| Artefakt | Pfad | Inhalt | Records |
|---|---|---|---|
| V2-Nachzug | `public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl` | 699 Zeilen, 699 Record-IDs (eigene Zaehllogik) | alle 699, damit auch 40er und Dev 379 enthalten (Schaetzung: Abdeckung ja, Schnittmenge nicht Zeile-fuer-Zeile geprueft) |
| V3-dev40b-Antworten | `data/harness_v3/model_run_dev40b_20261122/answers.jsonl` | Modellantworten mit `answer.cells` | nicht geprueft |
| V3-dev40-Antworten | `data/harness_v3/model_run_dev40_20261122/answers.jsonl` | vorhanden | nicht geprueft |
| Neu-25 | `data/harness_v3/model_run_25_20261123/answers.jsonl` plus `model_eval_25_20261123.json` | ein Lauf auf 25, 25/25 ok | 25er |
| B6g-Evidenz | `data/harness_v4/phaseB_b6g_dev379/evidence.json` | Belege | Dev 379 |
| B6g-Resolution | `data/harness_v4/phaseB_b6g_dev379/resolution.json` | finale Zellen/Konflikte | Dev 379 |
| B6g-Dokreferenz | `data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json` | global plus je Dokument (TP/FP/FN, resolved) | Dev 379, 67 Docs |
| Phase-A-Diagnose B6g | `data/harness_v4/phaseA_diagnose_b6g/{fehlermatrix.jsonl,faelle.jsonl,zusammenfassung.json,bericht.md}` | Kandidaten- und Fehlerbilanz | Dev 379 |
| Erstursachen | `data/harness_v4/phaseB_erstursache_vergleich/{erstursachen.jsonl,zusammenfassung.json,bericht.md}` | 819 Bindungsverluste mit Ursache | Dev 379 |
| R1-Baseline | `data/harness_v4/r1_phase0/{baseline_manifest.json,baseline_metrics.json,baseline_reproducibility.json}` | TP147/FP126/FN1324, Hashes | Dev 379 |
| R1-Upper-Bound | `data/harness_v4/r1_phase1/{upper_bound.json,upper_bound_details.json}` | 433 Mean/SD, L4=15 | Dev 379 |
| Phasen A/B | `data/harness_v4/phaseA_*`, `phaseB_b*_dev379` | Zwischenstaende B1-B6 | Dev 379 |

Welche Artefakte fuer V2 und B6 auf denselben Records vorliegen: V2-Nachzug (699) und B6g-Resolution (Dev 379) ueberschneiden sich auf Dev 379 und damit auf dem 40er-Slice (Schaetzung, nicht Zeile-fuer-Zeile geprueft). V2 auf den 51 Dokumenten ohne B6-Treffer liegt damit formal vor, wurde hier aber nicht ausgewertet.

## 7. Die 40-Record-Regression

### 7.1 Reproduktion (nur aus gespeicherten Vorhersagen, ohne neuen Lauf)

- Berichtete Referenz (Quelle: `stufe0_experiment_config_v1.json`): V2 auf 40 Records TP75/FP33/FN57, Goldzellen 132, Precision 0,6944, Recall 0,5682, F1 0,6250.
- Berichteter B6-Stand auf 40er-Slice (Quelle: `PHASE_I_AUSGANGSPUNKT_PERFORMANCE.md` Abschnitt 4): V2 75/33/57 F1 0,6250; V3 55/3/77 F1 0,5789; B6 10/6/122 F1 0,1351. Ob B6-40er mit demselben Skript und derselben Gold-Version wie die Referenz erzeugt wurde, ist nicht geprueft.
- Eigene Nachrechnung mit dem Scorer: nicht geprueft (kein neuer Lauf pro Regel; Abweichungen daher ebenfalls nicht geprueft).
- 25er-Kontrolle (Quelle: `MODEL_COMPARISON_RECONSTRUCTED.csv`): V2 55/15/21 offline nachgerechnet bestaetigt; V3/Neu nur berichtet bzw. Filterwirkung, Rohwerte abweichend. Das spricht fuer den Scorer, ersetzt aber keine 40er-Nachrechnung.

### 7.2 Record-Liste (40 IDs, Quelle: Stufe-0-Config)

`yun2024:1`, `yun2024:100`, `yun2024:110`, `yun2024:111`, `yun2024:112`, `yun2024:113`, `yun2024:114`, `yun2024:115`, `yun2024:116`, `yun2024:117`, `yun2024:118`, `yun2024:119`, `yun2024:121`, `yun2024:122`, `yun2024:123`, `yun2024:124`, `yun2024:125`, `yun2024:126`, `yun2024:127`, `yun2024:128`, `yun2024:129`, `yun2024:130`, `yun2024:137`, `yun2024:138`, `yun2024:139`, `yun2024:140`, `yun2024:141`, `yun2024:142`, `yun2024:143`, `yun2024:144`, `yun2024:145`, `yun2024:146`, `yun2024:147`, `yun2024:148`, `yun2024:149`, `yun2024:150`, `yun2024:151`, `yun2024:167`, `yun2024:168`, `yun2024:169`.

### 7.3 Tabelle aller Gold-Zellen der 40 Records

Nicht ableitbar. Es fehlt ein verbundenes Zwischenartefakt (Goldzellen je der 40 Records gegen V2-Status und B6-Status Zeile fuer Zeile). Eine eigene Verbindung waere ein neuer Auswertungslauf und unterbleibt pro Regel. Ersatz: Stufe-1-Tabelle auf der bereinigten 25er-Menge (Quelle: `STUFE1_DIAGNOSE_DEV40.md`): Kreuztabelle (T,T,T) 5, (T,F,T) 2, (T,T,F) 42, (T,F,F) 6, (F,T,F) 2, (F,F,F) 19; V2-exklusiv 6 Faelle alle in PMC4486927.

### 7.4 Verluststufe je Zelle (V2 findet, B6 nicht)

Nicht ableitbar je Zelle. Belegt sind nur Muster und Einzelbeispiele, keine vollstaendige Stufen-Tabelle:

- Stufe-1-Muster: 6/6 V2-exklusive brauchen Endpunkt- oder Populationssemantik (ETVR vs. SVR/EVR, BMI > 30), 0/6 primaer strukturell (Quelle: Stufe-1-Bericht Abschnitt 3).
- B6-Seite der Nachbarzellen: `intervention_events` falsch entschieden mit Wert 0,0; `comparator_events` ohne Entscheidung (`feld_anders_gebunden`); `yun2024:124`-Faelle mit `bindung_mehrdeutig_arm`; `yun2024:130` mit `goldarm_nicht_erkannt` bzw. offen (Quelle: derselbe Bericht).
- Fehlende Zwischenartefakte fuer eine vollstaendige Tabelle: Kandidatenliste je der 40 Records mit Hypothesen, Bindungsprotokoll (Assignment mit Regel/Grund) und Resolution-Scores je Feld. Vorhanden sind nur globale B6g-Dateien fuer Dev 379, keine 40er-Schnitt-Tabelle.

### 7.5 Beispielzelle im Volltext

Beispiel `yun2024:123` `intervention_events = 83,0` (Quelle: `STUFE1_DIAGNOSE_DEV40.md` Abschnitt 3.1):

- Textstelle (Auszug sinngemaess aus Bericht, kein Volltextzitat geprueft): Tabelle 2, Zeile ETVR 83/94 (88,3 Prozent), Abstract sichert N 48 Wochen n=94.
- V2-Ausgabe: Zelle vorhanden und korrekt, zusaetzlich 94/93/75 korrekt.
- B6-Zwischenstaende: bindet an Tabelle 4 statt Tabelle 2 (`table:04/row:02/col:01`), Grund Zeitpunkt/Endpunkt-Anteil unbekannt; finale Zelle falsch entschieden mit 0,0. Nachbarzelle `comparator_events` bleibt ohne Entscheidung (`feld_anders_gebunden`).
- Volltextdatei (`PMC4486927.md`) wurde in dieser Uebersicht nicht geoeffnet; Zitat daher nicht geprueft.

## 8. Die 51 Dokumente ohne Treffer (Dev 379)

Liste (Quelle: `dokumentreferenz.json`, `docs_without_hit_ids`):

PMC115849, PMC1574360, PMC1863515, PMC2681019, PMC2836833, PMC2952311, PMC2972614, PMC2974815, PMC3136370, PMC3169777, PMC3214395, PMC3263860, PMC3276927, PMC3278655, PMC3309311, PMC3321528, PMC3580751, PMC3687098, PMC3751573, PMC3912320, PMC3929816, PMC4210722, PMC4215531, PMC4323894, PMC4355974, PMC4357072, PMC4458006, PMC4486927, PMC4493951, PMC4511433, PMC4550271, PMC4709985, PMC4830045, PMC4880652, PMC4996097, PMC5079604, PMC5154016, PMC5268424, PMC5325897, PMC5459456, PMC5515881, PMC5541727, PMC5559992, PMC5655920, PMC5712123, PMC5771543, PMC57750, PMC5777645, PMC5781260, PMC5830087, PMC5971365.

Globale Kontrolle (Quelle: dieselbe Datei): 16/67 Docs mit Treffer, 51 ohne, Median-Dokument-Recall 0,0, Top-2-Goldanteil 236/1471, Top-11 664/1471.

Je Dokument sind aus der Referenz nur Gold, TP, FP, FN und resolved-Zahl entnehmbar (Beispiele: PMC5459456 92 Gold, 0 TP, 0 FP, 0 resolved; PMC115849 62 Gold, 0 TP, 52 FP, 52 resolved; PMC3169777 58 Gold, 0 TP, 0 FP; Quelle: `bericht.md`-Tabelle und eigene Lesepruefung der ersten Eintraege). Kandidatenzahl, Quellformat, Tabellenart, Parsing-Fehler und leere Ausgaben je Dokument sind nicht geprueft. Gemeinsame Eigenschaft: keine als Fakt belegt (nur Beobachtung aus Berichten: Klumpung auf wenige Dokumente und viele Prosa-Faelle, keine Ursachenbehauptung).

Findet V2 in diesen Dokumenten etwas: nicht geprueft. V2-Vorhersagen fuer 699 Records liegen vor, wurden hier aber nicht je der 51 Dokumente ausgewertet.

## 9. Offene Fragen und Luecken

1. Vollstaendige 40er-Zellentabelle (Gold gegen V2/B6): fehlt; braucht Gold-Records der 40 plus V2- und B6-Vorhersagen in einer Tabelle.
2. Verluststufe je der ca. 20 Zellen: fehlt; braucht Kandidaten, Hypothesen, Assignments und Resolution-Scores je Feld der 40 Records.
3. V2-Commit/Tag und exakte V2-Filterkette: fehlt; braucht Commit-Hash und Filter-Skript (V3/neu-Skript fehlt laut Forensik).
4. Scorer-/Gold-/Format-Aequivalenz je Lauf: fehlt; braucht Lauf-IDs mit Scorer-Version, Gold-Hash und Ausgabeformat.
5. 51-Dokument-Details (Kandidaten, Format, Parsing, V2-Vergleich): fehlt; braucht je-Dokument-Kandidatenzahlen und V2-Treffer je Dokument.
6. Exakte Zeilennummern aller Schwellen und V2-Pipeline-Signaturen: fehlt; braucht gezielte Code-Lesung (hier nur Kernstellen gelesen).
7. Split-Feld `dev` in `yun699_volltext_v2.jsonl`: nicht geprueft; braucht Felddefinition der 379er-Abgrenzung.

## Pruefprotokoll (nur lesend)

- Verzeichnislisten: `analysis` (nicht vorhanden), `research_agent/harness_v4`, `research_agent/harness_v3`, `data/harness_v4`, `docs/harness_v4`, `research_agent/harness_v4/semantics|resolution|candidates|evidence`, `data/harness_v4/phaseB_b6g_dev379`.
- Dateikoepfe: `dokumentreferenz.json`, `predictions_nachzug_20261122.jsonl`, `answers.jsonl` (dev40b), Berichte R1/Gesamt/Stufe 1/Phase B.
- Suche: `def score_cells|TOLERANCE|merge_predictions`, `resolved|conflicting|entschieden`, `def bind_candidates|bind_candidates`, `def generate`, `split|holdout|LEXICON`, Funktionslisten Binder/Resolution.
- Lektuere: `evaluation.py` (Zeilen 1-120, 120-193, 194-313), `resolve.py` (1-120, 120-222), `binder.py` (140-369, 439-516), Stufe-0-Config, Zusammenfassungen Phase A und Erstursachen, Dokreferenz-Bericht.
- Zaehllogik (nur lesend, kein Schreiben): 40er-IDs und Referenzwerte aus Stufe-0-Config; V2-Zeilen/IDs (699/699); Dokreferenz global und erste Eintraege; Verzeichnis- und Log-Listen (`git log`, `grep -n`).
- Nicht ausgefuehrt: kein Harness-Lauf, kein Scorer-Lauf, kein Modellaufruf, kein Netz. Deshalb Abschnitte 7.1/7.3/7.4/8 als nicht geprueft markiert.
