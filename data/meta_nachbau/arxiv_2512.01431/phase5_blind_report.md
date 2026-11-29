# Blinde Effektgroessen-Extraktion (ohne Gold)

Gelesen wurden ausschliesslich die Dokumente in `primaerstudien/`. Dieses Skript importiert keine Golddatei; der Abgleich steht in `phase5_blind_vergleich.md`.

## Kennzahlen

| Kennzahl | Wert |
|---|---:|
| Effekte | 12 |
| Hedges g gerechnet | **1** |
| Cohen d gerechnet (kein n noetig) | 3 |
| t gerechnet, d nicht | 4 |
| nicht extrahierbar | 3 |

## Einzelpruefung

| Effekt | Outcome | Status | Wert | Fundstelle |
|---|---|---|---:|---|
| S001/R001 | compliance rate (%) | g gerechnet | g = 0.3834 | S001.txt:251 (Overall, M (SD) in %) und :320 (n = 354 je Bedingung) |
| S002/R001 | pooled binary outcome, Chatbot vs. Human | t gerechnet, d nicht rechenbar | t = -0.1000 | S002.txt:356 (SE = 0.010; p = 0.896), Tabelle A.11 (Binary DVs) |
| S002/R002 | pooled continuous outcome, Chatbot vs. Human | t gerechnet, d nicht rechenbar | t = -2.3600 | S002.txt:357 (0.059 scale points, SE 0.025; p = 0.018), Tabelle A.11 |
| S003/R001 | post-treatment agreement (personalized LLM vs. human) | d gerechnet (ohne n) | d = 0.3277 | S003.txt ("the odds ... is +81.2 %"), OR mit 95%-KI |
| S003/R002 | post-treatment agreement (LLM vs. human) | d gerechnet (ohne n) | d = 0.1092 | S003.txt ("+21.9 %"), OR mit 95%-KI |
| S004/R001 | policy support (5-point) | Armwerte gelesen, g nicht rechenbar | - | S004.pdf Tab. 2, Zeile Policy Support, Faktor Message Source |
| S004/R002 | behavioral intention (5-point) | Armwerte gelesen, g nicht rechenbar | - | S004.pdf Tab. 2, Zeile Behavioral Intention, Faktor Message Source |
| S005/R001 | scaled agreement | nicht extrahierbar | - | S005.txt (27.597 Zeichen) enthaelt 51,72 / 55,63 / 30,75 / 29,24 nicht |
| S006/R001 | perceived message effectiveness | nicht extrahierbar | - | primaerstudien/ enthaelt kein S006 |
| S006/R002 | perceived message effectiveness | nicht extrahierbar | - | primaerstudien/ enthaelt kein S006 |
| S007/R001 | policy support (101-point), smoking ban | t gerechnet, d nicht rechenbar | t = 0.2740 | S007.txt (Study 1: t(892) = 0.27, b = 0.26, 95% KI [-1.60, 2.12]) |
| S007/R002 | policy support (101-point), assault weapons ban | t gerechnet, d nicht rechenbar | t = -0.8354 | S007.txt (Study 2: t(1501) = -0.84, b = -0.52, 95% KI [-1.74, 0.70]) |

Erzeugt von `scripts/phase5_blind_extraktion.py`, offline.
