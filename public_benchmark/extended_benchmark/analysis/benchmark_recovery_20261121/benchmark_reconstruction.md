# Benchmark-Rekonstruktion (Phase A)

**Stand:** 21.11.2026 · **Art:** Offline-Rekonstruktion aus gespeicherten
Predictions, kein Modell- und kein Netzaufruf · **Gold:** unverändert

Grundlage: `rekonstruiere_benchmark_20261121.py`, Ergebnis in
`benchmark_reconstruction.json`.

## 1. Frage

Ist der berichtete F1 von **0,8369** (20 Records, GLM-5.3, 8.000 Tokens)
reproduzierbar, und stimmen die beiden Referenzzahlen mit dem heute gemessenen
Stand überein?

## 2. Ergebnis

**Ja, beide Zahlen sind exakt reproduzierbar** — mit der alten Zählweise und
den gespeicherten Antworten, ohne neue Generierung, ohne Goldänderung:

| Lauf | F1 berichtet | F1 gerechnet | Abstand | P | R | exakt |
|---|---:|---:|---:|---:|---:|---|
| `yun20_8000_glm_cb_20261116` | 0,8369 | 0,836879 | −0,000021 | 0,9365 | 0,7564 | ja |
| `yun699_test60_20261116` | 0,7042 | 0,704156 | −0,000044 | 0,8324 | 0,6102 | ja |

Die Abstände sind reine Rundung der früher ausgewiesenen vier Nachkommastellen.

## 3. Was genau rekonstruiert wurde

| Merkmal | Wert | Quelle |
|---|---|---|
| Modell | `gwdg/glm-5.3` | Feld `model_id` in den Prediction-Zeilen |
| Prompt | `v2_timepoint_cb` bzw. `v2_timepoint`; `_cb` ist nur ein Cache-Buster und keine eigene Prompt-Fassung | `versions.py`, `run_extended_extraction.py` |
| Tokenlimit | 8.000 (20er), 4.000 (60er) | `gateway_params.max_tokens` |
| Temperatur | 0,0 | `gateway_params.temperature` |
| Prompt-Länge | 45.000 Zeichen Kürzungsgrenze | `yun_full/diagnose_sprint48.py` |
| Goldbasis | `yun_full/records/yun699.jsonl`, 699 Records, 2.773 Goldzellen | Recorddatei |
| Gold der 20er-Menge | 78 Goldzellen, SHA-256 `30c1d570d0db10d1…` | `benchmark_reconstruction.json` |
| Gold der 60er-Menge | 236 Goldzellen, SHA-256 `eaad2848405757e3…` | ebd. |

Der Gold-Hash ist der Beleg für „identische Goldzellen": Er wird in
`benchmark_reconstruction.json` festgehalten und im Test
`test_goldbasis_der_rekonstruktion_ist_unveraendert` gegen den heutigen Stand
geprüft. Keine Goldzelle wurde verändert, keine Matchingregel gelockert.

## 4. Die Zählweise hinter 0,8369

Die Zahl stammt aus `yun_full/auswerte_yun699.py` und ist dort 1:1 nachgebaut
(`bewerte_yun_alt`). Ihre Eigenschaften:

1. Schlüssel ist **nur das Feld**; je Feld gewinnt die erste Zelle.
2. Precision ist `richtig / (richtig + falsch)`. Zellen, für die das Gold keine
   Annotation hat, zählen **nicht** als falsch, sondern stehen separat.
3. Ein Record ohne Ausgabe trägt seine Goldzellen als *fehlend* bei, wird aber
   in der Precision nicht sichtbar.
4. Dubletten sind durch Punkt 1 strukturell unsichtbar: Eine zweite Zelle
   desselben Feldes wird verworfen, nicht als falsch gezählt.

Punkt 1 ist hier harmlos, weil die Feldnamen den Arm tragen
(`intervention_*` / `comparator_*`). Punkt 2 und 4 erklären aber den Abstand zur
strengen Zellbilanz (Abschnitt 5).

## 5. Dieselben Läufe unter der strengen Zellbilanz

Feld-und-Arm-Schlüssel, 1:1-Verbrauch, Precision über alle Vorhersagezellen,
Zellen aus Records ohne Goldannotation nicht als FP
(`metriken_20261121.py`).

**20 Records:**

| Zählung | Records bewertet | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `yun_alt` (Altzahl) | 20 | 59 | 4 | 15 | 0,9365 | 0,7564 | **0,8369** |
| streng, End-to-End | 19 | 59 | 8 | 19 | 0,8806 | 0,7564 | **0,8138** |
| streng, Conditional | 17 | 59 | 8 | 11 | 0,8806 | 0,8429 | **0,8613** |

**60 Records:**

| Zählung | Records bewertet | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `yun_alt` (Altzahl) | 60 | 144 | 29 | 63 | 0,8324 | 0,6102 | **0,7042** |
| streng, End-to-End | 57 | 144 | 34 | 92 | 0,8090 | 0,6102 | **0,6957** |
| streng, Conditional | 48 | 144 | 34 | 56 | 0,8090 | 0,7200 | **0,7619** |

Der alte Wert liegt zwischen den beiden strengen Werten. Er ist damit **nicht
falsch, aber auch nicht die beste Schätzung**: Er belohnt 20 Records, von denen
3 gar keine Zelle geliefert haben, und verschweigt 4 Vorhersagezellen ohne
Goldannotation sowie 4 Dubletten/Fremdschlüssel als Precision-Verlust.

## 6. Grenzen der Rekonstruktion

- Rekonstruiert ist die **Auswertung**, nicht die Generierung. Die gespeicherten
  Antworten sind unverändert; ob eine neue Generierung mit denselben Parametern
  dasselbe liefert, ist nicht geprüft und wäre ein Netzlauf.
- Die Rohantworten (`content_chars`, `predicted`) liegen in `predictions.jsonl`;
  der volle Prompt-Text ist aus `run_extended_extraction.build_prompt` ableitbar,
  aber nicht je Record eingefroren. Ein byte-genauer Prompt-Hash existiert für
  diese beiden Läufe nicht.
- Der 60er-Lauf nutzt 4.000 Tokens, der 20er 8.000; die beiden Zahlen sind
  deshalb auch untereinander nicht direkt vergleichbar.
- Die 20 Records sind eine geschichtete Stichprobe des Dev-/Testgemischs, kein
  unabhängiger Holdout. 78 Goldzellen tragen keine engen Konfidenzintervalle.

## 7. Lesart für die weitere Arbeit

Der alte Wert ist reproduzierbar, aber er ist eine **bedingte** Zahl auf 20
Records mit Ausgabe. Für Vergleiche über die ganze Breite des Benchmarks ist die
Zellbilanz mit ausgewiesenem Umfang nötig — siehe `evaluation_audit.md`.
