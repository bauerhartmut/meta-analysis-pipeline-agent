# Teil 10 – 04 Mathematische Obergrenzen

Quelle: `03_HYBRID_SZENARIEN.csv`, `metriken_teil10.json`, `01_ZELLVERGLEICH.csv`. Scorer Feld+Arm, TOL 1e-6.

## Basis

- V2: TP 1086, FP 261, FN 385, F1 0,770759.
- B6: TP 147, FP 126, FN 1324, F1 0,168578.

## Antworten auf die 7 Leitfragen

1. **Maximal zusaetzliche korrekte Zellen bei unveraendertem V2 (nur Ergaenzung): 3.**
   C-Klasse gesamt 5, davon B6-richtig 3, B6-falsch 2.
   Records: `yun2024:487` intervention_group_size 44,0; `yun2024:489` intervention_group_size 44,0; `yun2024:638` comparator_group_size 15,0.
   Falsch drohend: `yun2024:345` comparator_standard_deviation (B6 2,0 vs Gold 3,35); `yun2024:83` intervention_group_size (B6 35,0 vs Gold 940,0).

2. **Durch B6 theoretisch korrigierbare V2-Fehler (Konflikte): 6.**
   D-Klasse 73, davon V2-falsch/B6-richtig 6, V2-richtig/B6-falsch 57, beide falsch 10, beide richtig 0.
   Die 6 liegen auf 3 Records: `yun2024:346` (2x group_size 22,0), `yun2024:347` (2x group_size 22,0), `yun2024:99` (40,0 / 37,0).

3. **Nicht durch B6 korrigierbar: 379 V2-Fehler.**
   V2-FN gesamt 385 minus 6 korrigierbare = 379. Davon 201 E (beide liefern nichts), Rest B-Fehlstellen ohne B6-Kandidat.

4. **Neue Fehler bei vollständiger Ergaenzung (A1): +48 FP, +3 TP.**
   A1: TP 1089 (+3), FP 309 (+48), FN 382 (-3), Precision 0,77897 (-0,027), F1 0,75915 (Diff -0,011609).
   Deterministische Uebernahme verschlechtert F1.

5. **Maximaler F1 bei Ergaenzung (A2 Oracle): 0,772067 (Diff +0,001308).**
   TP 1089, FP 261, FN 382. Gewinn marginal.

6. **Maximaler F1 bei Konfliktkorrektur (B2 Oracle): 0,775018 (Diff +0,004259).**
   TP 1092 (+6), FP 255 (-6), FN 379 (-6). Deterministischer B1 dagegen: TP 1035 (-51), FP 312 (+51), F1 0,734564 (Diff -0,036195). B1 vernichtet 57 V2-Treffer und rettet nur 6.

7. **Kombinierte Oracle-Obergrenze (A2+B2, ohne Doppelzaehlung): F1 0,77632 (Diff +0,005561).**
   TP 1095 (+9), FP 255 (-6), FN 376 (-9), Precision 0,811111, Recall 0,744392.
   Herleitung: 3 (A2) + 6 (B2) = 9, per Assert ohne Doppelzaehlung geprueft.

## Einordnung

- Selbst mit perfektem Selektor (Oracle, nicht implementierbar) bleibt der Gewinn unter +0,006 F1 und +9 TP auf 1471 Goldzellen.
- Deterministische Strategien (A1, B1) sind negativ.
- Es existiert kein implementierbarer deterministischer Hybrid mit positivem F1 in den gemessenen Szenarien.
