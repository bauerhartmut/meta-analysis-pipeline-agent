# Gemini 4 Hydrogen auf dem GLM-Nulltreffer-Testset (27.11.2026)

Kurzfassung: Auf den acht Records, auf denen GLM 5.3 im P5-Lauf Zellen
geliefert und **keinen einzigen Goldwert getroffen** hat, erreicht
`gemini-4-hydrogen` ebenfalls **0 Treffer**: 16 Zellen, 16 falsch, 26 fehlend,
F1 0,0000. Auf fünf der acht Records ist die Zellmenge **identisch mit GLM**
(gleiche Felder, gleiche Arme, gleiche Werte). Drei Records beantwortet Gemini
mit leerer Zellenliste, wo GLM geraten hat.

Damit trennt dieser Datensatz die beiden Modelle nicht über die Zahl, sondern
über die Ausgabedisziplin — und er zeigt, dass die Fehler nicht modellspezifisch
sind, sondern aus Tabelle, Prompt und Goldadressierung kommen.

## 1. Testdatensatz

Auswahlregel, aus `analysis/glm53_p5_vergleich_20261120/vergleich_20261120.json`
gerechnet (nicht von Hand gesetzt):

```
goldzellen > 0
AND p5.zellen > 0          # GLM hat geantwortet, nicht abgebrochen
AND p5.tp == 0             # kein einziger Treffer im 24k-Lauf
AND glm.tp == 0            # auch im 8k-Referenzlauf kein Treffer
```

| Punkt | Wert |
|---|---|
| Records | **8** |
| Goldzellen | **26** |
| Dokumente | 7 |
| Datei | `testset_glm_null.jsonl` |
| sha256 | `84d16f06bea062653d2d52c6b542bb4635f82d9f745f21609fd250f7df7a417f` |
| GLM 5.3, P5 24k | 24 Zellen, TP 0, FP 24, FN 26 |
| GLM 5.3, Referenz 8k | 0 Zellen, TP 0 (alle acht `length_ohne_ergebnis`) |

Die **33 Records ohne Antwort** aus dem P5-Lauf sind bewusst nicht enthalten:
dort ist die Fehlmenge Verfügbarkeit (Reasoning-Budget), nicht eine falsche
Aussage. `yun2024:653` fällt heraus, weil es keine Goldzelle hat.

Records: `yun2024:113`, `:357`, `:362`, `:533`, `:615`, `:616`, `:626`, `:686`.
Die Auswahl ist bewusst adversarial: es sind genau die Fälle, in denen das
Modell eine Zahl gefunden und falsch gebunden hat.

## 2. Lauf

| Punkt | Wert |
|---|---|
| Modell | `gemini-4-hydrogen` (Antwortfeld `model` bestätigt) |
| Endpunkt | `https://generativelanguage.googleapis.com/v1beta/openai` (OpenAI-kompatibel) |
| Prompt | `v2_timepoint` aus `run_extended_extraction.build_prompt`, unverändert |
| Prompt-Grenze | 45.000 Zeichen Dokumenttext |
| Temperatur / Budget | 0,0 / 24.000 Completion-Tokens |
| Antworten | 8 von 8, HTTP 200, kein `length`, kein Parse-Fehler |
| Tokens | 35.595 Prompt + 445 Completion = **36.040** (14,4 % des 250k-Budgets) |
| Laufzeit | 103 s summiert |
| Reasoning-Tokens | 0 gemeldet |

Der Schlüssel stand nur in der Umgebungsvariable `GEMINI_API_KEY` und liegt in
keiner Datei des Repos.

## 3. Ergebnis

Scorer: `evaluate_extended.evaluate_numeric` (Feld und Arm, exakter Wert,
1:1-Verbrauch, Toleranz 1e-6) — derselbe Vergleich wie in der GLM-Auswertung.

| Metrik | Gemini 4 Hydrogen | GLM 5.3 (P5) |
|---|---:|---:|
| Goldzellen | 26 | 26 |
| Zellen | 16 | 24 |
| TP | **0** | **0** |
| FP | 16 | 24 |
| FN | 26 | 26 |
| Precision | 0,0000 | 0,0000 |
| Recall | 0,0000 | 0,0000 |
| F1 | 0,0000 | 0,0000 |
| exakte Records | 0/8 | 0/8 |

Je Record:

| Record | Gold | Zellen | TP | FP | FN | Status |
|---|---:|---:|---:|---:|---:|---|
| `yun2024:113` | 6 | 4 | 0 | 4 | 6 | `stop` |
| `yun2024:357` | 2 | 0 | 0 | 0 | 2 | `stop`, leere Zellenliste |
| `yun2024:362` | 4 | 2 | 0 | 2 | 4 | `stop` |
| `yun2024:533` | 2 | 0 | 0 | 0 | 2 | `stop`, leere Zellenliste |
| `yun2024:615` | 4 | 2 | 0 | 2 | 4 | `stop` |
| `yun2024:616` | 4 | 2 | 0 | 2 | 4 | `stop` |
| `yun2024:626` | 2 | 0 | 0 | 0 | 2 | `stop`, leere Zellenliste |
| `yun2024:686` | 2 | 6 | 0 | 6 | 2 | `stop` |

Auf den fünf beantworteten Records sind **alle 16 Zellen falsch**; es gibt
keinen Zufallstreffer. Auf den drei übrigen Records enthält die Antwort eine
leere Zellenliste — Gemini rät dort nicht.

## 4. Das Fehlerbild ist dasselbe wie bei GLM

Vergleich der Zellmengen (Feld, Arm, Wert) je Record:

| Record | Zellmenge identisch mit GLM? | Was beide lesen | Gold |
|---|---|---|---|
| `yun2024:686` | ja, 6/6 | Gesamtzeile: 34/34, Mittel 146,4 / 128,3 | 17 und 17 |
| `yun2024:113` | ja, 4/4 | Arme vertauscht (459 Interventionsarm, 456 Kontrolle), Mittel 170,63 / 180,34 aus anderem Zeitpunkt | 456 / 459, Mittel 167,61 / 173,28 |
| `yun2024:615` | ja, 2/2 | randomisiert: 769 / 667 | 754 / 656 (28-Wochen-Kollektiv) |
| `yun2024:616` | ja, 2/2 | randomisiert: 769 / 667 | 754 / 656 (28-Wochen-Kollektiv) |
| `yun2024:362` | ja, 2/2 | randomisiert: 919 / 922 | 720 / 682 (nicht im gelieferten Text) |
| `yun2024:357` | nein | Gemini: keine Zelle; GLM: 21 / 20 | 13 / 13 |
| `yun2024:533` | nein | Gemini: keine Zelle; GLM: 34 / 30 | 37 / 35 |
| `yun2024:626` | nein | Gemini: keine Zelle; GLM: 2,5 / 3,7 (Prozent) | 2 / 3 (Ereignisse) |

Fünf von acht Zellmengen sind **zeichengleich** mit GLM. Das ist kein
Cache-Effekt: der Endpunkt antwortet mit `model = gemini-4-hydrogen`, und die
drei abweichenden Records zeigen eigenes Verhalten. Die Erklärung ist die
Tabelle selbst:

- **`yun2024:686`**: 34 ist die Summe beider Arme (17 + 17), im Text als
  „34 healthy adults" genannt. Beide Modelle lesen die Gesamtzeile und ordnen
  sie beiden Armen zu.
- **`yun2024:615`/`:616`**: Im Text stehen beide Zahlenpaare — 769/667
  (randomisiert) und 754/656 (28-Wochen-Kollektiv). Gold will das zweite Paar;
  beide Modelle nehmen das randomisierte.
- **`yun2024:113`**: Die Gruppengrößen sind seitenvertauscht, die Mittelwerte
  stammen aus einem anderen Zeitpunkt (GLM nennt „1-month follow-up"). Beides
  identisch bei GLM.
- **`yun2024:362`**: Beide lesen 919/922 — die einzigen Gruppengrößen, die im
  gelieferten Text stehen.

Das ist ein Bindungsproblem an der Tabelle, kein Erkennungsproblem: die Zahlen
werden richtig gelesen und der falschen Zeile, dem falschen Arm oder dem
falschen Analysekollektiv zugeordnet.

## 5. Erreichbarkeitsprüfung und Grenzen

`pruefe_gold_erreichbarkeit.py` sucht jeden Goldwert im gelieferten Markdown
(Obergrenze, kein Zeilenbeweis): **22 von 26 Goldwerten sind erreichbar**.
Vier fehlen, alle in `yun2024:362` — dort steht keine der vier Goldzahlen im
Dokument. Dieser Record ist im Harness nicht lösbar.

Ohne `yun2024:362` bleibt das Bild unverändert: 22 Goldzellen, 14 Zellen,
**TP 0**, FP 14, FN 22, F1 0,0000.

Weitere Grenzen:

- Acht Records und 26 Goldzellen sind eine Stichprobe ohne Konfidenzintervall;
  „0 von 8" ist kein Populationsschätzer, sondern ein Einzelbefund.
- Der Datensatz ist adversarial ausgewählt (nur GLM-Nulltreffer). Er misst
  nicht die allgemeine Extraktionsqualität der beiden Modelle.
- Ein Lauf je Modell, Temperatur 0. Keine Wiederholungsmessung, keine
  Aussage zur Stabilität.
- Das Gold dieser acht Records ist teilweise selbst umstritten: Der Kopf von
  `PMC4319071` (`yun2024:113`) wurde im Pilotlauf als fehlerhaft
  zusammengesetzt dokumentiert (Basic 459, Plus 456); beide Modelle liefern
  dieselbe Armzuordnung, das Gold die umgekehrte. Ob Gold oder Modell recht
  hat, ist ohne Quellprüfung offen. `yun2024:362` ist im gelieferten Text gar
  nicht belegt. Ein Modell kann hier verlieren, ohne schlechter gelesen zu
  haben.
- Die Aussage „Gemini ist so gut/schlecht wie GLM" ist mit diesem Set **nicht**
  belegt. Belegt ist: auf diesem Set liegt keiner der beiden richtig, und die
  Fehlbindungen sind überwiegend dieselben.

## 6. Reproduktion

```bash
.venv/bin/python public_benchmark/extended_benchmark/gemini_hydrogen_20261127/baue_testdatensatz.py
export GEMINI_API_KEY=...
.venv/bin/python public_benchmark/extended_benchmark/gemini_hydrogen_20261127/run_gemini.py --max-tokens 24000
.venv/bin/python public_benchmark/extended_benchmark/gemini_hydrogen_20261127/evaluate_testset.py
.venv/bin/python public_benchmark/extended_benchmark/gemini_hydrogen_20261127/pruefe_gold_erreichbarkeit.py
```

Artefakte: `testset_glm_null.jsonl` (Records mit Gold), `testset_meta.json`
(Auswahlregel, GLM-Zahlen), `gemini_predictions.jsonl` (Rohantworten),
`ergebnis.json` (Metriken je Record), `gold_erreichbarkeit.json`,
`probe_modell.json` (Modellbestätigung des Endpunkts).
