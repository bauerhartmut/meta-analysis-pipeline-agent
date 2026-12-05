# Status des Laufs `bm_v2_20261205_glm`

Stand: 2026-12-05T21:40Z. Der Lauf ist **unvollstaendig** und als solcher
gekennzeichnet. Ursache ist das Anfragekontingent des Gateways, nicht das
Modell.

Zweiter Befund: Das Gateway liefert identische Prompts aus dem Cache. 76 von
117 Antworten mit HTTP 200 kamen in unter einer Sekunde zurueck, darunter 14
gespeicherte `length`-Antworten mit leerem Inhalt. Wiederholungen mit
demselben Prompt konnten diese Zeilen deshalb nicht reparieren. Der Runner
hat dafuer jetzt `--cache-buster` (Session-Tag im Systemprompt, Versionslabel
`_cb`), wie der Referenzrunner in `public_benchmark/extended_benchmark/`.

## Festschreibung

| Punkt | Wert |
| --- | --- |
| Modell | `gwdg/glm-5.3` (Gateway TUDaGPT) |
| Prompt-Version | `v6_target_fallback` |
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
| mit verwertbarer Antwort (mindestens eine Zelle) | 94 |
| Antwort ohne Zellen (Modell laesst aus) | 9 |
| Antwort nicht als JSON lesbar (Tokenlimit) | 14 |
| Gateway-Ausfall (31 Timeout, 3 x 429, 1 x 503) | 35 |
| kein Aufruf mehr (Kontingent erschoepft) | 57 |

Von den 57 Zeilen ohne Aufruf entfallen 33 auf `dev`, 19 auf `train` und 5 auf
`test`. Die Ausfaelle sind damit **nicht** gleichmaessig ueber die Splits
verteilt; die Splitwerte in `auswertung.md` sind entsprechend verzerrt.

## Ergebnisse

Ueber alle 209 Goldzeilen (fehlende Zeilen zaehlen als Fehlzeile):

| Kennzahl | Wert |
| --- | ---: |
| Zell-Precision | 0.807 |
| Zell-Recall | 0.419 |
| Zell-F1 | 0.551 |
| Zeilen exakt | 66 / 209 = 0.316 |
| Zeilen-Precision | 0.702 |
| Zeilen-F1 | 0.436 |

Nur ueber die 94 Zeilen mit verwertbarer Antwort (Extraktionsqualitaet ohne
die Kontingentausfaelle):

| Kennzahl | Wert |
| --- | ---: |
| Gold-Zellen | 360 |
| vorhergesagte Zellen | 420 |
| Treffer | 339 |
| Zell-Precision | 0.807 |
| Zell-Recall | 0.942 |
| Zell-F1 | 0.869 |
| Zeilen exakt | 66 / 94 = 0.702 |
| Zeilen-Precision = Zeilen-Recall = Zeilen-F1 | 0.702 |

Die 420 vorhergesagten Zellen bei 360 Goldzellen zeigen die Ueberextraktion:
0.807 Precision heisst knapp jede fuenfte Zelle ist zusaetzlich oder falsch.

## Blocker

Das Gateway antwortet mit

```
RateLimitError: Rate limit exceeded: user hourly request limit reached (3000 of 3000)
```

Das ist ein Kontingent des Kontos (3000 Anfragen je Stunde), nicht eine
Qualitaetsaussage des Modells. Zusaetzlich traten 300-s-Timeouts auf; der
Runner wurde deshalb auf 600 s und sechs Versuche umgestellt, der
Reparaturpfad fuer `finish_reason=length` ist implementiert
(`--repair-length`, Prompt-Version `v6_target_fallback_repair`).

## Fortsetzen

```bash
cd /d/daswu/AIResearch
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/11_run_benchmark.py \
  --run-id bm_v2_20261205_glm --workers 2 --attempts 8 --retry-failed --cache-buster
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/12_evaluate_benchmark.py \
  --run-id bm_v2_20261205_glm
```

`--retry-failed` wiederholt nur Zeilen ohne HTTP 200; bereits beantwortete
Zeilen bleiben unangetastet. Der Test-Split wird dabei nicht zur Promptwahl
benutzt.
