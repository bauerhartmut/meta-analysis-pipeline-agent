# Validierungslauf 195 Records — Zwischenstand (blockiert durch Endpunkt-Latenz)

> **Abgeschlossen am 22.11.2026: 195/195 Antworten.** Der Endpunkt erholte sich
> nach ~50 Records auf 1–4 s/Record. Die einmalige Auswertung steht in
> `../model_eval_validation195_20261122/ERGEBNIS.md` (F1 0,3898). Der Rest
> dieses Dokuments ist der Zwischenstand vom Zeitpunkt des Latenzblockers.

Zweck: einmalige, unabhängige Endzahl auf dem nie gemessenen `validation`-Split
(195 Records, dokumentdisjunkt zu Dev und Holdout), GLM 5.3,
`reasoning_effort low`, gleiche Einstellungen wie der Holdout-Lauf.

Befehl:

```
python -m research_agent.harness_v3.cli model-run \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --out data/harness_v3/model_run_validation195_20261122 \
  --split validation --model gwdg/glm-5.3 --reasoning-effort low --limit 195
```

## Stand

- **11 von 195** Antworten geschrieben, alle Status `ok`.
- Lauf läuft weiter (Hintergrundprozess), Antworten sind resumierbar
  (`answers.jsonl` wird fortgeschrieben, vorhandene Records werden uebersprungen).
- **Kein Ergebnis, keine Metrik.** Es gibt hier bewusst keine Zahl, weil der
  Lauf nicht abgeschlossen ist.

## Gemessene Latenz (aus `run.log`, echte Werte)

| Record | Sekunden | Prompt-Tokens | Antwort-Tokens |
|---|---:|---:|---:|
| yun2024:10 | 85,8 | 1 181 | 80 |
| yun2024:101 | 0,75 | 2 540 | 94 |
| yun2024:102 | 0,78 | 2 541 | 94 |
| yun2024:103 | 100,4 | 2 540 | 96 |
| yun2024:104 | 143,6 | 2 558 | 94 |
| yun2024:105 | 14,0 | 2 559 | 100 |
| yun2024:106 | 138,3 | 2 566 | 132 |
| yun2024:107 | 143,0 | 2 551 | 154 |
| yun2024:108 | 208,7 | 2 550 | 181 |
| yun2024:109 | 139,8 | 2 552 | 154 |
| yun2024:11 | 114,3 | 1 181 | 80 |

Median ~139 s pro Record; lokale Vorbereitung (Parsen, Index, Retrieval) ist
<0,1 s, die Zeit steckt vollstaendig im Endpunkt. Vergleich: derselbe Aufruf
brauchte beim Holdout-Lauf 154 s fuer 125 Records (1,23 s/Record), also rund
100-mal schneller. Die Latenz ist damit eine Eigenschaft des Endpunkts zum
jetzigen Zeitpunkt, nicht des Prompts.

## Hochrechnung

Bei 11 Records in ~13 min: **~5-6 Stunden** fuer die restlichen 184.
Kosten unveraendert ~2,5k Prompt-Tokens je Record (~0,5 Mio gesamt), die
Latenz kostet keine zusaetzlichen Tokens, nur Zeit.

## Naechster Schritt

- Weiterlaufen lassen: derselbe Befehl muss nicht neu gestartet werden; der
  Prozess schreibt weiter. Danach:
  `model-eval --split validation --answers data/harness_v3/model_run_validation195_20261122/answers.jsonl --out data/harness_v3/model_eval_validation195_20261122`.
- Abbrechen und spaeter erneut starten (Latenz war heute Morgen normal): der
  Abbruch eines Netzlaufs braucht ausdrueckliche Freigabe.
