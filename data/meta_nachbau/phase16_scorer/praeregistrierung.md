# Phase 16: Präregistrierter, typisierter Scorer

## Status

Diese Fassung wird **vor** dem ersten Scoring-Lauf committet und gehasht.
Danach wird nichts angepasst — auch keine Toleranz. Referenz v3 bleibt
unverändert.

## Warum drei Ebenen

Die zwölf Effekte haben vier verschiedene Datenstrukturen (`mean_sd`,
`md_se`, `or`, `f`). Ein gemeinsamer numerischer Vergleich wäre nicht
sinnvoll: Eine korrekte Effektstärke kann einen falschen Rohwert oder eine
falsche Quellenzuordnung verdecken. Deshalb getrennt:

| Ebene | Gegenstand | Einheit |
|---|---|---|
| **A: Rohdaten** | M, SD, n, M_diff, SE, OR, F, df | je Feld |
| **B: Effektberechnung** | g, d, t | dimensionslos |
| **C: Evidenz** | Studienzuordnung, Tabellenzeile, Arm, Quelle, Einheit | binär |

Eine Gesamt-F1 über Ebenen oder Feldtypen wird **nicht** gebildet.

## Vier Zustände

| Zustand | Bedeutung |
|---|---|
| `TP` | extrahiert und durch belegbare Referenz bestätigt |
| `FP` | extrahiert, durch belegbare Referenz widerlegt |
| `FN` | belegbarer Referenzwert fehlt in der Extraktion |
| `UNSCORABLE` | Referenz oder Quelle reicht für eine Entscheidung nicht |

Regeln:

* `UNSCORABLE` zählt **weder** als TP noch als FN noch als FP.
* Ist die Referenz nicht belegbar (`source_verified = false` und kein
  Formelbeleg), ist das Ergebnis **immer** `UNSCORABLE` — auch wenn der Wert
  numerisch abweicht.
* Fehlt ein Wert, dessen Referenz belegbar ist, ist das `FN`.
* Doppelte Extraktion desselben Feldes mit abweichenden Werten ist `FP`
  (eine der beiden ist falsch), sofern die Referenz belegbar ist.

## Feldtypen und Toleranzen (feldtypspezifisch)

| Feldtyp | Toleranz | Begründung |
|---|---|---|
| `mean`, `sd`, `md`, `se`, `or`, `f`, `g`, `d`, `t` | **0,5 % relativ** | übernommen aus `phase5_rohwert_abgleich.py`, nicht neu justiert |
| `n` | exakt (Integer) | Fallzahlen sind Zählwerte |
| `df` | exakt | Freiheitsgrade sind Zählwerte |
| `unit` | exakt (String) | Einheiten sind Kategorien |
| `sign` | exakt | Vorzeichenkonvention |

Null-Werte: Bei `soll = 0` gilt absolute Toleranz 1e-9, nicht relativ.

## Einheiten- und Vorzeichenprüfung

* Einheiten werden **separat** geprüft, nicht über den Zahlenwert. Ein Wert,
  der numerisch passt, aber die falsche Einheit trägt, ist `FP` auf Ebene C
  und `UNSCORABLE` auf Ebene A, wenn die Referenzeinheit selbst strittig ist.
* Vorzeichen: `-` und `−` sind identisch; das Vorzeichen wird exakt geprüft,
  nicht über den Betrag.

## Matching-Regeln

* Zuordnung ausschließlich über die Effekt-ID `Study_ID/Report_ID`.
  Keine Zuordnung über Wertnähe.
* Ein Extraktionswert wird nur dann einem Goldfeld zugeordnet, wenn beide
  dasselbe Feld bezeichnen (`effect_type` ↔ Goldfeldname).
* Kein Fuzzy-Matching, keine Synonyme.

## Umgang mit fehlenden und offenen Werten

* Fehlende Agentenwerte werden **nicht** aus Effektstärken rückwärts
  abgeleitet und **nicht** ergänzt.
* Offene Referenzfälle (S005/R001, S006/R001, S006/R002) sind auf Ebene A
  und B `UNSCORABLE`, solange kein Primärtext vorliegt.
* Referenz v3: nur S001 korrigiert; alles andere unverändert.

## Metrikdefinitionen

Pro Ebene und pro Feldtyp getrennt:

```
Precision = TP / (TP + FP)      (None, wenn Nenner 0)
Recall    = TP / (TP + FN)      (None, wenn Nenner 0)
F1        = 2PR / (P + R)       (None, wenn P oder R None oder P+R = 0)
```

Zusätzlich je Ebene: Anzahl bewertbarer Felder (TP+FP+FN) und Anzahl
`UNSCORABLE`.

## Validierung des Scorers

Zehn synthetische Fälle, die der Scorer erfüllen muss:

1. vollständig korrekte Extraktion → TP
2. fehlendes Pflichtfeld → FN
3. falscher Zahlenwert → FP
4. falsche Einheit → FP auf C
5. falsches Vorzeichen → FP
6. falscher Arm → FP auf C
7. doppelte Extraktion → FP
8. nicht prüfbarer Referenzwert → UNSCORABLE
9. korrekte Effektstärke bei falschem Rohwert → B TP, A FP
10. korrekte Rohwerte bei falscher Effektberechnung → A TP, B FP

Der Scorer gilt nur als tauglich, wenn alle zehn Fälle die erwartete
Klassifikation liefern.

## Harte Grenzen

Keine Modellaufrufe. Keine Änderung an Referenz v3, an Extraktionscode, an
historischen Ergebnissen. Keine Toleranzanpassung nach dem Lauf. Keine
Gesamtmetrik über inkompatible Feldtypen.
