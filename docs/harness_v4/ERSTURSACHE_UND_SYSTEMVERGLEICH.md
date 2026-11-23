# Erste Fehlerursache der 819 Bindungsverluste und Systemvergleich V2/V3/B6

Stand: 23.11.2026 · Dev-Split: 379 Records, 67 Dokumente, 1 471 Goldzellen.
Kein Modellaufruf, kein Netzzugang. Gold, Matching, Metrikdefinitionen und
Splits nur lesend verwendet; v3 und Validation/Holdout unangetastet.

Quellen: neu berechnete v4-Kette (B6g-Stand) für Kandidaten, Zuordnung und
Auflösung; V2-Vorhersagen aus
`predictions_nachzug_20261122.jsonl`; V3-Antworten aus
`model_run_dev40b_20261122/answers.jsonl` mit allen vier Prüfungen;
Maschinenfassung unter `data/harness_v4/phaseB_erstursache_vergleich/`.

## 1. Grundmenge und Verfahren

Die 819 Bindungsverluste sind definiert als Goldzellen, für die gilt:

- Goldwert steht im Dokumenttext (kein Quellenverlust),
- mindestens ein Wertkandidat mit dem Goldwert existiert (kein
  Kandidatenverlust),
- kein entschiedener Kandidat trägt Goldfeld und Goldwert
  (`key_candidates_total == 0`).

Die Zuordnung erfolgt in Kettenreihenfolge; die erste zutreffende Stufe ist
die erste Ursache. Geprüft wird:

1. Trägt überhaupt ein Goldwertkandidat eine Arm- oder
   Statistikhypothese?
2. Ist die Goldstatistik unter den Hypothesen?
3. Ist der Goldarm unter den Hypothesen?
4. Tragen Goldarm und Goldstatistik dieselbe Hypothese?
5. Bleibt dieser gemeinsame Kandidat mehrdeutig, wird er auf ein anderes
   Feld gebunden, oder bleibt er ohne Entscheidung?

Damit ist die Ursache immer die früheste gebrochene Stufe, nicht die
auffälligste. Die Zellen sind identisch mit der Fehlermatrix des B6g-Laufs
(819 von 819, keine Doppelungen). Drei weitere Zellen ohne entschiedenen
Goldkandidaten tragen einen Goldwert, der nicht im Text steht; sie gehören
zum Quellenverlust und sind hier ausgeschlossen (2 mit fehlender Statistik,
1 ohne Hypothese). Genau diese drei erklären die Differenz zu den
Fehlerklassen der Fehlermatrix.

## 2. Ergebnis: eine Ursache je Goldzelle

| Erste Ursache | Zellen | Anteil | Bedeutung |
|---|---:|---:|---|
| `semantik_ohne_hypothese` | 363 | 44,32 % | Goldwertkandidat trägt keine Arm-/Statistikhypothese |
| `goldstatistik_nicht_erkannt` | 158 | 19,29 % | Goldarm erkannt, Goldstatistik in keiner Hypothese |
| `goldarm_nicht_erkannt` | 111 | 13,55 % | Goldstatistik erkannt, Goldarm in keiner Hypothese |
| `feld_anders_gebunden` | 52 | 6,35 % | Kandidat mit Goldarm und Goldstatistik auf anderes Feld gebunden |
| `bindung_mehrdeutig_statistik` | 47 | 5,74 % | Arm und Statistik vorhanden, Statistikart mehrdeutig |
| `bindung_mehrdeutig_arm` | 39 | 4,76 % | Arm und Statistik vorhanden, Arm mehrdeutig |
| `hypothese_ohne_goldbezug` | 30 | 3,66 % | Hypothesen vorhanden, aber weder Goldarm noch Goldstatistik |
| `arm_statistik_getrennt` | 19 | 2,32 % | Arm und Statistik erkannt, aber nicht an derselben Hypothese |
| **Summe** | **819** | **100,00 %** | |

Kontrollrechnung: 363 + 158 + 111 + 52 + 47 + 39 + 30 + 19 = 819.

Die Sortierung ist eine echte Verfeinerung der bisherigen Fehlerklassen, keine
Neudefinition: `unzureichende_bindung` 550 = 363 + 52 + 47 + 39 + 30 + 19,
`falsche_statistik` 158 und `falscher_arm` 111 bleiben unverändert. Die drei
großen Blöcke sind damit erklärbar:

- **Mehr als vier von zehn Bindungsverlusten scheitern vor der Bindung:**
  Der Goldwertkandidat hat gar keine semantische Hypothese.
- **Knapp ein Drittel scheitert an genau einer fehlenden Dimension:**
  158-mal fehlt die Statistik, 111-mal der Arm.
- **Nur 138 Zellen erreichen die eigentliche Bindungsentscheidung** (52 falsch
  gebunden, 86 mehrdeutig); 19 weitere tragen Arm und Statistik nur getrennt.
  Die Bindung selbst ist damit nicht der größte Posten, sondern die Semantik
  davor.

In 20 der 86 mehrdeutigen Zellen ist gleichzeitig ein gemeinsamer Kandidat auf
ein anderes Feld gebunden. Dort gilt Mehrdeutigkeit als erste Ursache, weil
der Kandidat ohne Entscheidung bleibt; die Fehlbindung ist die Folge.

## 3. Ursache und Erzeugungspfad

| Erste Ursache | Tabelle | Prosa | gemischt |
|---|---:|---:|---:|
| `semantik_ohne_hypothese` | 135 | 182 | 46 |
| `goldstatistik_nicht_erkannt` | 1 | 41 | 116 |
| `goldarm_nicht_erkannt` | 17 | 64 | 30 |
| `feld_anders_gebunden` | 0 | 19 | 33 |
| `bindung_mehrdeutig_statistik` | 0 | 41 | 6 |
| `bindung_mehrdeutig_arm` | 0 | 13 | 26 |
| `hypothese_ohne_goldbezug` | 0 | 14 | 16 |
| `arm_statistik_getrennt` | 0 | 0 | 19 |

Reine Endpunktpfad-Kandidaten kommen in den 819 nicht vor. Zwei Muster sind
deutlich:

- Fehlt die Statistik, steht der Wert fast immer in Prosa oder in einer
  Mischung aus Prosa und Tabelle (157 von 158). Der Satz liefert Arm oder
  Zahl, aber kein Statistikwort.
- Fehlt der Arm, ist der Wert überwiegend in Prosa (64) oder gemischt (30);
  reine Tabellenkandidaten sind nur 17. Der Arm steckt dann nicht in der
  Zeile, die den Wert trägt.
- Ohne Hypothese verteilt es sich auf Tabelle (135) und Prosa (182): Auch
  tabellarische Zahlen ohne deklarierte Statistik bleiben semantisch leer.

## 4. Ursache und Feld

| Feld | Zellen | häufigste erste Ursache |
|---|---:|---|
| `intervention_group_size` | 153 | `semantik_ohne_hypothese` 69, `goldarm_nicht_erkannt` 33 |
| `comparator_group_size` | 129 | `semantik_ohne_hypothese` 67, `goldarm_nicht_erkannt` 26 |
| `comparator_mean` | 120 | `goldstatistik_nicht_erkannt` 50, `semantik_ohne_hypothese` 32 |
| `intervention_mean` | 112 | `goldstatistik_nicht_erkannt` 41, `semantik_ohne_hypothese` 24 |
| `comparator_standard_deviation` | 108 | `semantik_ohne_hypothese` 70, `goldarm_nicht_erkannt` 17 |
| `intervention_standard_deviation` | 93 | `semantik_ohne_hypothese` 67, `goldstatistik_nicht_erkannt` 8 |
| `intervention_events` | 54 | `goldstatistik_nicht_erkannt` 25, `semantik_ohne_hypothese` 17 |
| `comparator_events` | 50 | `semantik_ohne_hypothese` 17, `goldstatistik_nicht_erkannt` 13 |

Gruppengrößen scheitern fast ausschließlich an der Semantik oder am Arm,
Mittelwerte und Ereignisse stärker an der Statistik. Das passt zu den
Kandidatenregeln: Gruppengrößen stehen oft als nackte Zahl in Kopf oder Zeile,
Mittelwerte in Sätzen mit Statistikwort.

## 5. Systemvergleich auf identischen Records

Schnittmenge: 40 Records (alle `yun2024`), für die V2-Vorhersage, V3-Antwort
und B6-Zellen vorliegen; 132 Goldzellen. Alle drei Systeme werden mit
derselben Regel gemessen: Eine Zelle trifft, wenn Feld (inklusive Arm) und
Wert innerhalb 1e-6 übereinstimmen.

| System | TP | FP | FN | Precision | Recall | F1 | ausgegebene Zellen |
|---|---:|---:|---:|---:|---:|---:|---:|
| V2 (699-Nachzug) | 75 | 33 | 57 | 0,6944 | 0,5682 | 0,6250 | 108 |
| V3 (Antwort dev40b, alle Prüfungen) | 55 | 3 | 77 | 0,9483 | 0,4167 | 0,5789 | 58 |
| B6 (v4, Konfliktauflösung) | 10 | 6 | 122 | 0,6250 | 0,0758 | 0,1351 | 16 |

Die V2- und V3-Werte reproduzieren die dokumentierte Dev-40-Bilanz
(75/33/57 und 55/3/77) exakt, obwohl sie hier neu berechnet wurden. B6 liegt
auf diesem Slice deutlich darunter; das entspricht dem Dev-Gesamtwert
(147 von 1 471, 9,99 %) und ist kein Slice-Effekt.

Wo die Zellen landen (je Goldzelle, ein System kann höchstens einmal treffen):

| System | richtig | falsche Zelle | keine Zelle |
|---|---:|---:|---:|
| V2 | 75 | 29 | 28 |
| V3 | 55 | 0 | 77 |
| B6 | 10 | 6 | 116 |

V3 gibt keine einzige Zelle mit falschem Wert auf einem Goldfeld aus; seine
drei FPs liegen auf Feldern, für die Gold keine Zelle hat
(`yun2024:139` Events 503/524, `yun2024:169` Mean 480). V2 verteilt seine
108 Zellen breiter (4 davon auf Feldern ohne Goldzelle) und trifft dadurch
mehr, zahlt aber 29 falsche Zellen auf Goldfeldern.

### 5.1 Kreuztabelle je Goldzelle

| V2 | V3 | B6 | Zellen |
|---|---|---|---:|
| falsch | falsch | falsch | 55 |
| richtig | richtig | falsch | 45 |
| richtig | falsch | falsch | 20 |
| richtig | richtig | richtig | 8 |
| falsch | richtig | falsch | 2 |
| richtig | falsch | richtig | 2 |

Kontrollrechnung: 55 + 45 + 20 + 8 + 2 + 2 = 132; V2 richtig 75, V3 richtig
55, B6 richtig 10.

Nur 10 der 132 Zellen sind für B6 richtig. Von diesen 10 trifft V2 alle zehn
(8 + 2), V3 acht. Umgekehrt gibt es 20 Zellen, die nur V2 richtig hat, und 2,
die nur V3 richtig hat. Keine Zelle ist gleichzeitig für V2 und V3 falsch und für B6
richtig. Auf diesem Slice trägt B6 also nichts bei, was nicht mindestens ein
Modellpfad ebenfalls hätte.

### 5.2 Bindungsverluste im Vergleichsset

Im 40-Record-Set liegen 72 der 819 Bindungsverluste. Ihre erste Ursache und
das Abschneiden der Modellpfade auf genau diesen Zellen:

| Erste Ursache | Zellen | V2 richtig | V3 richtig |
|---|---:|---:|---:|
| `semantik_ohne_hypothese` | 29 | 18 | 18 |
| `bindung_mehrdeutig_arm` | 19 | 9 | 6 |
| `goldarm_nicht_erkannt` | 10 | 9 | 6 |
| `feld_anders_gebunden` | 7 | 6 | 2 |
| `goldstatistik_nicht_erkannt` | 6 | 3 | 3 |
| `arm_statistik_getrennt` | 1 | 0 | 0 |

Das ist der inhaltlich wichtigste Befund: Gerade in der größten Ursachengruppe
(`semantik_ohne_hypothese`) treffen V2 und V3 je 18 der 29 Zellen. Wo die
v4-Semantik keine Hypothese bildet, liefert der Modellpfad also in knapp zwei
Dritteln der Fälle das richtige Feld. Die übrigen Gruppen sind klein; die
Zahlen sind eine Orientierung, keine belastbare Messung.

## 6. Was das für die Architektur bedeutet

1. Der größte Hebel liegt **vor** der Bindung: 363 Zellen ohne jede Hypothese
   und 269 mit genau einer fehlenden Dimension. Mehr Kandidaten oder eine
   bessere Konfliktauflösung erreichen diese Zellen nicht.
2. Die fehlende Dimension ist ungleich verteilt: Statistik fehlt vor allem in
   Prosa (157 von 158), Arm fehlt vor allem in Prosa und gemischten Quellen.
   Ein Satzparser, der Statistikwörter und Armbezug aus dem Satz zieht, hat
   dort den direktesten Angriffspunkt.
3. Die eigentliche Bindung ist mit 138 Zellen der kleinste Posten. Wer zuerst
   an der Auflösung schraubt, optimiert das kleinste Segment.
4. Ein Modellpfad ist für die Semantiklücke nachweislich stark: In der
   größten Ursachengruppe trifft er mehr als die Hälfte. Eine v4-Architektur
   mit Modellhypothesen als zusätzlicher Semantikquelle hätte damit einen
   belegten Anknüpfungspunkt – ohne Gold, ohne neue Metrik.

## 7. Grenzen

- Die Ursachenzuordnung nutzt vorhandene Diagnosefelder. Sie sagt, an welcher
  Stelle die Kette zuerst scheitert, nicht warum der Parser dort scheitert.
- Der Systemvergleich umfasst 40 Dev-Records mit V3-Antworten. Er ist keine
  Holdout-Messung und nicht repräsentativ für die 379 Dev-Records; die
  Kreuztabelle hat kleine Zellen.
- V2 und V3 sind Modellläufe, B6 ist eine regelbasierte Kette ohne
  Modellpfad. Der Vergleich misst Systeme, nicht einzelne Regeln.
- Die 819 sind eine Teilmenge der 958 Zellen ohne Schlüssel. Quellen- (100)
  und Kandidatenverlust (39) bleiben außerhalb dieser Sortierung.

## 8. Empfehlung

Als Nächstes die 363 Zellen ohne Hypothese und die 157 Prosa-Zellen ohne
Statistik gemeinsam angehen: eine Prosa-Semantik, die Statistikwort und
Armbezug aus dem Satz liest, plus eine Modellhypothese als Fallback genau für
Zellen ohne Regelhypothese. Das adressiert 520 der 819 Bindungsverluste an
der Wurzel, ist offline auf den vorhandenen Kandidaten prüfbar und braucht
keinen neuen Netzlauf. Die Konfliktauflösung bleibt unangetastet, solange
dieses Segment nicht sichtbar schrumpft.

Reproduktion:

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_erstursache_vergleich.py
```
