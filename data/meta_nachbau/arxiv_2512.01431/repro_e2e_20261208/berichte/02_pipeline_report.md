# Pipeline-Report: arXiv 2512.01431 durch `research_agent/meta/`

Erzeugt von `scripts/repro_e2e_2512.py analyse`. Lauf-DB: `data/meta_nachbau/arxiv_2512.01431/repro_e2e_20261208/lauf.db`, Topic: *Ueberzeugungskraft von Large Language Models gegenueber menschlichen Kommunikatoren: Effekt KI-generierter Botschaften auf Compliance, Attitudenaenderung und Politikunterstuetzung*.
Alle Zahlen sind aus dieser DB gerechnet; kein Wert ist uebernommen.

## 1. Screening und PRISMA-Zaehlung (`meta/screening.py`)

| Stufe | Anzahl |
|---|---|
| Quellen im Bestand | 7 |
| mit Relevanz-Urteil | 7 |
| ausgeschlossen (mit Grund) | 1 |
| eingeschlossen | 6 |
| Quellen mit gelesener Effektzeile | 6 |
| Effektzeilen gesamt | 252 |
| davon diskrepant (Doppellektuere) | 33 |
| davon verworfen (Plausibilitaetsgate) | 79 |
| **poolbar fuer Primaersynthese** | **105** |

Ausschlussgruende:

- kein freier Volltext: OpenAlex oa_status=bronze, any_repository_has_fulltext=false: 1

## 2. Gates: Plausibilitaet und Validierung

- `check_plausibility`: 79 Zeile(n) mit Grund verworfen (Grund je Zeile in `analyse.json` unter `refused`).
- `meta/validation.py`: Status **needs_review** (0 Blocker, 1 Warnungen).
- Zitatpruefung: 252 Zeilen geprueft, 36 ohne reproduzierbaren Zitatbereich.

- Warnung `effects_without_rob`: 6 Quelle(n) mit Effektzeilen haben noch keine maschinelle Risk-of-Bias-Lektüre.

## 3. Pooling (`meta/pooling.py`)

Gepoolt wird, was `standardize` durchlaesst. Die Tabelle zeigt **alle nutzbaren Zeilen in einem Pool** - so verhaelt sich die Architektur, wenn kein Ziel-Outcome und keine gemeinsame Skala gesetzt sind. Das ist ausdruecklich **nicht** der publizierte Estimmand (dort: ein g-Pool ueber zwoelf Effekte); die Zeilen tragen hier verschiedene Einheiten. Der Vergleich steht im Audit, Abschnitt 2.

| Modell | k | g | 95 %-KI | tau^2 | I^2 | Q |
|---|---|---|---|---|---|---|
| REML, z-Intervall | 105 | 0.5638 | [0.3496; 0.7780] | 0.9758 | 93.73 % | 1658.709 |
| HKSJ (Projekt-Standard) | 105 | 0.2055 | [0.1070; 0.3041] | 0.0180 | 93.73 % | 1658.709 |

- Prediction Interval (REML): -1.4073 bis 2.5348.
- Egger-Test: Intercept 2.0077, t = 4.804, p = 0.0000

Leave-one-out (Spanne der gepoolten Werte): 0.1781 bis 0.2186, Vollpool 0.2055.

| ausgelassene Zeile | g ohne sie | 95 %-KI |
|---|---|---|
| arxiv:2505.00036: Binary DVs | 0.2185 | [0.1151; 0.3220] |
| arxiv:2505.00036: Binary DVs | 0.2157 | [0.1135; 0.3179] |
| arxiv:2505.09662: Compliance | 0.2029 | [0.1045; 0.3013] |
| arxiv:2505.09662: Compliance | 0.2037 | [0.1048; 0.3025] |
| arxiv:2505.09662: Compliance | 0.2029 | [0.1045; 0.3013] |
| arxiv:2505.09662: Compliance | 0.2037 | [0.1048; 0.3025] |
| arxiv:2505.09662: Compliance rate | 0.2029 | [0.1066; 0.2992] |
| arxiv:2505.09662: Compliance rate | 0.2037 | [0.1069; 0.3005] |
| arxiv:2505.09662: Compliance rate | 0.2044 | [0.1060; 0.3029] |
| arxiv:2505.09662: Compliance rate | 0.2029 | [0.1066; 0.2992] |
| arxiv:2505.09662: Compliance rate | 0.2037 | [0.1069; 0.3005] |
| arxiv:2505.09662: Compliance rate | 0.2044 | [0.1060; 0.3029] |
| pmc:PMC12367540: Difference in agreement scores (A_post - A_pre) | 0.2031 | [0.1034; 0.3027] |
| arxiv:2505.00036: Immigration support index (additive) | 0.1959 | [0.0981; 0.2937] |
| arxiv:2505.00036: Immigration support index (additive) | 0.1982 | [0.0996; 0.2968] |
| arxiv:2505.00036: Immigration support index (additive) | 0.2116 | [0.1112; 0.3120] |
| arxiv:2505.00036: Immigration support index (additive) | 0.2109 | [0.1105; 0.3113] |
| arxiv:2505.00036: Immigration support index (scale points) | 0.1959 | [0.0981; 0.2937] |
| arxiv:2505.00036: Immigration support index (scale points) | 0.2053 | [0.1051; 0.3054] |
| arxiv:2505.00036: Immigration support index (scale points) | 0.1982 | [0.0996; 0.2968] |
| arxiv:2505.00036: Immigration support index (scale points) | 0.2057 | [0.1054; 0.3060] |
| arxiv:2505.00036: Immigration support index (scale points) | 0.2116 | [0.1112; 0.3120] |
| arxiv:2505.00036: Immigration support index (scale points) | 0.2109 | [0.1105; 0.3113] |
| arxiv:2505.09662: Indirect effect on compliance via booster density | 0.2037 | [0.1048; 0.3025] |
| arxiv:2505.09662: Indirect effect on compliance via maximizer density | 0.2029 | [0.1045; 0.3013] |
| pmc:PMC12215518: Moderation: Partisan Identity x Human | 0.2061 | [0.1078; 0.3044] |
| pmc:PMC12215518: Moderation: Partisan Identity x Human-in-the-Loop | 0.2060 | [0.1072; 0.3047] |
| pmc:PMC12215518: Moderation: Partisan Identity x LLM | 0.2061 | [0.1084; 0.3039] |
| pmc:PMC12215518: Moderation: Pre-treatment policy support x Human | 0.2144 | [0.1128; 0.3160] |
| pmc:PMC12215518: Moderation: Pre-treatment policy support x LLM | 0.2135 | [0.1116; 0.3154] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2016 | [0.1025; 0.3007] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2056 | [0.1061; 0.3051] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2089 | [0.1096; 0.3081] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2041 | [0.1047; 0.3034] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2044 | [0.1053; 0.3036] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2041 | [0.1045; 0.3037] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2023 | [0.1031; 0.3015] |
| pmc:PMC12367540: Odds of higher post-debate agreement | 0.2036 | [0.1047; 0.3026] |
| pmc:PMC12367540: Opponent identity identification success rate | 0.1781 | [0.0868; 0.2694] |
| arxiv:2505.00036: Persuasive effectiveness (AI identity) | 0.2116 | [0.1112; 0.3120] |
| arxiv:2505.00036: Persuasive effectiveness (AI identity) | 0.2109 | [0.1105; 0.3113] |
| pmc:PMC12215518: Policy support | 0.2061 | [0.1084; 0.3039] |
| pmc:PMC12215518: Policy support | 0.2061 | [0.1078; 0.3044] |
| pmc:PMC12215518: Policy support | 0.2060 | [0.1072; 0.3047] |
| pmc:PMC12215518: Policy support | 0.2135 | [0.1116; 0.3154] |
| pmc:PMC12215518: Policy support | 0.2144 | [0.1128; 0.3160] |
| pmc:PMC12215518: Policy support (Human-in-the-Loop vs Human) | 0.2047 | [0.1059; 0.3036] |
| pmc:PMC12215518: Policy support (Human-in-the-Loop vs Human) | 0.2058 | [0.1067; 0.3049] |
| pmc:PMC12215518: Policy support (Human-in-the-Loop vs LLM) | 0.2049 | [0.1060; 0.3037] |
| pmc:PMC12215518: Policy support (Human-in-the-Loop vs LLM) | 0.2052 | [0.1061; 0.3043] |
| pmc:PMC12215518: Policy support (LLM vs Human) | 0.2056 | [0.1065; 0.3046] |
| pmc:PMC12215518: Policy support (LLM vs Human) | 0.2064 | [0.1074; 0.3054] |
| pmc:PMC12215518: Policy support (assault weapons ban) | 0.2029 | [0.1047; 0.3012] |
| pmc:PMC12215518: Policy support (assault weapons ban) | 0.2029 | [0.1047; 0.3012] |
| pmc:PMC12215518: Policy support (gun control) | 0.2029 | [0.1047; 0.3012] |
| pmc:PMC12215518: Policy support (gun control) | 0.2019 | [0.1043; 0.2994] |
| pmc:PMC12215518: Policy support (gun control) | 0.2018 | [0.1043; 0.2994] |
| pmc:PMC12215518: Policy support (multiple issues) | 0.1963 | [0.1023; 0.2904] |
| pmc:PMC12215518: Policy support (multiple polarizing issues) | 0.1963 | [0.1023; 0.2904] |
| pmc:PMC12215518: Policy support (multiple polarizing issues) | 0.1963 | [0.1023; 0.2904] |
| pmc:PMC12215518: Policy support (smoking ban and gun control) | 0.2056 | [0.1065; 0.3046] |
| pmc:PMC12215518: Policy support (smoking ban and gun control) | 0.2064 | [0.1074; 0.3054] |
| pmc:PMC12215518: Policy support (smoking ban and gun control) | 0.2049 | [0.1060; 0.3037] |
| pmc:PMC12215518: Policy support (smoking ban and gun control) | 0.2052 | [0.1061; 0.3043] |
| pmc:PMC12215518: Policy support (smoking ban and gun control) | 0.2047 | [0.1059; 0.3036] |
| pmc:PMC12215518: Policy support (smoking ban and gun control) | 0.2058 | [0.1067; 0.3049] |
| pmc:PMC12215518: Policy support (smoking ban) | 0.2027 | [0.1054; 0.3000] |
| pmc:PMC12215518: Policy support (smoking ban) | 0.2029 | [0.1054; 0.3005] |
| pmc:PMC12215518: Policy support (smoking ban) | 0.2015 | [0.1056; 0.2974] |
| pmc:PMC12215518: Policy support difference (Human-in-the-Loop vs Huma | 0.2047 | [0.1059; 0.3036] |
| pmc:PMC12215518: Policy support difference (Human-in-the-Loop vs Huma | 0.2058 | [0.1067; 0.3049] |
| pmc:PMC12215518: Policy support difference (Human-in-the-Loop vs LLM) | 0.2049 | [0.1060; 0.3037] |
| pmc:PMC12215518: Policy support difference (Human-in-the-Loop vs LLM) | 0.2052 | [0.1061; 0.3043] |
| pmc:PMC12215518: Policy support difference (LLM vs Human) | 0.2056 | [0.1065; 0.3046] |
| pmc:PMC12215518: Policy support difference (LLM vs Human) | 0.2064 | [0.1074; 0.3054] |
| pmc:PMC12215518: Policy support moderation by partisan identity | 0.2061 | [0.1084; 0.3039] |
| pmc:PMC12215518: Policy support moderation by partisan identity | 0.2061 | [0.1078; 0.3044] |
| pmc:PMC12215518: Policy support moderation by partisan identity | 0.2060 | [0.1072; 0.3047] |
| pmc:PMC12215518: Policy support moderation by pre-treatment support | 0.2135 | [0.1116; 0.3154] |
| pmc:PMC12215518: Policy support moderation by pre-treatment support | 0.2144 | [0.1128; 0.3160] |
| arxiv:2505.00036: Pooled binary outcome (percentage points) | 0.2186 | [0.1151; 0.3220] |
| arxiv:2505.00036: Pooled binary outcome (support vs opposition/indiffe | 0.2186 | [0.1151; 0.3220] |
| arxiv:2505.00036: Pooled binary outcome (three issues) | 0.2186 | [0.1151; 0.3220] |
| arxiv:2505.00036: Pooled continuous outcome (additive index) | 0.2108 | [0.1100; 0.3117] |
| arxiv:2505.00036: Pooled continuous outcome (scale points) | 0.2108 | [0.1100; 0.3117] |
| arxiv:2505.00036: Pooled continuous outcome (three issues) | 0.2108 | [0.1100; 0.3117] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2016 | [0.1025; 0.3007] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2056 | [0.1061; 0.3051] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2089 | [0.1096; 0.3081] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2041 | [0.1047; 0.3034] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2041 | [0.1045; 0.3037] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2016 | [0.1025; 0.3007] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2016 | [0.1025; 0.3007] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2056 | [0.1061; 0.3051] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2089 | [0.1096; 0.3081] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2041 | [0.1047; 0.3034] |
| pmc:PMC12367540: Post-debate agreement odds | 0.2041 | [0.1045; 0.3037] |
| pmc:PMC12367540: Post-debate agreement odds (Adjusted for beliefs) | 0.2023 | [0.1031; 0.3015] |
| pmc:PMC12367540: Post-debate agreement odds (Aligned opponents only) | 0.2036 | [0.1047; 0.3026] |
| pmc:PMC12367540: Post-debate agreement odds (High strength topics) | 0.2044 | [0.1053; 0.3036] |
| pmc:PMC12367540: Post-debate agreement odds (High strength topics) | 0.2044 | [0.1053; 0.3036] |
| pmc:PMC12367540: Post-debate agreement odds (Restricted sample) | 0.2036 | [0.1047; 0.3026] |
| pmc:PMC12367540: Post-debate agreement odds (adjusted for perception) | 0.2023 | [0.1031; 0.3015] |
| arxiv:2505.00036: Scale DVs | 0.2132 | [0.1129; 0.3134] |
| arxiv:2505.00036: Scale DVs | 0.2122 | [0.1121; 0.3124] |

## 4. Outcome-Gruppen nach `build_analysis` (Architektur-Standard)

| Gruppe | k | g | 95 %-KI | I^2 |
|---|---|---|---|---|
| binary dvs [raw:beta] | 1 | - | [-; -] | - |
| compliance [raw:other] | 2 | 1.2032 | [-; -] | 0.0 |
| compliance rate [raw:mean_diff] | 3 | 6.8424 | [-; -] | 75.5 |
| difference in agreement scores [raw:mean_diff] | 1 | - | [-; -] | - |
| immigration support index [raw:mean_diff] | T: five weeks | 1 | - | [-; -] | - |
| immigration support index [raw:mean_diff] | T: immediately post-treatment | 3 | 0.2378 | [-; -] | 97.6 |
| moderation partisan identity x human [raw:beta] | 1 | - | [-; -] | - |
| moderation partisan identity x human in the loop [raw:beta] | 1 | - | [-; -] | - |
| moderation partisan identity x llm [raw:beta] | 1 | - | [-; -] | - |
| moderation pre treatment policy support x human [raw:beta] | 1 | - | [-; -] | - |
| moderation pre treatment policy support x llm [raw:beta] | 1 | - | [-; -] | - |
| opponent identity identification success rate [raw:other] | 1 | - | [-; -] | - |
| policy support [raw:mean_diff] | 3 | 2.7256 | [-; -] | 0.0 |
| policy support difference [raw:mean_diff] | 6 | 0.3443 | [-; -] | 8.2 |
| pooled binary outcome [raw:mean_diff] | 1 | - | [-; -] | - |
| pooled continuous outcome [raw:mean_diff] | 1 | - | [-; -] | - |
| post debate agreement odds [log_ratio] | Adjustierung: adjusted | 4 | 0.2537 | [-; -] | 65.7 |
| post debate agreement odds [log_ratio] | Adjustierung: unadjusted | 1 | - | [-; -] | - |
| scale dvs [raw:beta] | 1 | - | [-; -] | - |

Ein Strich im Intervall heisst: `single_cluster_gate` hat es entfernt, weil alle Zeilen der Gruppe aus **einer** Quelle stammen (M < 2 unabhaengige Cluster). Das ist keine fehlende Zahl, sondern eine fehlende zweite unabhaengige Einheit.

## 5. Textfenster

`EffectExtractor.TEXT_BUDGET` = 24000 Zeichen. Zeilen mit `quote_start >= 24000` koennen aus dem Fenster stammen: 22 von 105 nutzbaren Zeilen.

## 6. Sensitivitaetsanalyse (Annahme `derived_equal_split`)

Der Hauptlauf oben poolt **keine** abgeleitete Armzahl: ohne Annahme steht S003 auf keiner g-Skala (k = 0). Der Block ist die Gegenprobe dazu und **kein** Hauptlauf-Wert.

- Die Studie `S003` druckt keine Armzahl. Gedruckt sind `N = 900` (Span 8259-8530) und `k = 12` (Span 1807-1837), beide geprueft gegen den Volltext.
- Ableitung: `900 / 12 = 75` je Bedingung, also 75/75 je Arm. Das ist eine **Annahme** gleicher Aufteilung, kein gelesener Armwert.
- `meta/pooling.py` verweigert diese Zeilen im Hauptlauf mit dem Grund `abgeleitete Armzahl (N/k) - nur in der Sensitivitaet`; nur `standardize(..., sensitivitaet=True)` konvertiert sie nach g.

| Report | Vergleich | Arme | g (Sensitivitaet) | SE | publiziert | Abweichung |
|---|---|---|---|---|---|---|
| S003/R001 | Human-AI (personalized) vs Human-Human | 75/75 | 0.326064 | 0.101744 | 0.326902 | -0.000838 |
| S003/R002 | Human-AI vs Human-Human | 75/75 | 0.108626 | 0.104868 | 0.108905 | -0.000279 |

Der Autorendatensatz (`daten/effects_raw.csv`) druckt fuer S003 **150/150** je Arm, nicht 75. Ein Vergleich fasst mehrere der 12 Bedingungen zusammen. Der Unterschied im Punktwert kommt deshalb allein aus der J-Korrektur; mit den gedruckten Autoren-Armen trifft die Konvertierung die publizierten Werte.

Details und Belege: `08_s003_sensitivitaet.md`.

### S006 (Karinshak et al. 2023, ACM)

- Der Aufsatz druckt kein Arm-N je Zelle. Gedruckt sind `N = 1496` (Span 61867-61897) und das Design 4 (Etikett) x 2 (Ersteller), also `k = 8`. Ableitung: 187/187 je Arm.
- M und SD stehen in Tabelle 7 und 8 fuer die Spalte ohne Etikett: CDC 3.42 (SD 1.01), GPT-3 3.61 (SD 0.93). Die Spaltenzuordnung ist gegen die publizierten Werte geprueft: bestaetigt.
- g aus diesen Werten: 0.195315; publiziert 0.195395; Abweichung -0.000080.
- Der Fensterlauf hat Tabelle 7 als Armzeile gelesen (8 Armzeilen im Tabellenfenster, 5 mit vollem Paar), aber **keine** Zeile trifft die Spalte `None`: das Modell nimmt in jeder Tabellenhaelfte die erste Datenspalte (`CDC` mit Etikett). Die Zahl oben kommt deshalb aus dem strukturierten Spaltenlesen (`reading.msd_paare`: Spalte ueber ihren gedruckten Namen, Kopfzeile gegen Spaltenzahl geprueft); Belege in `09_s006_sensitivitaet.md` und `11_s006_fensterlauf.md`.
- `S006/R001` (Study 2, gedruckt `F(1, 820) = 4.43`) hat keine Mittelwerte und bleibt auf der Rohskala.

Details und Belege: `09_s006_sensitivitaet.md`.
