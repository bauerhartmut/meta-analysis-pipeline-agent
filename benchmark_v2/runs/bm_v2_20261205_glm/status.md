# Status des Laufs `bm_v2_20261205_glm`

Stand: 2026-12-05T22:00Z. Der Lauf ist **unvollstaendig** und als solcher
gekennzeichnet. Ursache ist das Anfragekontingent des Gateways, nicht das
Modell: auch der Durchgang um 21:57 mit Cache-Buster und zwei Threads erhielt
nur 429 und 503 und schrieb keine Zeile.

## Festschreibung

| Punkt | Wert |
| --- | --- |
| Modell | `gwdg/glm-5.3` (Gateway TUDaGPT) |
| Prompt-Version | `v6_target_fallback` (Wiederholungen mit Cache-Buster: `_cb`) |
| Zeichenlimit im Prompt | 60000 |
| Temperatur | 0.0 |
| Datensatz | benchmark_v2 2.1.0 (25 Studien, 209 Zeilen) |
| Gold-Commit | `d492833` |
| Runner-Commit | `c0794a2` |

Die Werte stehen maschinenlesbar in `run_config.json`.

## Abdeckung

| Gruppe | Zeilen |
| --- | ---: |
| Goldzeilen gesamt | 209 |
| verwertbare Antwort (mindestens eine Zelle) | 95 |
| Gateway-Ausfall (30 Timeout, 3 x 429, 1 x 503) | 34 |
| kein Aufruf mehr (Kontingent erschoepft) | 56 |
| Antwort ohne Zellen | 9 |
| Antwort nicht als JSON lesbar (Tokenlimit) | 15 |

Die Ausfaelle sind nicht gleichmaessig ueber die Splits verteilt (33 der 56
nie aufgerufenen Zeilen liegen in `dev`); die Splitwerte in `auswertung.md`
sind entsprechend verzerrt.

## Ergebnisse

Ueber alle 209 Goldzeilen (fehlende Zeilen zaehlen als Fehlzeile):

| Kennzahl | Wert |
| --- | ---: |
| Gold-Zellen | 810 |
| vorhergesagte Zellen | 426 |
| Treffer | 341 |
| Zell-Precision | 0.801 |
| Zell-Recall | 0.421 |
| Zell-F1 | 0.552 |
| Zeilen exakt | 66 / 209 = 0.316 |
| Zeilen-Precision | 0.695 |

Nur ueber die 95 Zeilen mit verwertbarer Antwort:

| Kennzahl | Wert |
| --- | ---: |
| Gold-Zellen | 364 |
| vorhergesagte Zellen | 426 |
| Treffer | 341 |
| Zell-Precision | 0.801 |
| Zell-Recall | 0.937 |
| Zell-F1 | 0.863 |
| Zeilen exakt | 66 / 95 = 0.695 |

Die 426 vorhergesagten Zellen bei 364 Goldzellen sind der eigentliche Befund:
85 Zellen sind ueberzaehlig oder falsch, 23 Goldzellen fehlen. Der Recall ist
hoch, die Precision ist der Ansatzpunkt.

## Zum Kontingent

Das Limit ist anfragebasiert und stuendlich, nicht tokenbasiert:
`user hourly request limit reached (3000 of 3000)`. Das Fenster ist fest und
springt zur vollen Stunde um: 21:57 abgelehnt, 22:02 dieselbe Anfrage
angenommen (Schreibvorgang in `predictions.jsonl`).

Eigene Last am 2026-12-05 laut `data/tudagpt_tokens.jsonl`: 192 erfolgreiche
Aufrufe (19h 124, 20h 65, 21h 3) plus 140 protokollierte abgewiesene Versuche,
also rund 330 Anfragen. Frueher waren 467 Aufrufe in einer Stunde moeglich
(2026-11-22 10h) und 456 (2026-11-21 22h), ohne Limit. Die 3000 sind deshalb
nicht durch diesen Lauf allein gefuellt; der Schluessel wird geteilt.

## Zwei Blocker

1. **Stundenkontingent.** Das Gateway antwortet mit

   ```
   RateLimitError: Rate limit exceeded: user hourly request limit reached (3000 of 3000)
   ```

   Das ist ein Kontingent des Kontos, keine Qualitaetsaussage des Modells.

2. **Antwort-Cache.** Identische Prompts liefert das Gateway aus dem Cache; ein
   Teil der 200er-Antworten kam in unter einer Sekunde zurueck, darunter 14
   gespeicherte `length`-Antworten mit leerem Inhalt. Wiederholungen mit
   demselben Prompt konnten diese Zeilen deshalb nicht reparieren. Der Runner
   hat dafuer jetzt `--cache-buster` (Session-Tag im Systemprompt, Label `_cb`),
   wie der Referenzrunner in `public_benchmark/extended_benchmark/`.

## Metadaten je Antwort

Jede Zeile in `predictions.jsonl` traegt seit Commit `4e0a6d3` `request_id`,
`cache_buster`, `response_time_s`, `finish_reason`, `response_empty`,
`json_valid` und `attempt`. Zeilen aus dem ersten Durchgang haben diese Felder
noch nicht; sie bleiben auswertbar, tragen aber leere Metadaten.

## Fortsetzen

```bash
cd /d/daswu/AIResearch
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/11_run_benchmark.py \
  --run-id bm_v2_20261205_glm --workers 2 --attempts 8 --retry-failed --cache-buster
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/11_run_benchmark.py \
  --run-id bm_v2_20261205_glm --workers 2 --repair-length --cache-buster
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/12_evaluate_benchmark.py \
  --run-id bm_v2_20261205_glm
```

`--retry-failed` wiederholt nur Zeilen ohne HTTP 200; `--repair-length` fragt
Zeilen mit `finish_reason=length` mit kurzem Prompt erneut. Beide lassen
beantwortete Zeilen unangetastet. Der Test-Split wird nicht zur Promptwahl
benutzt.
