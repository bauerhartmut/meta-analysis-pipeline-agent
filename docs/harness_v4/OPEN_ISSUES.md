# Offene Punkte (forensische Prüfung, Stand 23.11.2026)

Keine Modellaufrufe, keine Gold-/Matching-/Metrikänderungen, keine Commits. Alles offline geprüft.

## O-A Stufe 1
- O-A1: 17 von 32 Ursprungsfällen (14 V2-exklusive + 3 V2&B6 aus den 15 ausgeschlossenen `yun_test186`-Records) wurden nie einzeln diagnostiziert. Ob darunter strukturelle Fälle sind, ist unbekannt. Erforderlich: falls je nachgeholt, dann nur als neue Version mit Kontaminationsvorbehalt, kein Retrofit in das No-Go.
- O-A2: B/C-Einstufung ohne Zweitannotator und ohne Inter-Rater-Maß. Die 6 V2-exklusiven tragen alle sekundär A-Anteile (Zeile/Kopf vorhanden). Die Trennschärfe strukturell vs. semantisch ist damit weicher als berichtet.
- O-A3: Alle 6 V2-exklusiven in 1 Dokument (PMC4486927). Keine Aussage über andere Dokumente möglich.

## O-B Datensätze
- O-B1: 25er-Menge = 24 Test + 1 Dev, 7 Dokumente, ein Dokument stellt 9/25 Records (PMC4880652). Keine unabhängige Holdout-Eigenschaft. Jede F1-Aussage muss als kontaminationsnah markiert bleiben.
- O-B2: DOI/PMID/Titel/Hash-Abgleich zwischen `yun699_volltext_v2` und `yun_test186` fehlt (Felder nicht vorhanden). Dokumentüberlappung nur über `document.id` (5 PMC-IDs) belegt.
- O-B3: Entwicklungs-/Kalibrierungs-/Auswahlhistorie von V2 und V3 ist in den Artefakten nicht rekonstruierbar. Dass V2/V3 die 25er-Testrecords nie zur Entwicklung nutzten, ist nicht belegt.

## O-C Vergleich
- O-C1: Gewinne (+2 vs. V2), FP-Listen und Enthaltungsänderungen sind in `model_eval_25_20261123.json` nicht einzeln belegt. Netto allein verdeckt gegenläufige Bewegungen. Erforderlich: Zelllisten je Vergleich, keine Neuberechnung auf diesen Daten als Bestätigung.
- O-C2: Auswertungsskript der 25er-Pipeline (Replay + 4 Prüfungen + `score_cells`) ist nicht als Datei committet. Rohrechnung ohne Checks weicht ab (V3roh 49/7/27, NEUroh 51/7/25). Reproduzierbar ist nur V2roh = berichtet (55/15/21).
- O-C3: Prompt-Asymmetrie V2 (`v2_timepoint_cb`, `v6_percell_timepoint`, 32k) vs. V3/neu (SYSTEM_PROMPT + `build_messages`, 2k) ist dokumentiert, aber kausal nicht zugeordnet. Ein V2-Replay bräuchte neue Freigabe + eigenes Budget.
- O-C4: V3 dev40b vs. neu weichen roh in 6/25 Records ab (u. a. yun2024:1, 122, 127, 130, 138, 139). Seed/Version nicht gepinnt. Exaktheitsbehauptung unzulässig.

## O-D Statistik
- O-D1–D4: Dokument-Bootstrap (10.000), Permutationstest, McNemar, LODO sind vorgesehen (Config `stufe0-v1`, Manifest, Entscheidungsvorlage), aber in `research_agent/harness_v3/evaluation.py` und `scripts/` für diesen 25er-Vergleich nicht implementiert und nicht ausgeführt. Tier1-Bootstrap (`score_tier1.py`, `evaluate_tier1.py`) gehört zu anderem Korpus und gilt nicht hier. Bei 7 Dokumenten wäre jede Nachholung auf diesen Daten instabil und darf nicht als Bestätigung dienen.

## O-E Repository/Push
- O-E1: `git merge-base HEAD origin/master` liefert leere Ausgabe (kein gemeinsamer Vorfahr im Klon auffindbar); `rev-list --left-right --count` = 885 1 (früher 877 1, +8 lokale Commits). Keine Integration durchgeführt.
- O-E2: Push scheitert am Pre-Push-Hook (`scripts/build_export.py --scan`, 25 Dateien / 449 Zeilen, u. a. `phase2_retrieval_*`, `phaseA_*fehlermatrix*`, `modellversuch_records_25.jsonl` mit 1 Zeile). Vorbestehende getrackte Dateien, nicht die neuen Prüfdateien. Hook nicht umgehen (`--no-verify` verboten).

## O-F Tests
- O-F1: 205 Tests grün, aber keine Tests für Split-Leaks, identische Vergleichsmengen oder Seed-Reproduzierbarkeit gefunden (grep ohne Treffer in `research_agent/tests/test_harness_v*`). Grün belegt technische Stabilität, keine wissenschaftliche Validität.

## Voraussetzungen für einen validen nächsten Versuch
1. Neuer Korpus mit Dev-/Validation-/Test auf Dokumentebene, vorab manifestiert; Test erst nach Entwicklungsabschluss öffnen.
2. V2/V3/Baselines auf identischen Records/Goldzellen/Matching/Toleranz, ein Auswertungsskript committet, Zelllisten (TP/FP/FN, Gewinne/Verluste, FPs) vollständig.
3. Modellversion + Seed + `prompt_sha` je Record gepinnt; sonst keine Reproduzierbarkeitsbehauptung.
4. Statistik nur auf unabhängigen Dokumenten (Bootstrap/Permutation/LODO), sonst als unsicher ausweisen.
5. Arbeitsverzeichnis bereinigen und Push-Hook-Thema (Ausnahmeliste) klären, bevor neue Artefakte getrackt werden.
