# Adaptive Two-Pass Extraction (Experiment 9)

Dev379: 379 Records / 67 Dokumente · Modell `gwdg/glm-5.3` · Pass 1 = unveraenderte V2-Prediction · Pass 2 = 229 Aufrufe nur fuer offene oder unplausible Felder

## Ergebnis (unveraendertes Scoring, Dev379)

| System | TP | FP | FN | Precision | Recall | F1 | Gewinn | Verlust | Netto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V2 (Referenz) | 1084 | 257 | 387 | 0,8084 | 0,7369 | 0,7710 | — | — | — |
| A Luecken fuellen | 1125 | 275 | 346 | 0,8036 | 0,7648 | 0,7837 | 41 | 0 | +41 |
| B Luecken + Korrekturen | 1127 | 273 | 344 | 0,8050 | 0,7661 | 0,7851 | 43 | 0 | +43 |

## Woher die Luecken kommen (Diagnose, offline)

| Groesse | Zellen |
|---|---:|
| V2-Fehler (FN) gesamt | 387 |
| davon Feld von V2 offen gelassen oder unplausibel (Pass-2-Ziel) | 218 |
| davon Feld belegt, aber mit falschem Wert (Pass 2 A/B erreicht das nicht) | 169 |
| Ziel-Zellen, deren Goldwert im Dokumenttext steht | 146 |
| ... und im an Pass 2 gelieferten Kontext steht | 113 |
| ... im Dokumenttext nicht auffindbar (Quellverlust) | 72 |

Literaturstellen wie `[12]` werden beim Zahlabgleich entfernt; ein Treffer heisst nur, dass die Ziffernfolge im Text vorkommt, nicht dass sie an der richtigen Stelle steht.

## Wirkung nach Feld

| Feld | V2 TP | B TP | V2 FN | B FN | Ziel-Zellen | davon im Kontext |
|---|---:|---:|---:|---:|---:|---:|
| intervention_group_size | 281 | 293 | 83 | 71 | 47 | 30 |
| intervention_events | 47 | 51 | 24 | 20 | 20 | 6 |
| intervention_mean | 118 | 121 | 45 | 42 | 19 | 9 |
| intervention_standard_deviation | 101 | 104 | 36 | 33 | 21 | 5 |
| comparator_group_size | 284 | 295 | 80 | 69 | 48 | 34 |
| comparator_events | 47 | 51 | 24 | 20 | 22 | 13 |
| comparator_mean | 110 | 113 | 54 | 51 | 20 | 12 |
| comparator_standard_deviation | 96 | 99 | 41 | 38 | 21 | 4 |

## Unabhaengige Laeufe (9C)

| Befund | Felder |
|---|---:|
| beide Laeufe liefern denselben Wert | 49 |
| nur ein Lauf liefert einen Wert | 44 |
| beide liefern verschiedene Werte | 0 |

Zwei Laeufe mit Temperatur 0,0 und 0,7 widersprechen sich in keinem einzigen Feld; sie unterscheiden sich nur in der Abdeckung. Damit gibt es in dieser Form keine Fehlerdiversitaet, aus der eine Uebereinstimmungsregel Gewinn ziehen koennte - Variante C entspricht rechnerisch Variante B.

Lauf 2 erzielt mit denselben 229 Aufrufen 1127 TP, aber 288 FP (F1 0,7810): die hoehere Temperatur bringt keinen zusaetzlichen Treffer, nur Rauschen. Bester Stand bleibt Variante B aus Lauf 1 mit F1 0,7851.

## Modellverhalten

Records ohne Pass-2-Bedarf: 150; Pass-2-Aufrufe: 229; gueltige Zuordnungen: 63; abgelehnte Modellfelder: 2 {'feld_nicht_beauftragt': 2}.

## Kosten

| Groesse | Lauf 1 (T=0,0) | Lauf 2 (T=0,7) |
|---|---:|---:|
| Aufrufe | 229 | 229 |
| Prompt-Tokens | 1044797 | 1044797 |
| Completion-Tokens | 10338 | 10517 |
| Reasoning-Tokens | 6101 | 5364 |
| Sekunden | 414.47 | 482.14 |

## Befund

1. **Der zweite Durchlauf verbessert V2.** Variante B holt 43 korrekte Zellen dazu und verliert 0 (Netto +43). F1 steigt von 0,7710 auf 0,7851, die Precision faellt von 0,8084 auf 0,8050.
2. **Der Gewinn ist strukturell begrenzt.** Von 387 V2-Fehlern sind nur 218 ueberhaupt Pass-2-Ziel; 169 sind falsche, aber plausible Werte, die eine reine Lueckenfuellung nicht anfassen kann.
3. **Quellverlust bleibt der groesste Einzelposten.** 72 der 218 Ziel-Zellen haben ihren Goldwert gar nicht im Dokumenttext; dort kann kein Modell extrahieren.

## Empfehlung

Variante B als Standard-Nachlauf behalten, aber nicht weiter an der Lueckenfuellung feilen. Der naechste Hebel ist der groessere Block: 169 V2-Zellen mit falschem, plausibel wirkendem Wert. Dafuer Pass 2 auf **alle** anwendbaren Felder ausweiten und nur ersetzen, wenn zwei unabhaengige Laeufe denselben abweichenden Wert liefern (kein Evidence-Veto, reine Deckung). Das ist Experiment 9C in der Variante, die tatsaechlich Zellen bewegt.

Grenzen: Dev379 (Test-Split unberuehrt), Modell nur als `gwdg/glm-5.3` belegt, kein Gateway-Pin, Gold/Matching/Scorer unveraendert. Die Diagnose nutzt Gold nur zur Messung, nie zur Auswahl der Pass-2-Records.

Reproduktion: `python analysis/regression_v2_b6g_20261124/v23_twopass/v23_two_pass.py --alle --ausgabe dev379` und mit `--lauf 2` fuer den zweiten Durchlauf.
