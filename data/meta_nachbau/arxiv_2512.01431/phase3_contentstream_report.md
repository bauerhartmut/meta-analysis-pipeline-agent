# Phase E2: Content-Stream-Diagnose S004

Read-only. Kein Gold, kein Scoring, kein Netz, kein Modellaufruf.
Erzeugt von `scripts/phase3_contentstream_probe.py`.

## Table 2 (S. 7)

Armlabel-Zeile y = 494.88, 119 Textoperationen im Kopfbereich, 0 `Do`-Operationen.

### Spaltengruppen (Mitte der Spaltenstaende)

| Gruppe | Spalten | von x | bis x | Mitte | vollstaendig | Faktor |
|---:|---|---:|---:|---:|---|---|
| 1 | Human, AI, F, Partial, ˘ | 182.16 | 367.92 | 275.04 | ja | Message Source |
| 2 | Human, AI, F, Partial, ˘ | 396.72 | 582.60 | 489.66 | ja | Message Label |
| 3 | F, Partial, ˘ | 621.24 | 686.28 | 653.76 | ja | Message Source × Message Label |

### Faktorlabels und Residualtest

| Text | y | x | Breite | Mitte | Gruppe | Residuum | naechste Gruppe | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Results of the two | 532.80 | 59.40 | 72.46 | 95.63 | 1 | 179.41 | 394.03 | verworfen |
| way ANOVA models examining message source and label™s effects on the outcome variables | 532.80 | 135.24 | 371.90 | 321.19 | 1 | 46.15 | 168.47 | verworfen |
| Message Source × | 518.40 | 613.56 | 75.60 | 651.36 | 3 | 2.40 | 161.70 | zugeordnet |
| Message Source | 512.64 | 243.84 | 65.00 | 276.34 | 1 | 1.30 | 213.32 | zugeordnet |
| Message Label | 512.64 | 460.92 | 60.01 | 490.92 | 2 | 1.26 | 162.84 | zugeordnet |
| Message Label | 506.88 | 620.16 | 60.01 | 650.16 | 3 | 3.60 | 160.50 | zugeordnet |

### Messslot -> Faktor / Stufe

| Slot x | Level | Level x | Abstand | Gruppe | Faktor |
|---:|---|---:|---:|---:|---|
| 182.00 | Human | 182.16 | 0.16 | 1 | Message Source |
| 237.50 | AI | 247.08 | 9.58 | 1 | Message Source |
| 396.60 | Human | 396.72 | 0.12 | 2 | Message Label |
| 452.00 | AI | 461.64 | 9.64 | 2 | Message Label |

### Study-Bloecke und Messzellen

| Block | y | Zellen | Slot belegt | mit Zeilenlabel | Konflikte |
|---|---:|---:|---:|---:|---:|
| Study 1 | 482.88 | 20 | 20 | 12 | 0 |
| Study 2 | 377.88 | 36 | 36 | 20 | 0 |
| Study 3 | 203.88 | 32 | 32 | 28 | 0 |

## Table 3 (S. 11)

Armlabel-Zeile y = 490.32, 129 Textoperationen im Kopfbereich, 0 `Do`-Operationen.

### Spaltengruppen (Mitte der Spaltenstaende)

| Gruppe | Spalten | von x | bis x | Mitte | vollstaendig | Faktor |
|---:|---|---:|---:|---:|---|---|
| 1 | Human, AI, F, Partial, ˘ | 182.16 | 367.92 | 275.04 | ja | Message Source |
| 2 | Human, AI, F, Partial, ˘ | 396.72 | 582.60 | 489.66 | ja | Message Label |
| 3 | F, Partial, ˘ | 621.24 | 686.28 | 653.76 | ja | Message Source × Message Label |

### Faktorlabels und Residualtest

| Text | y | x | Breite | Mitte | Gruppe | Residuum | naechste Gruppe | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Table 3 | 539.76 | 59.40 | 33.38 | 76.09 | 1 | 198.95 | 413.57 | verworfen |
| Results of the two | 527.04 | 59.40 | 79.61 | 99.21 | 1 | 175.83 | 390.45 | verworfen |
| way ANOVA models examining message source and label™s effects on the outcome variables | 527.04 | 142.92 | 409.21 | 347.53 | 1 | 72.49 | 142.13 | verworfen |
| Message Source × | 513.84 | 613.56 | 75.60 | 651.36 | 3 | 2.40 | 161.70 | zugeordnet |
| Message Source | 508.08 | 243.84 | 65.00 | 276.34 | 1 | 1.30 | 213.32 | zugeordnet |
| Message Label | 508.08 | 460.92 | 60.01 | 490.92 | 2 | 1.26 | 162.84 | zugeordnet |
| Message Label | 502.32 | 620.16 | 60.01 | 650.16 | 3 | 3.60 | 160.50 | zugeordnet |

### Messslot -> Faktor / Stufe

| Slot x | Level | Level x | Abstand | Gruppe | Faktor |
|---:|---|---:|---:|---:|---|
| 182.00 | Human | 182.16 | 0.16 | 1 | Message Source |
| 237.50 | AI | 247.08 | 9.58 | 1 | Message Source |
| 396.60 | Human | 396.72 | 0.12 | 2 | Message Label |
| 452.00 | AI | 461.64 | 9.64 | 2 | Message Label |

### Study-Bloecke und Messzellen

| Block | y | Zellen | Slot belegt | mit Zeilenlabel | Konflikte |
|---|---:|---:|---:|---:|---:|
| Study 1 | 478.32 | 20 | 20 | 12 | 0 |
| Study 2 | 373.32 | 36 | 36 | 20 | 0 |
| Study 3 | 199.32 | 32 | 32 | 28 | 0 |

