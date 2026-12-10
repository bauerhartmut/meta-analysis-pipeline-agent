# Schritt 4: Doppellektuere und Zitat-Span-Pruefung

Jede Studie wird zweimal unabhaengig gelesen. Jede Zeile traegt das woertliche Zitat; `validation.run_validation` prueft den Zeichenbereich erneut (`fulltext[start:end] == quote`).

| PMCID | Zeilen | Modellaufrufe | Fehlschlag |
|---|---|---|---|
| PMC4957928 | 35 | 3 | - |
| PMC11186684 | 22 | 2 | - |
| PMC7712529 | 4 | 2 | - |
| PMC4429329 | 12 | 3 | - |
| PMC9540995 | 15 | 3 | - |
| PMC2077107 | 0 | 2 | - |
| PMC9984261 | 2 | 2 | - |
| PMC10717277 | 4 | 2 | - |

## Quarantaene: Wert ohne verifizierten Zitatbeleg

3 Zeilen tragen eine Zahl, deren Zitat nicht zeichengleich im Text steht. Sie bleiben sichtbar und werden nicht gepoolt.

- `ea28d02b6cfc` pmc:PMC9540995: Pain scores
- `5c0e10cd1bb1` pmc:PMC9540995: Pain scores
- `d2a81e10d7ff` pmc:PMC9540995: Satisfaction with pain control
