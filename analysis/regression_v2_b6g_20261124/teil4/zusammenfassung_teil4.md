# Teil 4: Übereinstimmungs-Analyse V2 gegen B6g (offline, Dev 379)

## Vorab festgelegte Regeln (vor Einsicht der Ergebnisse fixiert, danach unverändert)

1. V2-Grundmenge: alle V2-Vorhersagezellen der 379 Dev-Records (1.354 inkl. 7 Zellen in Records ohne numerisches Gold; Scorer zählt 1.347).
2. B6-Status je (Record, Feld): B6 gibt genau dann „etwas aus", wenn die Resolutionszelle Status `resolved` mit Wert hat. (a) Übereinstimmung: |V2−B6| ≤ 1e-6. (b) Abweichung: beide Werte vorhanden und verschieden. (c) nichts: kein B6-Wert.
3. Gleichheit und TP/FP nach `evaluation.py` (Schlüssel Feld+Arm, Toleranz 1e-6, Greedy-Verbrauch je Record).
4. Kopfangabe ja = B6-Reason enthält „kopf_1", sonst nein.
5. S1: bei (b) gewinnt B6 genau bei E1 mit Kopfangabe, sonst V2. S2: wie S1, nur für group_size. S3: V2-Zellen mit (b) bei E1/Kopf werden gestrichen, nicht ersetzt. Ersetzung je (Record, Feld) als Ganzes.
6. Obergrenze: alle V2-FP in (a)/(b) streichen, TP unverändert (rein rechnerisch).
7. „Gar nicht prüfbar": V2-FP in (c) mit leerer Alternativenliste UND fehlendem `fehlermatrix`-Eintrag oder `value_candidates_total` 0.

Hinweis: Simulation auf Dev 379, kein Generalisierungsnachweis.

Skript: `analysis/regression_v2_b6g_20261124/teil4/teil4_auswertung.py`.

## 1. V2-Zellen nach B6-Status

Datei: `v2_zellen_gruppen.csv` (1.354 Zeilen).
(a) 145 Zellen (138 TP, 7 FP), V2-Precision 0,9517, fast nur group_size (123 der 145).
(b) 77 Zellen (57 TP, 20 FP), V2-Precision 0,7403, alle mit B6-Evidenz E1.
(c) 1.132 Zellen (891 TP, 241 FP), V2-Precision 0,7871.
B6-Evidenz in (a)/(b): E1 mit Kopfangabe 154, E1 ohne 68, E2/E3 0.

## 2. Abweichungen: wer richtig liegt

Datei: `abweichungen_wer_richtig.csv` (77 Zeilen).
V2 richtig 57, B6 richtig 6, keiner 14 (alle mit B6-Evidenz E1).
Nach Feld (V2/B6/keiner): group_size 29/6/6, Mean 16/0/7, SD 8/0/0, Events 4/0/4.
Jeweils E1; keine Abweichung mit E2/E3.

## 3. Schiedsregeln

Datei: `simulation_schiedsregeln.csv` (je Feld).
S1: TP 1077, FP 277, FN 394, F1 0,7625 (V2: 1086/261/385, F1 0,7708).
S2: identisch zu S1 (alle E1/Kopf-Abweichungen liegen in group_size).
S3: TP 1071, FP 259, FN 400, F1 0,7647.
Alle drei Regeln verschlechtern oder neutralisieren: S1 verliert 9 TP netto und
kostet 16 FP, S3 verliert 15 TP bei nur 2 entfernten FP.

## 4. Obergrenze

Alle 27 V2-FP in (a)/(b) streichen: TP 1086, FP 234, FN 385, F1 0,7782
(gegenüber V2-F1 0,7708 ein Plus von 0,0074, rein rechnerisch, keine Regel).

## 5. V2-FP ohne B6-Ausgabe

241 V2-FP in Gruppe (c), davon 55 gar nicht prüfbar (keine Alternativen und
keine Wertkandidaten in `fehlermatrix.jsonl`).

## Nicht prüfbar

- Echte Score-Rangfolge jenseits der gespeicherten Evidenzklasse.
- 7 V2-Zellen in Records ohne numerisches Gold (im Scorer ausgeschlossen, hier mitgezählt).
