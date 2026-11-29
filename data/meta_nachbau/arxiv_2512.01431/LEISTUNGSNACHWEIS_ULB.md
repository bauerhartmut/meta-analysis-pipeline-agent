# Leistungsnachweis (Kurzfassung, versioniert)

Vollfassung als Frebuff-Dokument: "Wissenschaftlich-technischer Leistungsnachweis:
Reproduktion und Fehlerdetektion in einer peer-reviewten Meta-Analyse".

## Bibliografie des Untersuchungsfalls

Hoelbling, L., Maier, S. & Feuerriegel, S. (2025). A meta-analysis of the persuasive
power of large language models. Scientific Reports 15, Artikel 43818.
DOI 10.1038/s41598-025-30783-y (CC BY 4.0, publiziert 2025-12-12; Preprint
arXiv:2512.01431 vom 2025-12-01). Autoren-Repository:
github.com/SM2982/MetaanalysisLLMPersuasion. Audit-Stand: Commit b956829.

## Verdikt

NO-GO fuer die Integration als vollstaendiger Reproduktionsbenchmark (2 von 4
Gate-Kriterien). Die Statistik ist reproduziert, der Zugang und die
Abhaengigkeitsstruktur sind es nicht.

| Kriterium | erfuellt | Befund |
|---|---|---|
| 7/7 Primaerstudien zugaenglich | nein | 6/7 geladen und validiert |
| 12 Effektgroessen rekonstruierbar | ja | max. Abweichung 3,1e-08 |
| Statistik unabhaengig reproduziert | ja | siehe Tabelle unten |
| Abhaengigkeiten korrekt behandelt | nein | 5 Studien mit je 2 Effekten |

## Reproduktion

| Kennzahl | eigen | Autoren |
|---|---|---|
| Gepooltes Hedges' g | 0,022627 | 0,0226 |
| SE | 0,035987 | 0,0360 |
| 95-%-KI | [-0,04791; 0,09316] | [-0,0479; 0,0932] |
| tau^2 | 0,010117 | 0,0101 |
| Q(11) | 40,066 | 40,0665 |
| I^2 | 75,97 % | 75,97 % |
| Trim-and-Fill | 0 fehlend | 0 fehlend |
| Egger z | 2,55 | 2,37 (nicht exakt nachgebildet) |

## Befund 1: Einheitenuebertragung bei S001

Primaerstudie (Schoenegger et al., arXiv:2505.09662, Tabelle 1): Claude 67,52
(SD 20,21) gegen Human 59,91 (SD 19,44), t(695) = 5,06, n = 354/354.
Datensatz der Meta-Analyse: M 0,6752 / SD 0,2021 gegen M 0,5991 / SD 19,44.

- g im Datensatz 0,0055, mit konsistenter Einheit 0,3834
- Pooled g 0,0226 -> 0,0614, KI [-0,032; 0,155], tau^2 0,0214, I^2 86,96 %
- Reine Sensitivitaetsrechnung mit den Zahlen der Primaerstudie, keine Schaetzung

## Befund 2: abhaengige Effektgroessen

S002, S003, S004, S006, S007 steuern je zwei Effekte bei; das Modell behandelt alle
als unabhaengig. S004/R002 ist im Datensatz selbst als "two dependent outcomes from
the same participant sample" kommentiert. Folge: zu kleine Standardfehler, zu hohe
Gewichte. Offener Pruefhinweis, kein nachgewiesener Fehler.

## Befund 3: Versionsvergleich

Tabelle 4: Verlagsfassung [-0,048; 0,093], arXiv-Fassung [-0,048; 0,099],
Repo-Output 0,0932. Abschreibfehler im arXiv, in der Verlagsfassung korrigiert.

## Grenzen

- S006 (Karinshak et al., DOI 10.1145/3579592) nur als Bronze-Kopie beim Verlag;
  nach Policy nicht automatisch abgerufen, nicht ersetzt.
- Egger-Test nicht exakt nachgebildet (z 2,55 vs. 2,37), vier Varianten dokumentiert.
- Keine vollstaendige Reproduktion aller Analysen (Subgruppen, Moderatoren).
- S001-Befund an der Primaerstudie belegt, aber nicht extern gegengeprueft.

## Belege

1. `daten/effect_size_reconstruction.json` - 12 Effekte, Abweichungen
2. `daten/statistical_reproduction.json` - Modell, Heterogenitaet, Sensitivitaet
3. `daten/egger_varianten.py` - dokumentierte Varianten des Egger-Tests
4. Commit b956829 - Skripte phase2b_2512_{daten,statistik,zugang,bericht}.py

## Einordnung

Technischer Leistungsnachweis, keine wissenschaftliche Begutachtung. Der S001-Befund
ist nicht als Fehler der Originalpublikation bestaetigt; dafuer waere eine
Rueckmeldung an die Autoren oder eine unabhaengige Zweitpruefung noetig.
