# Partial Reproduction Harness v1 - Wu et al. 2019

**Status: vorlaeufige Teilreproduktion, keine vollstaendige Reproduktion.**
8 von 10 Primaerstudien liegen lokal vor; BN 2015 und EA 2016 fehlen.

## 1 Methodik (aus dem Original uebernommen)

- Effektmass: WMD, Intervention minus Kontrolle.
- Modell: Random Effects, tau^2 nach DerSimonian-Laird (RevMan 5.3).
- Intervall: Wald 1.96*SE, wie RevMan 5.3 - bewusst kein Hartung-Knapp.
- Heterogenitaet: Q, df, p, I^2.
- Keine Imputation: fehlende Studien fehlen im Pool und werden gezaehlt.

## 2 Rekonstruierte Effekte

| Endpunkt | Einheit | k | WMD [95%-KI] | I^2 |
|---|---|---:|---|---:|
| HbA1c | % | 8 | -0.790 [-1.013; -0.567] | 88.7% |
| FPG | mmol/L | 8 | -1.643 [-2.104; -1.182] | 76.3% |
| PPG | mmol/L | 2 | -3.718 [-4.524; -2.913] | 0.0% |
| Insulin | U/Tag | 6 | -7.708 [-12.801; -2.616] | 90.1% |
| Gewicht | kg | 8 | -1.815 [-2.296; -1.334] | 74.4% |
| SBP | mmHg | 3 | -2.926 [-5.331; -0.520] | 0.0% |
| DBP | mmHg | 4 | -2.005 [-3.140; -0.870] | 0.0% |

## 3 Vergleich mit dem publizierten Wert

| Endpunkt | publiziert | rekonstruiert (k) | Delta | I^2 publiziert -> rekonstruiert |
|---|---|---|---:|---|
| HbA1c | -0.49 [-0.71; -0.28] | -0.790 [-1.013; -0.567] (k=8) | -0.300 | 92% -> 88.7% |
| FPG | -1.10 [-1.69; -0.51] | -1.643 [-2.104; -1.182] (k=8) | -0.543 | 84% -> 76.3% |
| PPG | -3.63 [-4.36; -2.89] | -3.718 [-4.524; -2.913] (k=2) | -0.088 | 0% -> 0.0% |
| Insulin | -5.42 [-8.12; -2.72] | -7.708 [-12.801; -2.616] (k=6) | -2.288 | 93% -> 90.1% |
| Gewicht | -2.13 [-2.66; -1.60] | -1.815 [-2.296; -1.334] (k=8) | +0.315 | 83% -> 74.4% |
| SBP | -3.17 [-4.53; -1.80] | -2.926 [-5.331; -0.520] (k=3) | +0.244 | 0% -> 0.0% |
| DBP | -1.60 [-2.52; -0.69] | -2.005 [-3.140; -0.870] (k=4) | -0.405 | 0% -> 0.0% |

## 4 Leave-one-out: traegt eine Studie den Pool?

| Endpunkt | Spanne des WMD ohne je eine Studie | Spanne der Verschiebung |
|---|---|---|
| HbA1c | -0.859 bis -0.744 | -0.070 bis +0.046 |
| FPG | -1.826 bis -1.536 | -0.182 bis +0.107 |
| Insulin | -9.273 bis -5.505 | -1.564 bis +2.203 |
| Gewicht | -1.975 bis -1.589 | -0.160 bis +0.226 |
| SBP | -3.418 bis -2.626 | -0.493 bis +0.300 |
| DBP | -2.350 bis -1.765 | -0.345 bis +0.240 |

## 5 Was die Abweichungen treibt (und was nicht)

1. **Fehlende Studien.** Nicht im Pool: BN 2015, EA 2016. Sie fehlen in
   jedem Endpunkt, nicht nur in einzelnen; jede gepoolte Zahl dieses Laufs ist
   damit ein Pool ueber hoechstens 8 von 10 Studien.
2. **Zeitpunkte.** Der Originaltext nennt nur das Gesamt-k = 10, die Studienzahl
   je Endpunkt steht ausschliesslich in den Forest-Plots (Abb. 1-8). Die hier
   gepoolten Zeitpunkte reichen von Woche 12 bis Woche 104; ein Teil der
   Abweichung ist Zeithorizont, nicht Rechenfehler.
3. **Dosisarm.** Wo mehrere Doesis gegen eine Kontrolle stehen, ist hier der
   hoechste Arm gewaehlt (JPW 2009 20 mg, JR 2014 25 mg, JR 2015 25 mg,
   JPW 2014 10 mg). Die Originalentscheidung ist im Text nicht dokumentiert.
4. **Praezision.** Wo die Studie eine adjustierte Differenz mit KI berichtet,
   ist deren SE hier die Gewichtsbasis. RevMan haette mit armweisen
   SD der Aenderung gewichtet; die Gewichte sind daher nicht identisch.
5. **Keine Imputation.** Fehlende Zellen wurden nicht geschaetzt, sondern
   als Luecke gefuehrt (siehe `extraction_results.csv`, Spalte `status`).

## 6 Entscheidungsregel - was dieser Lauf beantwortet

- **Berechenbar:** alle sieben kontinuierlichen Endpunkte, aber mit sehr
  unterschiedlichem Besatz (k = 2 bis 8).
- **Belastbar interpretierbar:** HbA1c (k = 8), FPG (k = 8), Gewicht (k = 8).
  Diese drei reproduzieren die Richtung und die Groessenordnung; HbA1c liegt
  allerdings ausserhalb des publizierten KI.
- **Nur Sichtung:** Insulin (k = 6, I^2 > 90 %), PPG (k = 2), SBP (k = 3),
  DBP (k = 4). Bei k < 5 traegt der Pool keine Aussage ueber den
  Originalwert.
- **Nicht beantwortbar:** welche Studien im Original je Endpunkt steckten und
  ob der Dosisarm-Wechsel den Rest der Differenz erklaert.

**Keine vollstaendige Reproduktion.** Dieser Lauf ist eine vorlaeufige
Teilreproduktion ueber 8 von 10 Studien mit dokumentierten Luecken.

