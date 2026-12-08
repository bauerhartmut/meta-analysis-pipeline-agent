# Patches an geschuetzten Kerndateien

Die Dateien unter "Kernbausteine: nicht oeffentlich" in `.gitignore`
(`orchestrator.py`, `report.py`, `meta/pooling.py`, `meta/extraction.py`, ...)
bleiben aus dem Repo heraus. Aenderungen daran sind erlaubt - sie muessen aber
nachvollziehbar bleiben, ohne dass der Quellcode ins Repo wandert.

## Regel (entschieden 2026-11-08)

1. Die Datei bleibt gitignored. Es wird kein Ausschnitt davon committet, auch
   kein Diff - ein Diff ist Quellcode.
2. Jede Aenderung bekommt hier einen Eintrag `<datei>_<thema>_<datum>.md` mit
   Anlass, betroffener Datei, Ankerpunkt, Wirkung, Pruefschritten und dem
   Stand der lokalen Sicherung.
3. Die lokale Sicherung liegt in `local_patches/` (gitignored). Der Eintrag
   nennt sie beim Namen, nicht ihren Inhalt.
4. Ein versioniertes Pruefskript macht den Zustand objektiv pruefbar:
   `python scripts/pruefe_report_patch.py`. Exit 0 = Patch wirksam,
   Exit 1 = mindestens ein Marker fehlt.
5. Eine Aenderung ohne Eintrag gilt als nicht dokumentiert - auch wenn sie
   lokal funktioniert.

## Warum kein Diff im Repo

Ein Patch von 20 Zeilen ist immer noch Quellcode aus einer Datei, die bewusst
nicht oeffentlich ist. Der Eintrag beschreibt deshalb den Ankerpunkt und die
Wirkung in Prosa; die Sicherung liegt lokal. Wer den Stand pruefen will, ruft
das Skript auf, statt den Code zu lesen.

## Bestehende Eintraege

| Eintrag | Datei | Status |
|---|---|---|
| `report_single_cluster_20261108.md` | `research_agent/report.py` | wirksam, Pruefskript Exit 0 |
| `pooling_rve_weights_20261109.md` | `research_agent/meta/pooling.py` | wirksam, Pruefskript Exit 0 |
| `report_rve_re_20261109.md` | `research_agent/report.py` | wirksam, Pruefskript Exit 0 |
| `extraction_effects_huellen_20261110.md` | `research_agent/meta/extraction.py`, `research_agent/llm/engine.py` | wirksam, Pruefskript Exit 0 |
| `pooling_lesepass_dedup_20261110.md` | `research_agent/meta/pooling.py` | wirksam, Pruefskript Exit 0 |
| `report_pruefspur_20261110.md` | `research_agent/report.py`, `research_agent/meta/pooling.py` | wirksam, Pruefskript Exit 0 |
| `extraction_textauswahl_20261129.md` | `research_agent/meta/extraction.py` | wirksam, Pruefskript Exit 0 |
| `pooling_skalen_konvertierung_20261208.md` | `research_agent/meta/pooling.py` | wirksam, Pruefskript Exit 0 |
| `pooling_se_source_vorrang_20261208.md` | `research_agent/meta/pooling.py` | wirksam, Pruefskript Exit 0 |
| `pooling_n_source_sensitivitaet_20261208.md` | `research_agent/meta/pooling.py` | wirksam, Pruefskript Exit 0 |
| `database_praezisionsherkunft_20261208.md` | `research_agent/database.py` | wirksam, Pruefskript Exit 0 |
| `extraction_se_source_20261208.md` | `research_agent/meta/extraction.py` | wirksam, Pruefskript Exit 0 |
| `extraction_arme_skalen_20261129.md` | `research_agent/meta/extraction.py` | wirksam, Pruefskript Exit 0 |
| `database_arme_skalen_20261129.md` | `research_agent/database.py` | wirksam, Pruefskript Exit 0 |
| `table_caption_ohne_titel_20261129.md` | `research_agent/research/table_extractor.py` | wirksam, Pruefskript Exit 0 |
| `database_armwerte_20261129.md` | `research_agent/database.py` | wirksam, Pruefskript Exit 0 |
| `extraction_deterministisch_20261129.md` | `research_agent/meta/extraction.py` | wirksam, Pruefskript Exit 0 |
