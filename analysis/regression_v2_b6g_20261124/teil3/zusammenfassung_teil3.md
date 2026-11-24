# Teil 3: Upper-Bound-Analyse Resolution und group_size (offline, Dev 379)

## Vorab festgelegte Simulationsregeln (vor Einsicht der Ergebnisse fixiert, danach unverändert)

1. Basis ist die vorhandene `resolution.json`; sie wird nicht geändert, die Simulation rechnet im Analyseskript.
2. Konflikt-Scope: B6-FN-Goldzellen, deren Resolutionszelle Status `conflicting` oder `not_found` mit nicht-leerer Alternativenliste hat.
3. Rang: Position des Goldwerts in der numerisch aufsteigend sortierten Alternativenliste (1-basiert); Kategorien Top-1, Top-2, später.
4. Top-1-Ausgabe: erstes Element der gespeicherten Alternativenliste (gespeichert sortiert, also numerisch kleinstes).
5. R-a: alle Scope-Zellen; R-b: nur Grund `gleichstand_gleicher_evidenz`; R-c: nur Evidenzklasse E1 oder E2.
6. Jede Scope-Zelle erzeugt genau eine Vorhersage: TP bei Match mit Gold, sonst FP.
7. 2a: Modus-Anteil je (Dokument, Arm); gezählt werden (Dok, Arm)-Einheiten mit Anteil mindestens 0,8 sowie Dokumente, in denen das für beide Arme gilt.
8. 2b: je (Dok, Arm): korrekte B6-Werte als TP-Werte; weitere Goldzellen gleichen Dok+Arm mit gleichem Wert zählen als TP-Obergrenze, mit anderem Wert als FP-Risiko.
9. 2c: FP-Muster in Priorität: 1) Wert 0,0; 2) Events statt N; 3) Gesamt-N; 4) andere N im Dokument; 5) sonst.

Hinweis: Die Simulation läuft auf Dev 379 und ist damit kein Generalisierungsnachweis.

Skript: `analysis/regression_v2_b6g_20261124/teil3/teil3_auswertung.py`.

## 1. Konflikte

Scope: 786 B6-FN-Goldzellen mit Alternativen (von 1324 FN).
Datei: `konflikte_scope.csv`. Verteilung: `konflikte_nach_feld_grund.csv`.

Je Feld (n / mit Gold / Top-1 / Top-2 / später):
`intervention_group_size` 226/81/2/39/40, `comparator_group_size` 221/95/11/9/75,
`intervention_mean` 86/13/2/1/10, `comparator_mean` 75/3/0/0/3,
`intervention_standard_deviation` 59/12/2/1/9,
`comparator_standard_deviation` 52/9/1/4/4,
`intervention_events` 37/4/0/1/3, `comparator_events` 30/8/1/4/3.
Je Grund: Gleichstand 628/160/19/56/85, zu-schwach-belegt 158/65/0/3/62.

Simulationsergebnisse (Datei `simulation_top1.csv`, neue Gesamtwerte):
R-a: +19 TP, +767 FP, neu 166/893/1305, F1 0,1312.
R-b: +19 TP, +609 FP, neu 166/735/1305, F1 0,1400.
R-c: +14 TP, +327 FP, neu 161/453/1310, F1 0,1544.
Top-1 je Feld: nur `comparator_group_size` liefert zweistellig (+11 R-a/R-b, +8 R-c);
Mean/SD/Events je Feld höchstens +2, `comparator_mean` und `intervention_events` +0.

## 2. group_size nach Dokument

a) Modus-Anteil: 128 (Dok, Arm)-Einheiten, davon 99 mit Anteil mindestens 0,8;
49 Dokumente erfüllen das für beide Arme. Datei: `groupsize_modus.csv`.
b) Übertragung: 15 Dokumente mit mindestens einem richtigen B6-group_size-Wert;
Obergrenze +14 TP bei +9 FP-Risiko. Datei: `groupsize_uebertragung.csv`.
c) 41 B6-group_size-FP: Muster `sonst` 22, `andere N im Dokument` 15, `Wert 0,0` 4,
`Events statt N` 0, `Gesamt-N statt Gruppen-N` 0. Datei: `groupsize_fp_41.csv`
mit 10 Beispielen (Seed 20261124), z. B. `yun2024:581` B6 0,0 gegen Gold 353,0
und `yun2024:251` B6 393,0/406,0 gegen Gold 388,0/402,0 (andere N im Dokument).

## 3. Nur-B6 (9 Zellen)

Datei: `nur_b6_9.csv`. Jeweils B6 mit E1-Grund
(`evidenz_E1_kopf_1_..._tabelle_1_...`), z. B. `yun2024:346/347` je 22,0,
`yun2024:487/489` je 44,0, `yun2024:638` 15,0, `yun2024:99` 37,0/40,0.
V2-Gründe aus Artefakten: 5-mal V2-Wert abweichend (z. B. 5,0 statt 22,0;
451,0/453,0 statt 37,0/40,0), 4-mal keine V2-Ausgabe im Feld.

## 4. Gesamtbild der Szenarien (Dev 379)

| Szenario | TP | FP | FN | F1 |
|---|---:|---:|---:|---:|
| A Ist B6g | 147 | 126 | 1324 | 0,1686 |
| B +R-a | 166 | 893 | 1305 | 0,1312 |
| C +R-b | 166 | 735 | 1305 | 0,1400 |
| D +R-c | 161 | 453 | 1310 | 0,1544 |
| E +Übertragung group_size | 161 | 135 | 1310 | 0,1822 |
| F beste Kombination | nicht geprüft (Überschneidung R-c/E nicht berechnet) | — | — | — |
| V2 zum Vergleich | 1086 | 261 | 385 | 0,7708 |

## Nicht prüfbar

- Echte Top-1-Auswahl nach Score (gespeichert ist nur die sortierte Alternativenliste).
- Kombination F ohne Überschneidungsrechnung.
- FP-Muster jenseits der vorab fixierten Heuristik.
