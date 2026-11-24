# Teil 10 – 00 Datenintegritaet und Vergleichsgrundlage

Stand: 24.11.2026. Offline, deterministisch, read-only. Kein Modellaufruf, kein Netz.

## Git-Basis

- Erwartet: `92d9816` oder nachvollziehbarer Nachfolger.
- Gemessen: HEAD `89096b6` (Nachfolger von `92d9816`, Inhalt: Uebergabe-Markdown `uebergabe_fuer_ki_agent_20261124.md`).
- Bewertung: zulaessig nach Auftrag (Nachfolger dokumentiert).
- Git-Status: untracked Altdateien vorhanden, keine Aenderung an Produktivcode, Gold oder Predictions durch Teil 10. Nur neue Dateien in `teil10/` werden gestagt.

## Eingaben (Hashes aus `metriken_teil10.json`)

- Records: `public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`
  SHA256 `2359112a4e046d95c367991b01b4e52a4b5d6cc958d744e8ce59061a3d00c59d`, 699 Records.
- V2: `public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl`
  SHA256 `86fa4eb0ce36050aec5ef3713f1a4d440fea5f280ad93fb7e097a5ced5caff6c`, 699 Zeilen.
- B6g: `data/harness_v4/phaseB_b6g_dev379/resolution.json`
  SHA256 `2f5de32bd616ccf5a4b17ac2070dac178dc056980ae3a50d02bb89141130002b`, 379 Runs.
- Scorer: `research_agent/harness_v3/evaluation.py`, TOLERANCE 1e-6, Schluessel Feld+Arm, Formel F1 = 2*TP/(2*TP+FP+FN).

## Vergleichsmenge

- Dev-IDs aus B6-resolution: 379.
- Davon in Records gefunden: 379 (missing_rec 0).
- Davon in V2 gefunden: 379 (missing_v2 0).
- Gemeinsame Menge common_dev: 379 Records.
- Record-IDs eindeutig: dup_records 0, dup_runs 0.
- Records ohne numerische Goldzelle: 5 (Scorer ignoriert dort Vorhersagen als FP, sie zaehlen als `zellen_ohne_gold`).
- Doppelte Zellschluessel je Record: im Scorer durch Greedy-Verbrauch je Record geloest (erste ungenutzte passende Vorhersage). Keine manuelle Doppelzaehlung in Teil 10.
- Fehlende Predictions: keine in common_dev.
- Fehlende Goldzellen separat: E-Klasse 201 Zellen (beide Systeme liefern nichts).

## Goldzellen und Extra-Zellen

- Goldzellen in common_dev: 1471.
- V2-Basis (Scorer): TP 1086, FP 261, FN 385, Precision 0,806236, Recall 0,738273, F1 0,770759.
- B6-Basis (Scorer): TP 147, FP 126, FN 1324, Precision 0,538462, Recall 0,099932, F1 0,168578.
- Reproduktion: identisch zu Hauptteil `metriken.json` (V2 1086/261/385, B6 147/126/1324). Scorer unveraendert verwendet.
- Vorhersagen ohne Goldschluessel (separat, keine TP/FP/FN-Erfingung): V2 83, B6 54. Diese fliessen nur ueber den Scorer als FP ein (ausser auf goldlosen Records), werden in `01_ZELLVERGLEICH.csv` nicht als Goldzeile gefuehrt.

## Disjunkte Mengen

- B6-Predictions existieren nur fuer Dev379. Fuer weitere V2-Saetze (yun699 ohne dev, test186, kandidaten, test76, yun450 aus Teil 5) liegen keine B6-Predictions vor.
- Daher keine Hybridbewertung ausserhalb Dev379. Kein Vergleich unterschiedlicher Record-Mengen. Nicht geprueft bleibt jede Uebertragung auf andere Saetze.

## Gesperrte 57 Records

- Auftrag: 57 gesperrte Records bleiben ausserhalb der Analyse, kein Tuning.
- Befund: Keine explizite 57er-Recordliste in den geprueften Dateien auffindbar (Sets in `stufe0_experiment_config_v1.json`: bereinigt_25, dev40_voll_40, test186_groesse, ueberlappung_*; 57 entspricht der Zahl `keiner`-Zellen auf dem 40er-Slice, nicht einer Recordliste).
- Konsequenz: Staerkere Einhaltung als gefordert — keinerlei Regelentwicklung, kein Tuning, keine Schwellen nach Ergebnissen. Nur deterministisches Zaehlen und Oracle-Obergrenzen auf common_dev. Keine Test-Records verwendet.

## Scorer-Unveraendertheit

- `score_cells` direkt importiert, keine Kopie, keine Toleranzaenderung, keine Matching-Aenderung.
- QS: Identitaetstest (V2 vs V2) und Leer-B6-Test bestehen (siehe `metriken_teil10.json`, qs-Block).

## Abbruchbedingung

- Nicht ausgeloest. Datenbasis eindeutig reproduzierbar. Hybridbewertung zulaessig.
