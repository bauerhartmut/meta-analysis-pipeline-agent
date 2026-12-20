# Ergebnis: Benchmark mit und ohne Skills

Lauf am 2026-12-20, Plan vorher festgelegt (`PLAN.md`, Commit `310e018`). 22 Studien, 66 Aufrufe, keine
Verbindungsfehler, 770.643 Eingabe- und 129.654 Ausgabe-Token. Modell: gwdg/qwen3.5-397b-a17b.

## Antwort

- **Gegen den heutigen Prompt** sind die Skills besser: 21 statt 17 von 22 Fällen richtig, kein Fall schlechter.
- **Gegen den neutralen Prompt** (ganzer Text, gleiches Format, keine Regeln) bringen die Skill-Regeln beim Wert
  **keinen messbaren Vorteil**: beide 21 von 22. Der Gewinn kommt also vor allem vom ganzen Text und vom klaren Format.
- Das vorab festgelegte Erfolgskriterium ist gegen „heute“ erfüllt, gegen „neutral“ **nicht**.

## Nach Plan gewertet

| | heute | neutral | skill |
|---|---|---|---|
| Korrelation oder Enthaltung richtig (22) | 17 | 21 | 21 |
| falscher Wert | 1 | 1 | 1 |
| offen | 2 | 0 | 0 |
| Antwort abgeschnitten | 2 | 0 | 0 |
| Fallzahl richtig / falsch / offen | 13 / 1 / 3 | 17 / 1 / 0 | 14 / 1 / 3 |
| Korrelationsart richtig (17) | nicht abgefragt | 16, 1 falsch | 17 |
| Schlafrichtung richtig (18) | nicht abgefragt | 18 | 15, 3 offen |

Exakter McNemar-Test: skill gegen heute 4 besser, 0 schlechter, p = 0,125. Skill gegen neutral 1 zu 1, p = 1,0.
Keiner der Unterschiede ist statistisch gesichert.

## Nachkontrolle (nach dem Lauf, nicht vorab geplant)

- **Ein Vergleichswert war falsch.** Bei PMC10893754 hatte die KI 1315 als Fallzahl festgelegt. Der Artikel bezieht
  die Tabelle auf die 913 Personen mit nächtlichem Sport; „neutral“ und „skill“ haben das richtig gelesen. Korrigiert
  stünde die Fallzahl bei 18 von 18 (neutral) und 15 von 18 (skill). Die Tabelle oben bleibt nach Plan.
- **Ein Treffer von „neutral“ ist geschenkt.** Bei PMC12835080 (drei Wellen) schrieb das Modell neun Werte in ein Feld;
  gewertet wurde der erste. Streng wären es 20 von 22. Der Skill meldete dort begründet „unklar“, wie vorgesehen.
- **Der Skill ließ Angaben weg.** In 3 Fällen (PMC11431134, PMC12403425, PMC13525800) lieferte er weder Fallzahl noch
  Skalen, obwohl sie im Text stehen. Das ist eine echte Schwäche.
- **Zitate sind mit Skill genauer:** 6 von 176 haben einen anderen Wortlaut, ohne Regeln 25 von 241.
- Die falschen Fälle: skill nahm bei PMC8817630 einen Teilwert (0,292) statt sich zu enthalten. neutral nahm bei
  PMC11884112 einen Regressionswert (0,473). heute nahm bei PMC8817630 ebenfalls Teilwerte.

## Codeprüfung

- Keiner der beiden falschen Werte (je einer bei neutral und skill) wurde bestätigt.
- Sie ist aber **zu streng**: Bei 7 von 21 richtigen Skill-Antworten meldete sie im Korrelationsteil einen Widerspruch.
  Gründe: gerade statt typografische Anführungszeichen im Zitat, Fußnotenziffern im Zeilennamen, eine leere erste
  Tabellenspalte. In einem Fall nannte das Modell wirklich die gespiegelte, leere Zelle.

## Grenzen

- Vergleichswerte von der KI gelesen, nicht von einem Menschen bestätigt; einer war nachweislich falsch.
- Nur 22 Studien, ein Durchgang, ein Modell, ein Thema. Die meisten Werte waren leicht zu finden.
- „heute“ ist ein einzelner Lesedurchgang. Das Programm liest zweimal und wiederholt kaputte Antworten; es könnte im
  Betrieb etwas besser abschneiden. Dafür wurde es bei mehreren Zeilen wohlwollend gewertet.
- Skills und Codeprüfung wurden nach dem Lauf nicht geändert. Wer sie jetzt verbessert, braucht neue Studien zum Messen.

Rohantworten liegen lokal in `roh/` (nicht im Repo). Nachrechnen: `python lauf.py auswerten`, `python nachkontrolle.py`.
