# Stand am 2026-12-22, Ende der Sitzung

- **Lauf vollständig:** 86 von 86 Antworten und 4 von 4 Rückfragen, keine leer, keine abgeschnitten. 94 gesendete Anfragen, 4 davon mit Fehler 503 gescheitert und je einmal nachgeholt.
  1.272.791 Eingabe- und 86.333 Ausgabe-Token, Modell gwdg/qwen3.5-397b-a17b. Der Lauf hielt nach drei 503-Fehlern an und wurde nach zehn Minuten fortgesetzt.
- **Noch nicht ausgewertet.** Kein Wert wurde angesehen. Version 2, 3 und 3 mit Skill sind ausgeschaltet und seit `c9bc934` unverändert.
- Antworten und Journal liegen nur lokal in `antworten/` und `lauf/`.

## Morgen, in dieser Reihenfolge

1. `python analysis/extraktion_v3_20261221/einfrieren.py` muss „unveraendert: 19 Dateien“ melden.
2. `python analysis/entwicklung_v3s_20261222/auswerten.py` (kostenlos), dann ERGEBNIS.md nach den drei Bedingungen in [PLAN.md](PLAN.md) schreiben.
3. Ganze Testsuite nacheinander: `python scripts/pruefe_tests_nacheinander.py`. Sie lief nach `c9bc934` noch nicht.
4. Entscheidung des Nutzers: Skill überarbeiten, verwerfen oder einen eigenen Plan für die 30 ungesehenen Studien.
