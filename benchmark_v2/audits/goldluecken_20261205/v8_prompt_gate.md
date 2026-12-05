# Befund: v8 ist an `--cell-timepoint` gekoppelt

Der v8-Prompt ist im Runner nicht allein über `--quellenzeile` erreichbar.
`build_prompt` (`public_benchmark/extended_benchmark/run_extended_extraction.py`,
Gate bei Zeile 305-308) gibt v8 nur zurück, wenn **beides** gesetzt ist:

| Flags | „Source discipline" im Prompt | `row_label` | Promptzeichen |
| --- | --- | --- | ---: |
| `--quellenzeile` allein | nein | nein | 1 755 |
| `--quellenzeile --cell-timepoint` | **ja** | **ja** | 2 561 |
| `--cell-timepoint` allein | nein | nein | 1 821 |

Gemessen mit `build_prompt(record, text, limit=60000, target_timepoint="Week 12",
fallback=True, …)` auf dem ersten Record aus `experiments/v8/records_95.jsonl`.

## Folge für den ersten Lauf

Ein Lauf mit `--quellenzeile` ohne `--cell-timepoint` erzeugt **keinen** v8-Prompt.
Genau das ist passiert: zwei Records wurden geschrieben, beide ohne `source`-Objekt
(Top-Level-Keys nur `cells`, `chosen_timepoint`, `discarded_timepoints`). Der Lauf
wurde nach 2 von 95 Aufträgen gestoppt; die Zeilen liegen als
`experiments/v8/verworfen_prompt_gate.jsonl` daneben und zählen nicht als Ergebnis.

## Konsequenz für die Versuchsanlage

Ein sauberer v8-Test ändert **zwei** Dinge gegenüber dem Snapshot (v6):
Zellzeitpunkt (v7) *und* Quellenangabe (v8). Deshalb gibt es nur zwei Varianten:

1. **v7 gegen v8** — 95 + 95 = **190 Aufrufe**, eine Variable (`source`-Disziplin).
2. **v6 gegen v8** — 95 Aufrufe, aber zwei Variablen; ein Delta wäre nicht
   zurechenbar.

Empfehlung: Variante 1. Sie kostet 95 Aufrufe mehr und beantwortet die Frage
sauber. Der Lauf ist vorbereitet (`experiments/v8/records_95.jsonl`, Trockenlauf
95/95), es fehlt nur die Entscheidung über das Kontingent.
