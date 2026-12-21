# Validierungssatz „Korrelationen aus offenen Metaanalysen“

Stand 2026-12-21: fertig und eingefroren. **Kein Modellaufruf, Version 2 ist aus.** Der Lauf wartet auf eine ausdrückliche Freigabe.

| Datei | Inhalt |
|---|---|
| `REGELN_ERWEITERUNG.md` | Datensätze und Regeln, festgelegt vor der Auswahl |
| `BENCHMARK_PLAN.md` | Aufbau, Vorzeichen, Klassen, Erfolg, Grenzen |
| `satz.csv` | 21 Studien mit Frage und Fundstelle, ohne Werte |
| `studienliste.csv` | jede geprüfte neue Arbeit mit Grund für Aufnahme oder Ausschluss |
| `auswahl_erweitert.py`, `auswerten_offen.py` | Auswahl und Auswertung, Tests jeweils in `test_*.py` |
| `kontrolle_ohne_wert.py` | Kontrolle, ob bei den O-Studien wirklich kein Wert gedruckt ist |
| `einfrieren_offen.py`, `pruefsummen.json` | prüft, ob seit dem Einfrieren etwas verändert wurde |

`quelle/`, `volltexte/` und `antworten/` bleiben lokal (keine erklärte Lizenz bzw. fremde Texte).

```
python einfrieren_offen.py              # alles unverändert?
python auswerten_offen.py referenz      # Referenz eindeutig? Nennt keine Werte
python auswerten_offen.py auswerten     # erst nach dem freigegebenen Lauf
```
