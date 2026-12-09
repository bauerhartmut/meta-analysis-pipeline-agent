# S004: Tabellenleser und Armzahlen (offline, 0 Modellaufrufe)

S004 (Chu & Liu 2024, OSF) druckt die Armpaare als `Label  M (SD)  M (SD)`
und nicht als `M SD`-Kopfzeile. Geprueft wird, ob der erweiterte Leser
`reading.msd_tabellen` diese Form strukturiert liest und ob gedruckte
Armzahlen daneben stehen.

## 1. Lesefenster

| Groesse | Wert |
|---|---|
| Volltext | 87876 Zeichen |
| Fenster | 25726-37089 (11363 Zeichen) |
| Herkunft | Tabellenanker (tabellen_anker) |

## 2. Was der Leser findet

| Bloecke gesamt | Bloecke im Fenster | gelesene M/SD-Paare |
|---|---|---|
| 1 | 0 | 0 |

Kein Block im Fenster: keine Zeile traegt genau so viele M/SD-Paare wie eine Kopfzeile Bedingungen nennt.

## 3. Die Zielwerte und ihr Befund

| Ziel | gedrucktes Paar | Span ok | im Fenster | als Paar gelesen | Grund |
|---|---|---|---|---|---|
| Policy Support (Study 2, R001) - Kontrolle | `4.21 (0.51) 4.17 (0.62) 0.007` | ja | ja | nein | 2 M/SD-Paare, keine Beschriftung auf der Zeile, weitere Zahlen: 0.007 |
| Policy Support (Study 2, R001) - Behandlung | `4.21 (0.51) 4.17 (0.62) 0.007` | ja | ja | nein | 2 M/SD-Paare, keine Beschriftung auf der Zeile, weitere Zahlen: 0.007 |
| Behavioral Intention (Study 3, R002) - Kontrolle | `Behavioral Intention 3.88 (0.81) 0.000 3.94 (0.85)` | ja | ja | nein | 2 M/SD-Paare, Beschriftung: `Behavioral Intention`, weitere Zahlen: 0.000 |
| Behavioral Intention (Study 3, R002) - Behandlung | `Behavioral Intention 3.88 (0.81) 0.000 3.94 (0.85)` | ja | ja | nein | 2 M/SD-Paare, Beschriftung: `Behavioral Intention`, weitere Zahlen: 0.000 |

## 4. Armzahlen

| Groesse | Befund |
|---|---|
| gedruckte Fallzahlen gelesen | 5 |
| davon stark (an ein Teilnehmerwort gebunden) | 0 |
| ausdrueckliche Armaufteilung | 0 |
| `derived_equal_split` moeglich | nein |

Gelesene Fallzahlen mit Zitat:

| Art | Wert | stark | Zitat |
|---|---|---|---|
| total | 322 | nein | `Similarly, labeling a video as created by AI also 322 participants provided informed conse...` |
| total | 9 | nein | `Method Sample CHATGPT NARRATIVE PREPRINT 9 Participants were recruited from Prolific panel...` |
| total | 1 | nein | `Stimuli and Procedures We measured participants' support of seven policies addressing obes...` |
| total | 579 | nein | `Method Sample In March 2023, a sample of 579 participants was recruited on Prolific.co (Ta...` |
| total | 1028 | nein | `ChatGPT-generated narratives' ability to lower counterarguing is intriguing as they did We...` |

Abstinenzgrund des Ableitungspfads: keine gedruckte Gesamtzahl; keine gedruckte Bedingungszahl.

## 5. `standardize` auf den vorhandenen S004-Zeilen

| Zeilen | Ablehnungsgrund | Anzahl |
|---|---|---|
| 32 | Plausibilitätsgate: Fallzahl je Arm nicht berichtet | 32 |

## 6. Abstand zu den Autorenwerten

| Report | Arme | M/SD Behandlung | M/SD Kontrolle | g (Autorenarme) | g (Gold) |
|---|---|---|---|---|---|
| S004/R001 | 174/174 | 4.17 (0.62) | 4.21 (0.51) | -0.070311 | -0.070311 |
| S004/R002 | 193/193 | 3.85 (0.87) | 3.88 (0.81) | -0.035622 | -0.035622 |

## 7. Befund

* Der Leser liest **kein** Armpaar aus S004. Die Bloecke im Fenster haben keine Zeile, die als `Label  M (SD)  M (SD)` durchgeht; die Gruende stehen in Abschnitt 3.
* S004 druckt **keine** Armzahl, die eine Stichprobe begruendet (kein starkes Gesamt-N, keine Aufteilung). `derived_equal_split` ist damit auch nicht ableitbar.
* Die Autorenarme in Abschnitt 6 ergeben mit ihrer Armzahl genau den Goldwert: es fehlt allein die **gedruckte** Armzahl, nicht der Effekt. Ohne sie bleibt die Zeile nicht poolbar - die Leiharmzahl (`inherit_arm_counts`) setzt dieselbe Zahl voraus und ist hier gesperrt.
