# Stufe 1 — strukturierte JATS-Eingabe statt Volltext

Schritt `jats_eingabe.py`, Budget 12000 Zeichen, ohne Netz und ohne
Modellaufrufe. Gemessen wird die Goldabdeckung: stehen die Goldwerte des
Records nach dem Umbau noch im Eingabetext?

| Kennzahl | Wert |
| --- | ---: |
| Records mit XML | 73 |
| Zeichen min / median / max | 8431 / 11747 / 12078 |
| Records ueber Budget | 16 |
| Goldzellen | 270 |
| davon im Eingabetext | 268 (99.3%) |
| Records mit voller Goldabdeckung | 72 |

## Je Record

| Record | PMCID | Zeichen | Tabellen | ausgelassen | Absaetze | Goldzellen | in Eingabe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `bmv2:45f838d6ea5821ab` | PMC4322191 | 11466 | 3 | 0 | 3 | 4 | 4 |
| `bmv2:cb0b2c4461efe3e3` | PMC6133042 | 11722 | 3 | 0 | 4 | 4 | 4 |
| `bmv2:ba5e7af300cf22ea` | PMC6133042 | 11559 | 3 | 0 | 4 | 4 | 4 |
| `bmv2:0a5b16e336573a49` | PMC6133042 | 11535 | 3 | 0 | 3 | 4 | 4 |
| `bmv2:a2603f3b27e848ea` | PMC6133042 | 11910 | 3 | 0 | 3 | 4 | 4 |
| `bmv2:ba87cb0cb4bd5dac` | PMC6133042 | 12013 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:6902d74ad022d12c` | PMC6133042 | 11685 | 3 | 0 | 4 | 6 | 6 |
| `bmv2:68030ed1fd3b5930` | PMC6133042 | 11708 | 3 | 0 | 4 | 4 | 4 |
| `bmv2:af1fbbf4be4bc697` | PMC6133042 | 11520 | 3 | 0 | 3 | 4 | 4 |
| `bmv2:d96476415bd8fe66` | PMC6133042 | 11521 | 3 | 0 | 3 | 4 | 4 |
| `bmv2:d85f687fece098e3` | PMC6133042 | 12016 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:e5058d7653403265` | PMC6133042 | 12029 | 3 | 0 | 3 | 4 | 4 |
| `bmv2:bfba83ee12677311` | PMC6133042 | 12054 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:73803a738957e797` | PMC6133042 | 11702 | 3 | 0 | 4 | 4 | 4 |
| `bmv2:4d9caee3cef01bd4` | PMC6133042 | 11686 | 3 | 0 | 4 | 4 | 4 |
| `bmv2:eeff0c3a13aef219` | PMC6133042 | 12074 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:8441859d54c68526` | PMC6133042 | 12041 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:6181d74f3ccbab20` | PMC6133042 | 12035 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:41dda1fb60886da6` | PMC6133042 | 11936 | 3 | 0 | 4 | 4 | 4 |
| `bmv2:9618bd1dd8c74a53` | PMC6133042 | 11858 | 3 | 0 | 4 | 6 | 6 |
| `bmv2:c2bd8570b0383380` | PMC6133042 | 12034 | 3 | 0 | 5 | 4 | 4 |
| `bmv2:9f2a503b8c6d9ef5` | PMC6133042 | 12078 | 3 | 0 | 4 | 4 | 4 |
| `bmv2:8ed5e4bc61bfffb0` | PMC10097606 | 11597 | 4 | 4 | 2 | 4 | 2 |
| `bmv2:4b4997cbab0f3dda` | PMC9237801 | 11778 | 1 | 2 | 4 | 4 | 4 |
| `bmv2:9a827458a94e729b` | PMC12455392 | 11574 | 2 | 1 | 4 | 4 | 4 |
| `bmv2:63f14014d19bcf22` | PMC12455392 | 11553 | 2 | 1 | 4 | 4 | 4 |
| `bmv2:b225655b663094b6` | PMC5433345 | 11924 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:83e6365d06a5575e` | PMC5433345 | 11927 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:78332d3e06f61c24` | PMC5433345 | 11923 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:64331571c636daab` | PMC5433345 | 11800 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:f236cfd3081df6a7` | PMC5433345 | 11803 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:05803bb175f87c26` | PMC5433345 | 11799 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:e37c812f841e8089` | PMC5433345 | 11802 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:a3d715016e28119d` | PMC5433345 | 12037 | 2 | 1 | 2 | 4 | 4 |
| `bmv2:7904803d6f0bff0a` | PMC5433345 | 12040 | 2 | 1 | 2 | 4 | 4 |
| `bmv2:a5f9277c237161a8` | PMC5433345 | 12036 | 2 | 1 | 2 | 4 | 4 |
| `bmv2:af343be1284ddecb` | PMC5433345 | 12032 | 2 | 1 | 2 | 4 | 4 |
| `bmv2:f19d15db63ddf4b6` | PMC5433345 | 11116 | 1 | 2 | 5 | 2 | 2 |
| `bmv2:9a3778d42cbd14ff` | PMC5433345 | 11115 | 1 | 2 | 5 | 2 | 2 |
| `bmv2:e5d52a4763ee1702` | PMC5433345 | 11774 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:cae1c1dcaa21b1f9` | PMC5433345 | 11776 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:e7112d51af549414` | PMC5433345 | 11779 | 2 | 1 | 3 | 4 | 4 |
| `bmv2:10531c24f730f552` | PMC4322191 | 11855 | 3 | 0 | 3 | 2 | 2 |
| `bmv2:36cd40e65c199243` | PMC4322191 | 11959 | 3 | 0 | 4 | 2 | 2 |
| `bmv2:ed1c18d8891f1a2d` | PMC4322191 | 11904 | 3 | 0 | 4 | 2 | 2 |
| `bmv2:85546ae999a5e8e9` | PMC6585712 | 11574 | 2 | 0 | 4 | 6 | 6 |
| `bmv2:a76edd037f61f206` | PMC6585712 | 11569 | 2 | 0 | 4 | 6 | 6 |
| `bmv2:67d937b559c4e694` | PMC6585712 | 11574 | 2 | 0 | 4 | 6 | 6 |
| `bmv2:718b4a9599593322` | PMC6585712 | 11695 | 2 | 0 | 5 | 2 | 2 |
| `bmv2:69ca6197c0099cf3` | PMC6585712 | 11696 | 2 | 0 | 5 | 2 | 2 |
| `bmv2:0e0be4ea9cabdb79` | PMC6585712 | 11695 | 2 | 0 | 5 | 2 | 2 |
| `bmv2:334e1977ac7d1136` | PMC6585712 | 11695 | 2 | 0 | 5 | 2 | 2 |
| `bmv2:a02dc00860c85cc4` | PMC6585712 | 11651 | 2 | 0 | 6 | 2 | 2 |
| `bmv2:861041ebe7c0aed6` | PMC6585712 | 12061 | 2 | 0 | 5 | 6 | 6 |
| `bmv2:ca1bad2786875b78` | PMC6585712 | 11397 | 2 | 0 | 6 | 6 | 6 |
| `bmv2:08b955adb0f51df0` | PMC6585712 | 11377 | 2 | 0 | 6 | 6 | 6 |
| `bmv2:6f90871230869353` | PMC6611587 | 8431 | 4 | 0 | 6 | 6 | 6 |
| `bmv2:5aa94f6ede9c5218` | PMC5113250 | 12021 | 4 | 0 | 2 | 2 | 2 |
| `bmv2:5770c34bd8c3e745` | PMC5113250 | 11747 | 4 | 0 | 3 | 2 | 2 |
| `bmv2:a7fa54f63c9cc436` | PMC5113250 | 11285 | 4 | 0 | 4 | 2 | 2 |
| `bmv2:b1c9a7fe776bab55` | PMC5113250 | 11683 | 4 | 0 | 4 | 2 | 2 |
| `bmv2:430d5fa7f9568ad3` | PMC5113250 | 11857 | 4 | 0 | 5 | 2 | 2 |
| `bmv2:2a7880cca65eb681` | PMC5113250 | 11513 | 4 | 0 | 4 | 2 | 2 |
| `bmv2:740f0e90010a2851` | PMC5113250 | 11281 | 4 | 0 | 4 | 2 | 2 |
| `bmv2:3f7ea88798422fe8` | PMC5113250 | 11683 | 4 | 0 | 4 | 2 | 2 |
| `bmv2:199b4a50d1c5b4ad` | PMC5113250 | 11960 | 4 | 0 | 5 | 2 | 2 |
| `bmv2:83c6f356dc628902` | PMC5113250 | 11593 | 4 | 0 | 5 | 2 | 2 |
| `bmv2:999f9202c85bb447` | PMC6324503 | 12009 | 2 | 1 | 2 | 4 | 4 |
| `bmv2:34283456ea0bbd42` | PMC7473960 | 11860 | 4 | 2 | 2 | 4 | 4 |
| `bmv2:8f67b371634ec31e` | PMC6242015 | 10614 | 2 | 0 | 6 | 4 | 4 |
| `bmv2:d5a2e615c1d91f50` | PMC9617838 | 11246 | 2 | 0 | 5 | 4 | 4 |
| `bmv2:9b87d2014d10b142` | PMC9617838 | 11247 | 2 | 0 | 5 | 4 | 4 |
| `bmv2:d17a8150e81a4a56` | PMC9617838 | 11240 | 2 | 0 | 5 | 4 | 4 |

## Grenzen

- Die Auswahl ist deterministisch (Begriffstreffer), nicht goldgesteuert.
  Fehlt eine Goldzelle, ist das ein Signal gegen das Budget, kein Beweis
  fuer einen Modellverlust.
- Der Text ist noch nicht im Lauf aktiv; Stufe 1 ist gebaut und gemessen,
  nicht im Modell erprobt. Dafuer braucht es einen Netzlauf.

