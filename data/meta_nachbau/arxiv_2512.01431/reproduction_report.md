# Phase 2B: Reproduktionsaudit arXiv 2512.01431

Meta-Analyse: *A Meta-analysis of the Persuasive Power of Large Language Models*
(arXiv:2512.01431; publiziert als Sci Rep, DOI 10.1038/s41598-025-30783-y).

## Ergebnis

**Verdikt: NO-GO** - 2 von 4 Gate-Kriterien erfuellt.

| Kriterium | erfuellt | Befund |
|---|---|---|
| alle sieben Primaerstudien vollstaendig zugaenglich | nein | 6/7 geladen und validiert |
| alle zwoelf Effektgroessen nachvollziehbar rekonstruiert | ja | max. Abweichung g_eigen vs. g_autoren = 3.1e-08 |
| statistische Ergebnisse unabhaengig reproduziert | ja | Pool 0.022627 vs 0.0226; I2 75.97 vs 75.97; Egger-z 2.55 vs 2.37 |
| methodische Abhaengigkeiten korrekt beruecksichtigt | nein | 5 Studien mit je 2 Effekten (S002, S003, S004, S006, S007); S004/R002 laut Datensatz zwei abhaengige Outcomes derselben Stichprobe |

## 1. Studienidentitaet und Zugang

| ID | Studie | Quelle | Kennung | Bytes | SHA-256 (Anfang) | validiert |
|---|---|---|---|---:|---|---|
| S001 | Schoenegger et al. 2025 | arXiv | arXiv:2505.09662 | 2508564 | cafb8b865dcdf5c2 | ja |
| S002 | Chen et al. 2025 | arXiv | arXiv:2505.00036 | 2793012 | c0246d5c974f0080 | ja |
| S003 | Salvi et al. 2025 | Europe PMC (JATS) | PMC12367540 | 113023 | 0c4d7d2360cb4b8e | ja |
| S004 | Chu & Liu 2024 | OSF/PsyArXiv | psyarxiv c3549 | 839801 | f2c4a88ef22a4c54 | ja |
| S005 | Goldstein et al. 2024 | Europe PMC (JATS) | PMC10878360 | 55527 | e7384212b9a2b5ec | ja |
| S006 | Karinshak et al. 2023 | keine (Verlags-Host) | 10.1145/3579592 | - | - | **nein** |
| S007 | Bai et al. 2025 | Europe PMC (JATS) | PMC12215518 | 115946 | edbc273fafd5c109 | ja |

Nicht beschafft: **Karinshak et al. 2023** (10.1145/3579592). OpenAlex weist nur eine Bronze-Kopie beim
Verlag aus (`oa_status = bronze`, `any_repository_has_fulltext = false`). Nach der
Policy werden Verlags-Hosts nicht automatisch abgerufen; damit fehlt eine der sieben
Studien und das Zugangsgate ist nicht erfuellt. Die Studie wurde nicht ersetzt.

## 2. Effektgroessen (WP 5-6)

Alle zwolf Effekte wurden aus den Rohwerten der Autoren-Tabelle nachgerechnet
(M/SD/n, t, F, Regressions-B/SE, OR+KI, Anteile+KI) mit `escalc`-SMD-Logik,
Prioritaetsreihenfolge und J-Korrektur wie im R-Code.

| Effekt | Methode | g (eigen) | g (Autoren) | |diff| |
|---|---|---:|---:|---:|
| S001/R001 | Mean+SD | 0.005530 | 0.005530 | 4.0e-10 |
| S002/R001 | Reg b/SE -> t -> SMD | 0.017610 | 0.017610 | 0.0e+00 |
| S002/R002 | Reg b/SE -> t -> SMD | -0.070267 | -0.070267 | 1.0e-10 |
| S003/R001 | OR to d | 0.326902 | 0.326902 | 0.0e+00 |
| S003/R002 | OR to d | 0.108905 | 0.108905 | 0.0e+00 |
| S004/R001 | Mean+SD | -0.070311 | -0.070311 | 1.8e-08 |
| S004/R002 | Mean+SD | -0.035622 | -0.035622 | 7.6e-09 |
| S005/R001 | Mean+SD | -0.131359 | -0.131359 | 2.0e-10 |
| S006/R001 | F to d | 0.148504 | 0.148504 | 7.3e-09 |
| S006/R002 | Mean+SD | 0.195395 | 0.195395 | 3.1e-08 |
| S007/R001 | Reg b/SE -> t -> SMD | 0.022318 | 0.022318 | 2.0e-09 |
| S007/R002 | Reg b/SE -> t -> SMD | -0.052794 | -0.052794 | 1.7e-09 |

Maximale Abweichung: **3.1e-08** - die Effektberechnung ist exakt reproduziert.

## 3. Statistik (WP 7)

| Groesse | eigen | Autoren | |diff| |
|---|---:|---:|---:|
| Pooled g | 0.022627 | 0.0226 | 2.73e-05 |
| SE | 0.035987 | 0.0360 | 1.27e-05 |
| KI unten | -0.047906 | -0.0479 | 6.50e-06 |
| KI oben | 0.093161 | 0.0932 | 3.90e-05 |
| tau^2 | 0.010117 | 0.0101 | 1.70e-05 |
| Q | 40.066000 | 40.0665 | 5.00e-04 |
| I^2 | 75.967717 | 75.9700 | 2.28e-03 |
| Egger b0 | -0.136546 | -0.1358 | 7.46e-04 |
| Egger z | 2.548835 | 2.3698 | 1.79e-01 |
| Trim-and-Fill (fehlende Studien) | 0 | 0 | 0 |

REML, Q, tau^2, I^2 und Trim-and-Fill stimmen. Der Egger-Test trifft den
veroeffentlichten z-Wert nicht exakt (Abweichung 0.18); Vorzeichen und
Signifikanzniveau stimmen. metafor schaetzt tau^2 im Modell mit Moderator neu;
mit den veroeffentlichten Angaben ist die exakte interne Gewichtung nicht
eindeutig rekonstruierbar. Das ist eine Grenze des Audits, kein Widerspruch
zum Ergebnis.

## 4. Abhaengigkeiten (WP 8)

Zwoelf Effekte stammen aus sieben Studien; fuenf Studien steuern je zwei bei:

- **S002**: R001 (Reg b/SE -> t -> SMD), R002 (Reg b/SE -> t -> SMD)
- **S003**: R001 (OR to d), R002 (OR to d)
- **S004**: R001 (Mean+SD), R002 (Mean+SD)
- **S006**: R001 (F to d), R002 (Mean+SD)
- **S007**: R001 (Reg b/SE -> t -> SMD), R002 (Reg b/SE -> t -> SMD)

Das Modell behandelt sie als unabhaengig (kein Studieneffekt, keine Kovarianz).
Der Datensatz markiert das Problem selbst: S004/R002 ist mit *two dependent
outcomes from the same participant sample* kommentiert. Der Standardsatz ist
damit zu klein, die Gewichte der betroffenen Studien zu hoch. Das Gate
verlangt korrekte Behandlung der Abhaengigkeiten - erfuellt ist es nicht.

## 5. Datenfund: Einheitenfehler bei S001

Die Primaerstudie berichtet Compliance als Prozentwerte: LLM M = 67,52 %
(SD 20,21) gegen Mensch M = 59,91 % (SD 19,44). In der Autoren-Tabelle steht
M_treatment = 0,6752 mit SD_treatment = 0,2021 (durch 100 geteilt), aber
M_control = 0,5991 mit SD_control = **19,44** (nicht geteilt).

- g im Datensatz: **0.0055**
- g nach Korrektur nur der Einheit: **0.3834**
- Pooled g: **0.0226** -> **0.0614**, KI [-0.0320; 0.1547], tau^2 0.0214, I^2 86.96 %

Das ist eine Sensitivitaetsrechnung mit den Zahlen der Primaerstudie, keine
Schaetzung und kein Eingriff in die Originaldaten. Sie zeigt: die Studie mit
dem groessten Einzeleffekt geht derzeit mit fast null ein.

## 6. Versionsvergleich (WP 10)

Die Sci-Rep-Fassung (PMC12705996) nennt in Tabelle 4 fuer alle Studien
0,023 [-0,048; **0,093**] und I^2 = 75,97 %. Die arXiv-Fassung nennt an
derselben Stelle [-0,048; **0,099**]. Der Modelloutput im Repo zeigt
[-0,0479; 0,0932]; die arXiv-Tabelle enthaelt also einen Abschreibfehler,
der in der Verlagsfassung korrigiert ist. Alle anderen Kennzahlen stimmen
zwischen beiden Fassungen ueberein.

## 7. Was das fuer den Benchmark bedeutet

- Reproduzierbar ist die **Statistik**: Effekte, Pooling, Heterogenitaet und
  Trim-and-Fill sind mit den Repo-Daten exakt nachrechenbar.
- Nicht erfuellt ist das **Zugangsgate**: 6/7 Studien, S006 nur als
  Bronze-Kopie beim Verlag.
- Nicht erfuellt ist die **Unabhaengigkeitsforderung**: fuenf Studien mit je
  zwei Effekten, mindestens ein Paar nachweislich aus derselben Stichprobe.
- Der Datensatz enthaelt einen **Einheitenfehler**, der den Pooled Estimate
  um rund ein Drittel verschiebt. Fuer einen Benchmark ist das kein Ausschluss,
  sondern ein guter Testfall fuer Fehlererkennung - aber die Goldwerte muessen
  dann als 'publiziert, fehlerhaft' deklariert werden.

