# Phase 2B: Lauf der Projekt-Pipeline auf den sieben Primaerstudien

Ziel: die Meta-Analyse von 2512.01431 nicht mit Audit-Skripten, sondern
mit der Effekt-Extraktion der Projekt-Pipeline rekonstruieren.

Aufbau: lokale Volltexte (keine Suche, kein Netzzugriff ausser dem
Modellaufruf), Kette wie im Orchestrator (`save_source_text` ->
Tabellenbloecke -> `EffectExtractor`), Modell `gwdg/qwen3.5-397b-a17b`,
eine Lesung je Dokument (kein Doppelpass).

## Befund 1: die Produktionseinstellung liest die Ergebnisse nicht

Mit dem Standardbudget von 24.000 Zeichen lieferte S001 **0 Zeilen**.
Ursache ist die Textauswahl, nicht das Modell: Der Volltext hat 135.120
Zeichen, der Ergebnisabschnitt mit den Compliance-Werten liegt bei Zeichen
19.429 - im gewaehlten Fenster kommt `67.52` **null** mal vor.

Gegenprobe: derselbe Prompt mit einem Fenster, das die Stelle enthaelt,
liefert **5 Zeilen**, darunter den Gesamtwert `7.61` mit KI `[4.66; 10.56]` - exakt Tabelle 1 der Primaerstudie.

## Befund 2: mit groesserem Fenster extrahiert die Pipeline, rekonstruiert
## die Meta-Analyse aber nicht

Mit 60.000 Zeichen Budget:

| Dokument | extrahierte Zeilen | davon in g konvertierbar |
|---|---:|---:|
| S001 | 13 | 0 |
| S002 | 8 | 8 |
| S003 | 11 | 8 |
| S004 | 0 | 0 |
| S005 | 6 | 0 |
| S007 | 12 | 11 |
| **gesamt** | **50** | **27** |

Abgleich gegen die zwoelf Gold-Effekte (Konversion wie im Review:
MD/SE -> t -> d, OR -> d, danach J-Korrektur):

- Gold-Effekte mit einer konvertierbaren Pipeline-Zeile: **6/12**
- davon innerhalb 1 % des Gold-g: **0/12**

| Studie | Rep | Outcome (Gold) | g Gold | g Pipeline | Abweichung |
|---|---|---|---:|---:|---:|
| S001 | R001 | compliance rate | 0.0055 | - | - |
| S002 | R001 | attitude change | 0.0176 | 0.0162 | 0.0014 |
| S002 | R002 | attitude change | -0.0703 | 0.0000 | 0.0703 |
| S003 | R001 | attitude change | 0.3269 | 0.1958 | 0.1311 |
| S003 | R002 | attitude change | 0.1089 | 0.1132 | 0.0043 |
| S004 | R001 | policy support | -0.0703 | - | - |
| S004 | R002 | behavioral intention | -0.0356 | - | - |
| S005 | R001 | scaled agreement | -0.1314 | - | - |
| S006 | R001 | perceived message effectiveness | 0.1485 | - | - |
| S006 | R002 | perceived message effectiveness | 0.1954 | - | - |
| S007 | R001 | policy support | 0.0223 | 0.0158 | 0.0065 |
| S007 | R002 | policy support | -0.0528 | -0.0372 | 0.0156 |

## Was die Pipeline richtig gelesen hat

Fuer S007 traf sie die beiden Regressionswerte des Reviews exakt:
`0.26` (SE `0.95`) und `-0.52` (SE `0.62`). Fuer S001 traf sie die
Truthful-Bedingung (`3.48 [0.82; 6.14]`), nicht aber den Gesamtwert
(`7.61`), den das Review gepoolt hat.

## Warum die Rekonstruktion scheitert

1. **Kein Arm-n.** Das Zeilenschema hat ein Feld `n` fuer die
   Gesamtstichprobe. Fuer `d = t * sqrt(1/n1 + 1/n2)` braucht man die
   Armgroessen; bei S007 sind es 300/300, das Feld nennt 1.203.
2. **Fehlende Praezision.** S005 liefert sechs Zeilen ohne SE und ohne KI
   (`23.0`, `19.1`, ...) - nicht konvertierbar.
3. **Leere Dokumente.** S004 (PsyArXiv-PDF) ergab 0 Zeilen.
4. **Skalierung.** S003 gab `or`-Werte wie `0.812` bei KI `[0.26; 1.607]`,
   waehrend das Review `1.812` verwendet - die Zeile meint offenbar einen
   anderen Bezug (log-OR/Referenzarm), nicht dieselbe Groesse.
5. **Fehlende Studie.** S006 hat keine freie Kopie und lief nicht mit.

## Verdikt

Die Pipeline hat die Meta-Analyse **nicht** rekonstruiert: 0 von 12
Gold-Effekten liegen nach der Konversion innerhalb 1 %. Sie liest
einzelne Werte korrekt, wenn sie im Textfenster stehen - die
Rekonstruktion der gepoolten Statistik bleibt der Audit-Kette
vorbehalten (max. Abweichung 3,1e-08 gegen die Autorenwerte).

Fuer die Aussendarstellung heisst das: die Pipeline liefert die
Extraktion, das Audit die Rekonstruktion. Der Satz "unsere Pipeline hat
die Meta-Analyse reproduziert" ist mit diesem Lauf nicht belegt.

## Reproduktion

```
.venv/bin/python.exe scripts/phase2b_2512_pipeline_lauf.py --alle --einfach --budget 60000
python scripts/phase2b_2512_pipeline_abgleich.py
python scripts/phase2b_2512_pipeline_bericht.py
```

Rohdaten: `daten/pipeline_extraktion.json` (50 Zeilen),
`daten/pipeline_abgleich.json`, `daten/probe_s001.json`, Lauf-DB
`pipeline_lauf.db` und Log `pipeline_lauf.log` (lokal, gitignoriert).
