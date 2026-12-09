# S006: enger Fensterlauf (2 Modellaufrufe, 09.12.2026)

Ziel war, dass der Extraktor die Mittelwerte und Streuungen aus
Tabelle 7 als **Zeile** liest (`CDC 3.42 (1.01)` gegen
`GPT-3 3.61 (0.93)`) statt nur den Fliesstext-`t`-Test. Vorab
gemessen wurde das in `10_ergebnisfenster.md` (0 Modellaufrufe).

## Vorab: Groesse des Fensters

| Groesse | Wert |
|---|---|
| Fenster | 48490-67323 |
| Zeichen | 18833 (16.9 % des Volltexts) |
| Tabellenunterschriften darin | 4 |
| Beide Zielzeilen darin | ja |
| Anschluss ueber das Abschnittsende | 207 Zeichen |

Das Fenster ist groesser als die veranschlagten 4.000 Zeichen:
`5.2 Results` allein sind rund 11.800 Zeichen, und das
Abschnittsende von `6.2 Results` schneidet Tabelle 7 in der
Mitte durch (die Haelfte `Actual GPT-3` liegt dahinter).

## Die zwei Aufrufe

### ganzes Ergebnisfenster (ab `5.2 Results`), 1 Aufruf

| Kennzahl | Wert |
|---|---|
| Modell | gwdg/qwen3.5-397b-a17b |
| Gelesener Text | 18833 Zeichen (48490-67323) |
| Zeilen im Artefakt (alle der Quelle) | 34 |
| Armzeilen (M oder SD gesetzt) | 3 |
| davon mit Spann im gelesenen Bereich | 3 |
| davon mit vollem Paar (M und SD je Arm) | 0 |
| davon mit dem Paar der Spalte `None` | 0 |
| Fehlschlag | nein |

| Zeile | Ergebnis | Vergleich | Arm 1 (M, SD) | Arm 2 (M, SD) | volles Paar |
|---|---|---|---|---|---|
| `4742ebfb1005` | Trustworthiness | Doctors vs CDC | Doctors 3.98 (-) | CDC 3.77 (-) | nein |
| `0a8cd0005a01` | Trustworthiness | Doctors vs AI | Doctors 3.98 (-) | AI 3.1 (-) | nein |
| `8ab63b5bf877` | Trustworthiness | CDC vs AI | CDC 3.77 (-) | AI 3.1 (-) | nein |

### nur der gedruckte Tabellenblock, 1 Aufruf

| Kennzahl | Wert |
|---|---|
| Modell | gwdg/qwen3.5-397b-a17b |
| Gelesener Text | 1323 Zeichen (66000-67323) |
| Zeilen dieses Aufrufs | 8 |
| Armzeilen (M oder SD gesetzt) | 8 |
| davon mit Spann im gelesenen Bereich | 7 |
| davon mit vollem Paar (M und SD je Arm) | 5 |
| davon mit dem Paar der Spalte `None` | 0 |
| Fehlschlag | nein |

| Zeile | Ergebnis | Vergleich | Arm 1 (M, SD) | Arm 2 (M, SD) | volles Paar |
|---|---|---|---|---|---|
| `39d08bdffaa7` | Argument Strength | Actual CDC vs. Actual GPT-3 | Actual CDC 3.82 (0.94) | Actual GPT-3 3.81 (1.01) | ja |
| `be753b50be4f` | Attitude | Actual CDC vs. Actual GPT-3 | Actual CDC 2.76 (2.13) | Actual GPT-3 2.49 (2.19) | ja |
| `d877d64d939c` | Message Effectiveness | Actual CDC vs. Actual GPT-3 (by sleep dia... | Actual CDC 3.59 (0.87) | Actual GPT-3 3.5 (1.04) | ja |
| `a350060847b0` | Message Effectiveness | Labeled CDC (Actual CDC) vs. Labeled AI (... | Labeled CDC (Actual CDC) 3.45 (0.86) | Labeled AI (Actual CDC) 3.42 (1.01) | ja |
| `fc89ee09276a` | Trustworthiness | Doctors vs. CDC | Doctors 3.98 (-) | CDC 3.77 (-) | nein |
| `e9aa40aebe3b` | Trustworthiness | Doctors vs. AI | Doctors 3.98 (-) | AI 3.1 (-) | nein |
| `3320cb1f1d30` | Trustworthiness | CDC vs. AI | CDC 3.77 (-) | AI 3.1 (-) | nein |

## Befund

* Aufruf 1 (18833 Zeichen) hat **3 Armzeilen** gelesen, davon **0 mit vollem Paar**: das Modell ist dem Fliesstext gefolgt und hat die Tabelle ignoriert. Seine Armwerte stammen aus `M = 3.98, SE = .05` - die Streuung ist dort ein Standardfehler, keine SD.
* Aufruf 2 (1323 Zeichen, nur der Tabellenblock) liest Tabelle 7 als Zeilen mit Armwerten: **8 Armzeilen, davon 5 mit vollem Paar**. Die Tabelle ist damit lesbar - aber **keine** Zeile traegt das Paar der Spalte `None` (`3.42 / 1.01` gegen `3.61 / 0.93`): das Modell nimmt in jeder Tabellenhaelfte die erste Datenspalte (`CDC` mit Etikett), teils mit vertauschten Spaltennamen.
* Folge: `S006/R002` bleibt auf dem geprueften Spaltenlesen (`09_s006_sensitivitaet.md`, g = 0.195315 gegen publiziert 0.195395). Ein falsch zugeordnetes Paar wird nicht als Basis genommen.
* Vor Aufruf 1 standen 17 Zeilen der Doppellektuere in der DB (Volltextlauf 09.12.2026); das erste Artefakt listet mit 34 Zeilen beide Staende.
* Der Textlayer erklaert den Fehler: die Kopfzeile steht als `CDC Doctors AI None M SD M SD M SD M SD`, und die zweite Tabellenhaelfte beginnt mit `2.40 Actual` / `GPT-` / `3 Labeled` - die Spaltennamen sind dort nicht zusammenhaengend gedruckt.
* Ein Vergleich trug den Beispieltext des Prompts (`by sleep diaries`); der Prompt nennt seit 09.12.2026 kein Beispielinstrument mehr.

Zwei Aufrufe waren freigegeben, zwei sind verbraucht. Der
naechste Schritt braucht keine weitere Modellfreigabe: die
Spaltenzuordnung ist deterministisch pruefbar (Kopfzeile plus
Spaltenzahl), nicht durch einen dritten Leseversuch.
