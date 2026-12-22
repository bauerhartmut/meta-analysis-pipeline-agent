# Ergebnis: Version 3 gegen Version 3 mit Skill auf 100 ungesehenen Studien

Lauf vom 2026-12-22 nach [PLAN.md](PLAN.md), ein Durchgang, ein Modell (`gwdg/qwen3.5-397b-a17b`), Versionen und Auswertung unverändert seit vor dem Lauf. 200 Antworten und 14 Rückfragen, alle beantwortet;
drei Anfragen scheiterten zuerst mit HTTP 502, drei wurden zuerst mit HTTP 429 (zu viele Anfragen) nicht angenommen; alle sechs wurden danach beantwortet. Eine Antwort der ersten Runde und eine Rückfrage waren abgeschnitten.

## Hauptergebnis

| | Version 3 | mit Skill |
|---|---|---|
| ausgegebene Werte | 63 | 60 |
| **davon falsch** | **9** | **0** |
| Fehlerrate, obere 95-%-Grenze (einseitig) | 23,6 % | **4,9 %** |
| gedruckte Werte gefunden (75) | 54 (72 %) | **60 (80 %)**, Bereich 69 bis 88 % |
| richtig enthalten, schwer (O, 13) | 9 | **13** |
| richtig enthalten, leicht (F, 12) | 8 | **12** |
| **richtig zusammen (100)** | **71** | **85** |

- **Das Fehlerziel ist erreicht, knapp:** Obergrenze 4,9 % bei verlangten 5 %. Ein einziger falscher Wert hätte es verfehlt.
- **Insgesamt ist der Skill nachweisbar besser:** 17 Fälle nur mit Skill richtig, 3 nur ohne, McNemar p = 0,003, und nicht mehr falsche Werte. 8 der 17 sind richtige Enthaltungen.
- **Beim Finden allein ist der Vorsprung nicht gesichert:** 9 gegen 3 Fälle, p = 0,15 (nach dem Lauf zusätzlich gerechnet).
- Gesamtwerte: 33 gegen 34 von 42. Teilmaße: 21 gegen 26 von 33. Der Unterschied beim Finden liegt vor allem bei Teilmaßen.
- **Vor** der Rückfrage hatte der Skill 84 richtig und 0 von 59 falsch. Von 14 Rückfragen half eine (PMC8516302), keine schadete; 13 zählen, die vierzehnte (PMC11864526) wurde abgeschnitten.

## Die neun falschen Werte der Version 3, am Text angesehen

- **Sechs ohne gedruckten Wert:** Das Modell nahm statt der gefragten eine ganz andere Variable, etwa „Job Insecurity“ für Griffkraft. Das prüft Version 3 nicht. Der Skill enthielt sich jedes Mal.
- **PMC8516302:** Gesamtwert der Bindung statt des gefragten Teilmaßes. **PMC10370735:** falsche Spalte.
- **PMC7735630: Fehler in unserem Satz.** Die Arbeit druckt das Paar für zwei Teilstudien; mein Doppel-Check übersah es wegen eines Tippfehlers in der Tabelle („Family Sizie“). Version 3 nannte den Wert der
  ersten Studie, der Skill enthielt sich zu Recht und nannte beide Werte.

## Fehler im Satz

Zwei der 75 Fragen waren nicht eindeutig; beide hat das Modell mit Skill offengelassen:

- **PMC7735630:** zwei Teilstudien, siehe oben.
- **PMC8274863:** Ich fragte nach der „Wirksamkeit“ der Neubewertung, die Tabelle druckt laut Anmerkung aber die mittlere Belastung. Die Enthaltung war berechtigt.

**Bereinigt, neben dem Hauptergebnis:** Version 3 mit 8 falschen von 62, Skill mit 0 von 60; gefunden 54 und 60 von 73. Am Urteil ändert sich nichts.

Nachprüfung nach dem Lauf: Alle Tabellen der 75 Arbeiten wurden tippfehlertolerant nach beiden Beschriftungen durchsucht. Außer PMC7735630 fand sich ein zweiter Koeffizient nur in PMC13436728
(0,551 in der Tabelle zur Diskriminanzvalidität, .539 in der eigentlichen Korrelationstabelle). Beide Fassungen nannten den Wert der Korrelationstabelle; der Fall bleibt.

## Warum dem Skill 15 Werte fehlen

| Ursache | Fälle |
|---|---|
| Modell nannte beide Beschriftungen richtig, **der Code fand die Zelle nicht** (leere Spiegelzelle, Fußnotenziffer, nummerierte oder doppelte Spalten, Spalten ohne Kopf) | 7: PMC10038312, PMC11198856, PMC6336322, PMC13160334, PMC9621443, PMC9013477, PMC9477296 |
| Modell nannte beide Beschriftungen richtig, **die Zuordnungsprüfung schlug falsch an** | 4: PMC13674726, PMC7098388, PMC12129150, PMC11864526 |
| Modell enthielt sich, weil die Anweisung Gesamtwerte verlangt | 2: PMC5894964, PMC7665789 |
| Frage nicht eindeutig (siehe oben) | 2: PMC7735630, PMC8274863 |

**11 der 15 sind Grenzen im Code.**

**Die Zuordnungsprüfung hat genutzt und geschadet.** In PMC8516302 stoppte sie den falschen Wert −0,72, die Rückfrage führte dann zum richtigen −0,62. Dafür blockierte sie vier richtige Werte. Ohne sie wäre in der
ersten Antwort 1 von 64 Werten falsch gewesen und das Fehlerziel verfehlt. Sie gehört deshalb verfeinert, nicht abgeschaltet.

## Was das Ergebnis nicht sagt

- **Kein „menschliches Niveau“:** Es gibt keinen Vergleich mit Menschen.
- Geprüft wurde nur das Finden einer Korrelation zu zwei benannten Variablen.
- 92 der 100 Arbeiten stammen aus PLOS ONE. In den Satz kamen nur Matrizen, die der Prüfcode versteht und deren Rohdaten beiliegen. Bei Tabellen anderer Verlage kann es schlechter sein.
- Die Fragen hat eine KI formuliert, ohne die Werte zu sehen. Werte nur im Fließtext kommen kaum vor.
- Zwölf der 25 Fälle ohne Wert sind leicht.
- **Der Satz ist verbraucht.** Ändert sich v3s jetzt, braucht die neue Fassung neue Studien. 3.472 Arbeiten der Suche sind noch nicht durchgesehen.

**Codestand dieses Laufs: Commit `dbce001`.** Danach wurde die Fassung mit Skill geändert. `auswerten.py` hier nicht erneut starten; es würde mit dem neuen Code rechnen.
