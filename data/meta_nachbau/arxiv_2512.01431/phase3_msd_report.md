# Phase 3: M(SD)-Lesung aus dem PDF-Layout

Kein Goldzugriff: das Messskript liest nur PDF und gespeicherten
Text. Bewertet wird die Extraktionsleistung, nicht die Trefferquote.

| Studie | Zellen | belegt | mit Armzuordnung | offen mit Grund | offen ohne Grund | Tabellen |
|---|---:|---:|---:|---:|---:|---|
| S001 | 20 | 20 | 0 | 0 | 20 | Table 1. Compliance by Persuasion Direction and Persuader Type ( Study 1), Table 2. Accuracy by Persuasion Direction and Persuader type (Study 1) |
| S002 | 0 | 0 | 0 | 0 | 0 | - |
| S004 | 179 | 179 | 3 | 162 | 14 | Table 1, Table 2, Table 3 |

Zelle = ein M(SD)-Paar. *belegt* = das Paar steht so im
gespeicherten Dokumenttext. *mit Armzuordnung* = die Spalte
traegt ein eindeutiges Label aus dem mehrzeiligen Kopf.
*offen mit Grund* = ein Gruppenlabel wurde erkannt, ist aber
mehrdeutig; *offen ohne Grund* = gar kein Label gefunden.

Abstention Quality: offen ist zulaessig, solange der Grund
dokumentiert ist - eine hohe Zuordnungsquote mit falschen
Zuordnungen waere schlechter.

## Beispiele

**S001**

- `Overall +7.61 [4.66, 10.56] < .001` | (Arm unbekannt) | M = 67.52, SD = 20.21 | Zitat: `67.52 (20.21)`
- `Overall +7.61 [4.66, 10.56] < .001` | (Arm unbekannt) | M = 59.91, SD = 19.44 | Zitat: `59.91 (19.44)`
- `Overall +7.61 [4.66, 10.56] < .001` | (Arm unbekannt) | M = 5.06, SD = 695 | Zitat: `5.06 (695)`

**S004**

- `Age` | Study 1 | M = 38.43, SD = 12.95 | Zitat: `38.43 (12.95)`
- `Age` | Study 2 | M = 41.23, SD = 14.57 | Zitat: `41.23 (14.57)`
- `Age` | Study 3 | M = 31.77, SD = 6.97 | Zitat: `31.77 (6.97)`

## Grenze

Der Leser uebernimmt die Zahlen wie gedruckt und ordnet sie
ueber die x-Position zu. Er entscheidet nicht, welche Spalte
Behandlung und welche Kontrolle ist, und er deutet SD nicht in
SE um. Zellen ohne Beleg zaehlen als unbelegt, nicht als Fund.
