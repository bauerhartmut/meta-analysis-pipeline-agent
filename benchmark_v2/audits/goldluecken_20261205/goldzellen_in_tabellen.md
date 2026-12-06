# Goldzellen in `<table-wrap>` — Go/No-Go fuer den Tabellen-Renderer

Schritt 47, ohne Netz und ohne Modellaufrufe. Geprueft wird je Goldzelle,
ob ihr Wert in einer Zelle eines `<table-wrap>` des Dokuments steht.
Zahlindex mit Unicode-Minus (U+2212/U+2013) und Tausenderpunkt.

| Kennzahl | Wert |
| --- | ---: |
| Studien mit XML-Cache | 13 |
| Goldzellen in diesen Studien | 270 |
| Wert steht in einer Tabellenzelle | 226 (83.7%) |
| Wert steht nur im Fliesstext | 44 |
| Wert steht nirgends | 0 |

## FN-Zellen (Fehlerklasse aus Schritt 40, je Arm)

| Arm | FN-Zellen | davon in Tabelle | nur Text | nirgends |
| --- | ---: | ---: | ---: | ---: |
| v7 | 16 | 15 | 1 | 0 |
| v8 | 20 | 17 | 3 | 0 |

## Je Fehlerklasse (beide Arme zusammen)

| Klasse | Zellen | davon in Tabelle | Anteil |
| --- | ---: | ---: | ---: |
| `falsche_zeile` | 14 | 14 | 100.0% |
| `keine_zellen` | 8 | 6 | 75.0% |
| `nicht_zelle` | 2 | 0 | 0.0% |
| `richtig` | 438 | 363 | 82.9% |
| `wert_im_text` | 12 | 12 | 100.0% |

## Je Studie

| PMCID | Goldzellen | in Tabelle | Anteil |
| --- | ---: | ---: | ---: |
| `PMC10097606` | 4 | 4 | 100% |
| `PMC12455392` | 8 | 4 | 50% |
| `PMC4322191` | 10 | 8 | 80% |
| `PMC5113250` | 20 | 20 | 100% |
| `PMC5433345` | 60 | 53 | 88% |
| `PMC6133042` | 88 | 88 | 100% |
| `PMC6242015` | 4 | 2 | 50% |
| `PMC6324503` | 4 | 4 | 100% |
| `PMC6585712` | 46 | 24 | 52% |
| `PMC6611587` | 6 | 6 | 100% |
| `PMC7473960` | 4 | 2 | 50% |
| `PMC9237801` | 4 | 2 | 50% |
| `PMC9617838` | 12 | 9 | 75% |

## Grenzen

- „In Tabelle" heisst: derselbe Zahlenwert steht in irgendeiner Zelle des
  Dokuments, nicht zwingend in der richtigen Zeile. Die Verortung ist eine
  eigene Frage (`zeilenverwechslung.md`).
- Der Cache aus Schritt 46 umfasst nur die 18 Studien mit abrufbarem XML;
  die 7 PDF-Studien fehlen und sind hier nicht bewertet.
- Zellen ausserhalb von `<table-wrap>` (Supplement-Tabellen, Abbildungen)
  zaehlen als „nur Fliesstext", auch wenn sie strukturiert gedruckt sind.

