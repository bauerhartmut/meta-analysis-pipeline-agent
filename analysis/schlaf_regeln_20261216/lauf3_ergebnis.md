# Ergebnis Lauf 3 „schlafqualitaet“ (20261216_142219)

Der Plan stand vor dem Start fest: `lauf3_plan.md`.

- **Skript:** `lauf3_auswertung.py`. Es arbeitet offline auf einer Kopie
  des Laufs, die Datenbank wurde per Backup kopiert.
- **Rohdaten:** `lauf3_auswertung.json`.
- **Review:** Der Nutzer hat alle 20 Zeilen freigegeben.

**Frage:** Wie stark hängt eine schlechte Schlafqualität bei Studierenden
mit dem wahrgenommenen Stress zusammen?

## 1. Hauptergebnis

- k = 20 Studien, n = 19.911 insgesamt (Summe der n je Zeile), eine Zeile je Studie.
- Methode: Fisher-z, REML, KI nach HKSJ (`test = "knha"`).

| Kennzahl | Wert |
|---|---|
| gepooltes r | **0,372** (z = 0,391) |
| 95 %-KI (HKSJ) | 0,336 bis 0,408 |
| Prädiktionsintervall (r) | 0,238 bis 0,493 |
| τ² (z-Skala) | 0,0046 |
| Q (df = 19) | 71,85, p < 0,001 |
| I², auf Q-Basis (Higgins, Gewichte des Fixed-Effect-Modells) | **73,6 %** |
| I², auf Basis von τ² (REML, `metafor`) | 79,4 % |
| Abgleich mit R/metafor 5.2.1 | maximale Abweichung 4,6·10⁻⁷ |

**I²-Definition:** Der Laufbericht `metaanalyse_volltext.md` nennt die
Q-basierte Definition mit 73,6 %. `metafor` meldet I² aus τ² mit 79,4 %.
Beide Werte sind korrekt und stammen aus denselben Daten. In diesem
Dokument steht immer die Definition dabei.

**Prädiktionsintervall:** Der Laufbericht gibt es auf der z-Skala an (0,243
bis 0,540). Zurückgerechnet nach r ergibt das 0,238 bis 0,493. Die frühere
Angabe im Chat („0,243 bis 0,540“ als r) war falsch.

**Weitere Prüfungen aus dem Laufbericht:**

- Egger-Test: Intercept 0,135, p = 0,86.
- Leave-one-out-Schätzungen liegen zwischen 0,380 und 0,399 (z-Skala).

## 2. Trichter

| Stufe | Lauf 2 (120450) | Lauf 3 (142219) |
|---|---|---|
| Treffer der Suche | 1087 | 218 (mit Populationsblock) |
| Volltexte | 122 | 109 (63 neu geladen, 46 aus früheren Läufen, 1 Fehler) |
| geprüft im Gatekeeper | 122 | 110 |
| mit gedruckter Korrelation, gelesen | 20 von 61 | 50 (= max_studien) |
| Studien mit mindestens einer Zeile | 6 | 39 |
| extrahierte Zeilen | 49 | 442 |
| Quarantäne (Zitat nicht zeichengleich) | – | 16 |
| Zeilen in der Review (1 je Studie) | 3 | 20 |
| freigegeben und gepoolt | 1 | 20 |

## 3. Unabhängige Prüfung von K2 und V2

**Lesefenster:** Untersucht wurden die 50 gelesenen Studien. Gemessen wurde
mit derselben Definition der Zielstelle wie in `lesefenster_messung.py`
(Phrasen-Konstrukte und gedruckter r-Wert).

- 33 Studien haben eine Zielstelle. Bei **27 von 33 (82 %)** lag sie im
  Lesefenster des Laufs.
- Ohne Treffer: PMC12273034, PMC10342613, PMC10887844, PMC13861263,
  PMC12664194, PMC10254597.
  - PMC10342613 und PMC13861263 kamen trotzdem mit einer passenden Zeile ins
    Zieltor, über eine andere Stelle im Text.
- Zum Vergleich die Messung auf Lauf 2 (In-Sample): 42 von 47 (89 %).
  Bisheriges Fenster V0: 29 von 47 (62 %).

**Zieltor:** Alle 20 Zeilen in der Review sind Paare aus Schlafmaß und
Stressmaß.

- Abgelehnt hat der Nutzer keine Zeile.
- Kollisionen vom Typ „quality of life“ kamen nicht vor.
- Abweichungen bei Messinstrument und Design gibt es dennoch (Abschnitt 4).
  K2 prüft nur die Konstrukte, nicht das Instrument.

## 4. Handprüfung von Population, Maß und n

Grundlage ist der Volltext der Laufkopie. Der Abgleich mit dem Text steht
in `lauf3_auswertung.json`.

| PMCID | r | n | Befund |
|---|---|---|---|
| PMC13362819 | 0,33 | 40 | **Korrelation von Veränderungen** (PSQI, ΔPSS), einarmige Prä-Post-Studie |
| PMC10594478 | 0,441 | 72 | **AIS × PSS**. In derselben Tabelle 3 steht PSQI × PSS mit **r = 0,531** |
| PMC12554725 | 0,372 | 796 | **AIS × PSS-14** (Spearman) |
| PMC13017797 | 0,372 | 679 | Stress mit **eigener Skala** (auf Basis von SF-36 und CCSMHS), nicht mit der PSS. r stammt aus Tabelle 2, im Zitat steht keine Zahl |
| PMC13825543 | 0,464 | 300 | **gemischte Population:** 6 Gruppen zu je 50, davon 3 Gruppen Ärztinnen und Ärzte (Residents, Interns) |
| PMC13163972 | 0,235 | 708 | **Spearman ρ, nur Frauen** (Studentinnen der Medizin und Pflege) |
| PMC13468451 | 0,43 | 1297 | n aus dem Abstract. Die Methoden nennen 1297, Tabelle 1 nennt 1279. Spearman ρ |
| PMC11853987 | 0,477 | 955 | n aus dem Abstract. 955 gültige Bögen, die Korrelation bezieht sich auf die Gesamtstichprobe |
| PMC12900322 | 0,366 | 2317 | n aus dem Abstract. N = 2317 steht auch im Volltext |

Die übrigen 11 Studien untersuchen Studierende mit PSQI oder
Schlafqualität × PSS. Darunter sind Studierende der Medizin, Pflege,
Zahnmedizin und Gesundheitsberufe; PMC13462080 untersucht nur Frauen.

**Spearman-Koeffizienten** sind gemeinsam mit Pearson-r gepoolt. Spearman ρ
nutzen PMC13870342, PMC13825543, PMC13468451, PMC13163972, PMC13861263 und
PMC12554725.

**Fund für die Prüfregeln:** Bei PMC13017797 hat die Zeile ein Zitat ohne
den Wert bestanden. Der Wert ist richtig, steht aber nur in der Tabelle.

## 5. Sensitivitätsrechnungen

Alle Varianten sind mit `metafor` gerechnet (REML, knha) und nach r
zurückgerechnet.

| Variante | k | r | 95 %-KI | PI (r) | I² Q-basiert | I² metafor |
|---|---|---|---|---|---|---|
| Hauptanalyse | 20 | 0,372 | 0,336 bis 0,408 | 0,238 bis 0,493 | 73,6 % | 79,4 % |
| S1: ohne ΔPSS und AIS (PMC13362819, PMC10594478, PMC12554725) | 17 | 0,372 | 0,329 bis 0,413 | 0,225 bis 0,503 | 77,6 % | 83,1 % |
| S1b: wie S1, aber PMC10594478 mit PSQI r = 0,531 | 18 | 0,376 | 0,333 bis 0,418 | 0,226 bis 0,509 | 77,0 % | 83,1 % |
| S1c: wie S1, zusätzlich ohne PMC13017797 (eigene Stressskala) | 16 | 0,373 | 0,326 bis 0,417 | 0,215 bis 0,511 | 79,0 % | 84,7 % |
| S2: ohne n aus dem Abstract (PMC13468451, PMC11853987, PMC12900322) | 17 | 0,357 | 0,317 bis 0,395 | 0,237 bis 0,466 | 66,4 % | 69,2 % |
| S3: ohne gemischte Population (PMC13825543) | 19 | 0,368 | 0,330 bis 0,404 | 0,236 bis 0,486 | 73,6 % | 78,9 % |
| S4: alle Einschränkungen zusammen (8 Studien weniger) | 12 | 0,343 | 0,291 bis 0,394 | 0,211 bis 0,463 | 73,8 % | 72,4 % |

**Lesart:**

- Keine Variante verschiebt das Ergebnis über das KI der Hauptanalyse
  hinaus. Die strengste Variante S4 liegt mit 0,343 etwas niedriger; ihr KI
  überlappt mit dem der Hauptanalyse.
- Die Richtung ist in allen Studien gleich: Schlechterer Schlaf geht mit
  mehr Stress einher.
- Die Heterogenität bleibt in jeder Variante substanziell, I² liegt bei 66 %
  oder darüber. Das Prädiktionsintervall reicht etwa von 0,21 bis 0,51.

## 6. Bewertung

- Schlechtere Schlafqualität hängt bei Studierenden **moderat** mit höherem
  wahrgenommenem Stress zusammen: r ≈ 0,37, in der strengsten Variante 0,34.
  Dieser Befund ist gegenüber den markierten Vorbehalten robust.
- **Querschnittsdaten:** Eine kausale Richtung lässt sich nicht ableiten.
  Die Studien rahmen Stress mal als Ursache, mal als Folge von schlechtem
  Schlaf.
- **Für Lauf 4 ff. anderer Fragen:**
  1. Das Zieltor prüft keine Instrumente. AIS statt PSQI und
     Veränderungswerte gingen deshalb durch.
  2. Eine Wahlregel für Instrumente fehlt. Sie würde PSQI vor AIS bevorzugen,
     wenn beide in derselben Tabelle stehen.
  3. In der Review fehlen der Sprung zum Beleg für n und eine Korrektur für
     r. Das ist der nächste Schritt.
  - Jede Regel dazu braucht eine eigene Vorregistrierung.
