# Plan: Testlauf auf dem zweiten Satz aus Rohdaten

Festgelegt am 2026-12-22, **vor jedem Modellaufruf und bevor Satz und Fragen feststehen**. Freigabe des Nutzers für Läufe über Tudagpt2 liegt vor. Version 3 und v3s bleiben im Programm ausgeschaltet. Auswahl nach [REGELN.md](REGELN.md).

## Lauf

Nur ein Arm: Version 3 mit Skill (v3s), zweite Fassung, eingefroren in Commit `d973047`. Je Frage ein Aufruf und höchstens eine Rückfrage. Modell und Einstellungen wie im ersten Testlauf. Der Satz wird genau einmal gemessen.

## Hauptfragen

1. **Wie oft ist ein ausgegebener Wert falsch?** Falsche Werte geteilt durch alle ausgegebenen, exakte obere 95-%-Grenze (einseitig). Ziel: höchstens 5 %. Erreicht nur, wenn die **obere Grenze** darunter liegt.
   Dafür nötig: 59 ausgegebene Werte bei 0 Fehlern, 93 bei einem, 124 bei zwei.
2. **Wie viele gedruckte Werte werden gefunden?** Richtige Werte durch alle K1-Fälle, exakter 95-%-Bereich. Gesamtwerte und Teilmaße zusätzlich getrennt.
3. **Wie oft wird ohne gedruckten Wert richtig enthalten?** O und F getrennt.

Zählweise wie in [wertung.py](../vergleich_v3_v2/wertung.py): gedruckter Wert mit Vorzeichen, `offen` und `fraglich` nie richtig, alle Fälle im Nenner. Alle drei Antworten auch getrennt nach PLOS ONE und anderen Zeitschriften, ohne Test.

## Nebenfrage

Hilft die Codeänderung? Beide Fassungen (`dbce001` und die jetzige) lesen **dieselben ersten Antworten**, ohne Rückfrage. Gepaart ausgezählt, „nachgewiesen“ nur bei McNemar p < 0,05. Die Anweisung an das Modell ist in beiden Fassungen gleich.

## Danach

- Jeder falsche Wert wird am Text angesehen. Ist eine Referenz oder Frage fehlerhaft oder mehrdeutig, **bleibt das Hauptergebnis stehen**; die bereinigte Zahl steht daneben, mit Begründung je Fall.
- Der Satz ist danach verbraucht. Eine Codeänderung wegen dieses Laufs braucht einen neuen Satz.
- Ein gutes Ergebnis aktiviert nichts. Darüber entscheidet der Nutzer.
- „Menschliches Niveau“ wird nicht behauptet: Ein Vergleich mit Menschen fehlt.
