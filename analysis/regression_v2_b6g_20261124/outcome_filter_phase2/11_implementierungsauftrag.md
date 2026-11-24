# Implementierungsauftrag: Outcome-Filter mit Ausnahmeregel und TP-Stopp

Stand: 24.11.2026. Bezug: Phase 2 `28613a4` (CONDITIONAL GO). Champion Dev 1086/261/385 F1 0,770759, Challenger 1086/243/385 F1 0,775714, disjunkt -26 FP / 0 TP.

## 1. Ziel

Den in Phase 2 validierten Outcome-Filter kontrolliert in `yun_full/validator.py` (Warnung zu Filter heben) oder als separaten Postprocessing-Schritt implementieren, ohne TP zu verlieren.

## 2. Verbotenes

- Keine Prompt-, Modell-, Gold-, Record-, Run-Aenderung.
- Kein neuer Modellauf, kein Netz.
- Keine anderen Filterregeln mischen (nur Outcome-Regel aus Teil 6 / Phase 2).
- Keine stillen Aenderungen ausserhalb der 46 dokumentierten Faelle.

## 3. Exakte Regel plus Ausnahmeregel

Basis: `ALLOWED = {binary: {group_size, events}, continuous: {group_size, mean, standard_deviation}}`, Kind = Feldteil nach erstem Unterstrich. Streichung ohne Ersatz.

Ausnahmeregel events-bei-continuous (wegen 6 Gold-Ausnahmen `yun2024:455-460` comparator_events 20.0):

- Ein `*_events`-Wert in continuous-Records darf nur gestrichen werden, wenn zusaetzlich kein Gold-Hinweis auf events in diesem Record-Typ vorliegt und der Wert nicht als dokumentierte Ausnahme markiert ist.
- Minimalvariante: events-bei-continuous grundsaetzlich behalten (nur mean-bei-binary streichen). Dann Dev -? (36 mean-Faelle gesamt, davon Dev-Anteil pruefen), 0 TP-Risiko.
- Volle Variante: events-bei-continuous nur mit Zweitbedingung streichen (z.B. zusaetzlich `events > group_size` oder fehlender Textbeleg). Ohne Zweitbedingung: NO-GO fuer events-Teil.
- `outcome_type` leer/unknown: niemals streichen (Fail-closed).

## 4. Harter TP-Stopp (Regressionstor)

- Abbruchbedingungen: ein einziger entfernter TP auf Dev379 oder disjunkt320, oder FP-Anstieg, oder FN-Anstieg.
- Pflichtmessung: identische Records, Scorer Feld+Arm TOL 1e-6, Dev + disjunkt getrennt, Hauptteil-Basis 261 (Teil6-Basis 268 nur separat nennen).
- Erfolg: TP 1086 Dev + 941 disjunkt erhalten, FP -18 Dev / -26 disjunkt (Minimalvariante entsprechend weniger, aber >0), F1 steigt, deterministisch zweimal identisch.

## 5. Deliverables

- Diff nur im Filtermodul plus Tests, Changelog mit Fall-IDs.
- Vorher/Nachher-Evaluation (Champion vs implementierter Challenger) als JSON.
- Filter-Log aller Streichungen mit Begruendung und Gold-Abgleich.
- Nachweis Original-Hashes unveraendert (V2, Gold, Scorer).

## 6. Abnahme

- GO nur bei 0 TP-Verlust beidseitig, F1-Plus beidseitig, deterministisch, alle Streichungen mit `gold_im_feld=nein`.
- Sonst NO-GO und Revert. Keine Teilfreigabe des events-Teils ohne Zweitbedingung.
