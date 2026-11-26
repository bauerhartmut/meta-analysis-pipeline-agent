# Experiment 15: Automated FN Recovery - Ergebnis

**Frage.** Erzeugt ein deterministischer Pass, der nur fehlende Felder fuellt
und vorhandene Werte unberuehrt laesst, mehr korrekte Extraktionen - ohne Gold,
ohne Modellaufruf, ohne Aenderung an Baseline, Gold, Matching oder Scorer?

**Antwort nach Messung auf Dev379: Nein. Der Pass ist netto negativ.**

| Stand | TP | FP | FN | F1 |
|---|---:|---:|---:|---:|
| V2 + Pass 2B (unveraendert) | 1127 | 273 | 344 | 0,7851 |
| + Recovery, Modus `fehlend` | 1127 | 285 | 344 | 0,7818 |
| + Recovery, Modus `konflikt` | 1109 | 291 | 362 | 0,7726 |

Der Pass wurde nicht abgeschaltet, weil er zu streng waere, sondern weil die
Menge, die er ueberhaupt erreicht, in beiden Modi fast nichts enthaelt, was
zum Gold passt.

## Aufbau

`v29_recovery.py` bindet Zellen deterministisch, aus zwei Quellen mit
identischen Regeln:

* `xml` - `v25.XmlTabelle` (colspan/rowspan aus dem JATS-XML, exakte Kopfpfade),
* `md`  - v4-Dokumentmodell (Markdown, Kopfzeilen ohne Spanngruppen).

Regeln je Zelle: Arm aus Spaltenkopf **oder** Zeilenbeschriftung, Endpunkt
ueber Kontextueberlappung, Messgroesse (mean/sd/n/events) im Kopf **oder** in
der Zeile, keine Veraenderungs- und keine Vergleichsspalte (p, OR, CI), und -
wenn die Tabelle mehrere Zeitpunkte nennt - muss die Zelle den letzten
berichteten Zeitpunkt selbst tragen. Uebernommen wird nur, wenn alle
Kandidaten denselben Wert liefern; Mehrdeutigkeit wird nicht erzwungen.
Gruppengroessen kommen aus `n = X` im Spaltenkopf, nicht aus dem Datenfeld.

Modi: `fehlend` fuellt nur Felder ohne Baseline-Wert (Auftragslage),
`konflikt` ersetzt einen vorhandenen Wert bei genau einer widersprechenden Zelle.

## Was gemessen wurde

2092 anwendbare Felder auf Dev379: 1387 mit Baseline-Wert, 705 ohne.

**Modus `fehlend` (XML-Quelle).** 693 der 705 Felder haben keine eindeutig
gebundene Zelle. 12 sind fuellbar - und **keines davon steht im Gold**. Alle
12 sind zwangslaeufig FP; F1 faellt auf 0,7818. Dass ein Feld anwendbar ist,
heisst nicht, dass der Goldbestand es enthaelt: 544 der 705 fehlenden Felder
sind gar nicht im Gold. Wer sie fuellt, kauft nur False Positives.

**Modus `konflikt` (XML-Quelle).** Von 1387 belegten Feldern widerspricht
genau eine gebundene Zelle in 30 Faellen. Davon sind **3 richtig, 27 falsch**
(Precision 0,10). 27-mal ist die Baseline korrekt und der Binder irrt - die
Ersetzung zerstoert TP. F1 faellt auf 0,7726.

**Die Markdown-Quelle liefert dasselbe Bild**: 62 Uebereinstimmungen,
12 Fuellungen (0 im Gold), 21 Konflikte mit 3 richtigen. Das Ergebnis ist kein
Artefakt der Quelle, sondern der Bindungsregel.

**Warum der Binder die echten Fehler nicht erreicht.** Von den 183 Feldern, auf
denen V2 einen falschen Wert hat (183 der 344 FN), trifft der Binder nur 3
richtig. Bei den 47 mehrdeutigen Faellen liegt der Goldwert 33-mal unter den
Kandidaten, aber nur **1-mal** unter denen, die V2 nicht schon gewaehlt hat.
Die verbleibenden Fehler sind also nicht "falsche Wahl unter erreichbaren
Zellen", sondern Zellen, die die Regel gar nicht erst erreicht.

## Die Arithmetik fuer 0,80

Bei `feld_arm`/`end_to_end` heben sich TP- und FN-Effekt einer korrekten
Ersetzung auf:

    F1(k) = (2254 + 2k) / 2871        k = korrekt ersetzte Zellen

Damit gilt:

* **22 korrekte Ersetzungen** erreichen 0,8006,
* reines Entfernen ueberzaehliger Zellen: `2254 / (2871 - x)`, also
  **54 entfernte FP** fuer 0,80.

Der FP-Zensus: 273 FP = 183 falsche Werte auf Goldfeldern + 97 ueberzaehlige
Felder + Rundung. Die 97 verteilen sich auf 44 Records, gleichmaessig ueber
beide Arme (47 comparator / 50 intervention) und alle Messgroessen; in keinem
Fall fehlt dem Kontext ein Comparator. **Es gibt kein goldfreies Merkmal, das
sie identifiziert.** Der Praezisionsweg ist damit genauso blockiert wie der
Recall-Weg.

## Grenzen

* Ein Lauf, eine Quelle je Modus, keine Wiederholung - der Pass ist
  deterministisch, Wiederholung wuerde nur dieselben Zahlen liefern.
* Die Auswertung nutzt Gold, aber nur nachtraeglich zur Bewertung; keine
  Entscheidung im Pass sieht Gold.
* Die 30 Konflikte sind eine kleine Stichprobe; die Precision 0,10 hat ein
  weites Konfidenzintervall.
* Kein Modellaufruf in diesem Experiment, also auch keine Aussage darueber,
  wie ein Modell unter denselben 30 Kandidaten entscheidet.

## Empfehlung

Den deterministischen Pass **nicht** in die Pipeline nehmen - er kostet F1.
Der gemessene Befund verschiebt die Frage: nicht "mehr extrahieren", sondern
"unter den erreichbaren Zellen richtig waehlen". Genau dort liegt der einzige
Hebel mit belegter Aussicht auf 0,80: 22 korrekte Zellentscheidungen genuegen.

Naechster kleiner Prototyp, weiterhin ohne Gold im Prompt: die 30
deterministisch gebundenen Konfliktkandidaten an das Modell geben (Kontext,
Kopfpfad, Zeilenbeschriftung, woertlicher Zelltext, bisheriger V2-Wert) mit
ausdruecklicher Option "behalten". Kosten: 30 Aufrufe. Erfolgsschwelle: 22
richtig aus V2+Pass 2B, oder 9 richtig, wenn die 13 Ersetzungen aus
Experiment 14 mitzaehlen. Braucht eine Freigabe fuer den Netzlauf.
