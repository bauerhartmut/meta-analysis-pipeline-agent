# Nachtrag zur Präregistrierung (vor der Parserausführung)

**Bezug:** `praeregistrierung.md`, Commit `d28b6cc`.
**Zeitpunkt:** vor der ersten Ausführung von `scripts/phase24a_parser.py`.

## Grund der Korrektur

Die Präregistrierung wurde nach dem Unterschriftenscan, aber vor der
vollständigen Lektüre der Tabellenausdehnung geschrieben. Fall A3 nannte
„Study 2: 11 Zeilen“. Der Textlayer von S004, Seite 7, zeigt tatsächlich:

| Studienblock | Zeilen |
|---|---:|
| Study 1 | 5 |
| Study 2 | 9 |
| Study 3 | 8 |
| **Summe** | **22** |

Das ist mit dem maschinellen Paarzähler vereinbar (88 M(SD)-Paare =
22 Zeilen × 4 Paare je Zeile). Die falsche Zahl war eine Annahme, keine
Messung; sie wird hiermit vor der Auswertung richtiggestellt.

## Ersetzte Festlegungen

1. **A3:** „Study 2: 11 Zeilen“ → „Study 2: 9 Zeilen; S004/T2 insgesamt
   22 Zeilen in der Reihenfolge 5/9/8“.
2. **Referenztabellen für M2–M6:** ausschließlich S001/T1, S001/T2 und
   S004/T2. S004/T1 (Demografie) wird nur inventarisiert und die Alterszeile
   manuell geprüft; die Spalten sind Studien, keine Arme, und würden M5
   verzerren. S001/T3, S001/S1, S001/S2 und S004/T3 bleiben wie festgelegt
   außerhalb der Genauigkeitsmetriken.

## Unverändert

Testfälle A1–A14, Mehrdeutigkeitsregeln, Toleranzen, M1–M7, die
Abnahmekriterien und alle Unveränderlichkeitsbedingungen bleiben wortgleich.
Insbesondere bleibt die Zielzeile S004/T2 **Study 2, Policy Support**.
