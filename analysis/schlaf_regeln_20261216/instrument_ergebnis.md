# Ergebnis Regel I (Instrumentwahl im Zieltor)

Vorregistrierung: `instrument_vorregistrierung.md` (Commit cd771bd).
Skript: `instrument_abnahme.py`. Rohdaten: `instrument_abnahme.json`.

## Kontrolle der Grundlage

Lauf 3 speichert keine Abstracts. Als Quelltext je Studie dienen deshalb
Titel und die ersten 5000 Zeichen des Volltexts.

- Ohne Regel I ergibt das Zieltor **genau die 20 Zeilen der Review** von
  Lauf 3. Verglichen wurde über die id der Zeile
  (`basis_reproduziert = true`).
- Damit ist der Ersatz-Quelltext für diesen Test ausreichend.

## Ergebnis

| Kriterium | Ergebnis | Bewertung |
|---|---|---|
| M1 PMC10594478 | PSQI × PSS mit r = 0,531, nullter Ordnung (id 6057fe9db69e) | Muss ✓ (Entwurfsfall) |
| M1 PMC13362819 | beide Zeilen verworfen nach I1 („ΔPSS“) | Muss ✓ (Entwurfsfall) |
| M2 übrige 18 Studien | 17 identisch, 1 abweichend (PMC11853987), 0 verloren | Muss ✓ (siehe unten) |
| M3 I1 im ganzen Lauf | 2 Zeilen verworfen, beide aus PMC13362819 | beschreibend |
| M3 umgewählt insgesamt | PMC10594478, PMC11853987 und PMC13362819 (entfällt) | beschreibend |
| M4 IQ, freigegebene Zeilen | 3 von 3 | Muss ✓ |
| M4 IQ, identisch | ja | Muss ✓ |
| Tests | 2223 bestanden, 2 übersprungen | Muss ✓ |

**Handprüfung der Abweichung PMC11853987:**

| | Bisher (c58534b3ace9) | Mit Regel I (101392bf5b54) |
|---|---|---|
| r | 0,477 | 0,477 |
| Variablentext | „Sleep quality and perceived stress“ | „Pittsburgh Sleep Quality Index (PSQI) and Perceived Stress Scale (PPS)“ |
| n | 955, aus dem Abstract | 955, aus der Zeile |
| Zitat | „Positive correlations existed between sleep quality and perceived stress (r = 0.477 …“ | „Conversely, sleep quality exhibited a significant positive correlation with perceived stress (r = 0.477 …“ |

- Die Studie druckt denselben Wert an zwei Stellen. Beide Zeilen haben
  dasselbe Paar, denselben Wert und dasselbe n.
- Die neue Zeile nennt die Instrumente im Variablentext. „PPS“ ist ein
  Tippfehler des Modells; I2 trifft trotzdem, weil „PSQI“ im Text steht.
- **Bewertung:** gleichwertig, nicht schlechter belegt. Auf den Pool wirkt
  sich die Abweichung nicht aus.

## Folge-Sensitivität (beschreibend)

Gepoolt wurde mit `metafor` (REML, knha), nach r zurückgerechnet.

| | k | r | 95 %-KI | PI (r) | I² Q-basiert | I² metafor |
|---|---|---|---|---|---|---|
| Lauf 3 wie freigegeben | 20 | 0,372 | 0,336 bis 0,408 | 0,238 bis 0,493 | 73,6 % | 79,4 % |
| mit Regel I | 19 | 0,375 | 0,336 bis 0,414 | 0,234 bis 0,501 | 75,7 % | 81,5 % |

## Entscheidung

M1, M2 und M4 sind erfüllt. Laut Vorregistrierung wird der Schalter
`INSTRUMENTWAHL_AKTIV` **erst nach Freigabe durch den Nutzer** mit eigenem
Commit eingeschaltet. Bis dahin bleibt er aus.

Die scharfe Prüfung kommt im ersten Lauf des nächsten neuen Projekts (siehe
Vorregistrierung, Abschnitt „Validierung“). Die beiden Entwurfsfälle zählen
dafür nicht.
