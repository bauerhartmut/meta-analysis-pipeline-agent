# Plan: Testlauf auf dem Satz aus Rohdaten

Festgelegt am 2026-12-22, **vor jedem Modellaufruf**. Freigabe des Nutzers vom selben Tag, im Voraus, für Läufe über Tudagpt2. Version 3 und v3s bleiben im Programm ausgeschaltet.

## Satz

100 ungesehene Arbeiten, je eine Frage: 75 mit gedrucktem Wert (K1), 13 schwere und 12 einfache ohne Wert (O, F). Auswahl nach [REGELN.md](REGELN.md): 6.000 Arbeiten durchgesehen, 162 Matrizen durch Rohdaten
bestätigt, 97 davon zulässig, die ersten 75 nach Hash genommen, dabei 8 aus inhaltlichen Gründen übersprungen (`VERWORFEN` in `fragen_wortlaut.py`). Gegenproben: 6 von 22.544. 92 der 100 Arbeiten stammen aus PLOS ONE.

## Lauf

Version 3 gegen Version 3 mit Skill (v3s), je Frage ein Aufruf je Arm, Vortritt wechselt, dazu höchstens eine Rückfrage bei v3s. 200 Aufrufe plus höchstens 100 Rückfragen, etwa 3 Millionen Eingabe-Token.
Modell und Einstellungen wie im Entwicklungslauf. Beide Versionen unverändert auf dem eingefrorenen Stand, auch mit den vier bekannten Schwächen im Code.

## Zählweise

Wie in [wertung.py](../vergleich_v3_v2/wertung.py): gedruckter Wert mit Vorzeichen, `offen` und `fraglich` nie richtig, alle 100 Fälle im Nenner.

**Hauptfragen, je Arm:**

1. **Wie oft ist ein ausgegebener Wert falsch?** Falsche Werte geteilt durch alle ausgegebenen, mit exakter oberer 95-%-Grenze (einseitig). Ziel: höchstens 5 %. Erreicht ist es nur, wenn die **obere Grenze** darunter liegt.
2. **Wie viele der 75 gedruckten Werte werden gefunden?** Mit exaktem 95-%-Bereich.
3. **Wie oft wird ohne gedruckten Wert richtig enthalten?** O und F getrennt.

**Vergleich:** Der Skill gilt als besser, wenn er mehr der 100 Fälle richtig hat und nicht mehr falsche Werte ausgibt. „Nachgewiesen“ heißt es nur bei McNemar p < 0,05 über alle 100.

## Danach

- Jeder falsche Wert wird am Text angesehen. Erweist sich eine Referenz oder Frage als fehlerhaft oder mehrdeutig, **bleibt das Hauptergebnis stehen**; die bereinigte Zahl steht daneben, mit Begründung je Fall.
- Der Satz ist danach verbraucht. Die übrigen zulässigen Arbeiten und die nicht durchgesehenen 3.472 bleiben für einen nächsten Satz.
- „Menschliches Niveau“ wird nicht behauptet: Ein Vergleich mit Menschen fehlt.

## Berichtigung vor dem ersten Aufruf (2026-12-22)

Nach dem ersten Einfrieren wurden für alle 75 Fälle sämtliche Datenspaltennamen mit den gedruckten Namen verglichen und der Text nach einem anderen Koeffizienten für dasselbe Paar abgesucht. Werte waren dabei
verdeckt, kein Modell gefragt. Kein Zeilenversatz, kein widersprechender Zweitwert. Drei Fälle entfallen, weil Referenz oder Frage nicht eindeutig ist, nicht wegen Schwierigkeit:

- **PMC8158923:** Zeile „AGB“ passt zur Datenspalte der Stammmasse, die eine eigene Zeile hat.
- **PMC7846014:** Die Legende nennt für LLSE die oberen statt der unteren Gliedmaßen.
- **PMC5757924** (Nachrücker): Die Datenspalten heißen anders als die gedruckten Teilmaße.

Es rücken die nächsten nach Hash nach. Dazu kommt die Kennzeichnung `teilmass`: Die Anweisung der Version 3 verlangt Gesamtwerte; bei Fragen nach einem Teilmaß kann sie zur Enthaltung führen.
Die Fundquote wird deshalb zusätzlich getrennt ausgewiesen. **Hauptmaß bleiben alle 75.**

## Nachtrag nach dem Lauf (2026-12-22)

„Kein widersprechender Zweitwert“ oben war zu weit gefasst: Vor dem Lauf wurden nur Sätze durchsucht, nicht die übrigen Tabellen. PMC7735630 druckt das Paar in zwei Tabellen. Einzelheiten in [ERGEBNIS.md](ERGEBNIS.md).
