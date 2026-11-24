# Teil 5: V2-Generalisierung und Fehlerstruktur (offline, Dev 379 plus disjunkte Mengen)

## Vorab festgelegte Regeln (vor Einsicht der Ergebnisse fixiert, danach unverändert)

1. Scorer wie zuvor (`evaluation.py`, Schlüssel Feld+Arm, Toleranz 1e-6, Greedy je Record).
2. Disjunktheit auf Record-ID-Ebene gegen die 379 Dev-Run-IDs; Gold-Vergleichbarkeit nur über Feld/Arm/Wert (Metadaten ignoriert).
3. Gold-im-Volltext: erste Fundstelle des Goldwerts im Markdown (Wortgrenzen); Fundstellenart: letzte Überschrift mit „abstract" → Abstract, Zeile mit „|" → Tabelle, sonst Prosa.
4. V2-Ausgabe je FN-Zelle: „keine" oder „anderer Wert" (erste V2-Zelle gleichen Felds).
5. Muster-Priorität: Arm vertauscht > Events/Prozent > SE/CI statt SD > Änderungswert statt Endwert > andere N im Dokument > anderer Zeitpunkt > sonst (Definitionen im Skript).
6. FP-Zusatz: „Feld nicht gefragt" = Record hat kein Gold in diesem Feld.
7. Record-Typ aus `context.outcome_type`, sonst „nicht geprüft".

Skript: `analysis/regression_v2_b6g_20261124/teil5/teil5_auswertung.py`.
Hinweis: Alle Fremdmengen-Messungen sind Beobachtungen auf gespeicherten Daten, kein prospektiver Generalisierungsnachweis.

## 1. Disjunktheit und Generalisierung

Datei: `mengen_disjunktheit.csv`. Dev379 (379) gegen: yun699_v2 699 (Overlap 379, disjunkt 320), yun_test186 186 (128/58), yun_kandidaten 262 (168/94), yun_test76_ziel 76 (40/36), yun_test76_ohne 76 (40/36), yun_dev43 43 (20/23), yun450 450 (245/205). Rest 699 minus Vereinigung: 57 Records (davon 0 in Dev379, d. h. vollständig disjunkt).
Gold-Vergleichbarkeit (`gold_vergleichbarkeit.csv`): yun699_volltext vs. v2 identisch 699/699; alle anderen Dateien weichen in Metadaten ab (unit vs. raw/timepoint), Feld/Arm/Wert wurde für die Messung direkt aus der jeweiligen Datei genommen.
Zielzeitpunkt-Hinweis: `yun_test76_ziel` führt pro Record `timepoint.target` (z. B. baseline mit Regel-Begründung), die Goldzellen tragen aber keinen Zeitpunkt; der Scorer berücksichtigt ihn nicht. Vergleichbarkeit daher nur für Feld+Wert gegeben, nicht für Zeitpunkt-Treue.

V2 auf disjunkten Mengen (Datei `v2_disjunkt_mengen.csv`, je Feld `v2_disjunkt_felder.csv`, V2-Abdeckung überall 100 Prozent):
yun699-minus-dev (320): 941/286/361, F1 0,7442.
test186-minus-dev (58): 158/41/62, F1 0,7542.
kandidaten-minus-dev (94): 243/79/97, F1 0,7341.
test76-minus-dev (36): 87/36/33, F1 0,7160.
yun_dev43-minus-dev (23): 90/6/24, F1 0,8571 (kleines n).
yun450-minus-dev (205): 458/197/243, F1 0,6755 (ältere Datei, schwächer).
Dev379 zum Vergleich: F1 0,7708. V2 liegt auf allen Volltext-Mengen bei 0,72–0,76.

## 2. V2-FN (385)

Datei: `v2_fn_385.csv`. Gold im Volltext: 289 ja, 96 nein.
Fundstellenart: Prosa 210, Tabelle 66, Abstract 13, keine Fundstelle 96.
Muster: keine V2-Ausgabe im Feld 206, anderer Zeitpunkt 81, sonst 41, Änderungswert statt Endwert 40, Arm vertauscht 11, andere N im Dokument 6, Events/Prozent 0, SE/CI statt SD 0.
Je Feld konzentriert: group_size-FN sind 95-mal „keine Ausgabe", Mean-FN 44-mal „keine Ausgabe" oder „anderer Zeitpunkt".

## 3. V2-FP (261)

Datei: `v2_fp_261.csv`. Muster: sonst (Gold im Feld mit anderem Wert) 173, Feld nicht gefragt 76, Arm vertauscht 12.
Je Feld: Mean 106, group_size 85, SD 40, Events 30 FP; davon „Feld nicht gefragt" vor allem bei Mean (49) und group_size (18).

## 4. Konzentration

Top-11-Dokumente nach Gold (144 bis 36 Goldzellen): FN-Anteil 133/385, FP-Anteil 97/261.
Record-Typ: FN continuous 300, binary 85; FP continuous 210, binary 51 (Rest „nicht geprüft": 0).

## 5. Beispiele

Datei: `beispiele_muster.csv` (je 5 pro Top-3-Muster, Seed 20261124, 300-Zeichen-Auszug).

## Nicht prüfbar

- Ob „anderer Zeitpunkt"/„Änderungswert"-Treffer tatsächlich die vom Gold gemeinte Stelle meinen (nur Positionsvergleich, keine Annotation).
- 96 FN ohne Gold-Fundstelle (Wert steht nicht im Markdown).
- yun450-Abweichung nach unten (ältere Datei, Ursache nicht geprüft).
