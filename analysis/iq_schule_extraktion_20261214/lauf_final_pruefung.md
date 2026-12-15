# Finaler Lauf 20261215_115030 (27B, hybrid): Telemetrie und Zeilenprüfung

Stand: 15.12.2026, 12:44. Der Lauf wartet in der Review. Geprüft hat
Claude, gegen den Volltext. Die menschliche Review steht noch aus.

## Telemetrie

- **Modell:** `hessian.ai/Qwen3.8-27B`. Suche: 61 Treffer mit der
  gespeicherten Suchstrategie.
- **Volltexte:** 113 aus früheren Läufen, 2 Fehler auch nach dem Nachlauf.
  Der Nachlauf kostete rund 7 Minuten.
- **API:** kein 429, kein 502.
- **Zitatrand:** 5 Zeilen haben ihren Span zurückbekommen.
- **Extraktion:** 20 Studien, davon 8 ohne Zeilen. 7 dieser 8 lieferten
  auch gestern mit 27B keine Zeile. PMC11391039 hatte gestern 23 Zeilen,
  aber kein r.
- **Review:** 5 Zeilen. Der gestrige echte Lauf hatte 1 Zeile, die
  Nachstellung mit engen Begriffen ergab 5 Studien.

## Prüfung der 5 Review-Zeilen gegen den Volltext

| Studie | r | n | Befund | Empfehlung |
|---|---|---|---|---|
| PMC9465416 | 0,18 | 212 | ✓ wie gestern | freigeben |
| PMC7589140 | 0,22 | 82 | ✓ IQ-Spalte, 22 + 60 Kinder | freigeben |
| PMC9036222 | 0,39 | 1964 | n falsch: Die Tabelle druckt 421 | n = 421 korrigieren |
| PMC12470879 | 0,31 | 695 | Teilgruppe „mit Migrationshintergrund“, n dort 226 + 149 = 375; 375 steht nicht im Text. Die Gesamtstichprobe druckt r(IQ, Notendurchschnitt) = −0,27 bei n = 695 (deutsche Noten, also +0,27 für Leistung). | ablehnen |
| PMC13230833 | 0,306 | 221 | **falsches Variablenpaar:** körperliche Aktivität T1 ↔ kognitive Fähigkeit T2. Richtig wäre kognitive Fähigkeit ↔ Schulleistung (0,439, Tabelle). | ablehnen |

**Fehlgriff im Zieltor (PMC13230833):** Die Zeile nennt „cognitive ability“
im Vergleich und „academic performance“ im Outcome-Text. Das Zieltor prüft
nicht, ob die Exposition **eine der beiden Variablen der Korrelation** ist.
Das ist offen für eine neue Regel.

**PMC5175510 fehlt:** Das Modell benennt das Outcome diesmal „Mid-year
Arabic score“. Das Outcome-Tor kennt Schulfachnoten nicht, 7 Zeilen
landen zusätzlich in Quarantäne. Gestern hieß dasselbe Outcome „Academic
achievement (Arabic)“. Die Benennung durch das Modell schwankt also.

## Pool bei empfohlener Review (k = 3)

PMC9465416 (0,18; 212), PMC7589140 (0,22; 82), PMC9036222 (0,39; 421):
r = **0,278**, 95 %-KI (HKSJ) −0,036 bis 0,542, I² = 75,7 %. Das Intervall
schließt 0 ein. Bei k = 3 ist HKSJ sehr breit.
