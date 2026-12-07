# Yun-699 — vollständige Auswertung (V2-Volltextlauf)

**Ersatzmessung** (nicht der 88er-Prompt). Grundlage: `glm_volltext699_v2_20261121` (v2_timepoint_cb, 32k, 699 Records, Modell `glm`, 21.11.2026). 657 bewertbare Records; 42 ausgeschlossen (31 ohne Gold, 11 ohne eine einzige belegte Goldzahl, 0 ohne Text). 2749 Goldzellen, davon 2513 exakt im Text belegt.

**Warum dieser Lauf?** Der 88er-Prompt (`69`) ist auf 645 Records vorbereitet und vorregistriert, aber das Gateway drosselt ihn: **alle 71** Anfragen des gestoppten Laufs ergaben 43× HTTP 429 und 28 Antworten in knapp 13 Minuten (≈ 2,2/Minute; Restlaufzeit 4,7–13,7 h). Nach 28 von 645 Antworten wurde er gestoppt und wird nicht automatisch fortgesetzt; ein Resume ist mit `69_yun699_lauf.py --workers 1` möglich, sobald die Quote es zulässt. Die vollständige 699er-Messung kommt deshalb aus dem eingefrorenen V2-Volltextlauf: derselbe Zellvergleich auf demselben Gold, dieselbe Feld-/Arm-Struktur — aber V2-Prompt, nicht der 88er-Prompt.

**Abgrenzung:** kein Evidenz-Gatekeeper (V2-Antworten tragen keine Zitate); 36 Records aus 7 von 120 Dokumenten enthalten `[Table`-Marker, aber keine geprüften Tabellenstrukturen wie im 88er-Lauf. Die F1-Zahl ist nicht mit dem 88er-Lauf vergleichbar.

## 1. Die Menge

- Records im Lauf: 699, bewertbar: 657, ausgeschlossen: 42
- Ohne verwertbare Antwort (fehlgeschlagen, keine Zellen): **18** Records mit 78 Goldzellen; sie zählen als FN (`kein_aufruf`).
- 43 Goldzellen sind `keine_zellen`: 27 aus Antworten ohne jede Zelle (gültig leer, kein Ausfall), 16 aus Antworten, deren Zellen der Ziel-Feld-Filter entfernt hat.

## 2. Gesamtmetriken

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Gesamt** | 657 | 2017 | 360 | 732 | 0.8485 | 0.7337 | 0.7870 |
| davon binary | 172 | 500 | 68 | 140 | 0.8803 | 0.7812 | 0.8278 |
| davon continuous | 485 | 1517 | 292 | 592 | 0.8386 | 0.7193 | 0.7744 |

Modell-Recall ohne nicht belegbare Goldzellen (154) und ohne technische Ausfälle (78): **0.8014** (2017 von 2517).

### Je Feld

| Feld | Gold | Treffer | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `comparator_events` | 156 | 97 | 0.7951 | 0.6218 |
| `comparator_group_size` | 635 | 516 | 0.9133 | 0.8126 |
| `comparator_mean` | 308 | 213 | 0.7662 | 0.6916 |
| `comparator_standard_deviation` | 275 | 167 | 0.7952 | 0.6073 |
| `intervention_events` | 150 | 101 | 0.8211 | 0.6733 |
| `intervention_group_size` | 635 | 517 | 0.8991 | 0.8142 |
| `intervention_mean` | 314 | 228 | 0.7972 | 0.7261 |
| `intervention_standard_deviation` | 276 | 178 | 0.8165 | 0.6449 |

## 3. Arm-Zuordnung

| Arm | Gold | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| intervention | 1375 | 1024 | 178 | 351 | 0.8519 | 0.7447 | 0.7947 |
| comparator | 1374 | 993 | 182 | 381 | 0.8451 | 0.7227 | 0.7791 |

- Zellvertauschungen: **37** (davon 28 in 14 Paarvertauschungen, 9 einseitig)

## 4. Was die Fehler bedeuten

**360 FP** und **732 FN** (Goldzellen); davon 500 Modell-FN, 154 Goldzellen ohne Textbeleg und 78 Zellen ohne Antwort.

### 4.1 FP-Klassen

| Klasse | Anzahl | Bedeutung |
| --- | ---: | --- |
| `wert_im_text` | 328 | Zahl steht im Text, ist aber nicht der Goldwert (Hypothese: Kontext- oder Zeitpunktverwechslung) |
| `rundung_oder_format` | 21 | Rundung, Format oder Ziffernvertauschung (Scorer-Klasse) |
| `vorzeichen_abweichend` | 3 | Vorzeichen verloren oder erfunden |
| `wert_nicht_im_text` | 8 | Zahl steht nicht im Text (halluziniert oder aus anderer Quelle) |

- **12 ×100-/÷100-Skalenfehler** (z. B. 82 statt 0,82) unter den FP.
- 15 Gruppengrößen-FP treffen die Gruppengröße des anderen Arms; das ist eine Armvertauschung und steckt bereits in den 37 Zellvertauschungen, keine eigene Fehlerart.
- **14 Paarvertauschungen**: beide Arme eines Feldes sind vertauscht; das ist ein Zuordnungsfehler, kein Zahlendreher.

### 4.2 FN-Klassen

| Klasse | Anzahl | Bedeutung |
| --- | ---: | --- |
| `wert_im_text` | 285 | Goldwert steht im Text, das Modell nannte einen anderen Wert |
| `nicht_zelle` | 145 | Goldwert steht im Text, wurde aber gar nicht als Zelle erfasst (Hypothese: Tabellen/Fußnoten; nicht je Fall geprüft) |
| `gold_nicht_belegt` | 154 | Goldwert steht nicht im Text; mit dieser Quelle nicht lösbar (aus dem Modell-Recall herausgerechnet) |
| `kein_aufruf` | 78 | technischer Ausfall, keine Antwort |
| `keine_zellen` | 43 | 27 leer, 16 nach Zielfeld-Filter leer |
| `rundung_oder_format` | 19 | Zahl gerundet, anders formatiert oder Ziffern vertauscht (Scorer-Klasse) |
| `wert_nicht_im_text` | 8 | Zahl steht nicht im Text |

Damit sind von 732 FN nur **500** echte Extraktionsfehler; 154 Modell-FN sind im Text nicht belegt. Insgesamt stehen 236 Goldzellen ohne wörtlichen Beleg da — darunter 66 richtige (abgeleitete) und 16 in technischen Ausfällen.

### 4.3 Belegt ist nicht richtig

236 der 2749 Goldzellen stehen nicht wörtlich im Text. Davon sind 66 trotzdem richtig (abgeleitete Werte wie 0 oder Summen), 154 sind FN ohne Beleg und 16 liegen in technischen Ausfällen. Die Belegquote allein ist deshalb kein Maß für Richtigkeit.

## 5. Beispiele (vollständige Listen in der JSON)

### 5.1 FP nach Klasse

| Record | Feld | Arm | Modellwert | Gold (nächster) | Klasse |
| --- | --- | --- | ---: | ---: | --- |
| `yun2024:10` | `comparator_events` | comparator | 25 | 5.0 | `wert_im_text` |
| `yun2024:12` | `intervention_standard_deviation` | intervention | 12.34 | 23.34 | `wert_im_text` |
| `yun2024:14` | `comparator_events` | comparator | 53 | 54.0 | `wert_im_text` |
| `yun2024:110` | `intervention_group_size` | intervention | 456 | 459.0 | `rundung_oder_format` |
| `yun2024:111` | `intervention_group_size` | intervention | 459 | 456.0 | `rundung_oder_format` |
| `yun2024:112` | `intervention_group_size` | intervention | 459 | 456.0 | `rundung_oder_format` |
| `yun2024:3` | `comparator_mean` | comparator | -7 | -0.7 | `vorzeichen_abweichend` |
| `yun2024:193` | `intervention_mean` | intervention | -0.24 | -0.59 | `vorzeichen_abweichend` |
| `yun2024:193` | `comparator_mean` | comparator | -0.38 | -0.63 | `vorzeichen_abweichend` |
| `yun2024:664` | `intervention_mean` | intervention | 15.2 | 101.9 | `wert_nicht_im_text` |
| `yun2024:664` | `intervention_standard_deviation` | intervention | 19.2 | 35.1 | `wert_nicht_im_text` |
| `yun2024:666` | `intervention_mean` | intervention | 21.8 | 206.9 | `wert_nicht_im_text` |

### 5.2 FN nach Klasse

| Record | Feld | Arm | Goldwert | Modellwert | Klasse |
| --- | --- | --- | ---: | ---: | --- |
| `yun2024:10` | `comparator_events` | comparator | 5 | 25.0 | `wert_im_text` |
| `yun2024:14` | `comparator_events` | comparator | 54 | 53.0 | `wert_im_text` |
| `yun2024:22` | `intervention_mean` | intervention | 48.13 | 44.33 | `wert_im_text` |
| `yun2024:30` | `intervention_standard_deviation` | intervention | 9.5 | — | `nicht_zelle` |
| `yun2024:30` | `comparator_standard_deviation` | comparator | 7.4 | — | `nicht_zelle` |
| `yun2024:31` | `intervention_standard_deviation` | intervention | 8.9 | — | `nicht_zelle` |
| `yun2024:3` | `comparator_mean` | comparator | -0.7 | -7.0 | `gold_nicht_belegt` |
| `yun2024:6` | `intervention_standard_deviation` | intervention | 1.37 | — | `gold_nicht_belegt` |
| `yun2024:6` | `comparator_standard_deviation` | comparator | 0.32 | — | `gold_nicht_belegt` |
| `yun2024:63` | `intervention_group_size` | intervention | 23 | — | `kein_aufruf` |
| `yun2024:63` | `intervention_events` | intervention | 23 | — | `kein_aufruf` |
| `yun2024:63` | `comparator_group_size` | comparator | 19 | — | `kein_aufruf` |
| `yun2024:137` | `comparator_group_size` | comparator | 89 | — | `keine_zellen` |
| `yun2024:216` | `intervention_group_size` | intervention | 8 | — | `keine_zellen` |
| `yun2024:216` | `comparator_group_size` | comparator | 8 | — | `keine_zellen` |
| `yun2024:110` | `intervention_group_size` | intervention | 459 | 456.0 | `rundung_oder_format` |
| `yun2024:111` | `intervention_group_size` | intervention | 456 | 459.0 | `rundung_oder_format` |
| `yun2024:112` | `intervention_group_size` | intervention | 456 | 459.0 | `rundung_oder_format` |

## 6. Ausgeschlossene Records

| Grund | Records | Goldzellen | belegt |
| --- | ---: | ---: | ---: |
| `ohne_gold` | 31 | 0 | 0 |
| `ohne_beleg` | 11 | 24 | 0 |

## 7. Abgleich mit der 699er-Basis

Derselbe Scorer auf allen 699 Records ohne Ausschluss ergibt **2.027 TP / 364 FP / 746 FN** (2.027 + 746 = 2.773 Goldzellen, F1 0.7851). Diese Auswertung zählt auf den 657 bewertbaren Records **2.017 / 360 / 732** (2.017 + 732 = 2.749). Die Differenz sind genau die 24 Goldzellen der 42 ausgeschlossenen Records: 10 TP und 14 FN weniger, dazu 4 FP weniger.

## 8. Grenzen

- 18 Records ohne Antwort sind technische Ausfälle (`length`/kaputtes JSON), keine Extraktionsfehler; sie sind als `kein_aufruf` ausgewiesen.
- Kein Evidenz-Gatekeeper: der V2-Lauf trägt keine Zitate.
- Der Lauf ist vom 21.11.2026 und nutzt 32k Volltext; der 88er-Prompt wurde auf diesem Korpus nicht gemessen (28/645, Gateway-Drosselung).

