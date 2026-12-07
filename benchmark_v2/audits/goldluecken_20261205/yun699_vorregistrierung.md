# Vorregistrierung: Yun-699 mit dem 88er-Protokoll

Stand: 2026-12-07, **vor** dem ersten Modellaufruf. Diese Datei legt Menge,
Ausschlussregel, Protokoll und Auswertung fest. Änderungen danach nur als
datierter Nachtrag.

## Gegenstand und Abgrenzung

Der Yun-699-Datensatz (`yun_full/records/yun699.jsonl`, 699 Records aus 120
Markdown-Abstracts, 2.773 Goldzellen) ist **nicht** das 95er-Set der bisherigen
Pipeline: beide haben null gemeinsame PMCIDs. Angewendet wird dasselbe
Protokoll, nicht dieselbe Benchmark. Die Zahlen sind deshalb nicht mit den
0,9548 des 88er-Laufs zu vergleichen.

## Ausschlussregel (deterministisch, ohne Modell)

Quelle: `yun699.jsonl`, SHA-256 `c22ed3fb…c0b1`, geprüft gegen
`yun_full/manifest.json`. Für jede Goldzelle wird die exakte numerische Form im
Dokument gesucht (Methode aus
`analysis/yun_phase2_evidenz_20261204/extrahiere_evidenz.py`: keine Rundung,
Zahlengrenze, Punkt/Komma und Tausendertrenner).

| Grund | Definition | Records |
|---|---|---:|
| `ohne_gold` | keine Goldzelle, nicht bewertbar | 31 |
| `ohne_text` | Dokumentdatei fehlt oder ist leer | 0 |
| `ohne_beleg` | **keine** Goldzelle in exakter Form im Dokument; mit dieser Quelle nicht lösbar | 23 |
| **verbleibend** | mindestens eine belegte Goldzelle | **645** |

Einzelne nicht belegte Goldzellen bleiben im Nenner und werden bei der
Auswertung als `gold_nicht_belegt` von echten Modell-FN getrennt. Es gibt keine
Zellausschlüsse.

## Protokoll

- Ein Aufruf je Record, Modell `glm` (`gwdg/glm-5.3`), `reasoning_effort: low`,
  `temperature: 0`, `max_tokens` wie im 88er-Lauf, `--workers 3`.
- Eingabe: `jats_eingabe.baue_eingabe` mit leerer Tabellenliste (relevante
  Absätze), Ziel-Felder aus dem Gold, Ziel-Zeitpunkt aus `timepoint.target`.
- Belegpflicht `52_ab_lauf.BELEG`, `source_table_id: "text"` ist ausdrücklich
  erlaubt; jede Zelle braucht ein wörtliches Zitat, das die Zahl enthält.
- Nachbearbeitung: Ziel-Filter, `evidenz.filtere`, dann
  `40_v8_auswertung.analysiere` (exakter Zellvergleich, Toleranz 1e-9).
- Höchstens 5 Versuche je Auftrag, höchstens 2 Leerwiederholungen. Eine leere
  Zellenliste gilt wie in der eingefrorenen Pipeline als Ergebnis, nicht als
  Fehlversuch; sie wird nicht nachträglich neu gezogen.

## Auswertung (vorab festgelegt)

- Gesamt, binär/kontinuierlich, je Feld, je Arm: TP, FP, FN, Precision, Recall, F1.
- Zellvertauschungen gegen das Gold des anderen Arms; Paar- und einseitige
  Vertauschungen getrennt.
- FP/FN einzeln mit Klasse; FN zusätzlich `gold_nicht_belegt`, wenn der Goldwert
  im Dokument nicht in exakter Form steht.
- Vom Gatekeeper verworfene Zellen mit Grund und `gold_richtig`.
- Ausschlüsse mit Grund und Goldzellen; die 645 sind der Nenner.

## Was ausdrücklich nicht passiert

- Keine Gold-, Scorer- oder Split-Änderung.
- Kein Nachtlauf einzelner Records nach Sicht der Ergebnisse.
- Keine Hochrechnung der 645 auf die 699; die 54 Ausschlüsse bleiben benannt.
- Kein Vergleich der F1-Zahl mit dem 88er-Lauf als „Verschlechterung“: anderer
  Korpus, andere Dokumentart (Abstract statt Volltext mit Tabellen).
