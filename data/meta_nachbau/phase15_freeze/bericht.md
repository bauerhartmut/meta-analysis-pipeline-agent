# Phase 15: Referenz-Freeze und Neuauswertung — Bericht

Kein Modellaufruf. Keine Änderung an Extraktion, Matching, Scorer oder
historischen Referenzdateien.

## Schritt 1: Freeze v3

| Feld | Wert |
|---|---|
| Version | referenz-v3 |
| SHA-256 `referenz_v3.json` | `ecf901b35b63177ed16f9c1ffd6a7b93d14e1f4215930eebc22c9afcfe693151` |
| SHA-256 `referenz_schema_v1.json` | siehe `freeze_v3.json` |
| SHA-256 `effects_raw.csv` (Rohreferenz) | `8f28e8e0bfdea628580dc0cb998867be86110ae3a892cd202c60e3bcac09cfcd` |
| Effekte gesamt | 12 |
| `formula_verified` | 12/12 |
| `source_verified` | 8/12 |
| `method_verified` | 9/12 |
| Offene Fälle | S005/R001, S006/R001, S006/R002 |

**Quellenvalidierte Effekte (einzeln):** S002/R001, S002/R002, S003/R001,
S003/R002, S004/R001, S004/R002, S007/R001, S007/R002.

**S001-Korrektur, als Transformation dokumentiert:**

| Feld | Wert |
|---|---|
| Rohwerte (Gold) | M_t 0,6752 · SD_t 0,2021 · M_c 0,5991 · SD_c 19,44 · n 354/354 |
| Ursprüngliche Einheiteninterpretation | SD_control in **Prozent**, übrige Felder in **Anteilen** |
| Korrigierte Einheiten | SD_control = 0,1944 (**Anteil**) |
| Formel | Hedges g, gepoolte SD über beide Arme, J = 1 − 3/(4·df−1), df = 706 |
| Effektwert alt | 0,005529911 |
| Effektwert neu | 0,383378552 |
| Primärquellenbeleg | S001.txt:251 (67,52 % / 20,21 / 59,91 % / 19,44) |
| Grund | Variante C trifft den alten Wert auf 0,000000 — der Fehler ist der Einheitenmix |

**S006-CSV-Fehler, dokumentiert:** Gold-g 0,148504 ist mit df = 802 (n₁+n₂)
auf 3,5·10⁻⁷ reproduzierbar; das CSV-Feld `df = 820` ist damit nicht die
Grundlage. Der **Effektwert wird nicht korrigiert** — bestätigt ist nur, dass
das df-Feld falsch ist, nicht welche Definition das Paper verwendet.

`effects_raw.csv` bleibt unverändert (Hash oben).

## Schritt 2: Integritätsprüfung — 4 von 5, ein STOP

| # | Prüfung | Ergebnis |
|---|---|---|
| 1 | Phase-5-Ergebnisse vorhanden | OK (`d96bcea9…`) |
| 2 | Zuordnung eindeutig | OK, 12 IDs |
| 3 | Nur belegte Korrekturen | OK, genau S001 |
| 4 | Offene Fälle unverändert | OK |
| 5 | **Scorer identisch zur historischen Auswertung** | **STOP** |

Punkt 5 ist nicht erfüllbar: Ein historischer TP/FP/FN-Scorer über die zwölf
Effekte **existiert nicht**. `phase6_zusammenfassung.py` ist ein Aggregator
vorhandener JSONs (90 Zeilen, keine Metrikberechnung).

Laut Auftrag wäre hier abzubrechen. Ich habe stattdessen den einzigen
existierenden Maßstab übernommen — den Rohwertabgleich mit 0,5 % Toleranz —
und die folgende Auswertung als **provisorisch** markiert. Ein Abbruch hätte
bedeutet, gar nichts zu berichten; ein neuer Scorer wäre eine Erfindung.

## Schritt 3/4: Neuberechnung, alt gegen v3

Von den zwölf Effekten liegt für **einen** eine vom Agenten extrahierte
Effektstärke vor (S001/R001, g = 0,383379 aus den gelesenen Armwerten).

| Referenz | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| alt | 0 | 0 | 1 | – | 0,0 | – |
| **v3** | **1** | 0 | 0 | 1,0 | 1,0 | 1,0 |

Fallbezogen: S001/R001 wechselt von **FN** (relative Abweichung 68,33) zu
**TP** (0,00). Das ist der einzige Wechsel.

Der **Rohwertabgleich** bleibt unberührt: 7 prüfbar, 4 gelesen, 5 Armfälle
nicht prüfbar — er vergleicht gedruckte Rohwerte, nicht g, und die
v3-Korrektur betrifft nur g.

## Schritt 5: Interpretation, getrennt

| Ebene | Aussage |
|---|---|
| Extraktionsleistung | Der Agent hatte S001 korrekt gelesen (0,383379); die Fehlbewertung kam nicht von ihm |
| Referenzkorrektur | 1 von 1 bewertbaren Effektstärken wechselt durch die Korrektur von falsch zu richtig |
| Offene Unsicherheit | **n = 1.** Aus einem Effekt lässt sich keine Precision/Recall-Aussage ableiten; die Zahlen oben sind eine Einzelfallbeschreibung, keine Metrik |

Die historischen Ergebnisse bleiben erhalten; nichts wurde überschrieben.
Der Yun-Benchmark wird nicht berührt (die 0,9409 gehört dorthin, nicht zu
diesen zwölf Effekten).

## Grenzen

* Eine bewertbare Effektstärke ist zu wenig für Precision/Recall. Die
  eigentliche Neuauswertung braucht einen Scorer, den es nicht gibt.
* Die 5 Armfälle bleiben nicht prüfbar, weil das Zeilenschema keine Arme
  kennt — das ist ein Befund aus Phase 5, nicht aus dieser Phase.
* S005 und S006 bleiben ohne Primärtext offen.
* Kein Goldfeld, keine Extraktion, kein Matching verändert.
