# Phase 13: Goldstandard-Audit — Bericht

Kein Modellaufruf. Originalgold **unverändert**; korrigierte Fassung in
`gold_referenz_v2.json`.

## Alle zwölf Effekte nachgerechnet

| ID | Art | Gold g | nachgerechnet | Differenz |
|---|---|---:|---:|---:|
| S001/R001 | mean_sd | 0,005529911 | 0,005529911 | 0 |
| S002/R001 | md_se | 0,017609809 | 0,017609809 | 0 |
| S002/R002 | md_se | −0,070266978 | −0,070266978 | 0 |
| S003/R001 | or | 0,326901592 | 0,326901592 | 0 |
| S003/R002 | or | 0,108905117 | 0,108905117 | 0 |
| S004/R001 | mean_sd | −0,070310540 | −0,070310540 | 0 |
| S004/R002 | mean_sd | −0,035621775 | −0,035621775 | 0 |
| S005/R001 | mean_sd | −0,131359413 | −0,131359413 | 0 |
| **S006/R001** | f | 0,148503676 | 0,146868077 | **−0,00164** |
| S006/R002 | mean_sd | 0,195395169 | 0,195395169 | 0 |
| S007/R001 | md_se | 0,022318184 | 0,022318184 | 0 |
| S007/R002 | md_se | −0,052794345 | −0,052794345 | 0 |

**11 von 12 sind formal exakt reproduzierbar.** Die Effektmaße sind
konsistent verwendet (Hedges g mit J-Korrektur; bei OR `d = ln(OR)·√3/π`; bei
M_diff/SE `SMD = t·√(1/n₁+1/n₂)`; bei F `d = 2√(F/df)`).

## Ein Einheitenfehler, einer offen

**S001/R001 — belegt:** SD_control steht in Prozent (19,44), alle anderen
Felder in Anteilen (0,6752 / 0,2021 / 0,5991). Variante C trifft den alten
Wert auf 0,000000; mit konsistenten Einheiten ergibt sich **0,383379**.
Korrektur in v2: `gold_g = 0,383378552`, `SD_control = 0,1944`.

**S006/R001 — offen:** Gold 0,148504, nachgerechnet 0,146868. Zusätzlich nennt
die CSV `df = 820`, obwohl n = 401/401 auf df = 800 führt. Kein Primärtext im
Arbeitsverzeichnis → **nicht entschieden**, als offener Punkt geführt.

## Einheiten, je Feld mit Quelle

Für jeden Armwert steht die Einheit mit Herkunft (`scripts/phase13_gold_audit.py`,
Konstante `EINHEITEN`). Nicht aus der Größenordnung geraten:

* S001: Anteile, außer SD_control (Prozent) — Quelle: gedruckte Tabelle
  (67,52 % / 20,21 / 59,91 % / 19,44).
* S004 (beide), S006/R002: 5-Punkt-Skala, konsistent.
* S005: alle vier Werte Prozent, konsistent.
* S002, S003, S007: keine Armwerte, sondern Kontrast bzw. Teststatistik.

**Ergebnis: 1 von 5 Armzeilen inkonsistent, 4 von 5 konsistent.**

## Goldfehler und Extraktionsfehler getrennt

| Kategorie | Befund |
|---|---|
| Goldfehler (belegt) | S001/R001 Einheitenmix |
| Gold offen | S006/R001 (nicht reproduzierbar, kein Primärtext) |
| Extraktionsfehler | in diesem Audit **keine** — die Arme wurden korrekt gelesen |
| Nicht prüfbar am Primärtext | S005/R001, S006 (kein Dokument) |

Die beiden Qualitätsdimensionen bleiben getrennt: Referenzqualität
(11/12 reproduzierbar, 1 Fehler belegt, 1 offen) und Extraktionsqualität
(aus Phase 5/9/10, hier nicht neu bewertet).

## Die 0,9409-Grenze

In den vorhandenen Artefakten ist **keine** Zahl 0,9409 zu finden (Suche über
`data/`, `docs/`, `scripts/`). Ich kann die theoretische Obergrenze deshalb
nicht neu bestimmen: Es fehlt die Bezugsgröße (Anzahl der als nicht auflösbar
geltenden Goldzellen im Yun-Benchmark). Die Neuberechnung ist offen und wird
nicht geschätzt.

## Grenzen

* S005/R001 und S006 sind am Primärtext nicht prüfbar (kein Dokument bzw.
  Werte nicht im Volltext). Ein „Gold korrekt" ist für sie **nicht** belegt.
* Nur die zwölf Goldeffekte geprüft, nicht die 20 CSV-Zeilen (8 sind keine
  Goldeffekte).
* Einheiten beruhen auf den gedruckten Tabellen; die CSV selbst trägt keine
  Einheitenspalte — das ist die eigentliche Ursache des S001-Fehlers.
* Kein Goldfeld überschrieben, keine Benchmark-Zahl neu gerechnet.
