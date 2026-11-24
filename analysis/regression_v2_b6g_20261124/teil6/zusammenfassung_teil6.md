# Teil 6: V2-Verbesserungspotenziale (offline, Dev 379 plus 320 disjunkte Records)

## Vorab festgelegte Regeln (vor Einsicht der Ergebnisse fixiert, danach unverändert)

1. Outcome-Regel aus der Aufgabendefinition (nicht getunt): binär → {group_size, events} je Arm; stetig → {group_size, mean, standard_deviation} je Arm.
2. Simulation: V2-Zellen mit regelwidrigem Feld werden gestrichen (kein Ersatz), danach Neu-Matching nach `evaluation.py`.
3. Fehlende Ausgaben: (i) keine V2-Zeile, (ii) Zeile ohne Zellen, (iii) Zeile mit Zellen, aber Feld fehlt.
4. Tolerante Suche zusätzlich: Tausendertrennung, führende Nullen, Dezimaltrennzeichen, Ganzzahlform (45.0↔45), Unicode-Minus, Prozent-als-Anteil.
5. Tabellen-Nachprüfung: „|" → Tabelle; sonst Tab oder ≥3 Zahlenspalten → tab-getrennt; sonst Prosa.

Skript: `analysis/regression_v2_b6g_20261124/teil6/teil6_auswertung.py`.
Hinweis: Simulationen auf gespeicherten Daten, kein Generalisierungsnachweis.

## 1. Outcome-Typ-Filter

a) Gold-Verletzungen in allen 699 Records: 6 von 2.773 Goldzellen (alle `comparator_events` 20,0 in stetigen Records `yun2024:455–460`, ein Dokument). Die Regel gilt bis auf diese 6 Ausnahmen. Datei: `gold_regelverletzungen.csv`.
b) Simulation (Datei `simulation_outcome_filter.csv`): Dev379 entfernt 0 TP und 18 Scorer-FP (20 gestrichene Zellen, davon 2 in Records ohne numerisches Gold), neu 1086/243/385, F1 0,7757 (von 0,7708). Disjunkt320 entfernt 0 TP und 26 FP, neu 941/260/361, F1 0,7519 (von 0,7442). Der Filter kostet nirgends einen Treffer.
c) Von 76 „Feld nicht gefragt"-FP erfasst die Regel 18 (keiner davon group_size); 58 bleiben übrig. Datei: `fp_feldfrage_regel.csv`.

## 2. Fehlende V2-Ausgaben (206 FN)

Klassen: (i) keine Zeile 0 FN, (ii) Zeile ohne Zellen 94 FN in 28 Records, (iii) Feld fehlt 112 FN in 59 Records. Datei: `fehlende_v2_klassifikation.csv`.
Rohfelder (i)/(ii): length/kein_json 56, stop/keine_verwertbaren_zellen 28, Timeout/kein_json 10.
Disjunkt320: 361 FN, davon 183 fehlend (ii 22, iii 161, i 0) — dasselbe Muster ohne (i).

## 3. Zeitpunkt (121 FN)

Alle 121 Records führen `timepoint.target` (meist Regeltext, kein konkreter Zeitpunkt). V2 gibt in 0 von 121 Fällen einen Zeitpunkt aus (kein `timepoint`-Feld befüllt). Übereinstimmung daher 0. Datei: `zeitpunkt_121.csv`.

## 4. Gold im Volltext

Tolerant neu gefunden: 19 von 96. Datei: `tolerante_suche_96.csv`.
Prosa-Nachprüfung: 0 von 210 Prosa-Fundstellen sind tab-getrennt ohne „|".

## Nicht prüfbar

- Ob die 18/26 entfernten FP tatsächlich alle regelwidrig im Sinne des Golds sind (nur Feldregel, kein Inhaltsvergleich).
- Timeout-Ursachen (10 Fälle) und length-Abbrüche (56 Fälle) im Modelllauf.
- 77 weiterhin nicht im Volltext gefundene Goldwerte.
