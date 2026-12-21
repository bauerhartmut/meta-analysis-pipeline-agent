# Vergleichslauf Version 3 gegen Version 2: Werkzeug, noch ohne Testsatz

Gebaut am 2026-12-22, **vor jedem Vergleichslauf und ohne Modellaufruf**. Es fehlt ein ungesehener Testsatz: Der Satz in
[validierung_v3_20261221](../validierung_v3_20261221/SUCHE.md) endete mit Stopp.

| Datei | Zweck |
|---|---|
| [vergleich.py](vergleich.py) | je Frage ein Aufruf je Arm (v2, v3), Arme wechseln sich mit dem Vortritt ab. Senden, Journal, Sicherung und Wiederholung aus dem Lauf vom 2026-12-21, unverändert. Sendet nur, wenn [einfrieren.py](../extraktion_v3_20261221/einfrieren.py) keine Abweichung meldet und jede Anfrage ihrer Prüfsumme gleicht. |
| [wertung.py](wertung.py) | Zählweise und Urteil aus [BENCHMARK_PLAN.md](../validierung_v3_20261221/BENCHMARK_PLAN.md): `offen` und `fraglich` nie richtig, alle Fälle im Nenner, Kriterien 1 bis 4, McNemar in K, K1 und K2 getrennt, mildere Nebenrechnung daneben. |
| `test_*.py` | erfundene Antworten und eine Simulation gegen den nachgestellten Anbieter |

Der Lauf liest nur `fragen.csv` mit genau den Spalten `pmcid;variable_a;variable_b;welle` und die Volltexte. Gruppe und Referenzwert dürfen dort nicht stehen.

Ein echter Lauf braucht drei Dinge: einen eingefrorenen, ungesehenen Testsatz, die Prüfsummen seiner Anfragen und eine eigene Freigabe.
