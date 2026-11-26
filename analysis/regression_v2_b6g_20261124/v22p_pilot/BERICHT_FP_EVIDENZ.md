# V2-FP-Evidenz-Diagnose auf Dev379 (Experiment 5)

Read-only bis auf das JSON-Artefakt; keine Modellaufrufe, keine Annotationen,
keine Aenderung an Gold, Scorer, Schema, Predictions, Regeln oder
Veto-Mechanismen. Bewertung mit `metriken_20261121.bewerte` (Import),
modus feld_arm, end_to_end, TOLERANZ 1e-6. Selbsttest mit 11 Faellen.
Doppellauf bitidentisch (`422db0e2...9115ef`).

## Basis und Reproduktion

Dev379-IDs aus `data/harness_v4/phaseB_b6g_dev379/resolution.json` („runs“),
Records aus `yun699_volltext_v2.jsonl`, V2 aus
`predictions_nachzug_20261122.jsonl`. Die FP/TP-Mengen wurden nach
bewerte-Logik (Greedy, 1:1, feld_arm, Records ohne bewertbare Goldzelle
ausgenommen) rekonstruiert: **TP 1086, FP 261, FN 385 — exakt die erwartete
Bilanz.** Die untersuchte FP-Menge ist damit identisch mit der offiziellen.

Die timepoint-Regel der Records („primaerer/letzter Zeitpunkt“) wurde bewusst
ignoriert — sie haengt vom Tabelleninhalt ab. Als unabhaengige Targets zaehlen
nur die manuelle Dev-Annotation (43 Records, 4 Test-Records ausgeschlossen)
und ein Zeitpunkt aus dem Outcome-Titel. Ohne Target ist keine Einstufung als
`directly_supported` moeglich.

FP-Typen nach bewerte-Detail: **fp_wert 181** (gleicher Key, falscher Wert),
**fp_fremdschluessel 76** (Key ohne Gold), **fp_dublette 4**.

## Ergebnis: 261 FP

| Klasse | FP | Anteil | TP-Kontrolle (1086) |
| --- | --- | --- | --- |
| `supported_with_context` | 108 | 41,4 % | 487 (44,8 %) |
| `wrong_arm` | 61 | 23,4 % | 197 (18,1 %) |
| `not_comparable` (keine Tabelle) | 46 | 17,6 % | 113 (10,4 %) |
| `wrong_outcome` | 34 | 13,0 % | 172 (15,8 %) |
| `directly_contradicted` | 7 | 2,7 % | 41 (3,8 %) |
| `no_evidence_found` | 5 | 1,9 % | 29 (2,7 %) |
| `ambiguous` | 0 | 0 % | 47 (4,3 %) |
| `directly_supported` | 0 | 0 % | 0 (0 %) |
| `wrong_timepoint` | 0 | 0 % | 0 (0 %) |

248 von 261 FP haben **kein unabhaengiges Target**; die 12 mit
Outcome-Titel-Target sind alle `not_comparable` (keine Tabelle), der einzige
mit manuellem Target ist `no_evidence_found`. Die Zeitdimension ist damit —
wie in Experiment 4 — mit unabhaengigen Mitteln unpruefbar: 0 `supported`,
0 `wrong_timepoint` auf beiden Seiten ist kein Beleg fuer passende
Zeitpunkte, sondern dafuer, dass niemand einen unabhaengigen Zeitpunkt hat,
gegen den man pruefen koennte.

## Veto-Potenzial: negativ

**Weites Veto** (`directly_contradicted` + `wrong_arm` + `wrong_outcome` +
`wrong_timepoint`): 102 FP getroffen, **410 TP verloren**. Auf jede
verhinderte FP kaemen vier verlorene TP.

**Enges Veto** (`directly_contradicted` allein — Wert steht eindeutig beim
Gegen-Arm): 7 FP getroffen, **41 TP verloren**. Auf jede verhinderte FP
kaemen sechs verlorene TP.

Beide hypothetischen Vetos sind damit unbrauchbar. Die TP-Kontrolle zeigt
warum: korrekte V2-Zellen fallen in dieselben Klassen (`wrong_arm` 18 %,
`wrong_outcome` 16 %, `contradicted` 4 %). Die vorhandene Evidence-Engine
kann FP und TP nicht trennen — sie misst die Grenzen der Tabellenbelegbarkeit,
nicht die Korrektheit der Extraktion.

`no_evidence_found` ist kein Veto-Signal: nur 5 FP (1,9 %) gegen 29 TP
(2,7 %). Der Auftragsfall „falscher Zahlenwert, nirgends belegt“ ist auf
beiden Seiten selten. Wie vorgegeben wurde diese Klasse nicht als
Veto-Grund gewertet.

## Beispiele

**Enges Veto ist fragil.** yun2024:267, intervention_mean 17.0 (Gold 17.1,
fp_wert): Der Wert „17 %“ steht unter „Control (n = 109) // Previous history
of serious disease“ — Gegen-Arm belegt, also `directly_contradicted`. Bei
einer Toleranzdifferenz von 0.1 zum Goldwert ist das kein belastbarer
Widerspruch, sondern ein Prozent-Artefakt mit fremdem Arm-Label. Die
TP-Kontrolle enthaelt 41 solcher Faelle bei korrekten Extraktionen.

**Fremdschluessel sind tabellenplausibel.** yun2024:384, intervention_mean
80.0 (kein Gold-Key, fp_fremdschluessel): „80±13“ unter „Uncomplicated n =
179 // Heart rate ...“, dazu Fliesstexttreffer — `supported_with_context`.
Solche Extra-Zellen sehen tabellarisch vernünftig aus, gehoeren aber nicht
zum Gold. Ein Veto auf Belegbarkeit wuerde sie behalten, kein Veto kann sie
erkennen.

**Defekte Outcomes bleiben ausgewiesen.** yun2024:151, intervention_mean
11609.0 (Gold 11897.0, fp_wert): Outcome `n" consonant improvement` ist ein
Parsing-Artefakt wie in Experiment 4 (yun2024:149). Wert nirgends belegt —
`no_evidence_found` ohne Target. Hier scheitert die Messung an der
Datenqualitaet, nicht an der Tabelle.

**TP-Kontrolle als Messlatte.** yun2024:121, intervention_events 17.0
(korrekt, 4 Tabellenfunde, Fliesstexttreffer): `wrong_arm` — der korrekte
Wert steht in der Tabelle, aber ohne belegbaren Armbezug. Dieselbe
Konstellation wie bei 61 FP. Die Messung ist fuer FP und TP gleich streng.

## Entscheidungsvorlage

1. **Wie viele der 261 FP lassen sich durch bereits vorhandene,
   unabhaengige Evidenzpruefungen erkennen?** Diagnostisch fallen 102 in
   Widerspruchs-Klassen, 7 in die engste. **Sicher ablehnen laesst sich
   keine einzige**, weil dieselben Pruefungen 410 bzw. 41 korrekte TP
   faelschlich ablehnen wuerden.
2. **Wie viele der 1086 TP wuerden dieselben Pruefungen faelschlich
   ablehnen?** 410 (weit) bzw. 41 (eng) — in beiden Faellen ein Vielfaches
   des Nutzens.

Nach dem Auftragskriterium (30–50 verhinderte FP bei 0–5 verlorenen TP)
heisst das: **kein konservativer Veto-Modus mit der vorhandenen Engine
erreichbar.** Der Engpass ist derselbe wie in Experiment 4 — fehlende
unabhaengige Targets (248/261) und fehlender Armbezug — nicht die
Veto-Schwelle.

## Fuenf Dimensionen (Zusammenfassung)

1. **Feldtyp:** `wrong_arm` konzentriert sich auf fp_wert (57/61),
   Fremdschluessel sind ueberwiegend `supported_with_context` (54/76) —
   plausible Zusatzwerte ausserhalb des Golds.
2. **Arm:** symmetrisch (Intervention 133, Comparator 133 FP ohne
   not_comparable-Differenz); kein Armvorteil.
3. **Tabelle gegen Fliesstext:** 46 FP ohne Tabelle, 108 nur mit
   Kontextbeleg — die Engine sieht bei FP und TP dasselbe Bild.
4. **Zeitpunkt:** ohne unabhaengiges Target unpruefbar (248/261 ohne Target;
   0 supported, 0 wrong_timepoint beidseits).
5. **Evidenz vs. Korrektheit:** `supported_with_context` dominiert FP (41 %)
   und TP (45 %) gleichermassen — Belegbarkeit trennt nicht nach
   Korrektheit.

## Grenzen

1. Die Fundsuche ist Diagnose, kein Korrektheitsbeweis; ein Fund belegt keine
   semantische Richtigkeit, fehlende Evidenz keine Falschheit.
2. Outcome- und Arm-Beleg sind dokumentierte Messentscheidungen (Wortpruefung
   ab vier Zeichen mit Strenge-Regel; Armname oder passende generische Rolle;
   Klammerinhalte erhalten), keine Pipeline-Regeln.
3. Ohne unabhaengiges Target keine `directly_supported`-Einstufung — das
   drueckt die Zahl per Design, nicht per Zufall.
4. Fliesstextsuche nur im Markdown-Volltext; Werte in Abbildungen oder
   gescannten Tabellen zaehlen als `no_evidence_found` bzw.
   `supported_with_context` ohne Tabellenfund.
5. `directly_contradicted` ist eng definiert (Gegen-Armrolle belegt, eigene
   nicht); Prozent-Artefakte und Duplikate koennen diese Klasse ausloesen
   — siehe yun2024:267 und yun2024:215.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_18_fp_evidenz.py
```

Artefakt: `v22p_18_fp_evidenz.json` (FP mit Fundstellen, TP-Kontrolle ohne
Funddetails), SHA-256 `422db0e2...9115ef` im Doppellauf bitidentisch.
Tests: `pytest public_benchmark/tests -q` → 586 passed.
`scripts/pruefe_report_patch.py` → Exit 0 (wirksam).
