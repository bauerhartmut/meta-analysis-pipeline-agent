# v8-Experiment (95 Records)

Isolierter Vergleich: derselbe Prompt plus `--quellenzeile` (v8), sonst nichts
geändert — Modell `gwdg/glm-5.3`, Temperatur 0, `--prompt-limit 60000`,
2 Threads, gleiche Dokumenttexte wie im kanonischen Snapshot.

## Dateien

- `records_95.jsonl` — Kopie der 95 Records aus dem Snapshot, die dort eine
  prognostizierte Zeile haben, mit `document.split = "v8"`. Der Split-Tag
  existiert nur, damit der Runner die Auswahl lädt; Gold, Schema und
  Record-IDs sind unverändert.
- `lauf.log` — Ausgabe des Laufs.

## Auswertung

```
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/40_v8_auswertung.py
```

Schreibt `audits/goldluecken_20261205/v8_auswertung.md/.json`: TP/FP/FN,
Precision, Recall, F1 gesamt und je Feld, Label-Verifikation (wörtlich / leer /
nicht belegt), gewonnene und verlorene Zellen gegenüber v6.
