# Teil 8: Leere V2-Zeilen und V2-gegen-V6 (offline, Dev 379 plus test186-Lauf)

## Vorab festgelegte Regeln (vor Einsicht der Ergebnisse fixiert, danach unverändert)

1. Leere Zeile = `predicted.cells` und `rows` leer. Klassen: (A) gültiges JSON mit Zellen unter anderem Schlüssel/Format; (B) gültiges JSON ohne verwertbare Zellen; (C) kein JSON; (D) sonst.
2. Toleranter Parser nur im Analyseskript: `json.loads`, sonst Regex-Suche nach {"field":..,"value":..}-Objekten im Content.
3. V2/V6-Vergleich auf Schnittmenge der Records mit Zellen in beiden Läufen (125 Records), Gold aus `records/yun_test186.jsonl` für beide (Feld/Arm/Wert-identisch zu yun699_v2, nur Metadaten abweichend; im Skript geprüft).

Skript: `analysis/regression_v2_b6g_20261124/teil8/teil8_auswertung.py`.
Hinweis: nur gespeicherte Daten, kein Generalisierungsnachweis.

## 1. Leere Zeilen stop/keine_verwertbaren_zellen (Dev 15, disjunkt 17 Records)

a) Alle 32 Roh-Contents lauten exakt `{"cells": []}` (Länge 13): gültiges JSON, Top-Level-Schlüssel nur `cells`, 0 Zellen mit Wert null, 0 Zellen ohne value, keine Zellen unter anderen Schlüsseln. Datei: `leere_stop_analyse.csv`.
b) Klassen: (B) 32 Records mit 36 Goldzellen (Dev 15 Records/28 Goldzellen, disjunkt 17/8); (A), (C), (D) je 0.
c) Simulation toleranter Parser: 0 zusätzliche Zellen, TP/FP/FN und F1 unverändert (Dev 1086/268/385 F1 0,7689 inkl. 7 Zellen ohne Gold; disjunkt 941/286/361 F1 0,7442). Datei: `simulation_toleranter_parser.csv`. Es gibt nichts zu parsen — das Modell hat bewusst leer geliefert.
d) Beispiele: `beispiele_leerklassen.csv` (5-mal Klasse B, Seed 20261124; andere Klassen leer).

## 2. V2 gegen V6 (Datei: `lauf_steckbriefe.csv`, `v2_v6_schnittmenge.csv`, `v2_v6_felder.csv`)

a) V2-Nachzug: 699 Zeilen, Modell `gwdg/glm-5.3`, Prompt `v2_timepoint_cb`, max_tokens 32000, Temperatur 0,0. V6-Lauf `runs/yun_test186_v6_20261115/predictions.jsonl`: 186 Zeilen, Modell `gwdg/glm-5.3`, Prompt `v6_target_fallback`, max_tokens/Temperatur nicht gespeichert (nicht geprüft). Anteil ohne verwertbare Zellen: V6 55/186 (50-mal kein_json/length, 5-mal keine_verwertbaren/stop).
b) Schnittmenge mit Zellen in beiden: 125 Records. Gleicher Scorer, Gold aus test186: V2 335/70/58, F1 0,8396; V6 338/153/55, F1 0,7647. V6 holt 3 TP mehr, kostet 83 FP. Je Feld siehe `v2_v6_felder.csv`.
c) Von 121 V2-Zeit-FN liegen 10 in der Schnittmenge; V6 trifft 0 davon. Auf der Schnittmenge verliert V6 13 V2-TP und gewinnt 16 eigene (Datei `zeit_fn_v6.csv`).
d) Modell identisch (`gwdg/glm-5.3` beiderseits), Prompts verschieden (`v2_timepoint_cb` vs. `v6_target_fallback`); V6-Temperatur nicht gespeichert, sodass Promptwirkung und Zufall nicht zu trennen sind.

## Nicht prüfbar

- Warum das Modell leer liefert (kein Grund im Content).
- V6-Temperatur und V6-max_tokens (nicht in der Datei).
- V6 auf Dev 379 (kein V6-Lauf auf diesen Records gespeichert).
