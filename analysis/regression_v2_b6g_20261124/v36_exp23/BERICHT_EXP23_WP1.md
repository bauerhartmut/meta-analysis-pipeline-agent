# Experiment 23, Arbeitspaket 1 — Benchmark-Audit mit verteilter Belegkette

Datum: 2026-11-27 · Strang: `v36_exp23` · Status: **WP1 abgeschlossen**
· offline, kein Modellaufruf · E22 und die Pipeline unverändert

## 1. Auftrag und Korrektur

E22 verlangte eine **gemeinsame** Evidenzstelle für Wert, Arm, Messgröße und
Zeitpunkt und kam so auf 76 von 1 471 belegbaren Goldzellen (5,2 %). Diese Zahl ist
als Aussage über den Datensatz zu streng: In echten Berichten steht der Wert in
Tabelle 2, die Armdefinition im Methodenteil und der Zeitpunkt in einer
Spaltenüberschrift oder im Fließtext. E23 prüft deshalb eine **Kette**, deren Glieder
an verschiedenen Stellen liegen dürfen.

Nicht getan: kein E21, kein neuer Kandidatengenerator, kein Modellaufruf, keine
Änderung an E22, Gold, Scorer oder Pipeline.

## 2. Methode

Je Goldzelle werden drei Glieder belegt (`e23_audit.py`):

| Glied | Belegmöglichkeiten |
| --- | --- |
| Wert | typkorrekte Zahlzelle; sonst Zahl in einer Tabelle an anderer Position; sonst Zahl in einem Satz |
| Arm | Armname am Wert (Kopf/Zeile); sonst Definition eines Labels in einem Satz des Dokuments; sonst Ausschluss bei genau zwei Wertspalten |
| Zeitpunkt | Token am Wert und dokumentweit letzter; sonst Tabelle mit dem dokumentweit letzten Zeitpunkt; sonst Allokation bei Gruppengrößen; sonst „im Dokument nicht benannt“ |

Klassen: **A** Vollkette mit Arm am Wert, **B** Vollkette mit Arm aus einer Definition
oder per Ausschluss, **C** Wert belegt, Arm nicht belegbar, **D** Wert im Dokument nicht
auffindbar, **E** Wert und Arm belegt, Zeitpunkt nicht bestimmbar.

## 3. Ergebnis

| Klasse | Zellen | Anteil |
| --- | --- | --- |
| A Vollkette, Arm am Wert | 389 | 26,4 % |
| B Vollkette, Arm verteilt | 59 | 4,0 % |
| C Arm nicht belegbar | 538 | 36,6 % |
| D Wert fehlt im Dokument | 141 | 9,6 % |
| E Zeitpunkt nicht bestimmbar | 344 | 23,4 % |
| **Vollkette (A+B)** | **448** | **30,5 %** |

Gegenüber E22 sind das **+374 Zellen**; alle 74 E22-Fälle sind enthalten (Prüfung
`e22_ist_teilmenge`). Die 5,2 % waren also überwiegend **Prüferstrenge**, nicht
Unlösbarkeit. Korrekte Aussage: Für 30,5 % der Goldzellen lässt sich eine vollständige
Belegkette nachweisen; für 69,5 % nicht.

Nach Feldtyp:

| Feldtyp | Zellen | Vollkette | Anteil |
| --- | --- | --- | --- |
| Gruppengröße | 728 | 409 | 56,2 % |
| Mittelwert | 327 | 21 | 6,4 % |
| Streuung | 274 | 4 | 1,5 % |
| Ereignisse | 142 | 14 | 9,9 % |

Der Benchmark bleibt damit **auf GruppenGRÖSSEN konzentriert**. Für Mittelwerte und
Streuungen fehlt im Korpus fast immer ein Glied der Kette — meist der Arm (89 bzw. 74
Zellen) oder der Wert selbst (67 bzw. 41).

## 4. Was die drei Glieder kosten

| Befund | Zellen | Interpretation |
| --- | --- | --- |
| Wert im Dokument nicht auffindbar | 141 | harte Lücke: rückgerechnet, aus Prozenten berechnet oder gar nicht berichtet (Mittelwert 67, Streuung 41) |
| Arm nicht belegbar | 538 | Tabelle nennt den Arm nicht und keine Stelle definiert das Label (Gruppengröße 303) |
| Zeitpunkt nicht bestimmbar | 344 | davon 282 in Dokumenten, die **überhaupt keinen** Zeitpunkt nennen, 62 in Tabellen, die nicht die letzte sind |
| Wert an falscher Position | 8 | Zahl steht in der Zelle, aber nicht an der typkorrekten Stelle |

43 der 67 Dokumente enthalten **kein einziges** Zeitpunkt-Token. Das relativiert den
E22-Befund „1 von 33 Zeitpunkten richtig“: Ein Teil dieser Fehler ist nicht
Modellversagen, sondern fehlende Information im Korpus. Ein Dokument-/Zeitpunktmodell
kann im günstigsten Fall die 62 Zellen mit vorhandenem, aber falsch zugeordnetem
Zeitpunkt lösen — nicht die 282 ohne jede Angabe.

## 5. Produktionsstand auf belegbaren Zellen

Der eingefrorene Stand (v23b + E17-Filter) auf denselben Zellen:

| Teilmenge | Zellen | korrekt | Anteil |
| --- | --- | --- | --- |
| Vollkette | 448 | 380 | **84,8 %** |
| keine Vollkette | 1 023 | 750 | 73,3 % |

Der Unterschied von 11,5 Punkten ist ein **Hinweis**, keine kausale Aussage: Die beiden
Teilmengen sind verschieden zusammengesetzt. Er stützt aber die Vermutung, dass ein
Teil der F1-Lücke an der Evidenzlage hängt und nicht an der Extraktion.

## 6. WP2 — Spezifikation Dokument-/Zeitpunktmodell

Ziel: die Glieder „Arm“ und „Zeitpunkt“ aus dem Dokument ableiten, ohne die
Pipeline-Semantik zu ändern. Umsetzung als eigenes Modul neben dem Harness, gemessen
gegen den Audit, nicht gegen F1.

1. **Zeitpunktliste je Dokument.** Alle Tokens mit Position, normalisiert in Tage
   (Woche = 7, Monat = 30, Jahr = 365, Baseline = 0, Allokation separat). Relative
   Angaben („end of treatment“, „post-intervention“) als benannte Phase, nicht als Zahl.
2. **Zuordnung Wert → Zeitpunkt.** Über die Tabelle und die Spalte, nicht über die
   Zelle: eine Tabelle hat einen Zeitpunkt, eine Spalte kann einen abweichenden haben.
3. **Allokation vs. Outcome.** Gruppengrößen und Baseline-Charakteristika sind
   Allokationswerte; sie bekommen nie einen Outcome-Zeitpunkt.
4. **Mehrdeutigkeit erhalten.** Zwei plausible Zeitpunkte bleiben zwei; kein
   Stilles-Default.

Akzeptanz: (a) die 62 auditierbaren E-Zellen werden bestimmbar, ohne eine der 448
Vollketten zu verlieren; (b) keine Zelle erhält einen Zeitpunkt, den das Dokument nicht
nennt; (c) der Audit bleibt reproduzierbar (`--pruefen`).

Erwarteter Hebel: **+62 Zellen (4,2 %)**. Deutlich größer ist der Hebel beim Arm
(538 Zellen); dort liegt WP2b: ein Armmodell aus dem Design-Absatz, das Tabellenspalten
zuordnet, statt den Armnamen im Kopf zu suchen.

## 7. WP3 — Architekturvergleich (braucht Freigabe)

Die Zahlen 2/50 (deterministisch) gegen 39/50 (Modellpfad) belegen, dass der
Modellpfad trägt. Der Vergleich ist aber noch kein Architekturtest: Beide Pfade lesen
unterschiedliche Repräsentationen, und die Stichprobe ist klein. WP3 sollte deshalb
auf dem Audit aufsetzen: dieselben 448 Vollketten-Zellen, drei Arme
(deterministisch, Modell einmalig, Modell + deterministische Verifikation), gleiche
Ausgabe, Precision/Recall je Feldtyp. Das braucht Modellaufrufe und damit eine
gesonderte Freigabe.

## 8. Grenzen

* Die Armdefinition wird über Satz + Label heuristisch gefunden (113 Zellen mit
  Definition insgesamt, 51 davon in Vollketten). Das ist ein Beleg, keine
  Gewissheit; jede Zelle trägt die zitierte Stelle.
* Keine zweite menschliche Prüfung. Die Kette ist maschinell belegt und je Zelle
  nachlesbar, aber nicht gegengezeichnet.
* 165 der 448 Vollketten stützen den Wert auf einen Satz, 142 auf ein `n =` im Kopf,
  85 auf eine Zelle, 56 auf eine Zahl an nicht typkorrekter Position. Die letzten
  beiden Gruppen sind qualitativ schwächer und im Audit markiert (`wert_typ_ok`).
* Der Audit ist kein neuer Benchmark und ersetzt E22 nicht; er ist die Prüfung, ob
  E22 zu streng war. Er war es.

## 9. Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v36_exp23/e23_audit.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v36_exp23/e23_audit.py --pruefen
```

`e23_pruefung.json`: 5 von 5 Prüfungen bestanden (1 471 Zellen, jede genau eine Klasse,
keine CJK-Zeichen, E22-Satz vollständig enthalten, keine Klasse ohne Beleg).

| Datei | SHA256 |
| --- | --- |
| `e23_audit.py` | `80f72c571a1ea95456fd6ca1c3dc40714d6968be5c57448297f2b387119807a1` |
| `e23_audit.jsonl` | `ea40e74ab32436c151fb02d0900d1c02f7b1ecc21a5bf2a3cdc4c29e945606e9` |
| `e23_audit.json` | `013057372139bba6ecb50fa0f1420aca0a2babdf828a253ff41e3686fe2911dd` |

## 10. Korrektur nach der Stichprobenprüfung (WP1b)

Die Validierung traf Zellen, deren scheinbarer Wert eine Literaturangabe
(`[4, 5, 11, 12]`) oder eine Probandenkennung (`HC19`) war. Die Zahlenerkennung
verlangte keine Tokengrenzen und zählte sie mit. Korrigiert wurde nur diese
Erkennung; Gold, Scorer und Pipeline blieben unberührt.

| Kennzahl | oben (WP1) | korrigiert |
| --- | --- | --- |
| Vollkette | 448 (30,5 %) | **436 (29,6 %)** |
| A / B | 389 / 59 | 377 / 59 |
| Arm nicht belegbar | 538 | 539 |
| Wert fehlt | 141 | 158 |
| Zeitpunkt nicht bestimmbar | 344 | 338 |
| neu gegenüber E22 | 374 | 362 |

Nach Feldtyp: Gruppengröße 397, Mittelwert 21, Streuung 4, Ereignisse 14 (Anteile
54,5 % / 6,4 % / 1,5 % / 9,9 % unverändert). Wertlücken: Mittelwert 71, Streuung 49,
Ereignisse 22, Gruppengröße 16. Zeitpunktlücken: Mittelwert 149, Streuung 151,
Ereignisse 38. Der eingefrorene Stand erreicht auf den 436 Vollketten 371 korrekt
(85,1 %), auf den übrigen 1 035 Zellen 759 (73,3 %).

Zusätzlich zeigte die Validierung, dass die **Ausschluss-Regel** (zwei Wertspalten,
anderer Kopf trägt den Gegenarm) nicht belastbar ist: alle 8 Vollketten ohne jeden
Armbeleg stammen aus ihr. Belastbar sind damit 436 − 8 = **428 Vollketten**; die
8 Zellen sind an `arm_art = "ausschluss"` erkennbar.

Alle weiteren Zahlen dieses Berichts (Abschnitte 3 bis 5) sind durch die Tabelle
oben zu ersetzen; die Aussagen und Rangfolgen ändern sich nicht. Details:
`BERICHT_EXP23_WP1B_VALIDIERUNG.md`.
