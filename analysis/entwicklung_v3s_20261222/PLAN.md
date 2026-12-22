# Plan: Entwicklungslauf Version 3 gegen Version 3 mit Skill

Festgelegt am 2026-12-22, **vor jedem Modellaufruf**. Der Lauf braucht eine eigene Freigabe.

## Zweck und Grenze

Zeigen, ob Skill und Rückfrage auf bekannten Fehlern wirken. **Kein Beleg**: Alle 43 Studien sind gesehen, und der Skill wurde aus genau diesen Fehlern gebaut.
Ein Gewinn hier ist eine notwendige, keine hinreichende Bedingung. Die 30 ungesehenen Studien bleiben unberührt.

## Aufbau

- 43 Fragen aus [erstellen.py](erstellen.py): 22 Smartphone und Schlaf (Referenz von einer KI gelesen), 21 aus dem Satz vom 2026-12-21. 29 mit gedrucktem Wert (K1), 14 ohne (O).
- Je Frage ein Aufruf Version 3 und ein Aufruf Version 3 mit Skill, Vortritt wechselt. Bleibt das Ergebnis mit Skill `offen` (mit behebbarem Grund) oder `fraglich`, folgt genau eine Rückfrage.
- **Aufrufe: 86, dazu höchstens 43 Rückfragen**, dazu höchstens ein Wiederholungsversuch je Aufruf bei Serverfehlern. Die 86 Aufrufe senden etwa 1,2 Millionen Eingabe-Token;
  jede Rückfrage sendet den Volltext erneut, also grob bis 1,8 Millionen Eingabe-Token, wenn alle 43 Rückfragen nötig wären.
- Modell, Temperatur, Tokengrenze, Senden und Journal wie im Probelauf. Prüfsummen: [prompts.json](prompts.json); Versionen: [einfrieren.py](../extraktion_v3_20261221/einfrieren.py).

## Zählweise

Aus [wertung.py](../vergleich_v3_v2/wertung.py): gedruckter Wert mit gedrucktem Vorzeichen, nur Endnullen dürfen fehlen. `offen` und `fraglich` nie richtig. Bei O ist nur die Enthaltung richtig.

- Drei Spalten: Version 3, Version 3 mit Skill **vor** der Rückfrage (erste Antwort), Version 3 mit Skill **nach** der Rückfrage. So ist zu sehen, ob der Skill-Text oder die Rückfrage wirkt.
- PMC12835080 (drei Wellen): Ein begründetes `unclear` zählt im Hauptmaß **nicht** als richtig; es steht daneben (`offen_ok`).
- `fraglich` bei gedrucktem Wert (unnötige Enthaltung, gegen die keine Rückfrage hilft) wird je Arm einzeln ausgewiesen.

- **Einigkeit**, nur beschreibend: Wie oft nennen Version 3 und Version 3 mit Skill denselben Wert, und wie oft ist er dann richtig? Das ahmt zwei Leser nach, ist aber dasselbe Modell und
  deshalb nicht unabhängig.
- Werte mit „unbelegter“ Zuordnung werden einzeln ausgewiesen.

## Geändert vor jedem Modellaufruf (2026-12-22)

Zuordnungsprüfung, Ergänzen gekürzter Beschriftungen und Rückfrage bei `fraglich` kamen nach der ersten Fassung dieses Plans dazu. Die 86 Anfragen, ihre Prüfsummen und die drei
Erfolgsbedingungen sind unverändert.

## Woran „der Skill wirkt“ gemessen wird

1. Mit Skill **mehr richtige** Fälle als ohne, über alle 43.
2. Mit Skill **nicht mehr falsche** Werte, getrennt in K1 und O.
3. Rückfragen machen **keinen** O-Fall falsch.

Trifft eins davon nicht zu, wird der Skill vor einem Lauf auf ungesehenen Studien überarbeitet oder verworfen. Die vier Studien aus dem Fehlerkatalog werden einzeln berichtet.

## Danach

Wirkt der Skill, braucht der Beleg einen eigenen Plan für die 30 ungesehenen Studien. Die alten Mindestzahlen sind dort verfehlt; das wird offen als kleinerer Satz ausgewiesen.
„Menschliches Niveau“ wird auch dann nicht behauptet: Dafür fehlt ein Vergleich mit Menschen.
