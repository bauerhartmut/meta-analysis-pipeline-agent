# Harness v4 — Projektstand und Ergebnisse

Stand: 23.11.2026 · HEAD: `db69784` · Dev-Split: 379 Records, 67 Dokumente, 1 471 Goldzellen.

Dieser Stand dokumentiert den aktuellen Entwicklungs- und Messzustand von Harness v4.
Es gab keinen Modellaufruf und keinen Netzzugang. Goldwerte, Matchingregeln,
Metrikdefinitionen, Splits, v3 sowie Validation und Holdout blieben unverändert.

## 1. Ergebnis im Überblick

Aktiver Stand ist B6 mit n/N-Armquelle aus Caption oder Kopfzeile.

| Größe | Wert |
|---|---:|
| Key-Recall | 0,3487 (513/1 471) |
| Key-Recall inklusive mehrdeutiger Treffer | 0,5262 (774/1 471) |
| Kandidaten-Precision | 0,4409 (1 059/2 402) |
| Zell-Recall | 0,0999 (147/1 471) |
| Zell-Precision | 0,5385 (147/273) |
| Korrekte Zellen | 147 |
| Goldtreffer ohne Entscheidung | 340 |
| Goldtreffer mit falschem Wert | 26 |
| Goldzellen ohne Schlüsselzuordnung | 958 |
| Zeilenbindung | 0,6474 (112/173) |
| Erzeugte Kandidaten | 205 831 |

Quellen: `data/harness_v4/phaseB_b6g_dev379/evidence.json`,
`data/harness_v4/phaseB_b6g_dev379/resolution.json`,
`data/harness_v4/phaseA_diagnose_b6g/zusammenfassung.json`.

## 2. Entwicklungslinie von Phase A bis B6

| Schritt | Key-Recall | Kandidaten-Precision | Zell-Recall | Zell-Precision |
|---|---:|---:|---:|---:|
| Ausgang, Phase A | 0,3460 (509) | 0,4854 | 0,0931 (137) | 0,4613 |
| B1: Zeilen- und Segment-IDs | 0,3460 (509) | 0,4854 | 0,0931 (137) | 0,4613 |
| B2: Endpunkt lokal aus Zeile, Caption und Kopfpfad | 0,3460 (509) | 0,4854 | 0,0931 (137) | 0,5093 |
| B3: Arm-Aliase aus Record-Kontext | 0,3467 (510) | 0,4623 | 0,0986 (145) | 0,5216 |
| B3b: Aliasse nur bei kurzer, benennender Beschriftung | 0,3467 (510) | 0,4623 | 0,0986 (145) | 0,5273 |
| B4: Zeitpunktarten Baseline, Follow-up und Change | 0,3467 (510) | 0,4623 | 0,0986 (145) | 0,5273 |
| B5: Ereignisformate, nur bei binärem Endpunkt | 0,3521 (518) | 0,4406 | 0,0999 (147) | 0,5385 |
| B5b: Prosa-Gruppengröße nur an der Zahl selbst | 0,3481 (512) | 0,4407 | 0,0999 (147) | 0,5385 |
| B6: n/N-Arm aus Caption oder Kopfzeile | 0,3487 (513) | 0,4409 | 0,0999 (147) | 0,5385 |

Detailgeschichte: `docs/harness_v4/PHASE_B_ZEILENBINDUNG.md`.

## 3. Fehlerbild im aktiven Stand

| Fehlerklasse | Goldzellen | Bedeutung |
|---|---:|---|
| `unzureichende_bindung` | 551 | Wert vorhanden, aber kein Kandidat mit Goldfeld |
| `konflikt` | 340 | Goldkandidat vorhanden, Feld blieb offen |
| `falsche_statistik` | 160 | Statistikart verwechselt |
| `fehlender_kandidat` | 136 | Goldwert in keinem Kandidaten enthalten |
| `falscher_arm` | 111 | Wert dem falschen Arm zugeordnet |
| `falscher_zeitpunkt` | 18 | Wert dem falschen Zeitpunkt zugeordnet |
| `falscher_wert` | 7 | Anderer Zahlenwert gewählt |
| `falscher_endpunkt` | 1 | Wert ohne oder mit falschem Endpunktbezug gewählt |

Zusatzbefund: 97 Goldwerte stehen nicht im Text, 39 weitere stehen im Text,
werden aber nicht als Kandidat erzeugt.

## 4. Ergebnisse nach Feld

| Feld | Gold | Korrekt | Entschieden |
|---|---:|---:|---:|
| Intervention Gruppengröße | 364 | 58 | 76 |
| Comparator Gruppengröße | 364 | 74 | 91 |
| Intervention Mittelwert | 163 | 3 | 12 |
| Comparator Mittelwert | 164 | 4 | 15 |
| Intervention Standardabweichung | 137 | 3 | 7 |
| Comparator Standardabweichung | 137 | 3 | 8 |
| Intervention Ereignisse | 71 | 1 | 7 |
| Comparator Ereignisse | 71 | 1 | 3 |

Quelle: `data/harness_v4/phaseB_b6g_dev379/resolution.json`.

## 5. Fehlerketten der 958 Zellen ohne Schlüssel

Von 1 471 Goldzellen haben 958 keinen entschiedenen Kandidaten mit Goldfeld.
Sie zerfallen offline belegbar in drei Stufen:

| Stufe | Definition | Anzahl |
|---|---|---:|
| Quellenverlust | Goldwert steht nicht im Dokumenttext | 100 |
| Kandidatenverlust | Goldwert steht im Text, kein Kandidat mit Goldwert | 39 |
| Bindungsverlust | Wertkandidaten vorhanden, keiner trägt das Goldfeld | 819 |
| **Summe** | | **958** |

Die 819 Bindungsverluste tragen je Goldzelle genau eine erste Ursache in
Kettenreihenfolge (Wert → Statistik/Arm → gemeinsame Hypothese →
Bindungsentscheidung):

| Erste Ursache | Zellen | Anteil |
|---|---:|---:|
| `semantik_ohne_hypothese` | 363 | 44,32 % |
| `goldstatistik_nicht_erkannt` | 158 | 19,29 % |
| `goldarm_nicht_erkannt` | 111 | 13,55 % |
| `feld_anders_gebunden` | 52 | 6,35 % |
| `bindung_mehrdeutig_statistik` | 47 | 5,74 % |
| `bindung_mehrdeutig_arm` | 39 | 4,76 % |
| `hypothese_ohne_goldbezug` | 30 | 3,66 % |
| `arm_statistik_getrennt` | 19 | 2,32 % |

Kontrollen: Summe 819; Zellmenge identisch mit der Fehlermatrix; die
Sortierung verfeinert die Fehlerklassen der 819 (`unzureichende_bindung` 550,
`falsche_statistik` 158, `falscher_arm` 111), die drei Zellen ohne Textbeleg
fehlen dort. Muster: 157 von 158 fehlenden Statistiken stehen in Prosa oder
gemischt, 94 von 111 fehlenden Armen ebenso; nur 138 Zellen erreichen
überhaupt die Bindungsentscheidung.

Quellen: `FEHLERKETTENANALYSE.md`, `ERSTURSACHE_UND_SYSTEMVERGLEICH.md`,
`data/harness_v4/phaseB_erstursache_vergleich/`.

## 6. Systemvergleich V2, V3 und B6 auf identischen Records

Schnittmenge: 40 Dev-Records (alle `yun2024`), für die V2-Vorhersage,
V3-Antwort und B6-Zellen vorliegen; 132 Goldzellen. Alle drei Systeme mit
derselben Zellregel (Feld inklusive Arm plus Wert, Toleranz 1e-6):

| System | TP | FP | FN | Precision | Recall | F1 | Zellen |
|---|---:|---:|---:|---:|---:|---:|---:|
| V2 (699-Nachzug) | 75 | 33 | 57 | 0,6944 | 0,5682 | 0,6250 | 108 |
| V3 (dev40b, alle Prüfungen) | 55 | 3 | 77 | 0,9483 | 0,4167 | 0,5789 | 58 |
| B6 (v4) | 10 | 6 | 122 | 0,6250 | 0,0758 | 0,1351 | 16 |

V2 und V3 reproduzieren die dokumentierte Dev-40-Bilanz exakt. Alle 10
B6-Treffer hat auch V2; 20 Zellen trifft nur V2, 2 nur V3, keine Zelle nur B6.
Im Set liegen 72 der 819 Bindungsverluste; in der Gruppe
`semantik_ohne_hypothese` treffen V2 und V3 je 18 von 29 Zellen.

## 7. Wichtige belegte Entscheidungen

- Arm-Aliase stammen nur aus Kopf oder Zeile, nur bei kurzen benennenden
  Beschriftungen und höchstens ein Alias-Arm; der Alias schlägt das Lexikon.
- Zeitpunktarten werden nur ausgewiesen. Eine Follow-up-Präferenz und ein
  pauschaler Zeitpunkt-Konflikt wurden verworfen.
- `n/N` wird als Zähler mit Nenner und Rechenweg geführt, Prozentwerte werden
  typisiert und niemals als Zähler verwendet.
- Ereignisse werden nur bei binärem Endpunkt gelöst. Ohne diese Grenze fiel die
  Zell-Precision auf 0,4565.
- Prosa-Gruppengrößen zählen nur, wenn die Zahl selbst als solche dasteht,
  etwa `n=456` oder `456 participants`.
- Eine reine Vorwärtsregel für Satz- und Arm-Paarung wurde gemessen und
  verworfen: Sie senkte die Konflikte, drückte den Key-Recall aber auf 0,2828
  und verletzte damit die Leitplanke von 0,3460.

## 8. Tests, Artefakte und Reproduktion

- Tests: 205 bestanden für Harness v4 und v3.
- Wichtige Berichte: `V4_ENTWICKLUNGSBERICHT.md`, `PHASE_A_DIAGNOSE.md`,
  `PHASE_B_ZEILENBINDUNG.md`, `PHASE_A_BESTANDSAUFNAHME.md`,
  `FEHLERKETTENANALYSE.md`, `ERSTURSACHE_UND_SYSTEMVERGLEICH.md`.
- Wichtige Messartefakte: `data/harness_v4/phaseB_b6g_dev379`,
  `data/harness_v4/phaseA_diagnose_b6g`,
  `data/harness_v4/phaseB_erstursache_vergleich`.
- Reproduktion auf Dev 379:

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli evidence \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseB_b6g_dev379

PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli resolve \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseB_b6g_dev379
```

## 9. Offene Punkte

- Das Ziel von 0,20 Zell-Recall ist mit 0,0999 nicht erreicht.
- 340 Konflikte und 819 Bindungsverluste bleiben offen; 363 davon scheitern
  bereits an fehlender Semantik, bevor die Bindung beginnt.
- Ereignisse sind mit 2 von 142 korrekten Zellen weiterhin schwach.
- Zeitpunktkodierte Spalten wie `SD48W` oder `SD24W` bleiben offen, weil die
  Dauer dort kein Lexikon-Arm ist.
- V2- und V3-Läufe existieren nur für 40 Dev-Records, nicht für Dev 379; der
  Systemvergleich ist deshalb eine Stichprobe, keine Dev-Messung.
- Das Repository ist divergiert: `origin/master` enthält `83fbfe1`, der lokal
  nicht in der Historie liegt (lokal 876 Commits voraus). Ein Push wäre
  non-fast-forward und wurde nicht ausgeführt; Force-Push ist ausgeschlossen.
- Kernbausteine, v3, Gold, Matching, Splits und Metriken blieben unangetastet.
