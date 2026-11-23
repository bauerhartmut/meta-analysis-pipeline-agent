# Phase B — Fehlerkettenanalyse der 958 Goldzellen ohne Schlüsselzuordnung

Stand: 23.11.2026 · Dev-Split: 379 Records, 67 Dokumente, 1 471 Goldzellen.
Kein Modelllauf, kein Netzzugang, keine Änderung an Gold, Matching,
Metrikdefinitionen, Splits, v3 oder Validation/Holdout.
Quelle: `data/harness_v4/phaseA_diagnose_b6g/fehlermatrix.jsonl` (1 471 Zeilen),
`zusammenfassung.json`, `data/harness_v4/phaseB_b6g_dev379/resolution.json`.

## 1. Ergebnis vorab

Von 1 471 Goldzellen haben 958 keinen Kandidaten mit Goldfeld
(`key_candidate is None`, `key_candidates_total == 0`).
Diese 958 zerfallen offline-belegbar in drei Stufen:

| Stufe | Definition | Anzahl |
|---|---|---:|
| Quellenverlust | Goldwert steht laut Diagnose nicht im Dokumenttext, kein Schlüssel | 100 |
| Kandidatenverlust | Goldwert steht im Text, aber kein Kandidat mit Goldwert (`value_candidates_total == 0`) | 39 |
| Bindungsverlust | Goldwert steht im Text, Wertkandidaten vorhanden, aber kein Kandidat trägt das Goldfeld | 819 |
| Summe | | 958 |

Kontrollrechnung: 100 + 39 + 819 = 958.
Gesamtbilanz aller 1 471 Zellen: 147 korrekt, 340 Konflikt mit Goldkandidat,
26 mit Goldkandidat und falschem Wert, 958 ohne Schlüssel.

## 2. Abgrenzung zur Phase-A-Formulierung

Phase A nennt 97 plus 39 als `fehlender_kandidat` (136).
Das ist eine Fehlerklasse, nicht die Stufenzerlegung:

- `fehlender_kandidat` 136 = 97 nicht im Text + 39 im Text ohne Kandidat.
- Quellenverlust in dieser Datei ist weiter gefasst: alle 100 Zellen ohne
  Schlüssel und ohne Textbeleg, also 97 aus `fehlender_kandidat` plus
  2 aus `falsche_statistik` plus 1 aus `unzureichende_bindung`.
- Insgesamt stehen 108 Goldwerte nicht im Text: 100 ohne Schlüssel plus
  8 mit Schlüssel, die als `konflikt` offen bleiben (Rundungs- oder
  Konvertierungsrand, im Text nicht wörtlich gefunden, aber rechnerisch
  als Goldkandidat geführt).

Es wurde nichts umdefiniert; beide Zählungen stehen nebeneinander.

## 3. Fehlerklassen innerhalb der 958

| Fehlerklasse | Anzahl | Davon nicht im Text | Davon im Text |
|---|---:|---:|---:|
| `unzureichende_bindung` | 551 | 1 | 550 |
| `falsche_statistik` | 160 | 2 | 158 |
| `fehlender_kandidat` | 136 | 97 | 39 |
| `falscher_arm` | 111 | 0 | 111 |
| Summe | 958 | 100 | 858 |

Die übrigen Klassen (`konflikt` 340, `falscher_zeitpunkt` 18,
`falscher_wert` 7, `falscher_endpunkt` 1, korrekt 147) haben definitionsgemäß
einen Goldkandidaten und gehören nicht zu den 958.

## 4. Felder innerhalb der 958

| Feld | Ohne Schlüssel |
|---|---:|
| Intervention Gruppengröße | 165 |
| Comparator Mittelwert | 151 |
| Intervention Mittelwert | 146 |
| Comparator Gruppengröße | 135 |
| Comparator Standardabweichung | 124 |
| Intervention Standardabweichung | 116 |
| Intervention Ereignisse | 62 |
| Comparator Ereignisse | 59 |

Zum Vergleich die 819 Bindungsverluste allein (im Text, mit Wertkandidaten):

153, 129, 120, 112, 108, 93, 54, 50 in derselben Feldreihenfolge.
Gruppengrößen stellen 294 der 958, Mittelwerte 297, Streuungen 240,
Ereignisse 121. Der Verlust konzentriert sich nicht auf ein Feld.

## 5. Gründe (`why`) innerhalb der 958

| Begründung laut Diagnose | Anzahl |
|---|---:|
| Kandidat mit Goldwert trägt keine semantische Hypothese | 364 |
| Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden | 157 |
| Goldwert kommt im Dokumenttext nicht vor | 97 |
| Arm Comparator erkannt, keine Hypothese mit Goldstatistik Mean | 51 |
| Arm Intervention erkannt, keine Hypothese mit Goldstatistik Mean | 42 |
| Goldwert im Text, aber von keinem der vier Pfade als Kandidat erzeugt | 39 |
| Statistik Gruppengröße erkannt, kein Kandidat mit Goldarm Intervention | 33 |
| Statistik Gruppengröße erkannt, kein Kandidat mit Goldarm Comparator | 26 |
| Arm Intervention erkannt, keine Hypothese mit Goldstatistik Ereignisse | 25 |
| Statistik Standardabweichung erkannt, kein Kandidat mit Goldarm Comparator | 17 |
| Wert in Tabelle ohne passende Arm-/Statistikbindung | 16 |
| Statistik Mean erkannt, kein Kandidat mit Goldarm Intervention | 16 |
| Wert nur in Prosa/Endpunktpfad ohne passende Bindung | 14 |
| Arm Comparator erkannt, keine Hypothese mit Goldstatistik Ereignisse | 13 |
| Statistik Mean erkannt, kein Kandidat mit Goldarm Comparator | 13 |
| Arm Comparator erkannt, keine Hypothese mit Goldstatistik Standardabweichung | 11 |
| Arm Intervention erkannt, keine Hypothese mit Goldstatistik Gruppengröße | 10 |
| Arm Intervention erkannt, keine Hypothese mit Goldstatistik Standardabweichung | 8 |
| Statistik Standardabweichung erkannt, kein Kandidat mit Goldarm Intervention | 5 |
| Statistik Ereignisse erkannt, kein Kandidat mit Goldarm Comparator | 1 |

Summe 958. Die ersten beiden Zeilen allein erklären 521 der 958 Fälle.

## 6. Kandidatenlage bei den 819 Bindungsverlusten

- Wertkandidaten pro Goldzelle: 1 (199), 2 (179), 3 (127), 4 (81), 5 (57),
  6 (51), 7 und mehr (125). Nur 136 der 958 haben null Wertkandidaten;
  das sind exakt die 39 im Text plus 97 nicht im Text aus `fehlender_kandidat`.
- Erzeugungspfade aller Wertkandidaten in diesen 819 Fällen:
  Prosa 1 525, Tabelle 1 213, Endpunkt 464. Es fehlt also meist nicht an
  Zahlen, sondern an der Feldzuordnung.
- Häufigste Zuordnungsgründe auf Kandidatenebene (Auszug aus den jeweils
  ersten fünf Wertkandidaten je Goldzelle): `statistik_fehlt` 891,
  `arm_fehlt` 425, `mehrere_arten_im_satz` 168, `mehrere_arme_in_hypothesen` 85,
  `mehrere_arme_im_bildunterschrift` 48, `prozent_ist_keine_zielgroesse` 62,
  `p_wert_ist_keine_zielgroesse` 14. Das heißt: Der Kandidat existiert,
  aber Statistik oder Arm bleiben leer oder mehrdeutig.

## 7. Was das für die Kette bedeutet

1. **Quelle (100):** Dachverlust. Ohne Textbeleg kann kein Pfad liefern.
   Gehört zur Recall-Obergrenze, nicht zur Binder-Optimierung.
2. **Kandidat (39):** Echte Lücke der vier Pfade trotz Textbeleg.
   Kleinstes Segment, aber direkt messbar: jede dort geschlossene Lücke
   erzeugt neue Schlüsseltreffer.
3. **Bindung (819):** Größtes Segment. Davon 363 ohne jede Hypothese und
   157 mit erkanntem Wert, Arm und Statistik, aber ohne entschiedene Bindung.
   Dazu 299 mit einseitiger Teilerkennung (nur Arm oder nur Statistik).
   Der Hebel liegt in Kopf-, Zeilen- und Satzbindung, nicht in mehr Kandidaten.

## 8. Empfehlung

Als Nächstes die 819 Bindungsverluste nach genau einer ersten Fehlerursache
je Goldzelle sortieren (V2/V3/B6-Vergleich auf identischen Records),
statt weiter an der Kandidatenmenge zu arbeiten: 819 von 958 scheitern trotz
vorhandener Wertkandidaten an fehlender oder mehrdeutiger Arm-/Statistikbindung.
