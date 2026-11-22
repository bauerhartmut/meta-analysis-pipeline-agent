# Einmalige Endzahl: Validation 195 Records (GLM 5.3)

Unabhängige Messung auf dem nie zuvor gemessenen `validation`-Split
(195 Records, dokumentdisjunkt zu Dev und Holdout). Ein Lauf, danach **keine**
Änderung an Pipeline, Regeln oder Prompt.

## Lauf

| Größe | Wert |
|---|---|
| Antworten | **195 / 195**, alle Status `ok`, `finish_reason = stop` |
| Prompt-Tokens | 475 269 (2 437 je Record) |
| Antwort-Tokens | 32 045 (164 je Record) |
| Summe Request-Zeit | 1 952,7 s (10,0 s/Record, wegen einer Latenzphase von 100–200 s) |
| Zellen je Antwort | 35×0, 6×1, 59×2, 7×3, 52×4, 36×6 → ⌀ 2,92 |
| Modell | `gwdg/glm-5.3`, `reasoning_effort low`, Temperatur 0 |

Artefakte: `answers.jsonl`, `run_meta.json`, `run.log`.

## Ergebnis (End-to-End)

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 |
|---|---:|---:|---:|---|---|---|---|
| **E alle Prüfungen** | **238** | **145** | **600** | **0,6214** | **0,2840** | **0,3898** | 0,4862 |
| E3 ohne Baseline | 238 | 151 | 600 | 0,6118 | 0,2840 | 0,3879 | — |
| E2 ohne Prozent | 246 | 160 | 592 | 0,6059 | 0,2936 | 0,3955 | — |
| E1 nur Endpunkt | 248 | 166 | 590 | 0,5990 | 0,2959 | 0,3962 | — |
| E0 ohne Prüfungen | 257 | 170 | 581 | 0,6019 | 0,3067 | 0,4063 | — |

**Die Prüfungen kosten auf diesem Split netto F1** (0,4063 → 0,3898): 19 TP
weniger, 25 FP weniger. Isoliert (jeweils Endpunktpfad plus eine Prüfung):

| Zusatz | TP | FP | F1 | Wirkung |
|---|---:|---:|---:|---|
| Armplatz | 246 | 166 | 0,3936 | −2 TP, ±0 FP |
| Baseline | 248 | 160 | 0,3981 | ±0 TP, **−6 FP** |
| Prozent | 240 | 151 | 0,3906 | **−8 TP, −15 FP** |

Die Baselineprüfung hilft leicht, die Prozentprüfung ist hier der größte
F1-Kostenfaktor, die Armplatzprüfung praktisch neutral.

## Vergleich mit v2 und Baseline auf denselben 195 Records

| System | TP | FP | FN | Precision | Recall | F1 | Conditional F1 |
|---|---:|---:|---:|---|---|---|---|
| Baseline (v1) | 527 | 101 | 311 | 0,8392 | 0,6289 | **0,7190** | 0,8046 |
| v2 (699-Nachzug) | 587 | 154 | 251 | 0,7922 | 0,7005 | **0,7435** | 0,7511 |
| v3 (E) | 238 | 145 | 600 | 0,6214 | 0,2840 | **0,3898** | 0,4862 |

## Einordnung

- Der Split ist nicht generell schwerer: Baseline und v2 liegen hier nur
  ~0,02 unter ihren 699er-Werten (0,7389/0,7633). Der Einbruch ist
  **v3-spezifisch**: Recall 0,429 (Holdout) → 0,284 (Validation).
- Ursache ist dieselbe wie in `docs/harness_v3/ANALYSE_V3_VS_V2.md`: v3 gibt nur
  eindeutige, wörtlich belegte Zellen aus. Auf Validation liefert das Modell in
  35 von 195 Antworten **null** Zellen und im Schnitt nur 2,92 Zellen; v2
  schreibt für jedes Feld eine Zelle.
- Die Prozentprüfung, auf dem Holdout noch −3 FP ohne TP-Kosten, kostet hier
  8 TP — sie ist nicht stabil über Dokumente hinweg.

## Status

Diese Zahl ist die **einzige unabhängige Endzahl** und ab jetzt eingefroren.
Sie ist deutlich schlechter als der Holdout-Wert (0,5209) und bestätigt, dass
die v3-Vollvariante dem v2-Pfad derzeit nicht ebenbürtig ist.
