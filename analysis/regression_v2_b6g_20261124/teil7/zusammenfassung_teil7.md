# Teil 7: Fehlende V2-Felder und Zeitpunkt (offline, Dev 379 plus 320 disjunkte Records)

## Vorab festgelegte Regeln (vor Einsicht der Ergebnisse fixiert, danach unverändert)

1. Missing-Menge: V2-FN mit Muster „keine V2-Ausgabe im Feld" aus Teil 5 (Dev 206, disjunkt 183; disjunkt im Skript neu bestimmt).
2. (a) explizit vs. still: Roh-Content enthält Feldnamen UND (null-Wert oder nicht_gefunden/not_found/not reported/missing/nicht berichtet/n/a) → explizit; sonst still.
3. (d) fast alle = mindestens 6 fehlende Felder im selben Record.
4. (2) fehlgeschlagen = Zeile ohne verwertbare Zellen; Mehrfach-Zeilen über Nachzug plus dev40/dev40b/25-Dateien gezählt (letztere als Nicht-V2 markiert).
5. Fundstellenart/Outcome-Typ für Dev aus Teil-5-Tabelle übernommen; disjunkt ohne Zuordnung → „nicht geprüft".

Skript: `analysis/regression_v2_b6g_20261124/teil7/teil7_auswertung.py`.
Hinweis: nur gespeicherte Daten, kein Generalisierungsnachweis.

## 1. Fehlendes Feld (Dev 206, disjunkt 183)

a) Erwähnung im Roh-Content: Dev 206-mal still, 0-mal explizit; disjunkt 183-mal still, 0-mal explizit. V2 lässt fehlende Felder kommentarlos weg. Dateien: `fehlendes_feld_dev379.csv`, `fehlendes_feld_disjunkt320.csv`.
b) Dev nach Feld: group_size 95, Mean 39, SD 42, Events 30; nach Arm: Comparator 104, Intervention 102 (kein Arm-Muster). Disjunkt nach Feld: SD 83, group_size 46, Events 33, Mean 21; nach Arm: Comparator 100, Intervention 83.
c) Dev Fundstelle: Prosa 120, Tabelle 10, Abstract 9, kein Fund 67. Dev Outcome-Typ: stetig 160, binär 46. Disjunkt Outcome-Typ: stetig 153, binär 30; Fundstelle disjunkt nicht geprüft.
d) Fast alle (≥6): Dev 7 Records, disjunkt 1 Record, Maximum jeweils 6 (z. B. Dev `yun2024:209/213/525/556/557` je 6).
e) Beispiele: `beispiele_fehlendes_feld.csv` (je 5 pro Top-3-Muster, Seed 20261124, Roh-Auszug 300 Zeichen).

## 2. Leere Zeilen

Dev 29 Records, disjunkt 22 Records mit Zeile ohne verwertbare Zellen (Dateien `leere_zeilen_dev379.csv`, `leere_zeilen_disjunkt320.csv`). Rohstatus Dev: stop/keine_verwertbaren_zellen 15, length/kein_json 11, Timeout/kein_json 3; disjunkt: 17/3/2. Prompt-Version überall `v2_timepoint_cb`, `max_tokens` 32000.
Mehr als eine Zeile: im V2-Nachzug 0 Records (699 Zeilen/699 IDs, eindeutig); 5 Records (`yun2024:1/130/137/167/168`, alle V2-leer im Nachzug) haben zusätzlich Zeilen in dev40/dev40b/25-Dateien, die aber andere Prompts nutzen (keine V2-Wiederholung). Datei: `mehrfach_zeilen.csv`.

## 3. Zeitpunkt im V2-Prompt (nur gelesen, Datei `public_benchmark/extended_benchmark/run_extended_extraction.py`)

- Fassung: `PROMPT_VERSION = "v2_timepoint"` (Zeile 65); `VERSION_TARGET_FALLBACK = "v6_target_fallback"` (Zeile 73); `_cb` ist nur Cache-Buster (`bestimme_version`, Zeilen 115–152: Fallback+Target → v6, sonst v2).
- Record-Kontext ist in der Eingabe enthalten (`_kopf`, Zeilen 150–160: Intervention/Comparator/Outcome/Outcome type aus `record["context"]`).
- `timepoint.target` wird nur in den v5/v6/v7/v8-Zweigen verwendet (`build_prompt`, Zeilen 275–307); im v2-Standardzweig (sonst-Fall, Zeilen 338–341) steht wörtlich: „Use the values measured at the end of the intervention (post-test), not baseline values and not follow-up values from a later measurement point." Das Schema dort (`v6_percell_timepoint`) kennt kein Zeitfeld pro Zelle — passend dazu sind in allen 1.347 Nachzug-Zellen und allen Zeilen `timepoint`/`target_timepoint` leer.
- `v6_target_fallback` (Zeilen 309–318) dagegen: „Target time point (binding): … Extract each result at exactly this time point … use the closest reported time point instead … and name the time point you used for that cell in its "timepoint" field … Then state … chosen_timepoint and … discarded_timepoints."
- Unterschiede in Stichpunkten: v2 = fester Post-Test ohne Ziel und ohne Zeitfeld, Felder schweigen bei Abweichung; v6 = verbindliches Ziel mit Rückfall auf nächsten berichteten Zeitpunkt, Zeitfeld pro Zelle plus chosen/discarded; v6 unterscheidet Zwischen- und Endpunkte explizit, v2 nur post-test vs. baseline/später.

## Nicht prüfbar

- Ob stille Felder bewusst oder durch Abbruch fehlen (Roh-Content unterscheidet das nicht).
- Fundstellenart disjunkt (keine Teil-5-Zuordnung).
- Ob Mehrfach-Zeilen je denselben V2-Prompt existieren (keine zweite identische V2-Datei).
