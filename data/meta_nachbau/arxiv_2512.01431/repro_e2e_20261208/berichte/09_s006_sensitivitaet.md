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

| Tabelle | gedruckte Zeile | Spalte | Paar (M, SD) | Span ok |
|---|---|---|---|---|
| Table 7 (CDC erstellt) | `Msg. Eff. 3.59 0.87 3.45 0.86 3.45 0.93 3.42 1.01` | None | (3.42, 1.01) | ja |
| Table 8 (GPT-3 erstellt) | `Msg. Eff. 3.50 1.04 3.47 0.96 3.28 0.95 3.61 0.93` | None | (3.61, 0.93) | ja |

Die Spaltenzuordnung ueber die Reihenfolge ist eine Annahme. Sie ist
hier **bestaetigt**, weil nur dieses Paar die publizierten Werte des
Autorendatensatzes trifft (M/SD Kontrolle 3.42, Behandlung 3.61): ja.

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

## 4. Was die Doppellektuere gelesen hat

Die Extraktion hat die **t-Tests** gelesen, nicht die Tabelle:

| Feld | Wert |
|---|---|
| Zeile | `bf7926fd7d25` |
| Ergebnis | Message Effectiveness |
| Vergleich | GPT-3 messages vs CDC messages (no source label) |
| `effect_type` | mean_diff |
| `effect` | - |
| `raw_value` | -2.03 |
| Zitat | `as more effective, t(441) = -2.03, p < .05` |
| Hauptlauf | verweigert: Plausibilitätsgate: kein Effektwert gelesen |
| Sensitivitaet | g = -, SE = - (-) Plausibilitätsgate: kein Effektwert gelesen |

`raw_value` ist der t-Wert. Ein t-Wert ohne Armzahl ergibt kein g; die
Zeile bleibt im Hauptlauf auf der Rohskala. Deshalb rechnet der
Bericht die Tabellenwerte getrennt.

## 5. Was offen bleibt

* S006/R001 (Study 2, gedruckt `F(1, 820) = 4.43`) hat keine
  Mittelwerte im Text und bleibt auf der Rohskala
  (publiziertes g = 0.148503676, nicht reproduzierbar).
* Die Autoren rechnen mit 222/221 fuer diesen Vergleich, das Papier
  druckt fuer Study 3 insgesamt 1496. Beides ist gedruckt bzw.
  dokumentiert; die Zahlen beschreiben verschiedene Stichproben des
  Experiments, nicht denselben Datensatz.
* Ein Pool ueber beide Zeilen waere ein Pool aus einer Quelle
  (`single_cluster_gate`) und steht hier nicht.
