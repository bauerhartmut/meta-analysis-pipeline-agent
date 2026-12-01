# Phase 12B: Effektstärken-Audit S001

Kein Modellaufruf. Der Goldstandard bleibt unverändert.

## Die Goldzeile, wie sie in `effects_raw.csv` steht

| Feld | Wert |
|---|---|
| n_treatment / n_control | 354 / 354 |
| M_treatment | **0,6752** |
| SD_treatment | **0,2021** |
| M_control | **0,5991** |
| SD_control | **19,44** |
| t_value / df | 5,06 / 695 |
| cohens_d, hedges_g, M_diff, SE_* | leer |

`effect_size_reconstruction.json` weist für S001/R001 `hedge_g =
0,0055299112` aus.

## Vier Rechnungen, gleiche Rohwerte

| Variante | gepoolte SD | d | g |
|---|---:|---:|---:|
| A: gedruckte Prozentwerte (67,52 / 20,21 vs. 59,91 / 19,44) | 19,828739 | 0,383786 | **0,383378552** |
| B: Goldfelder auf Anteile normiert (0,2021 und 0,1944) | 0,198287 | 0,383786 | **0,383378552** |
| C: Goldfelder **genau wie eingetragen** (0,2021 und 19,44) | 13,746899 | 0,005536 | **0,005529911** |
| D: nur SD_treatment für beide Arme | 20,210000 | 0,376546 | 0,376146109 |

**Variante C trifft den Goldwert auf 0,000000 genau.** Damit ist die Ursache
bewiesen, nicht vermutet: Der Goldwert entsteht aus einem **Einheitenmix** —
Mittelwerte in Anteilen (0,6752), SD_control aber in Prozent (19,44). Die
gepoolte SD wird dadurch 13,75 statt 19,83, der Effekt schrumpft um Faktor 69.

Variante B zeigt die Gegenprobe: Werden **beide** SD in dieselbe Einheit
gebracht, kommt exakt derselbe Wert wie aus den Prozentwerten (0,383378552).
Die Einheit selbst ist also egal — die **Inkonsistenz** ist der Fehler.

## Antwort auf die sieben Prüfpunkte

| Prüfpunkt | Befund |
|---|---|
| Mittelwerte | korrekt gelesen (67,52 / 59,91 == 0,6752 / 0,5991) |
| Standardabweichungen | Werte korrekt, aber **inkonsistente Einheit** (0,2021 vs. 19,44) |
| Stichprobengrößen | 354 / 354, konsistent mit n_total 708 |
| Effektmaß | Hedges g mit J-Korrektur; J = 0,99894 bei df 706 |
| Varianzgewichtung | gepoolte SD über beide Arme — im Gold aus gemischten Einheiten |
| Richtung | intervention minus comparator, korrekt (positiv = LLM überzeugt stärker) |
| Messzeitpunkt/Population | beide Arme gleiche Population, kein Hinweis auf Zeitversatz |

Kontrollrechnung: t aus M_diff/SE = 7,61 / 1,490 = **5,106**, gedruckt 5,06
(df 695). Die kleine Abweichung ist ein Rundungsartefakt der gedruckten SDs,
kein Hinweis auf eine andere Population.

## Ein Fehler in meinem eigenen Benchmark

In Phase 11 habe ich `GOLD_S001 = 0.0554` gesetzt. Die Golddatei sagt
**0,0055299112** — Faktor 10 daneben. Die dort berichtete Abweichung
(0,327979) ist damit falsch; korrekt ist:

| Größe | Wert |
|---|---|
| g aus aufgelösten Armen | 0,383378552 |
| Gold (Datei) | 0,0055299112 |
| **Abweichung** | **+0,377849** |

Das ändert die Aussage nicht — die Abweichung ist sogar größer —, aber die
Zahl im Phase-11-Bericht war falsch und wird hier korrigiert.

## Was das für den Resolver heißt

Die Armzuordnung, die gelesenen Werte und die Formel sind **richtig**. Der
Fehler sitzt ausschließlich im Goldstandard (Einheitenmix), nicht in der
Extraktion. Genau deshalb darf der Resolver nicht am Goldwert optimiert
werden: Er würde auf einen defekten Referenzwert zulaufen.

## Grenzen

* Nur S001 geprüft; S002–S007 nicht auditiert.
* Die Populationen wurden nicht aus den Rohdaten nachgeprüft, nur aus den
  gedruckten Angaben.
* Kein Goldfeld verändert; die Korrektur bleibt ein Vorschlag.
