# Plan: Entwicklungslauf Version 3 gegen Version 3 mit Skill

Festgelegt am 2026-12-22, **vor jedem Modellaufruf**. Der Lauf braucht eine eigene Freigabe.

## Zweck und Grenze

Zeigen, ob Skill und Rückfrage auf bekannten Fehlern wirken. **Kein Beleg**: Alle 43 Studien sind gesehen, und der Skill wurde aus genau diesen Fehlern gebaut.
Ein Gewinn hier ist eine notwendige, keine hinreichende Bedingung. Die 30 ungesehenen Studien bleiben unberührt.

## Aufbau

- 43 Fragen aus [erstellen.py](erstellen.py): 22 Smartphone und Schlaf (Referenz von einer KI gelesen), 21 aus dem Satz vom 2026-12-21. 29 mit gedrucktem Wert (K1), 14 ohne (O).
- Je Frage ein Aufruf Version 3 und ein Aufruf Version 3 mit Skill, Vortritt wechselt. Bleibt das Ergebnis mit Skill `offen` und hat der Grund einen Satz, folgt genau eine Rückfrage.
- **Aufrufe: 86, dazu höchstens 43 Rückfragen**, dazu höchstens ein Wiederholungsversuch je Aufruf bei Serverfehlern. Erwartet etwa 1,2 Millionen Eingabe-Token.
- Modell, Temperatur, Tokengrenze, Senden und Journal wie im Probelauf. Prüfsummen: [prompts.json](prompts.json); Versionen: [einfrieren.py](../extraktion_v3_20261221/einfrieren.py).

## Zählweise

Aus [wertung.py](../vergleich_v3_v2/wertung.py): gedruckter Wert mit gedrucktem Vorzeichen, nur Endnullen dürfen fehlen. `offen` und `fraglich` nie richtig. Bei O ist nur die Enthaltung richtig.

## Woran „der Skill wirkt“ gemessen wird

1. Mit Skill **mehr richtige** Fälle als ohne, über alle 43.
2. Mit Skill **nicht mehr falsche** Werte, getrennt in K1 und O.
3. Rückfragen machen **keinen** O-Fall falsch.

Trifft eins davon nicht zu, wird der Skill vor einem Lauf auf ungesehenen Studien überarbeitet oder verworfen. Die vier Studien aus dem Fehlerkatalog werden einzeln berichtet.

## Danach

Wirkt der Skill, braucht der Beleg einen eigenen Plan für die 30 ungesehenen Studien. Die alten Mindestzahlen sind dort verfehlt; das wird offen als kleinerer Satz ausgewiesen.
„Menschliches Niveau“ wird auch dann nicht behauptet: Dafür fehlt ein Vergleich mit Menschen.
