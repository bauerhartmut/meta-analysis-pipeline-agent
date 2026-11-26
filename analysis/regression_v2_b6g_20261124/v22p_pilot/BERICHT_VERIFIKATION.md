# Pilot B: Verifikationsfrage je Tabelle

Freigabe: 8 Aufrufe, zwei Dokumente. Modell: `qwen3.5:35b`, Temperatur 0,
Seed 42, Thinking aus, Cache und Protokoll wie in Pilot A.

## Die geänderte Aufgabenstellung

Nicht mehr „ordne alle Zeilen dieser Tabelle zu", sondern: **Enthält diese
Tabelle Daten zu diesem Outcome, und wo (Zeile/Spalte) — mit Textbeleg?**
Der Prompt enthält keinen Prüfwert, keinen Ankerarm und keinen Ankerzeitpunkt.
Die 20 Anker dienen nur der Ergebniskontrolle.

Ergebnis der engen Fassung: **0 von 20 vollständig, 20 mehrdeutig.**
Der Grund ist ein Formatfehler meiner Frage, kein Modellfehler: Wo das Outcome
in den **Spalten** steht (PMC4319071/table2), gibt es keine „Zeile, die das
Outcome trägt" — das Modell antwortete korrekt mit Beleg
(`High-energy snacks (pieces) | Mean (SE)`), nannte aber keine Zeile, und meine
Prüfung verlangte eine.

## Nachauswertung ohne neuen Aufruf

Die vorhandenen Antworten wurden deterministisch weiterverarbeitet
(`v22p_09b_adresse.py`): Tabelle und Outcome aus dem Modellbeleg, die
Adressbildung symmetrisch aus der Tabellenorientierung —

* Arme in Zeilen: Zeile = Record-Arm, Spalte = Spalte aus dem Beleg,
* Arme in Spalten: Spalte = Record-Arm, Zeile = Zeile aus dem Modell,

Zahl und Arm kommen deterministisch aus XML und `binde_arm`.

| Ergebnis | Anzahl |
| --- | --- |
| vollständig (Wert an der Adresse, Arm gebunden, Zeitpunkt gebunden) | **3** |
| Adresse ohne den Wert | 17 |
| kein Modelltreffer | 0 |

Die drei Treffer sind nachvollziehbar: `PMC4319071/table2`, Zeile 11 (Control,
4-month), Spalte 6 (`High-energy snacks (pieces) | Mean (SE)`) enthält 2.84 und
0.13 — genau die Fundstelle des Ankers. Analog Zeile 7 (1-month) und
`table2`/Zeile 11/Spalte 4 für „Vegetable intake".

## Was das zeigt

1. **Das Modell löst die Ebenen 1–3.** Es findet die richtige Tabelle und das
   Outcome wieder (58 Outcome-Treffer über 8 Tabellen, Belege zitieren die
   Kopfketten wörtlich). Kein Anker blieb ohne Modelltreffer.
2. **Die Lücke ist die Adressbildung.** Niemand hat bisher festgelegt, wer
   Zeile und Spalte liefert. Modell allein: 0. Modell (Tabelle/Outcome) plus
   Code (Arm, Zahl): 3 von 20.
3. **Die Zeitpunktbedingung bleibt ungeprüft.** Die drei Treffer erfüllen
   „Zeitpunkt gebunden", nicht „richtiger Zeitpunkt": Bei yun2024:110 ist der
   Anker 4-month, gebunden wurden Zeile 7 (1-month) **und** Zeile 11 (4-month).
   Ohne Zeitpunktreferenz ist die vierte Bedingung nicht entscheidbar; 3/20 ist
   deshalb eine **Obergrenze**.

## Grenzen

1. Die 3 Treffer sind eine **Nachauswertung** der Pilot-B-Antworten, kein
   eigener Lauf. Die Adressbildung ist dabei von mir festgelegt worden — sie ist
   die Hypothese, nicht ihr Beweis.
2. 17 Anker bleiben ohne Wert an der Adresse; für die meisten nennt das Modell
   `table5` (Mixed-Model-Tabellen), wo die SE-Spalte anders liegt.
3. Die Zeitpunktprüfung ist strukturell (gebunden), nicht referenziell.
4. Zwei Dokumente, 20 Anker, ein Modell — keine Generalisierung.
5. Zwei Auswertungsfehler in diesem Lauf sind korrigiert und dokumentiert:
   Vergleich der Armrolle gegen den Record-Armnamen (ergab fälschlich 0 Arme)
   und eine gekürzte Zellenliste, die den Wert nicht zeigte.

## Einordnung nach der vereinbarten Grenze

3 von 20 liegt in der Stufe **„Ansatzpunkt vorhanden, Fehlerursachen gezielt
untersuchen"** — nicht in „Architektur verdient einen großen Validierungslauf".
Produktionsreife: nein.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_09_verifikation.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_09b_adresse.py
```

Kosten: 8 Aufrufe (Pilot B), die Nachauswertung läuft vollständig aus dem Cache.
