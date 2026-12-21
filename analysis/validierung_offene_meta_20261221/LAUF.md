# Laufregeln für die 42 Aufrufe

Festgelegt am 2026-12-21, vor jedem Modellaufruf. Ergänzt `BENCHMARK_PLAN.md`, ändert daran nichts. **Der echte Lauf ist nicht freigegeben.**

## Was das Modell bekommt

- Anweisung des Arms, Frage (`variable_a`, `variable_b`) und der Volltext aus PMC mit Koordinaten. Sonst nichts, auch keine PMC-Nummer.
- `lauf.py` liest die Fragen aus `fragen.csv`. Dort stehen weder Gruppe noch Kennung, Fundstelle oder Wert. Nur der Wortlaut des Maßes stammt aus der Datendatei.
- Ein Wächter im Prozess bricht ab, sobald eine Datei unter `analysis/` geöffnet wird, die nicht auf der kurzen Erlaubnisliste steht, oder irgendwo eine
  CSV- oder Excel-Datei. Datendateien, `satz.csv` und die Auswertung sind damit gesperrt. Die Prüfsummen kontrolliert vorher ein eigener Prozess.
- `prompts.json` hält die Prüfsumme jeder der 42 Anfragen fest. Weicht eine ab, wird nichts gesendet.

## Ein Aufruf

`gwdg/qwen3.5-397b-a17b`, Temperatur 0, 8192 Ausgabe-Token, JSON-Format, ohne Nachdenken; dieselbe Anfrageform wie im Programm. Der Aufruf läuft aber nicht über
`LLMEngine`, weil diese bei Zeitüberschreitung selbst wiederholt. Hier heißt einmal senden genau einmal senden. Immer nur ein Aufruf zur Zeit. Die Reihenfolge der Studien
folgt der Prüfsumme der PMC-Nummer, die Arme wechseln sich mit dem Vortritt ab.

1. Journal: „gesendet“ steht auf der Platte, **bevor** die Anfrage hinausgeht.
2. Die ganze Antwort des Anbieters geht sofort nach `lauf/roh/`, dann der Text unverändert nach `antworten/`. Erst danach folgt der nächste Aufruf.
3. Bei einem Neustart wird nichts Beantwortetes erneut gesendet. Fehlt nur die Textdatei, entsteht sie aus der gesicherten Antwort.

## Fehler

| Fall | Folge |
|---|---|
| Antwort mit Text, auch abgeschnitten oder kein JSON | gilt, wird nie wiederholt |
| Zeitüberschreitung (15 Minuten), Verbindungsabriss, Serverfehler, leere Antwort, Abbruch während des Wartens | zählt als Versuch, kann bezahlt sein; einmal nachgeholt, am Ende der Runde |
| auch der zweite Versuch scheitert | leere Datei, „technisch“ in der Auswertung |
| 429 (zu viele Anfragen) | zählt nicht als Versuch; warten wie verlangt, höchstens 5-mal, dann hält der Lauf an |
| Server nicht erreichbar, Schlüssel abgelehnt, andere 4xx, Umleitung | zählt nicht als Versuch; der Lauf hält sofort an |
| 3 gescheiterte Versuche hintereinander | der Lauf hält an, damit eine Störung nicht alle Aufrufe verbraucht |

Obergrenze: 2 Versuche je Aufruf, also höchstens 84 gesendete Anfragen. Ein zweiter gleichzeitiger Lauf ist gesperrt.

## Probelauf

`probelauf.py` startet einen nachgestellten Anbieter auf diesem Rechner und lässt `lauf.py` als eigenen Prozess gegen ihn laufen, mit den 21 echten Texten und eingebauten
Störungen, einschließlich Abschuss mitten im Aufruf. Danach läuft die eingefrorene Auswertung. Die Antworten sind vorher geplant, also steht fest, was herauskommen
muss. Alles landet in `probelauf/`, nie in `antworten/`. Wie die Codeprüfung der Version 2 auf den echten Texten urteilt, wird dabei weder ausgegeben noch aufgehoben.

## Start in zwei Schritten

Zuerst `--hoechstens 2` (ein Aufruf je Arm), dann `stand`: Modellname, Abschneiden und Token, keine Werte. Meldet der Anbieter ein anderes Modell oder ist eine
Antwort abgeschnitten, wird angehalten und berichtet. Sonst folgt der Rest. Die ersten beiden Antworten zählen und werden nicht wiederholt.

## Befehle

```
python probelauf.py                              # simuliert, kostenlos
python lauf.py bereit                            # prüft alles vor dem Start, sendet nichts
python lauf.py stand                             # was ist erledigt?
python lauf.py echt --freigegeben [--hoechstens N]   # NUR nach ausdrücklicher Freigabe; setzt einen angehaltenen Lauf fort
python auswerten_offen.py auswerten              # wenn alle 42 Dateien da sind
```
