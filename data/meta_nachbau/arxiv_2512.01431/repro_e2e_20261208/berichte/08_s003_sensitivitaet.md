# Teil C: S003 mit abgeleiteter Armzahl (N/k)

Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Das ist
eine **Sensitivitaetsanalyse**, kein Hauptlauf: die Armzahl ist aus
einem gedruckten Gesamt-N und einer gedruckten Bedingungszahl
gerechnet (`n_source='derived_equal_split'`), nicht gelesen.

## 1. Die beiden Belege im Volltext

| Groesse | Wert | Zitat | Span |
|---|---|---|---|
| Gesamt-N | 900 | `Experimental design Participants ( N = 900) recruited for our experiment were redirecte...` | 8259-8530, `fulltext[start:end] == quote`: ja |
| Bedingungszahl k | 12 | `assigned to 1 of 12 conditions` | 1807-1837, `fulltext[start:end] == quote`: ja |

Gedrucktes Design: 2x2x3. `k` ist gegen das Produkt des Designs geprueft; eine Abweichung haette den Lauf abgestanden.

## 2. Die Ableitung

`n_per_condition = 900 / 12 = 75`, also je Arm 75. Die Gleichheit der
Bedingungen steht **nicht** im Text: sie ist die Annahme, die den
Lauf zur Sensitivitaet macht.

| Gate | erlaubt | Gruende |
|---|---|---|
| Hauptlauf (`sensitivitaet=False`) | nein | abgeleitete Armzahl (N/k) - nur in der Sensitivitaet |
| Sensitivitaet (`sensitivitaet=True`) | ja | - |

## 3. Was `standardize` rechnet

* `S003/R001`: gelesen in 4 Lesepaessen (`bf88b0bddfd0`, `44a542961ad2`, `8d09d3c7c9a8`, `ccb1fab44cfe`); die Tabelle zeigt den ersten.
* `S003/R002`: gelesen in 3 Lesepaessen (`fd78963ffc6c`, `8f05ead60550`, `771829d1caab`); die Tabelle zeigt den ersten.

| Zeile | Vergleich | Arme | `n_source` | Hauptlauf | g (Sensitivitaet) | SE | publiziert | Abweichung |
|---|---|---|---|---|---|---|---|---|
| `bf88b0bddfd0` (S003/R001) | Human-AI (personalized) vs Human-Human | 75/75 | `derived_equal_split` | verweigert: abgeleitete Armzahl (N/k) statt gedruckter Armzeile - nur in der Sensitivitaet | 0.3260635117561163 | 0.10174421783732406 | 0.326901592 | -0.00083808 |
| `fd78963ffc6c` (S003/R002) | Human-AI vs Human-Human | 75/75 | `derived_equal_split` | verweigert: abgeleitete Armzahl (N/k) statt gedruckter Armzeile - nur in der Sensitivitaet | 0.10862591620692728 | 0.10486779013444662 | 0.108905117 | -0.000279201 |

## 4. Warum ein Restunterschied bleibt

Der publizierte Wert ist mit den **gedruckten** Autoren-Armen gerechnet.
Der Autorendatensatz (`daten/effects_raw.csv`) nennt fuer S003 `150/150`
je Arm, nicht 75. Die Ableitung N/k ist also **nicht** die Aufteilung,
mit der die Autoren gerechnet haben: 900 Teilnehmende verteilen sich
auf 12 Bedingungen, aber ein Vergleich fasst mehrere Bedingungen
zusammen.

| Zeile | Arme | g | SE |
|---|---|---|---|
| `bf88b0bddfd0` | 150/150 (Autoren) | 0.3269015920310254 | 0.10200573076036246 |
| `fd78963ffc6c` | 150/150 (Autoren) | 0.10890511714304749 | 0.10513733156799017 |

Der Unterschied im Punktwert kommt allein aus der J-Korrektur: sie
haengt an den Freiheitsgraden (n1 + n2 - 2). Der OR selbst ist
gedruckt und wird nicht neu geschaetzt. Ein kleiner Unterschied ist
deshalb kein Widerspruch, sondern die Folge der kleineren Arme.

## 5. Grenzen

* Die Ableitung ist eine Annahme ueber gleiche Aufteilung. Sie steht
  im Datensatz (`n_source='derived_equal_split'`) und wird im
  Hauptlauf verweigert; sie ist kein Ersatz fuer eine gedruckte Armzeile.
* Die Autoren rechnen mit geclusterten Standardfehlern und zwei
  Datenpunkten je Human-Human-Debatte. Dieses SE bildet der Lauf nicht
  nach; verglichen wird der Punktwert, nicht die Praezision.
* Ein Pool ueber beide Zeilen waere ein Pool aus einer Quelle
  (`single_cluster_gate`), nicht zwei unabhaengige Einheiten - deshalb
  steht hier kein gepoolter Wert.
