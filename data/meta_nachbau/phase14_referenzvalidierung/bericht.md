# Phase 14: Referenzvalidierung — Bericht

Kein Modellaufruf. Historische Golddateien unverändert.
Artefakte: `referenz_schema_v1.json`, `referenz_v3.json`.

## Die drei Status, getrennt

| Status | Anzahl | Bedeutung |
|---|---:|---|
| `formula_verified` | **12 / 12** | Effektgröße aus den gespeicherten Werten reproduzierbar |
| `source_verified` | **8 / 12** | Ausgangswerte **und Einheiten** durch Primärquelle bestätigt |
| `method_verified` | **9 / 12** | Effektmaß, Richtung und Berechnungsmethode bestätigt |

Die Differenz ist der Punkt: Dass alle zwölf formelhaft aufgehen, sagt nichts
über die Richtigkeit der Eingaben. „Gold korrekt" ist für 8 Effekte belegt,
nicht für 12.

## S006/R001 — geklärt, ohne automatische Korrektur

Der Goldwert ist nicht mit dem CSV-Feld `df = 820` reproduzierbar
(g = 0,146868, Differenz −0,00164). Er ist **mit df = 802** reproduzierbar:

| df | g | Differenz zum Goldwert |
|---:|---:|---:|
| 800 (n₁+n₂−2) | 0,148689190 | +1,86·10⁻⁴ |
| 801 | 0,148596521 | +9,28·10⁻⁵ |
| **802 (n₁+n₂)** | **0,148504024** | **+3,48·10⁻⁷** |
| 820 (CSV) | 0,146868077 | −1,64·10⁻³ |

Status: **`formula_verified` mit df = 802**, aber `method_verified: false`.
Welche Freiheitsgraddefinition das Paper verwendet, ist ohne Primärtext nicht
entscheidbar. Der Effektwert wird **nicht** korrigiert; das CSV-Feld `df` ist
als `inconsistent` markiert (820 statt 802).

## Referenzversion v3

| Kategorie | Inhalt |
|---|---|
| **bestätigte Korrektur** | S001/R001: `SD_control` 19,44 → 0,1944, `gold_g` 0,005530 → 0,383379. Beleg: Variante C trifft den alten Wert auf 0,000000 |
| **offen, nicht übernommen** | S006/R001 (df 820 vs. 802) |
| **unverändert, nicht quellenvalidiert** | S005/R001, S006/R002 |
| **unverändert, validiert** | S002/R001, S002/R002, S003/R001, S003/R002, S004/R001, S004/R002, S007/R001, S007/R002 |

Keine stillschweigende Übernahme offener Fälle.

## Yun-Obergrenze 0,9409

Die Arithmetik ist nachvollziehbar: 1 − 164/2773 = **0,940858**.
Die **Bezugsgrößen** sind es nicht: Weder 164 noch 2773 finden sich in den
vorhandenen Artefakten (Suche über `data/`, `docs/`, `scripts/`).

Damit gilt: **historisch berichtet, arithmetisch konsistent, nicht unabhängig
reproduziert.** Eine Neuberechnung unterbleibt, weil weder die 164 als
unauflösbar klassifizierten Goldzellen noch der Nenner 2773 belegt sind.
Die 0,9409 gehört zum Yun-Benchmark und nicht zu den zwölf Effekten dieser
Studie; die beiden Referenzsysteme werden nicht vermischt.

## Auswirkungen auf historische Benchmarkmetriken

**Nicht neu berechnet** — so verlangt es die Grenze (erst nach Einfrieren der
Referenz). Qualitativ, ohne Zahl:

* Das S001-Gold ist um Faktor ~69 zu klein. Jede Poolung, die S001 einbezieht,
  zieht den Schätzer Richtung 0 und überschätzt die Heterogenität.
* Die Gütezahlen aus Phase 5/6 sind deshalb gegen einen teils defekten
  Referenzwert gemessen. Sie werden nach dem Einfrieren neu gerechnet, nicht
  überschrieben.

## Grenzen

* `source_verified` stützt sich auf die in Phase 5 erhobenen Textstellen, nicht
  auf eine erneute Sichtung der PDFs.
* S005 und S006 bleiben ohne Primärtext — dort ist „korrekt" nicht behauptet,
  nur „formelhaft reproduzierbar".
* Der Einheitenstatus beruht auf den gedruckten Tabellen; die CSV hat keine
  Einheitenspalte, was die Ursache des S001-Fehlers ist.
* Kein Goldfeld geändert.
