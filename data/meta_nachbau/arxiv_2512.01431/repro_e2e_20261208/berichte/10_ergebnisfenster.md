# Enges Ergebnisfenster: Groesse und Abdeckung (0 Modellaufrufe)

Geprueft wird, ob ein Fenster ab dem Ergebnisabschnitt die gedruckte
Tabelle der berichteten Effekte wirklich enthaelt. Regeln: das Fenster
beginnt am ersten Ergebnisabschnitt, endet an dessen Abschnittsende
und greift hoechstens 2500 Zeichen weiter bis zur letzten gedruckten
Zahlenzeile (`reading.ergebnisfenster`).

| Studie | Volltext | Fenster | Anteil | Tabellen | Zahlenzeilen |
|---|---|---|---|---|---|
| S006 | 111337 | 48490-67323 (18833 Zeichen) | 16.9 % | 4 | 9 |
| S004 | 87876 | -1--1 (0 Zeichen) | 0.0 % | 0 | 0 |

Tabellen im Fenster:

* S006: `Table 4. Message ratings by creator and vaccination status Creator CDC GPT-` (49565-49640)
* S006: `Table 5. Regression: Demographics and message ratings DVs Argument strength Message effect` (53265-53400)
* S006: `Table 6. LIWC: CDC versus GPT-3 linguistic composition Condition N Mean Std. Error Mean t ` (56528-56656)
* S006: `Table 7. Message ratings by source and creator Actual CDC Labeled CDC Doctors AI None M SD` (66852-67101)
* S004: keine Tabellenunterschrift im Fenster.

## Zielwerte im Fenster

| Studie | Zielwert | Span | im Fenster |
|---|---|---|---|
| S006 | M/SD CDC-Seite (Tabelle 7, Spalte None) `Msg. Eff. 3.59 0.87 3.45 0.86 3.45 0.93 3.42 1.01` | 18468-18517 | ja |
| S006 | M/SD GPT-3-Seite (Tabelle 7, Spalte None) `Msg. Eff. 3.50 1.04 3.47 0.96 3.28 0.95 3.61 0.93` | 18684-18733 | ja |
| S004 | M/SD Policy Support (Study 2, Tabelle) `4.21 (0.51)      4.17 (0.62)` | - | nein |
| S004 | M/SD Behavioral Intention (Study 3, Tabelle) `3.85 (0.87)` | - | nein |

## Gegenprobe: bisheriger Weg (`reading.fenster`, 24.000 Zeichen)

| Studie | Fenster | Bereich | Zeichen | abgeschnitten | Ziele drin |
|---|---|---|---|---|---|
| S006 | context | 22255-32918 | 10663 | ja | nein |
| S006 | results | 24922-37941 | 13019 | ja | nein |
| S004 | full_text | 0-24000 | 24000 | ja | nein |

## Eingrenzung durch `select_text_for_effects`

| Studie | Fenster bleibt ganz | Zeichen nach Auswahl | Ziele drin |
|---|---|---|---|
| S006 | ja | 18833 | ja |
| S004 | - | - | - |

## Befund

* S006: 18833 Zeichen, beide Tabellenzeilen im Fenster: ja. Das Fenster ist **groesser** als die veranschlagten 4.000 Zeichen - `5.2 Results` allein sind 38767 Zeichen (Abschnitte 24922-63689). Ein 4.000-Zeichen-Fenster nur um die Tabellen (ca. 63323-67323) wuerde `5.2 Results` verlieren; deshalb liest der Nachlauf den ganzen Ergebnisbereich von `5.2 Results` bis zum Tabellenende.
* S004: keine Ergebnisspalte in der Abschnittskarte (16 Abschnitte, alle Seitenbloecke). Das Fenster ueber die Karte bleibt leer; die gedruckten Armzeilen stehen im Block `chatgpt narrative preprint 6` (25726-37089, 11363 Zeichen), beide Zielwerte darin: ja. Eine Fensterung ueber die Karte ist hier nicht moeglich, nur ueber die Stelle der Tabelle.
