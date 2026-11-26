# Tabellenbewusste Kandidatenextraktion (Experiment 7)

Dev379 · 379 Records · 67 Dokumente · 2707 Kandidaten · 7.52 s · 0 Modellaufrufe

## Ergebnis gegen V2

| System | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| V2 (Referenz) | 1086 | 261 | 385 | 0,8062 | 0,7383 | 0,7708 |
| v22q Zeilenleser | 102 | 103 | 1369 | 0,4976 | 0,0693 | 0,1217 |

Gepaart: 8 Gewinne, 992 Verluste, Netto -984.

## Obergrenze vor jeder Bindung

| Quelle | Goldzellen mit Wert | Anteil |
|---|---:|---:|
| in einer Tabellenzelle | 646 | 0,4392 |
| irgendwo im Dokument | 1342 | 0,9123 |

Ein reiner Tabellenleser kann hoechstens den Tabellenanteil erreichen; 
der Rest steht ausschliesslich im Fliesstext.

| Feld | Gold | davon in Tabelle | Anteil |
|---|---:|---:|---:|
| intervention_group_size | 364 | 112 | 0,3077 |
| intervention_events | 71 | 23 | 0,3239 |
| intervention_mean | 163 | 103 | 0,6319 |
| intervention_standard_deviation | 137 | 96 | 0,7007 |
| comparator_group_size | 364 | 91 | 0,2500 |
| comparator_events | 71 | 20 | 0,2817 |
| comparator_mean | 164 | 107 | 0,6524 |
| comparator_standard_deviation | 137 | 94 | 0,6861 |

Befund: Die Stufe-2-Leser erreichen nur einen Teil der tabellenresidenten 
Werte. Der Rest verteilt sich auf zwei Ursachen: (a) die Outcome-Zeile 
wird nicht erkannt (Arm im Zeilenpfad, Endpunkt im Spaltenkopf, abweichende 
Zeilenbeschriftung), (b) der Arm ist im Dokument nicht woertlich an den 
Record-Armnamen gebunden (Control/Basic/Plus, Dauer- und Dosisarme).

## Verluststufen (wo der Recall verloren geht)

| Stufe | Umfang | Anteil |
|---|---:|---:|
| Wert-Recall (Stufe 2, Wert irgendwo) | 396/1471 | 0,2692 |
| Zeilen-Recall (Stufe 2, Outcome-Stelle erkannt) | 201/1471 | 0,1366 |
| Key-Recall (Stufe 3, Feld und Arm gebunden) | 160/1471 | 0,1088 |
| Zell-Recall (Stufe 4, als TP ausgegeben) | 102/1471 | 0,0693 |

Zellstatus: 205 entschieden, 50 Gleichstand, 2777 nicht gefunden (128 Records mit mindestens einer Zelle).

## Je Feld

| Feld | Gold | TP | FP | FN | F1 v22q | F1 V2 |
|---|---:|---:|---:|---:|---:|---:|
| intervention_group_size | 364 | 13 | 11 | 351 | 0,0670 | 0,8121 |
| intervention_events | 71 | 0 | 1 | 71 | — | 0,7121 |
| intervention_mean | 163 | 3 | 7 | 160 | 0,0347 | 0,7083 |
| intervention_standard_deviation | 137 | 1 | 2 | 136 | 0,0143 | 0,7938 |
| comparator_group_size | 364 | 74 | 31 | 290 | 0,3156 | 0,8244 |
| comparator_events | 71 | 1 | 3 | 70 | 0,0267 | 0,7015 |
| comparator_mean | 164 | 9 | 32 | 155 | 0,0878 | 0,6667 |
| comparator_standard_deviation | 137 | 1 | 16 | 136 | 0,0130 | 0,7529 |

## Stufenprofil je Feld (Stufe 2 und 3)

| Feld | Gold | Wert | Zeile | Key | Zelle |
|---|---:|---:|---:|---:|---:|
| intervention_group_size | 364 | 143 | 36 | 19 | 13 |
| intervention_events | 71 | 6 | 1 | 0 | 0 |
| intervention_mean | 163 | 41 | 21 | 9 | 3 |
| intervention_standard_deviation | 137 | 6 | 4 | 1 | 1 |
| comparator_group_size | 364 | 145 | 91 | 89 | 74 |
| comparator_events | 71 | 6 | 5 | 5 | 1 |
| comparator_mean | 164 | 43 | 38 | 34 | 9 |
| comparator_standard_deviation | 137 | 6 | 5 | 3 | 1 |

## Armlexikon

| Klasse | Records |
|---|---:|
| comparator:direkt | 25 |
| comparator:generisch | 17 |
| comparator:kein_beleg | 202 |
| comparator:mehrdeutig | 132 |
| comparator:satz | 3 |
| intervention:direkt | 19 |
| intervention:generisch | 4 |
| intervention:kein_beleg | 203 |
| intervention:mehrdeutig | 142 |
| intervention:satz | 11 |

## Befund und Empfehlung

1. **Tabellenverstaendnis allein ist auf diesem Benchmark gedeckelt.** 
Nur 646 von 1471 Goldzellen (0,4392) stehen in einer Tabellenzelle. V2 erreicht 0,7383 Recall, weil das Modell auch Prosa liest. Kein Tabellenleser kann diesen Anteil ueberschreiten, unabhaengig davon, 
wie gut die Bindung wird.
2. **Die Bindung ist der zweite Deckel.** Von den tabellenresidenten 
Werten erreicht Stufe 3 nur einen kleinen Teil als Key-Kandidat; 
Hauptgrund sind Armnamen, die im Dokument nicht woertlich auftauchen 
(Control/Basic/Plus, 48W/24W, Dosisarme). Genau das ist die Namensklasse 
aus der frueheren Diagnose, nicht ein Leseproblem.
3. **Ein Strukturfehler im Dokumentmodell ist messbar und reparierbar.** 
Bei zweizeiligen Koepfen verliert der Parser die leeren Spacer-Zellen der 
Spanngruppe; Unterkoepfe stehen dann eine Spalte zu weit links. Die 
lokale Reparatur in Stufe 1 verbessert den Spaltenleser, beseitigt den 
Effekt aber nicht fuer alle Tabellen.

Empfehlung: keinen weiteren Tabellenleser bauen. Der naechste Schritt 
ist eine quellenuebergreifende Kandidatenvereinigung (Tabelle + Prosa + 
vorhandene V2-Zellen) mit unveraenderter Bindung, gemessen an derselben 
Stufenleiter. Wenn die Bindung dort ebenfalls unter V2 bleibt, ist die 
Grenze deterministisch und der Modellpfad bleibt Referenz.

## Grenzen

- Der Prototyp liest nur Tabellen; Ergebnisse, die ausschliesslich im
  Fliesstext stehen, sind fuer ihn nicht erreichbar (V2 liest beides).
- Das Armlexikon bindet nur belegte Bezeichnungen. Studien mit
  abstrakten Armnamen (Control/Basic/Plus) ohne Textbeleg bleiben offen.
- Die Zeitpunktwahl folgt der Benchmark-Regel (letzter berichteter
  Zeitpunkt); weicht die Goldannotation davon ab, ist das ein
  Konventionskonflikt, kein Extraktionsfehler.
- Kein Test-Split beruehrt, keine Goldzelle gelesen ausser zur Messung.

Reproduktion: `PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22q_tabellenbewusst/v22q_zeilenleser.py`
