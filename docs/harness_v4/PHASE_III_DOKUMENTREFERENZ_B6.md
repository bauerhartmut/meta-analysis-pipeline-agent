# Phase III – Dokumentengetrennte Referenzmessung B6 (eingefroren)

Stand: 24.11.2026 · Basis B6g unveraendert · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung.

## 1. Zweck

Pool-Kennzahlen allein verdecken Klumpung auf wenigen Dokumenten.
Diese Referenz friert die B6-Leistung je Dokument ein. Jede kuenftige
Hypothese wird gepaart auf denselben 67 Dokumenten mit derselben
Zellregel (Feld inklusive Arm plus Wert, Toleranz 1e-6) gemessen.

## 2. Quelle und Reproduktion

- Records: `public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`
  (Dev-Split, 379 Records, 67 Dokumente, 1471 Goldzellen).
- Entschiedene Zellen: `data/harness_v4/phaseB_b6g_dev379/resolution.json`
  (Runs, Status `resolved` mit Wert).
- Skript: `scripts/v4_phaseB_dokumentreferenz.py` (nur lesend).
- Artefakte: `data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json`,
  `data/harness_v4/phaseB_b6g_dokreferenz/bericht.md`.

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_dokumentreferenz.py
```

## 3. Globale Kontrolle (muss mit B6 uebereinstimmen)

TP 147, FP 126, FN 1324 · Precision 0,5385 · Recall 0,0999 · F1 0,1686.

## 4. Dokumentstreuung (Kernbefund)

- Dokumente mit mindestens einem Treffer: 16 von 67.
- Dokumente ohne Treffer: 51 von 67 (Liste in `dokumentreferenz.json`,
  Feld `docs_without_hit_ids`).
- Median Dokument-Recall: 0,0.
- Konzentration Gold: Top-2 Dokumente 236 von 1471 (16,0 %),
  Top-11 Dokumente 664 von 1471 (45,1 %).
- Traeger: `PMC3475525` (24 Records, 144 Gold, 34 TP, Precision 0,8947),
  `PMC5777419` (8 Records, 40 Gold, 16 TP), `PMC5874317` (6 Records,
  36 Gold, 12 TP), `PMC3654355` (10 Records, 60 Gold, 10 TP).
- Schwere Faelle: `PMC5459456` (16 Records, 92 Gold, 0 TP, 0 Entscheidungen),
  `PMC115849` (29 Records, 62 Gold, 0 TP bei 52 FP),
  `PMC3169777`/`PMC2972614`/`PMC4215531` (je 46–58 Gold, 0 TP).

Deutung: 51 von 67 Dokumenten liefern keinen einzigen finalen Treffer.
Ein Pool-F1-Anstieg ohne dokumentengepaarte Auswertung waere
Klumpungs-Kosmetik.

## 5. Regel fuer alle folgenden Experimente

- Hoechstens drei Ursachen je Phase-III-Runde.
- Wertung nur gepaart je Dokument gegen diese Referenz.
- Zu berichten: TP/FP/FN-Differenz global plus Zahl der Dokumente mit
  Verbesserung/Verschlechterung und Median-Recall.
- Erfolg nur bei gepaarter Verbesserung, kein Erfolg nur aus Pool-F1.
- P2 (Tabellen-Kopfpfad als Hypothesen-Fallback) nur dann angehen, wenn
  vorab ein konkretes Beispiel belegt, dass Kopfpfad-Information final
  durch Evidenz und Resolution kommt. Sonst verwerfen statt ausbauen.

## 6. Naechster Schritt

P2-Vorpruefung an einem Tabellen-Beispiel mit Kopfpfad-Signal:
Semantik-Hypothese erzeugen und pruefen, ob die Zelle final
`resolved` wird. Falls nein, P2 ohne Pipeline-Umbau verwerfen.
