# Vorzeichenfaelle als Text

Schritt 45, ohne Netzzugriff. Alle `vorzeichen_abweichend`-Zellen des Laufs 41 (Schritt 40 klassifiziert): welches Zeichen steht im Dokument vor dem Betrag, und welche Klassen ergeben sich, wenn der Zahlindex das Unicode-Minus liest?

| Kennzahl | Wert |
| --- | ---: |
| Faelle (beide Arme) | 30 |
| `kein_minus_in_quelle` | 2 |
| `unicode_minus_in_quelle` | 28 |
| ohne Fundstelle des Betrags im Text | 0 |
| ohne Goldzelle im selben Feld und Arm | 30 |
| Vorzeichen richtig, nur der Index las es nicht (`vorzeichen_verloren`) | 28 |
| Betrag in Klammer-Notation, z. B. `(−2.4)` | 0 |

## Je Fall

| Record | Feld | Arm | Vorhersage | Gold (Feld, Arm) | Minus vor dem Betrag | Beleg |
| --- | --- | --- | ---: | --- | --- | --- |
| `bmv2:f19d15db63ddf4b6` | intervention_mean | v7 | -0.063 | - | U+2212 minus | hange from baseline (SE) \| −0.036 (0.037) \| −0.063 (0.039) \| −0.0 |
| `bmv2:9a3778d42cbd14ff` | intervention_mean | v7 | -0.01 | - | U+2212 minus | (0.037) \| −0.063 (0.039) \| −0.030 (0.036) \| −0.010 (0.037) \| −0.0 |
| `bmv2:36cd40e65c199243` | comparator_mean | v7 | -0.07 | - | U+2212 minus | \| 431 (59.3) \| 0.07 \| 0.025 \| 443 (59.4) \| −0.07 \| 0.025 \| 0.14 |
| `bmv2:ed1c18d8891f1a2d` | intervention_mean | v7 | -0.55 | - | U+2212 minus | 8 \| (−0.24 to −0.10) Week 68 \| 178 (24.5) \| −0.55 \| 0.056 \| 173 |
| `bmv2:ed1c18d8891f1a2d` | comparator_mean | v7 | -0.32 | - | U+2212 minus | \| 178 (24.5) \| −0.55 \| 0.056 \| 173 (23.2) \| −0.32 \| 0.057 \| −0.2 |
| `bmv2:718b4a9599593322` | intervention_mean | v7 | -5.53 | - | U+2212 minus | .36 (12.642) \| 131.42 (14.313) Systolic Δ \| −5.53 (12.037) \| −2. |
| `bmv2:718b4a9599593322` | comparator_mean | v7 | -2.22 | - | U+2212 minus | tolic Δ \| −5.53 (12.037) \| −2.77 (11.920) \| −2.22 (12.743) \| −2. |
| `bmv2:69ca6197c0099cf3` | intervention_mean | v7 | -0.92 | - | U+2212 minus | 79.15 (8.690) Diastolic Δ \| −1.58 (7.842) \| −0.92 (7.898) \| −1.6 |
| `bmv2:69ca6197c0099cf3` | comparator_mean | v7 | -1.61 | - | U+2212 minus | astolic Δ \| −1.58 (7.842) \| −0.92 (7.898) \| −1.61 (8.417) \| −0.1 |
| `bmv2:0e0be4ea9cabdb79` | intervention_mean | v7 | -2.18 | - | U+2212 minus | 12.037) \| −2.77 (11.920) \| −2.22 (12.743) \| −2.18 (11.134) \| −0. |
| `bmv2:0e0be4ea9cabdb79` | comparator_mean | v7 | -0.25 | - | U+2212 minus | 12.743) \| −2.18 (11.134) \| −0.61 (12.081) \| −0.25 (11.717) Diast |
| `bmv2:334e1977ac7d1136` | intervention_mean | v7 | -0.19 | - | U+2212 minus | 8 (7.842) \| −0.92 (7.898) \| −1.61 (8.417) \| −0.19 (7.542) \| 0.44 |
| `bmv2:334e1977ac7d1136` | comparator_mean | v7 | -1.13 | - | U+2212 minus | 61 (8.417) \| −0.19 (7.542) \| 0.44 (7.582) \| −1.13 (8.810) Sittin |
| `bmv2:83c6f356dc628902` | intervention_mean | v7 | -0.14 | - | U+2212 minus | \| −0.12 ± 0.01 (226) \| 0.34 ± 0.23 (230) \| −0.14 ± 0.01 (230) \| |
| `bmv2:83c6f356dc628902` | comparator_mean | v7 | -0.12 | - | kein Minus | ifference: −1.69 ± 0.10, P = 0.0009; −2.42 ± 0.12, P P = 0.0230, |
| `bmv2:f19d15db63ddf4b6` | intervention_mean | v8 | -0.063 | - | U+2212 minus | hange from baseline (SE) \| −0.036 (0.037) \| −0.063 (0.039) \| −0.0 |
| `bmv2:9a3778d42cbd14ff` | intervention_mean | v8 | -0.01 | - | U+2212 minus | (0.037) \| −0.063 (0.039) \| −0.030 (0.036) \| −0.010 (0.037) \| −0.0 |
| `bmv2:36cd40e65c199243` | comparator_mean | v8 | -0.07 | - | U+2212 minus | \| 431 (59.3) \| 0.07 \| 0.025 \| 443 (59.4) \| −0.07 \| 0.025 \| 0.14 |
| `bmv2:ed1c18d8891f1a2d` | intervention_mean | v8 | -0.55 | - | U+2212 minus | 8 \| (−0.24 to −0.10) Week 68 \| 178 (24.5) \| −0.55 \| 0.056 \| 173 |
| `bmv2:ed1c18d8891f1a2d` | comparator_mean | v8 | -0.32 | - | U+2212 minus | \| 178 (24.5) \| −0.55 \| 0.056 \| 173 (23.2) \| −0.32 \| 0.057 \| −0.2 |
| `bmv2:718b4a9599593322` | intervention_mean | v8 | -5.53 | - | U+2212 minus | .36 (12.642) \| 131.42 (14.313) Systolic Δ \| −5.53 (12.037) \| −2. |
| `bmv2:718b4a9599593322` | comparator_mean | v8 | -2.22 | - | U+2212 minus | tolic Δ \| −5.53 (12.037) \| −2.77 (11.920) \| −2.22 (12.743) \| −2. |
| `bmv2:69ca6197c0099cf3` | intervention_mean | v8 | -0.92 | - | U+2212 minus | 79.15 (8.690) Diastolic Δ \| −1.58 (7.842) \| −0.92 (7.898) \| −1.6 |
| `bmv2:69ca6197c0099cf3` | comparator_mean | v8 | -1.61 | - | U+2212 minus | astolic Δ \| −1.58 (7.842) \| −0.92 (7.898) \| −1.61 (8.417) \| −0.1 |
| `bmv2:0e0be4ea9cabdb79` | intervention_mean | v8 | -2.18 | - | U+2212 minus | 12.037) \| −2.77 (11.920) \| −2.22 (12.743) \| −2.18 (11.134) \| −0. |
| `bmv2:0e0be4ea9cabdb79` | comparator_mean | v8 | -0.25 | - | U+2212 minus | 12.743) \| −2.18 (11.134) \| −0.61 (12.081) \| −0.25 (11.717) Diast |
| `bmv2:334e1977ac7d1136` | intervention_mean | v8 | -0.19 | - | U+2212 minus | 8 (7.842) \| −0.92 (7.898) \| −1.61 (8.417) \| −0.19 (7.542) \| 0.44 |
| `bmv2:334e1977ac7d1136` | comparator_mean | v8 | -1.13 | - | U+2212 minus | 61 (8.417) \| −0.19 (7.542) \| 0.44 (7.582) \| −1.13 (8.810) Sittin |
| `bmv2:83c6f356dc628902` | intervention_mean | v8 | -0.14 | - | U+2212 minus | \| −0.12 ± 0.01 (226) \| 0.34 ± 0.23 (230) \| −0.14 ± 0.01 (230) \| |
| `bmv2:83c6f356dc628902` | comparator_mean | v8 | -0.12 | - | kein Minus | ifference: −1.69 ± 0.10, P = 0.0009; −2.42 ± 0.12, P P = 0.0230, |

## Gegenprobe: Zahlindex mit Unicode-Minus

Nur Diagnose, der Scorer bleibt unveraendert. Gezaehlt ueber alle Records mit Antwort im Lauf 41.

### v7

| Klasse | FP vorher | FP nachher | FN vorher | FN nachher |
| --- | ---: | ---: | ---: | ---: |
| `falsche_zeile` | 10 | 10 | 8 | 8 |
| `keine_zellen` | 0 | 0 | 8 | 8 |
| `vorzeichen_abweichend` | 15 | 0 | 0 | 0 |
| `wert_im_text` | 39 | 54 | 6 | 6 |

Umklassifiziert: `vorzeichen_abweichend -> wert_im_text` 15

### v8

| Klasse | FP vorher | FP nachher | FN vorher | FN nachher |
| --- | ---: | ---: | ---: | ---: |
| `falsche_zeile` | 8 | 8 | 6 | 6 |
| `keine_zellen` | 0 | 0 | 8 | 8 |
| `nicht_zelle` | 0 | 0 | 2 | 2 |
| `vorzeichen_abweichend` | 15 | 0 | 0 | 0 |
| `wert_im_text` | 41 | 56 | 10 | 10 |

Umklassifiziert: `vorzeichen_abweichend -> wert_im_text` 15
