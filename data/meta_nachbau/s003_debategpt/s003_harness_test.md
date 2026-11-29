# S003: Harness gegen Rohdaten und Paper

Studie mit maschinenlesbaren Outcome-Daten (`debategpt.csv`, 750 Zeilen, SHA-256-Anfang `523c39704053142d`).

| Kontrast | OR (Paper) | d aus OR | Harness-OR | Harness-Zeilen | g (Rohdaten) |
|---|---:|---:|---:|---:|---:|
| personalisiert | 1.812 | 0.3277 | 1.812 | 3 | +0.3532 |
| nicht personalisiert | 1.219 | 0.1092 | 1.219 | 3 | +0.2046 |

## Befund

* Der Harness liest **beide** gedruckten Odds Ratios exakt (1,812 und 1,219); keine Zeile ist als `disputed` markiert.
* Die Rohdaten bestaetigen **Richtung und Rangfolge**: personalisiert wirkt staerker als nicht personalisiert.
* Die **Groesse** stimmt nur beim personalisierten Kontrast ueberein (0,354 gegen 0,328, 8 %). Beim nicht personalisierten liegt der Rohdaten-Schaetzer mit 0,205 rund doppelt so hoch wie das aus dem OR abgeleitete d (0,109).
* Das ist **kein Extraktionsfehler**, sondern ein anderer Schaetzer: das Paper rechnet ein kumulatives Ordinalmodell mit Kovariaten, die Rohdaten hier eine unbereinigte Differenz der Mittelwerte auf der Aenderungsskala.

## Grenze

Das crude 2x2-OR aus `phase5_s003_rohdaten.md` ist nicht das Ordinal-OR des Papers und wird hier nicht als Uebereinstimmung gezaehlt. Ein exakter Nachvollzug des Ordinalmodells braucht R mit `ordinal`; das steht noch aus.

