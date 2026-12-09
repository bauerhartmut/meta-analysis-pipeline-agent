# Sensitivitaet S006: abgeleitete Armzahl (1496 / 8 = 187)

Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Die
Armzahl ist aus einem gedruckten Gesamt-N und einem gedruckten Design
gerechnet (`n_source='derived_equal_split'`), nicht gelesen. Der
Hauptlauf verweigert diese Zeile.

## 1. Die Belege im Volltext

| Groesse | Wert | Zitat | Span |
|---|---|---|---|
| Gesamt-N | 1496 | `The final sample size was 1496` | 61867-61897, Span ok: ja |
| Bedingungszahl k | 8 | `We used a 4 (labeled source: CDC, Doctor, GPT-3, control) by 2 (actual source: CDC vs. ...` | 62536-62666, Span ok: ja |

`k` folgt aus dem gedruckten Design 4 (Etikett) x 2 (Ersteller). Die
Gleichheit der Zellen ist die Annahme, die den Lauf zur Sensitivitaet
macht.

## 2. Die gedruckten M/SD-Paare

Gelesen von `reading.msd_paare` (Spalte `None`, Zeile `Msg. Eff.`): die Spalte wird ueber ihren gedruckten Namen gewaehlt, nicht ueber ihre Position. Die Kopfzeile zaehlt die `M SD`-Paare und vergleicht sie mit der Zahl der belegten Labels; passt das nicht, wird der Block abgelehnt.

| Tabelle | gedruckte Zeile | Spalte | Paar (M, SD) | Span ok | Kopf ok |
|---|---|---|---|---|---|
| Table 7 (CDC erstellt) | `Msg. Eff. 3.59 0.87 3.45 0.86 3.45 0.93 3.42 1.01` | None | (3.42, 1.01) | ja | ja |
| Table 8 (GPT-3 erstellt) | `Msg. Eff. 3.50 1.04 3.47 0.96 3.28 0.95 3.61 0.93` | None | (3.61, 0.93) | ja | ja |

Welche Haelfte welche Bedingung ist, steht im gedruckten Blocktitel (`Table 7. Message ratings by source an...` bzw. `Actual GPT- 3 Labeled`). Die Zuordnung ist gegen die publizierten Werte des Autorendatensatzes geprueft (M/SD Kontrolle 3.42, Behandlung 3.61): ja.

## 3. Gate und Umrechnung

| Gate | erlaubt | Gruende |
|---|---|---|
| Hauptlauf (`sensitivitaet=False`) | nein | abgeleitete Armzahl (N/k) - nur in der Sensitivitaet |
| Sensitivitaet (`sensitivitaet=True`) | ja | - |

`inherit_arm_counts` hat 1 Zeile(n) mit 187.000000/187.000000 Armen geschrieben.

| Weg | Arme | g | SE | Abweichung zum publizierten g |
|---|---|---|---|---|
| Tabellenwerte, abgeleitete Arme | 187/187 | 0.195315 | 0.103456 | -0.000080 |
| Tabellenwerte, Autorenarme | 222/221 | 0.195395 | 0.095088 | 0.000000 |
| aus gedrucktem t(441) | 222/221 | 0.192569 | - | -0.002826 |

Publizierter Referenzwert (`gold_referenz_v2.json`, reproduziert aus
`effects_raw.csv`): g = 0.195395169.

## 4. Was die Extraktion gelesen hat

Der Fensterlauf (2 Aufrufe, `11_s006_fensterlauf.md`) hat Tabelle 7 als Zeile mit Armwerten gelesen. **Keine** Armzeile trifft das gedruckte Paar der Spalte `None`; die M/SD in Abschnitt 3 kommen deshalb aus dem strukturierten Spaltenlesen (`reading.msd_paare`, Spans unten).

| Extraktor-Zeile | Ergebnis | Vergleich | Arm 1 (M, SD) | Arm 2 (M, SD) | trifft R002 |
|---|---|---|---|---|---|
| `4742ebfb1005` | Trustworthiness | Doctors vs CDC | Doctors 3.98 (-) | CDC 3.77 (-) | nein |
| `0a8cd0005a01` | Trustworthiness | Doctors vs AI | Doctors 3.98 (-) | AI 3.10 (-) | nein |
| `8ab63b5bf877` | Trustworthiness | CDC vs AI | CDC 3.77 (-) | AI 3.10 (-) | nein |
| `39d08bdffaa7` | Argument Strength | Actual CDC vs. Actual GPT-3 | Actual CDC 3.82 (0.94) | Actual GPT-3 3.81 (1.01) | nein |
| `be753b50be4f` | Attitude | Actual CDC vs. Actual GPT-3 | Actual CDC 2.76 (2.13) | Actual GPT-3 2.49 (2.19) | nein |
| `d877d64d939c` | Message Effectiveness | Actual CDC vs. Actual GPT-3 (by sleep diaries) | Actual CDC 3.59 (0.87) | Actual GPT-3 3.50 (1.04) | nein |
| `a350060847b0` | Message Effectiveness | Labeled CDC (Actual CDC) vs. Labeled AI (Actual CDC) | Labeled CDC (Actual CDC) 3.45 (0.86) | Labeled AI (Actual CDC) 3.42 (1.01) | nein |
| `fc89ee09276a` | Trustworthiness | Doctors vs. CDC | Doctors 3.98 (-) | CDC 3.77 (-) | nein |
| `e9aa40aebe3b` | Trustworthiness | Doctors vs. AI | Doctors 3.98 (-) | AI 3.10 (-) | nein |
| `3320cb1f1d30` | Trustworthiness | CDC vs. AI | CDC 3.77 (-) | AI 3.10 (-) | nein |

Grund: keine Armzeile traegt das gedruckte Paar (CDC [3.42, 1.01] / GPT-3 [3.61, 0.93]).

Der Extraktor hat die Tabelle also **gelesen** - die Armwerte stehen mit verifiziertem Spann in der DB -, aber die **Spalte** ist falsch: er nimmt in jeder Tabellenhaelfte die erste Datenspalte (`CDC` mit Etikett) statt der Spalte `None`. Ein falsches Paar ist kein Beleg; die Rechnung bleibt beim strukturierten Spaltenlesen (`reading.msd_paare`), dessen Paar die Autorenwerte trifft.

Zielzeile dieser Sensitivitaet:

| Feld | Wert |
|---|---|
| Zeile | `bf7926fd7d25` |
| Ergebnis | Message Effectiveness |
| Vergleich | GPT-3 messages vs CDC messages (no source label) |
| `effect_type` | mean_diff |
| `effect` | - |
| `raw_value` | -2.03 |
| Arm 1 | - (-) |
| Arm 2 | - (-) |
| Zitat | `as more effective, t(441) = -2.03, p < .05` |
| Hauptlauf | verweigert: Plausibilitätsgate: kein Effektwert gelesen |
| Sensitivitaet | g = -, SE = - (-) Plausibilitätsgate: kein Effektwert gelesen |

## 5. Was offen bleibt

* S006/R001 (Study 2, gedruckt `F(1, 820) = 4.43`) hat keine
  Mittelwerte im Text und bleibt auf der Rohskala
  (publiziertes g = 0.148503676, nicht reproduzierbar).
* Die Autoren rechnen mit 222/221 fuer diesen Vergleich, das Papier
  druckt fuer Study 3 insgesamt 1496. Beides ist gedruckt bzw.
  dokumentiert; die Zahlen beschreiben verschiedene Stichproben des
  Experiments, nicht denselben Datensatz.
* Ein Vergleich der Tabelle trug den Beispieltext des Prompts (`by sleep diaries`) - das Modell hat ihn uebernommen. Der Prompt nennt seit 09.12.2026 kein Beispielinstrument mehr; beide Laeufe liefen mit der alten Fassung, die Zeile ist im Bericht genannt.
* Ein Pool ueber beide Zeilen waere ein Pool aus einer Quelle
  (`single_cluster_gate`) und steht hier nicht.
