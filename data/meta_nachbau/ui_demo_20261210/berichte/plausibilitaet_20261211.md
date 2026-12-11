# Plausibilitaetspruefung Dexmedetomidin und POD (UI-Demo)

Read-only gegen `review.json` und den Volltext-Cache; geprueft am 2026-12-11T11:55:34.095057+00:00.

- Zeilen: 5, davon freigegeben 5, freigegeben mit Fehlerbefund **3**
- Vorschlaege: 8, mit Fehlerbefund 6

## zeile PMC13641108 - 7/47 vs 17/49 (human_approved)

- Beleg: `There was less delirium during the initial 5 postoperative days in patients assigned to dexmedetomidine (14.9%, 7 of 47 patients) than in those given placebo (3`
- keine Befunde

## zeile PMC13450604 - 32/410 vs 17/425 (human_approved)

- Beleg: `\| Delirium \|  \| 32(7.8%) \| 17(4.0%) \| 0.021 \|`
- Kopf: `\|  \| Propofol Group n=412 \| Dexmedetomidine Group n=422 \| P value \|`
- Arm Propofol Group: n=412, E=32, Rolle=nicht belegt
- Arm Dexmedetomidine Group: n=422, E=17, Rolle=i
- Zuordnung: Prozentprobe (E/n passt nur in einer Belegung zum gedruckten Prozentwert)
- **FEHLER** (n_abweichung): Eingetragene Fallzahlen 410/425 stehen so nicht im Kopf; gedruckt ist Propofol Group n=412 / Dexmedetomidine Group n=422
- **FEHLER** (komparator): Kein Arm im Kopf ('Propofol Group', 'Dexmedetomidine Group') ist als PICO-Vergleich 'Placebo' belegt (Kopf oder Legende) - aktiver Komparator oder Legende von Hand pruefen

## zeile PMC13496124 - 12/116 vs 24/116 (human_edited)

- Beleg: `According to the ITT analysis, the dexmedetomidine group had a lower incidence of POD than the placebo group (10.3% [12/116] vs 20.7% [24/116]`
- keine Befunde

## zeile PMC13439613 - 1/100 vs 1/100 (human_edited)

- Beleg: `\| Postoperative delirium (n, %) \| 1 (1.0%) \| 1 (1.0%) \| RR 1.00 \| 1.000 \|`
- Kopf: `\| Outcome \| OFA (n = 98) \| OA (n = 97) \| Effect estimate (95% CI) \| P value \|`
- Arm OFA: n=98, E=1, Rolle=i
- Arm OA: n=97, E=1, Rolle=nicht belegt
- Zuordnung: Spaltenposition (gleiche Zellzahl in Kopf und Zeile)
- **FEHLER** (n_abweichung): Eingetragene Fallzahlen 100/100 stehen so nicht im Kopf; gedruckt ist OFA n=98 / OA n=97
- **FEHLER** (komparator): Kein Arm im Kopf ('OFA', 'OA') ist als PICO-Vergleich 'Placebo' belegt (Kopf oder Legende) - aktiver Komparator oder Legende von Hand pruefen

## zeile PMC12574253 - 20/74 vs 10/77 (human_edited)

- Beleg: `\| Incidence of POD [n (%)] \| 20 (27%) \| 10 (13%) \| 0.045* \|`
- Kopf: `\|  \| Midazolam group (n = 73) \| Dexmedetomidine group (n = 72) \| P value \|`
- Arm Midazolam group: n=73, E=20, Rolle=nicht belegt
- Arm Dexmedetomidine group: n=72, E=10, Rolle=i
- Zuordnung: Spaltenposition (gleiche Zellzahl in Kopf und Zeile)
- **FEHLER** (n_abweichung): Eingetragene Fallzahlen 74/77 stehen so nicht im Kopf; gedruckt ist Midazolam group n=73 / Dexmedetomidine group n=72
- **FEHLER** (komparator): Kein Arm im Kopf ('Midazolam group', 'Dexmedetomidine group') ist als PICO-Vergleich 'Placebo' belegt (Kopf oder Legende) - aktiver Komparator oder Legende von Hand pruefen

## vorschlag PMC13641108 - 7/47 vs 17/49 (offen)

- Beleg: `There was less delirium during the initial 5 postoperative days in patients assigned to dexmedetomidine (14.9%, 7 of 47 patients) than in those given placebo (3`
- keine Befunde

## vorschlag PMC13450604 - 32/410 vs 17/425 (offen)

- Beleg: `\| Delirium \|  \| 32(7.8%) \| 17(4.0%) \| 0.021 \|`
- Kopf: `\|  \| Propofol Group n=412 \| Dexmedetomidine Group n=422 \| P value \|`
- Arm Propofol Group: n=412, E=32, Rolle=nicht belegt
- Arm Dexmedetomidine Group: n=422, E=17, Rolle=i
- Zuordnung: Prozentprobe (E/n passt nur in einer Belegung zum gedruckten Prozentwert)
- **FEHLER** (n_abweichung): Eingetragene Fallzahlen 410/425 stehen so nicht im Kopf; gedruckt ist Propofol Group n=412 / Dexmedetomidine Group n=422
- **FEHLER** (komparator): Kein Arm im Kopf ('Propofol Group', 'Dexmedetomidine Group') ist als PICO-Vergleich 'Placebo' belegt (Kopf oder Legende) - aktiver Komparator oder Legende von Hand pruefen

## vorschlag PMC13496124 - 12/116 vs 24/116 (offen)

- Beleg: `According to the ITT analysis, the dexmedetomidine group had a lower incidence of POD than the placebo group (10.3% [12/116] vs 20.7% [24/116]`
- keine Befunde

## vorschlag PMC12922267 - 83/92 vs 72/91 (offen)

- Beleg: `\| No Delirium (0) \| 83 (90.2%) \| 72 (79.1%) \|`
- Kopf: `\| Delirium Severity \| Group D(n = 92) \| Group C(n = 91) \|`
- Arm Group D: n=92, E=83, Rolle=i
- Arm Group C: n=91, E=72, Rolle=k
- Zuordnung: Spaltenposition (gleiche Zellzahl in Kopf und Zeile)
- **FEHLER** (nicht_ereignis): Zeile 'No Delirium (0)' zaehlt Patienten ohne Ereignis - fuer die 2x2-Tafel gilt die Ereigniszeile

## vorschlag PMC12495960 - 19/92 vs 46/92 (offen)

- Beleg: `\| Incidence of emergence deliriumb \| 19 (20.7%) \| 46 (50.0%) \| RR = 0.413 (0.263, 0.648) \| <0.001 \|`
- Kopf: `\| Variables \| Esketamine-dex Group (n = 92) \| Control Group (n = 92) \| EstimatedEffect Size (95% CI) \| P value \|`
- Arm Esketamine-dex Group: n=92, E=19, Rolle=nicht belegt
- Arm Control Group: n=92, E=46, Rolle=k
- Zuordnung: Spaltenposition (gleiche Zellzahl in Kopf und Zeile)
- **FEHLER** (intervention): Kein Arm im Kopf ('Esketamine-dex Group', 'Control Group') nennt die PICO-Intervention 'Dexmedetomidine'

## vorschlag PMC13439613 - 1/100 vs 1/100 (offen)

- Beleg: `\| Postoperative delirium (n, %) \| 1 (1.0%) \| 1 (1.0%) \| RR 1.00 \| 1.000 \|`
- Kopf: `\| Outcome \| OFA (n = 98) \| OA (n = 97) \| Effect estimate (95% CI) \| P value \|`
- Arm OFA: n=98, E=1, Rolle=i
- Arm OA: n=97, E=1, Rolle=nicht belegt
- Zuordnung: Spaltenposition (gleiche Zellzahl in Kopf und Zeile)
- **FEHLER** (n_abweichung): Eingetragene Fallzahlen 100/100 stehen so nicht im Kopf; gedruckt ist OFA n=98 / OA n=97
- **FEHLER** (komparator): Kein Arm im Kopf ('OFA', 'OA') ist als PICO-Vergleich 'Placebo' belegt (Kopf oder Legende) - aktiver Komparator oder Legende von Hand pruefen

## vorschlag PMC13777149 - 7/60 vs 9/61 (offen)

- Beleg: `\| Ye et al., 2024 \| 7 (11.7%) \| 9 (14.8%) \| 3.1 (−9.0 to 15.1) \| 0.616 \| The incidence of postoperative delirium was 11.7% (7 of 60 patients) in the OFA group a`
- Kopf: `\| Author (Year)[192021] \| OFA Group \| OBA Group \| Risk Difference (95% CI) \| P \| Findings \|`
- Arm OFA Group: n=None, E=7, Rolle=nicht belegt
- Arm OBA Group: n=None, E=9, Rolle=nicht belegt
- Zuordnung: Spaltenposition (gleiche Zellzahl in Kopf und Zeile)
- **FEHLER** (uebersicht): Zeile stammt aus einer Studien-Uebersicht (Ye et al., 2024) - keine Primaerdaten dieser Quelle
- **FEHLER** (komparator): Kein Arm im Kopf ('OFA Group', 'OBA Group') ist als PICO-Vergleich 'Placebo' belegt (Kopf oder Legende) - aktiver Komparator oder Legende von Hand pruefen
- **FEHLER** (intervention): Kein Arm im Kopf ('OFA Group', 'OBA Group') nennt die PICO-Intervention 'Dexmedetomidine'

## vorschlag PMC12574253 - 20/74 vs 10/77 (offen)

- Beleg: `\| Incidence of POD [n (%)] \| 20 (27%) \| 10 (13%) \| 0.045* \|`
- Kopf: `\|  \| Midazolam group (n = 73) \| Dexmedetomidine group (n = 72) \| P value \|`
- Arm Midazolam group: n=73, E=20, Rolle=nicht belegt
- Arm Dexmedetomidine group: n=72, E=10, Rolle=i
- Zuordnung: Spaltenposition (gleiche Zellzahl in Kopf und Zeile)
- **FEHLER** (n_abweichung): Eingetragene Fallzahlen 74/77 stehen so nicht im Kopf; gedruckt ist Midazolam group n=73 / Dexmedetomidine group n=72
- **FEHLER** (komparator): Kein Arm im Kopf ('Midazolam group', 'Dexmedetomidine group') ist als PICO-Vergleich 'Placebo' belegt (Kopf oder Legende) - aktiver Komparator oder Legende von Hand pruefen
