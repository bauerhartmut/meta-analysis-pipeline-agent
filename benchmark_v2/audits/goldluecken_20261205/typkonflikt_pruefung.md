# Typ- und Streuungspruefung der 38 Zeilen

Lauf `bm_v2_20261205_glm`. Grundlage: `adjudikation_belege.md` (Tabellen im Wortlaut).

Die Spaltenzuordnung ueber den Zellindex ist hier **nicht** belastbar: die
Kopfzeile dieser Renders hat eine andere Zellenzahl als die Datenzeile
(die Labelspalte fehlt im Kopf). Deshalb wird jede Zeile ueber belegbare
Zahlidentitaeten geprueft — Klammerzahl, Zahl hinter `±`, Nachbarzelle — und
zusaetzlich ueber eine Rechenprobe, die von jeder Lesart unabhaengig ist.

## Ergebnis

| Urteil Statistiktyp | Zeilen |
| --- | ---: |
| `typ_bestaetigt` | 28 |
| `typ_widerspruch` | 10 |

| Urteil Streuung | Zeilen |
| --- | ---: |
| `se_bestaetigt` | 27 |
| `streuung_ist_sd` | 10 |
| `range_bestaetigt` | 1 |

## Rechenprobe (Plausibilitaet, kein Beweis)

Ein SE `S` bei Fallzahl `n` bedeutet SD `S * sqrt(n)` — fuer einen einfachen
Mittelwert mit unabhaengigen Beobachtungen. Bei einem MMRM mit Kovariaten und
unstrukturierter Kovarianz ist der Standardfehler anders definiert; die Probe
kann eine SE-Angabe daher stuetzen, aber nicht widerlegen. Die tragenden
Belege sind der gedruckte Banner und die Zahlenidentitaet.

Die Tabelle zeigt, welche SD aus einer SE-Annahme folgen wuerde:

| Zeile | Registry-Wert ± Streuung | n | SD bei SE-Annahme | plausibel |
| --- | --- | ---: | ---: | --- |
| `bmv2:36cd40e65c199243` | 0.025 (als SE) | 674 | 0.6 | ja |
| `bmv2:846a886537986d36` | 2.17 (als SE) | 731 | 58.7 | ja |
| `bmv2:b6a87f96cb7e06e5` | 2.96 (als SE) | 731 | 80.0 | ja |
| `bmv2:ed1c18d8891f1a2d` | 0.052 (als SE) | 675 | 1.4 | ja |
| `bmv2:e1203dba3eb468bc` | 11.92 (als SE) | 257 | 191.1 | nein |
| `bmv2:718b4a9599593322` | 12.037 (als SE) | 258 | 193.3 | nein |
| `bmv2:69ca6197c0099cf3` | 7.898 (als SE) | 257 | 126.6 | nein |
| `bmv2:9134e16d438f6dac` | 7.842 (als SE) | 258 | 126.0 | nein |
| `bmv2:08d962d404b2a772` | 12.081 (als SE) | 257 | 193.7 | nein |
| `bmv2:0e0be4ea9cabdb79` | 11.134 (als SE) | 258 | 178.8 | nein |
| `bmv2:f5f69359e27fde69` | 7.582 (als SE) | 257 | 121.5 | nein |
| `bmv2:334e1977ac7d1136` | 7.542 (als SE) | 258 | 121.1 | nein |
| `bmv2:a02dc00860c85cc4` | 8.917 (als SE) | 257 | 143.0 | nein |
| `bmv2:bb871190a30ab8e2` | 8.336 (als SE) | 258 | 133.9 | nein |
| `bmv2:836f892be73e6513` | 0.11 (als SE) | 230 | 1.7 | ja |
| `bmv2:5aa94f6ede9c5218` | 0.07 (als SE) | 230 | 1.1 | ja |
| `bmv2:eefb37b2c23ad1dc` | 0.13 (als SE) | 230 | 2.0 | ja |
| `bmv2:7ebeb160caa1c976` | 0.1 (als SE) | 230 | 1.5 | ja |
| `bmv2:ccbdbc59a1453963` | 0.12 (als SE) | 230 | 1.8 | ja |
| `bmv2:e833f51c1abdba9a` | 0.13 (als SE) | 230 | 2.0 | ja |
| `bmv2:e19b4d00dbec8add` | 0.11 (als SE) | 230 | 1.7 | ja |
| `bmv2:0e3875453af159ff` | 0.11 (als SE) | 230 | 1.7 | ja |
| `bmv2:3c7bbcb5a031db27` | 0.1 (als SE) | 230 | 1.5 | ja |
| `bmv2:5770c34bd8c3e745` | 0.12 (als SE) | 230 | 1.8 | ja |
| `bmv2:c7d5f013c2cc0e1f` | 0.06 (als SE) | 230 | 0.9 | ja |
| `bmv2:a7fa54f63c9cc436` | 0.79 (als SE) | 230 | 12.0 | ja |
| `bmv2:b1c9a7fe776bab55` | 1.15 (als SE) | 230 | 17.4 | ja |
| `bmv2:e79fd3f6e32b5ac6` | 0.94 (als SE) | 230 | 14.3 | ja |
| `bmv2:430d5fa7f9568ad3` | 0.85 (als SE) | 230 | 12.9 | ja |
| `bmv2:2a7880cca65eb681` | 0.97 (als SE) | 230 | 14.7 | ja |
| `bmv2:740f0e90010a2851` | 1.0 (als SE) | 230 | 15.2 | ja |
| `bmv2:3f7ea88798422fe8` | 1.13 (als SE) | 230 | 17.1 | ja |
| `bmv2:199b4a50d1c5b4ad` | 0.81 (als SE) | 230 | 12.3 | ja |
| `bmv2:cfaa4b16beb7896b` | 0.01 (als SE) | 230 | 0.2 | ja |
| `bmv2:5c541f799d9a448d` | 0.02 (als SE) | 230 | 0.3 | ja |
| `bmv2:d5d974512a42bd6f` | 0.02 (als SE) | 230 | 0.3 | ja |
| `bmv2:83c6f356dc628902` | 0.01 (als SE) | 230 | 0.2 | ja |

Bei den zehn Vitalzeichen-Zeilen aus NCT01648582 waere die SD rund 121 bis
193 mmHg (Faktor sqrt 257 = 16,03) — fuer eine Blutdruckaenderung
unplausibel. Das spricht gegen einen Standardfehler, entscheidet es aber
nicht allein.

## Je Zeile

| record_id | Studie | Registry (Typ / Streuung / n) | gedruckt | Identitaet | Typ | Streuung |
| --- | --- | --- | --- | --- | --- | --- |
| `bmv2:10531c24f730f552` | NCT00941798 | median / range / 749 | Table 2: 'Follow-up time, median months (range) / 13.3 (0-19.6) / 13.4 | keiner | `typ_bestaetigt` | `range_bestaetigt` |
| `bmv2:36cd40e65c199243` | NCT00941798 | least_squares_mean / se / 674 | Table 3: 'Final visit / 674 (92.7) / 0.06 / 0.025 / 699 (93.7) / -0.07 | keiner | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:846a886537986d36` | NCT00941798 | least_squares_mean / se / 731 | Table 3: 'Week 68 / 176 (24.2) / 0.06 / 0.028 ... Morning / 730 / 22.3 | nachbar | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:b6a87f96cb7e06e5` | NCT00941798 | least_squares_mean / se / 731 | Table 3: 'Daytime / 731 / 27.1 / 2.96 / 749 / 19.5 / 2.95' | nachbar | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:ed1c18d8891f1a2d` | NCT00941798 | least_squares_mean / se / 675 | Table 3: 'Final visit / 675 (92.7) / -0.55 / 0.052 / 687 (92.2) / -0.3 | keiner | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:08d962d404b2a772` | NCT01648582 | least_squares_mean / se / 257 | -0.61 (12.081) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:0e0be4ea9cabdb79` | NCT01648582 | least_squares_mean / se / 258 | -2.18 (11.134) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:334e1977ac7d1136` | NCT01648582 | least_squares_mean / se / 258 | -0.19 (7.542) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:69ca6197c0099cf3` | NCT01648582 | least_squares_mean / se / 257 | -0.92 (7.898) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:718b4a9599593322` | NCT01648582 | least_squares_mean / se / 258 | -5.53 (12.037) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:9134e16d438f6dac` | NCT01648582 | least_squares_mean / se / 258 | -1.58 (7.842) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:a02dc00860c85cc4` | NCT01648582 | least_squares_mean / se / 257 | 3.18 (8.917) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:bb871190a30ab8e2` | NCT01648582 | least_squares_mean / se / 258 | 4.18 (8.336) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:e1203dba3eb468bc` | NCT01648582 | least_squares_mean / se / 257 | -2.77 (11.920) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:f5f69359e27fde69` | NCT01648582 | least_squares_mean / se / 257 | 0.44 (7.582) | klammer | `typ_widerspruch` | `streuung_ist_sd` |
| `bmv2:0e3875453af159ff` | NCT01855919 | least_squares_mean / se / 230 | -1.41 ± 0.11 (209) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:199b4a50d1c5b4ad` | NCT01855919 | least_squares_mean / se / 230 | 5.63 ± 0.81 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:2a7880cca65eb681` | NCT01855919 | least_squares_mean / se / 230 | 5.56 ± 0.97 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:3c7bbcb5a031db27` | NCT01855919 | least_squares_mean / se / 230 | -2.15 ± 0.10 (210) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:3f7ea88798422fe8` | NCT01855919 | least_squares_mean / se / 230 | 5.78 ± 1.13 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:430d5fa7f9568ad3` | NCT01855919 | least_squares_mean / se / 230 | 6.72 ± 0.85 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:5770c34bd8c3e745` | NCT01855919 | least_squares_mean / se / 230 | -2.25 ± 0.12 (210) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:5aa94f6ede9c5218` | NCT01855919 | least_squares_mean / se / 230 | -2.46 ± 0.13 (209) | keiner | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:5c541f799d9a448d` | NCT01855919 | least_squares_mean / se / 230 | -0.13 ± 0.02 (140) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:740f0e90010a2851` | NCT01855919 | least_squares_mean / se / 230 | 6.40 ± 1.00 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:7ebeb160caa1c976` | NCT01855919 | least_squares_mean / se / 230 | -1.69 ± 0.10 (209) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:836f892be73e6513` | NCT01855919 | least_squares_mean / se / 230 | -2.43 ± 0.11 (209) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:83c6f356dc628902` | NCT01855919 | least_squares_mean / se / 230 | -0.14 ± 0.01 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:a7fa54f63c9cc436` | NCT01855919 | least_squares_mean / se / 230 | 8.47 ± 0.79 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:b1c9a7fe776bab55` | NCT01855919 | least_squares_mean / se / 230 | 10.58 ± 1.15 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:c7d5f013c2cc0e1f` | NCT01855919 | least_squares_mean / se / 230 | -1.46 ± 0.06 (209) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:ccbdbc59a1453963` | NCT01855919 | least_squares_mean / se / 230 | -2.42 ± 0.12 (209) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:cfaa4b16beb7896b` | NCT01855919 | least_squares_mean / se / 230 | -0.01 ± 0.01 (140) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:d5d974512a42bd6f` | NCT01855919 | least_squares_mean / se / 230 | -0.13 ± 0.02 (140) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:e19b4d00dbec8add` | NCT01855919 | least_squares_mean / se / 230 | -2.15 ± 0.10 (210) | keiner | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:e79fd3f6e32b5ac6` | NCT01855919 | least_squares_mean / se / 230 | 12.56 ± 0.94 (230) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:e833f51c1abdba9a` | NCT01855919 | least_squares_mean / se / 230 | -2.46 ± 0.13 (209) | pm | `typ_bestaetigt` | `se_bestaetigt` |
| `bmv2:eefb37b2c23ad1dc` | NCT01855919 | least_squares_mean / se / 230 | -2.63 ± 0.13 (209) | pm | `typ_bestaetigt` | `se_bestaetigt` |

Fuenf Zeilen aus NCT00941798 sind von Hand gegen die gedruckten Spalten
geprueft (Tabellenrender ohne ausgerichtete Kopfzeile); das Zitat steht in
der Spalte «gedruckt».

## Was das fuer die 10 B-Faelle bedeutet

Die Registry fuehrt die Zahl aus der Klammer (`12.037`, `11.134`, …) als
Streuung mit Typ `se`. Dieselbe Zahl steht in einer Tabelle, deren Banner
`Mean (SD) vital signs` lautet. Die Identitaet der Zahl mit dem gedruckten
Klammerwert und der Banner sind die tragenden Belege; die Rechenprobe stuetzt
sie. Belegt ist damit die Streuung (SD), nicht der Statistiktyp: die Registry
beschreibt ihr Outcome als `LS means ... MMRM`, die Tabelle druckt einen
Mittelwert. Das ist ein Quellenkonflikt und bleibt offen
(siehe `phase3_bericht.md`).

## Was das fuer die 23 Fallzahl-Zeilen bedeutet

Die Registry-Streuung `0.11` steht hinter `±` in der Zelle, und `printed.n`
ist die Arm-Kopfzahl (226/230), nicht die Zahl in der Klammer (200/209).
Die Zeile ist also in sich konsistent, paart aber Kopfzahl und Zellwert.
Welche der beiden Fallzahlen zum Ergebnis gehoert, ist eine
Populationsfrage, keine Rechenfrage.

