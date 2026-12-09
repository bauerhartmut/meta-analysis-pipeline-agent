# Teil C: Armzahlen aus Tabellen (S002)

Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Jede
Zahl stammt aus dem gespeicherten Volltext oder aus der Rekonstruktions-
tabelle; der Leser prueft seine Belege gegen `fulltext[start:end]`.

Die Zuordnung Zeile -> Tabelle haengt an gedruckten Belegen: die
Ueberschrift ueber dem Zitat nennt die Studie, das Zitat nennt den
Zeitpunkt, und Tabellenkopf plus Ueberschrift nennen beides. Die
normalisierte `population`-Spalte wird dafuer nicht mehr gelesen.

## 1. Was der Textlayer als Armzahlen-Tabelle hergibt

* `Table A.2: Study 1 Balance Check: Immediate Post-Treatment` (Study 1, immediate)
  * Beleg: `Table A.2: Study 1 Balance Check: Immediate Post-Treatment | 1.5 Covariate Balance Check`
  * Bedingungen: AIchat_AIassistant, AIchat_teacher, human, placebo
  * Werte: [1272, 1250, 1305, 1323]
  * Zeilenschild `N` verschoben: ja
* `Table A.3: Study 1 Balance Check: Long-Term` (Study 1, long_term)
  * Beleg: `Table A.3: Study 1 Balance Check: Long-Term | 1.5 Covariate Balance Check`
  * Bedingungen: AIchat_AIassistant, AIchat_teacher, human, placebo
  * Werte: [836, 837, 839, 900]
  * Zeilenschild `N` verschoben: ja

Abgelehnt (mit Grund):

* `Table A.1: Study 1 Conversation Statistics` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.4: Study 1 Percentage of Missing Data by Outcome and Treatment` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.5: Study 1 Treatment Effects by Outcome` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.6: Study 1 Treatment Effects comparing AI Prompts by` - keine Kopfzeile mit Bedingungsspalten
* `Table A.7: Study 2 Conversation Statistics` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.8: Study 2 Balance Check` - Kopfzeile abgeschnitten (Variable, Chat, Human, Human, Human, Placebo, Chat, Chat, P-)
* `Table A.9: Study 2 Percentage of Missing Data by Outcome and` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.10: Study 2 Treatment Effects by Outcome and Issue` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.11: Study 2, Pooling Across Issues` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.12: Study 2 Treatment Effects among Baseline Opponents` - keine ganzzahlige Stichprobenzeile zur Kopfzeile
* `Table A.13: Study 2, Pooling Across Issues, Among Baseline Op-` - keine ganzzahlige Stichprobenzeile zur Kopfzeile

## 2. S002-Effektzeilen vor und nach der Vererbung

| Stand | Skala/Status | Zeilen |
|---|---|---|
| vorher | abgestanden: Doppel-Extraktion widersprüchlich | 6 |
| vorher | abgestanden: kein Standardfehler | 6 |
| vorher | raw:beta | 4 |
| vorher | raw:mean_diff | 18 |
| nachher | abgestanden: Doppel-Extraktion widersprüchlich | 6 |
| nachher | abgestanden: kein Standardfehler | 6 |
| nachher | hedges_g | 3 |
| nachher | raw:beta | 4 |
| nachher | raw:mean_diff | 15 |

Vererbt: 6 von 34 Zeilen. Abgestanden: 28 Zeilen.

| Zeile | Vergleich | Zeitpunkt | Arme | g | SE | danach |
|---|---|---|---|---|---|---|
| `b22ea3e0b7df` | AI chatbot vs Placebo | immediately post-treatment | 1272/1323 | 0.527792 | 0.039935 | auf `hedges_g` |
| `f8bb5ef914b7` | AI chatbot vs Placebo | five weeks | 836/900 | - | - | Doppel-Extraktion widersprüchlich |
| `05e693711920` | AI chatbot vs Placebo | immediately post-treatment | 1272/1323 | - | - | Doppel-Extraktion widersprüchlich |
| `3ad0122afdfd` | AI chatbot vs Placebo | five weeks later | 836/900 | - | - | Doppel-Extraktion widersprüchlich |
| `a497837267d4` | AI chatbot vs Placebo (immediately post-treatmen | immediately post-treatment | 1272/1323 | 0.527792 | 0.039935 | auf `hedges_g` |
| `10d8aa60ef45` | AI chatbot vs Placebo (five weeks later) | five weeks later | 836/900 | 0.309086 | 0.048299 | auf `hedges_g` |

Warum 28 Zeilen keine Tabellen-Arme bekommen:

| Grund | Zeilen |
|---|---|
| Zeitpunkt steht nicht im Zitat der Zeile | 6 |
| Vergleichsseite 'AI identifying as human' nennt 2 Arme | 6 |
| Zitat steht nicht an quote_start im Text | 6 |
| Zitat und Ueberschrift nennen verschiedene Studien (1 / 2) | 6 |
| weder Zitat noch Ueberschrift nennen die Studie; Zeile nennt ihren Zeitpunkt nicht | 4 |

## 3. Die publizierten S002-Paare

| Paar | Methode | n1/n2 (Rekonstruktion) | Autoren-g | im Text gedruckt |
|---|---|---|---|---|
| S002/R001 | Reg b/SE -> t -> SMD | 2600/1300 | 0.01760980916389173 | siehe Abschnitt 1 |
| S002/R002 | Reg b/SE -> t -> SMD | 2235/2276 | -0.07026697787718801 | siehe Abschnitt 1 |

Die Frage "wie nahe an den publizierten Werten" ist fuer diese
beiden Paare **nicht** beantwortbar, und zwar aus zwei Gruenden, die
im Lauf belegt sind: R001 wird vom Extraktor nie als `b = 0.014`
gelesen, und R002 ist eine Regression ueber Study 2, deren
Balancetabelle (A.8) eine zerstueckelte Kopfzeile hat - der Leser
steht dort absichtlich still. Die vererbten Arme gehoeren zu Study 1
(A.2/A.3) und damit zu einem anderen Schaetzer; ein Vergleich der
g-Werte waere ein Vergleich zweier Fragen.

## 4. Was `build_analysis` aus denselben Zeilen macht

`usable` = 10 Zeilen, Gruppen: binary dvs [raw:beta] (1 Zeilen), immigration support index [hedges_g] (1 Zeilen), immigration support index [raw:mean_diff] | T: five weeks (1 Zeilen), immigration support index [raw:mean_diff] | T: immediately post-treatment (2 Zeilen), pooled binary outcome [raw:mean_diff] (1 Zeilen), pooled continuous outcome [raw:mean_diff] (1 Zeilen), scale dvs [raw:beta] (1 Zeilen)

## 5. Studie

| n_total | n_treatment | n_control | n_source |
|---|---|---|---|
| None | None | None | - |

Die Studie traegt hier bewusst **keine** Armzahl: S002 druckt zwei
Tabellen (sofort und langfristig) mit verschiedenen Zahlen. Eine
Studienzahl muesste eine der beiden waehlen - das waere eine
Entscheidung, keine Lesung. Die Arme stehen deshalb an der Zeile
(`n_source='table_reported'`), mit Kopfzeilen-Beleg in der Tabelle.

