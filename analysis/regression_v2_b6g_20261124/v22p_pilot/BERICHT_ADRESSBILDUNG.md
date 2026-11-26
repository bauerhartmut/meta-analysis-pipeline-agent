# Deterministische Adressbildung (Pilot B, Nachtrag)

Kein Modellaufruf. Ausgewertet werden ausschließlich die gecachten Antworten aus
Pilot B. Gold, Scorer, V2.0 und die Referenzstände P2/P3/P5/P6 sind unberührt.

## Verfahren

`zuordnung/zelladresse.py` übersetzt eine Modellantwort in Koordinaten:

| Orientierung | Zeile | Spalte |
| --- | --- | --- |
| Arme in Zeilen | Record-Armname im Zeilenlabel | Kopfkette aus dem Modellbeleg |
| Arme in Spalten | Zeilenlabel aus dem Modellbeleg | Record-Armname in der Kopfkette |

Der Zeitpunkt kommt aus der Gruppenzeile über der Zeile oder aus dem zeitlichen
Teil des Spaltenkopfs (`Pre`, `Post`, `4-month follow-up`), nie aus einer
Statistikbezeichnung. Die Zahl kommt aus dem XML-Kandidaten der so gebildeten
Zelle. Fehlt der Beleg, der Arm oder die Zeitangabe, entsteht **keine** Adresse
und die Zuordnung wird abgelehnt.

Zeitpunktregel: Der Anker nennt keinen Zeitpunkt. Unter den werttragenden Zellen
muss deshalb **genau ein** Zeitpunkt stehen; mehrere bedeuten `mehrdeutig`.

## Ergebnis der 20 Anker

| Kategorie | Anzahl |
| --- | --- |
| vollständig korrekt | **1** |
| mehrdeutig | **2** |
| falsch gebunden | 0 |
| abgelehnt | **17** |
| fehlender Wert an einer gültigen Adresse | 0 |

| Fehlerursache | Anzahl |
| --- | --- |
| Outcome (kein Modelltreffer) | 0 |
| Adressbildung (Beleg trifft keine Spalte/Zeile) | 0 |
| **Arm** (Record-Armname nicht in der Tabelle) | **17** |
| Zeitpunkt (mehr als einer unter den werttragenden Zellen) | 2 |

## Vorher / Nachher

| Stand | korrekt | mehrdeutig | falsch | abgelehnt |
| --- | --- | --- | --- | --- |
| P6 regelbasiert | 0 | 20 | 0 | 0 |
| Pilot A (offene Zeilenzuordnung) | 0 | 10 | 10 | 0 |
| Pilot B roh (Modell muss Zeile nennen) | 0 | 20 | 0 | 0 |
| **Pilot B + deterministische Adressbildung** | **1** | **2** | **0** | **17** |

**Die 3/20 aus der Pilot-B-Nachauswertung sind nicht bestätigt.** Mit festen
Regeln für Adresse und Zeitpunkt bleibt 1 vollständiger Anker; die beiden
anderen sind mehrdeutig, weil der Ankerwert unter zwei Messzeitpunkten steht
(1-month und 4-month) und der Anker keinen Zeitpunkt nennt. Die frühere 3 war
eine Obergrenze, wie im Auftrag angenommen.

## Was der Lauf über die Architektur sagt

Die Adressbildung ist **nicht** der Blocker: 0 von 20 Fällen scheitern daran,
dass der Beleg keine Spalte oder Zeile trifft, und 0 daran, dass der Wert an
einer gültigen Adresse fehlt.

Der Blocker ist Ebene 4, der **Armbezug Record → Tabelle**, in 17 von 20 Fällen:

* PMC4319071: Der Record nennt als Intervention „Individual cognition and
  self-regulation processes intervention"; die Tabelle führt die Arme als
  „Control", „Basic", „Plus". Der Name kommt in keiner Zeile und keiner
  Kopfkette vor.
* PMC5380326: Dort stehen die Arme in den Spalten („Placebo (40)",
  „Vitamin D (40)"); für diese Tabellen muss die Orientierung als
  „Arme in Spalten" erkannt werden, sonst sucht die Adressbildung den Arm in
  den Zeilenlabels und findet nichts.

Beides ist ein Namens- und Orientierungsproblem, kein Adressproblem. Es ist
genau die Stelle, an der P3 (Namensauflösung) angesetzt hat, ohne die Coverage
zu verbessern.

## Grenzen

1. Die Zeitpunktregel ist streng (genau ein Zeitpunkt), aber nicht referenziell:
   der Anker nennt keinen Zeitpunkt. „Korrekt" heißt hier „eindeutig", nicht
   „richtiger Zeitpunkt".
2. Die Ursache „Arm" bündelt zwei Unterfälle (Record-Armname ≠ Tabellenarm,
   und Orientierung falsch erkannt). Sie zu trennen braucht einen Lauf, der die
   Orientierung je Tabelle mitschreibt.
3. Zwei Dokumente, 20 Anker, ein Modell, keine Generalisierung.
4. Reproduzierbarkeit: reine Cache-Auswertung, zwei Läufe mit identischem
   Ergebnis (1/2/0/17).

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_10_adressbildung.py
python -m pytest public_benchmark/tests/test_zelladresse.py -q
```

Artefakt: `v22p_10_adressbildung.json` mit Adressen, Zeitpunkten und Belegen
je Anker.
