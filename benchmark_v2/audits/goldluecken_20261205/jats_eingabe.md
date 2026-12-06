# Stufe 1 — strukturierte JATS-Eingabe statt Volltext

Schritt `jats_eingabe.py`, Budget 14000 Zeichen, ohne Netz und ohne
Modellaufrufe. Gemessen wird die Goldabdeckung: stehen die Goldwerte des
Records nach dem Umbau noch im Eingabetext?

| Kennzahl | Wert |
| --- | ---: |
| Records mit XML | 73 |
| Zeichen min / median / max | 14007 / 14069 / 14104 |
| Records ueber Budget | 73 |
| Goldzellen | 270 |
| davon im Eingabetext | 269 (99.6%) |
| Records mit voller Goldabdeckung | 72 |
| Arm-B-False-Negatives im Eingabetext | 21 von 22 |

## Je Record

| Record | PMCID | Zeichen | Tabellen | ausgelassen | Absaetze | Goldzellen | in Eingabe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `bmv2:45f838d6ea5821ab` | PMC4322191 | 14089 | 3 | 0 | 7 | 4 | 4 |
| `bmv2:cb0b2c4461efe3e3` | PMC6133042 | 14045 | 3 | 0 | 12 | 4 | 4 |
| `bmv2:ba5e7af300cf22ea` | PMC6133042 | 14066 | 3 | 0 | 6 | 4 | 4 |
| `bmv2:0a5b16e336573a49` | PMC6133042 | 14050 | 3 | 0 | 8 | 4 | 4 |
| `bmv2:a2603f3b27e848ea` | PMC6133042 | 14033 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:ba87cb0cb4bd5dac` | PMC6133042 | 14093 | 3 | 0 | 9 | 4 | 4 |
| `bmv2:6902d74ad022d12c` | PMC6133042 | 14080 | 3 | 0 | 7 | 6 | 6 |
| `bmv2:68030ed1fd3b5930` | PMC6133042 | 14081 | 3 | 0 | 7 | 4 | 4 |
| `bmv2:af1fbbf4be4bc697` | PMC6133042 | 14082 | 3 | 0 | 8 | 4 | 4 |
| `bmv2:d96476415bd8fe66` | PMC6133042 | 14083 | 3 | 0 | 8 | 4 | 4 |
| `bmv2:d85f687fece098e3` | PMC6133042 | 14087 | 3 | 0 | 12 | 4 | 4 |
| `bmv2:e5058d7653403265` | PMC6133042 | 14075 | 3 | 0 | 6 | 4 | 4 |
| `bmv2:bfba83ee12677311` | PMC6133042 | 14102 | 3 | 0 | 11 | 4 | 4 |
| `bmv2:73803a738957e797` | PMC6133042 | 14021 | 3 | 0 | 9 | 4 | 4 |
| `bmv2:4d9caee3cef01bd4` | PMC6133042 | 14101 | 3 | 0 | 11 | 4 | 4 |
| `bmv2:eeff0c3a13aef219` | PMC6133042 | 14045 | 3 | 0 | 11 | 4 | 4 |
| `bmv2:8441859d54c68526` | PMC6133042 | 14088 | 3 | 0 | 11 | 4 | 4 |
| `bmv2:6181d74f3ccbab20` | PMC6133042 | 14080 | 3 | 0 | 9 | 4 | 4 |
| `bmv2:41dda1fb60886da6` | PMC6133042 | 14104 | 3 | 0 | 12 | 4 | 4 |
| `bmv2:9618bd1dd8c74a53` | PMC6133042 | 14062 | 3 | 0 | 11 | 6 | 6 |
| `bmv2:c2bd8570b0383380` | PMC6133042 | 14083 | 3 | 0 | 9 | 4 | 4 |
| `bmv2:9f2a503b8c6d9ef5` | PMC6133042 | 14100 | 3 | 0 | 12 | 4 | 4 |
| `bmv2:8ed5e4bc61bfffb0` | PMC10097606 | 14050 | 4 | 4 | 10 | 4 | 3 |
| `bmv2:4b4997cbab0f3dda` | PMC9237801 | 14071 | 1 | 2 | 6 | 4 | 4 |
| `bmv2:9a827458a94e729b` | PMC12455392 | 14090 | 2 | 1 | 8 | 4 | 4 |
| `bmv2:63f14014d19bcf22` | PMC12455392 | 14069 | 2 | 1 | 8 | 4 | 4 |
| `bmv2:b225655b663094b6` | PMC5433345 | 14045 | 2 | 1 | 8 | 4 | 4 |
| `bmv2:83e6365d06a5575e` | PMC5433345 | 14048 | 2 | 1 | 8 | 4 | 4 |
| `bmv2:78332d3e06f61c24` | PMC5433345 | 14044 | 2 | 1 | 8 | 4 | 4 |
| `bmv2:64331571c636daab` | PMC5433345 | 14025 | 2 | 1 | 5 | 4 | 4 |
| `bmv2:f236cfd3081df6a7` | PMC5433345 | 14028 | 2 | 1 | 5 | 4 | 4 |
| `bmv2:05803bb175f87c26` | PMC5433345 | 14024 | 2 | 1 | 5 | 4 | 4 |
| `bmv2:e37c812f841e8089` | PMC5433345 | 14027 | 2 | 1 | 5 | 4 | 4 |
| `bmv2:a3d715016e28119d` | PMC5433345 | 14085 | 2 | 1 | 5 | 4 | 4 |
| `bmv2:7904803d6f0bff0a` | PMC5433345 | 14088 | 2 | 1 | 5 | 4 | 4 |
| `bmv2:a5f9277c237161a8` | PMC5433345 | 14084 | 2 | 1 | 5 | 4 | 4 |
| `bmv2:af343be1284ddecb` | PMC5433345 | 14045 | 2 | 1 | 8 | 4 | 4 |
| `bmv2:f19d15db63ddf4b6` | PMC5433345 | 14076 | 2 | 1 | 5 | 2 | 2 |
| `bmv2:9a3778d42cbd14ff` | PMC5433345 | 14075 | 2 | 1 | 5 | 2 | 2 |
| `bmv2:e5d52a4763ee1702` | PMC5433345 | 14096 | 2 | 1 | 8 | 4 | 4 |
| `bmv2:cae1c1dcaa21b1f9` | PMC5433345 | 14011 | 2 | 1 | 7 | 4 | 4 |
| `bmv2:e7112d51af549414` | PMC5433345 | 14014 | 2 | 1 | 7 | 4 | 4 |
| `bmv2:10531c24f730f552` | PMC4322191 | 14038 | 3 | 0 | 9 | 2 | 2 |
| `bmv2:36cd40e65c199243` | PMC4322191 | 14089 | 3 | 0 | 5 | 2 | 2 |
| `bmv2:ed1c18d8891f1a2d` | PMC4322191 | 14090 | 3 | 0 | 6 | 2 | 2 |
| `bmv2:85546ae999a5e8e9` | PMC6585712 | 14064 | 2 | 0 | 7 | 6 | 6 |
| `bmv2:a76edd037f61f206` | PMC6585712 | 14064 | 2 | 0 | 7 | 6 | 6 |
| `bmv2:67d937b559c4e694` | PMC6585712 | 14064 | 2 | 0 | 7 | 6 | 6 |
| `bmv2:718b4a9599593322` | PMC6585712 | 14093 | 2 | 0 | 8 | 2 | 2 |
| `bmv2:69ca6197c0099cf3` | PMC6585712 | 14094 | 2 | 0 | 8 | 2 | 2 |
| `bmv2:0e0be4ea9cabdb79` | PMC6585712 | 14093 | 2 | 0 | 8 | 2 | 2 |
| `bmv2:334e1977ac7d1136` | PMC6585712 | 14093 | 2 | 0 | 8 | 2 | 2 |
| `bmv2:a02dc00860c85cc4` | PMC6585712 | 14088 | 2 | 0 | 8 | 2 | 2 |
| `bmv2:861041ebe7c0aed6` | PMC6585712 | 14076 | 2 | 0 | 9 | 6 | 6 |
| `bmv2:ca1bad2786875b78` | PMC6585712 | 14045 | 2 | 0 | 9 | 6 | 6 |
| `bmv2:08b955adb0f51df0` | PMC6585712 | 14100 | 2 | 0 | 10 | 6 | 6 |
| `bmv2:6f90871230869353` | PMC6611587 | 14062 | 4 | 0 | 15 | 6 | 6 |
| `bmv2:5aa94f6ede9c5218` | PMC5113250 | 14073 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:5770c34bd8c3e745` | PMC5113250 | 14065 | 4 | 0 | 5 | 2 | 2 |
| `bmv2:a7fa54f63c9cc436` | PMC5113250 | 14052 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:b1c9a7fe776bab55` | PMC5113250 | 14042 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:430d5fa7f9568ad3` | PMC5113250 | 14035 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:2a7880cca65eb681` | PMC5113250 | 14068 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:740f0e90010a2851` | PMC5113250 | 14048 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:3f7ea88798422fe8` | PMC5113250 | 14042 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:199b4a50d1c5b4ad` | PMC5113250 | 14039 | 4 | 0 | 6 | 2 | 2 |
| `bmv2:83c6f356dc628902` | PMC5113250 | 14082 | 4 | 0 | 8 | 2 | 2 |
| `bmv2:999f9202c85bb447` | PMC6324503 | 14057 | 2 | 1 | 4 | 4 | 4 |
| `bmv2:34283456ea0bbd42` | PMC7473960 | 14007 | 4 | 2 | 3 | 4 | 4 |
| `bmv2:8f67b371634ec31e` | PMC6242015 | 14046 | 2 | 0 | 12 | 4 | 4 |
| `bmv2:d5a2e615c1d91f50` | PMC9617838 | 14071 | 2 | 0 | 7 | 4 | 4 |
| `bmv2:9b87d2014d10b142` | PMC9617838 | 14072 | 2 | 0 | 7 | 4 | 4 |
| `bmv2:d17a8150e81a4a56` | PMC9617838 | 14065 | 2 | 0 | 7 | 4 | 4 |

## Grenzen

- Die Auswahl ist deterministisch (Begriffstreffer), nicht goldgesteuert.
  Fehlt eine Goldzelle, ist das ein Signal gegen das Budget, kein Beweis
  fuer einen Modellverlust.
- Der Text ist noch nicht im Lauf aktiv; Stufe 1 ist gebaut und gemessen,
  nicht im Modell erprobt. Dafuer braucht es einen Netzlauf.

