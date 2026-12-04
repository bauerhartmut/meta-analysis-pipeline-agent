# Phase 2: Vorregistrierung der Evidenzdiagnose

Stand: 2026-12-04. Diese Datei wird **vor** der Ziehung und **vor** der ersten
Sichtung eines Falls committet. Sie legt Grundgesamtheiten, Auswahl, Seed,
Klassifikationsschema und Auswertungsregeln fest. Änderungen nach der Ziehung
sind nur als datierte Ergänzung zulässig, nicht als stille Korrektur.

## Zweck

Phase 1 hat gezeigt: 630 der 746 nicht korrekt getroffenen V2-Zellen liegen in
vollständigen Antworten (273 nie genannt, 357 falsch). Phase 2 untersucht, wo
die Information auf dem Weg von der Quelle zur Zelle verloren geht:

- Wird eine vorhandene Evidenz nicht extrahiert (Gruppe A)?
- Wird ein Wert genannt, aber falsch gebunden (Gruppe B)?
- Wie sieht ein korrekter Fall aus (Gruppe C, Kontrolle)?

Die 50 Fälle erlauben eine Ursachenexploration. Sie erlauben **keine**
Schätzung der Häufigkeit von Fehlerklassen im Gesamtkorpus.

## Eingefrorene Datenbasis

Die V2-Referenz ist ab jetzt unveränderlich. SHA-256 zum Zeitpunkt dieser
Vorregistrierung (siehe `baseline_freeze.json`):

| Datei | SHA-256 |
|---|---|
| `public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl` | `2359112a…c59d` |
| `public_benchmark/extended_benchmark/runs/glm_volltext699_v2_20261121/predictions.jsonl` | `cd27894b…5913` |
| `research_agent/harness_v3/evaluation.py` | `8cb03aff…f217` |
| `public_benchmark/extended_benchmark/yun_full/auswerte_yun699.py` | `088d027d…6b15` |
| `analysis/yun_phase1_diagnose_20261201/phase1_zellen.csv` | `b48c1136…9fcb` |

Keine Änderung an Goldstandard, Scorer, Predictions oder Phase-1-Auswertung.
Read-only, keine Modellaufrufe, keine Netzverbindung.

## Grundgesamtheiten

Quelle ist `phase1_zellen.csv`, Lauf `V2 (32k, Volltext)`, 2.773 Goldzellen:

| Gruppe | Definition | Umfang |
|---|---|---:|
| A | Status `nie_genannt` (Feld fehlt in der Antwort) | 389 |
| B | Status `falsch` (Feld genannt, erster Wert weicht ab) | 359 |
| C | Status `korrekt` (Feld genannt, Wert stimmt) | 2.025 |

Gruppe B folgt der Feld-zuerst-Regel aus Phase 1. Der Harness zählt 357 statt
359, weil zwei Zellen den richtigen Wert erst an zweiter Stelle einer
Mehrfachmeldung tragen; die Stichprobe ist davon nicht abhängig.

## Auswahlverfahren (vor der Sichtung festgelegt)

1. Seed: `20261204`.
2. Rang je Zelle: `sha256("20261204:" + record_id + ":" + field)`, aufsteigend
   als Hex verglichen. Das ist versionsunabhängig reproduzierbar.
3. Gruppen werden in der Reihenfolge A, B, C gezogen.
4. Innerhalb einer Gruppe werden die Zellen nach Rang sortiert und der Reihe
   nach genommen, bis die Zielgröße erreicht ist.
5. **Höchstens eine Zelle pro Record über alle drei Gruppen.** Ein Record, der
   bereits gezogen wurde, wird übersprungen. Das verhindert, dass wenige
   Studien die 50 Fälle dominieren.
6. Zielgrößen: A = 20, B = 20, C = 10.
7. Die Ziehung erzeugt nur IDs und Metadaten (`stichprobe.csv`); sie liest
   keine Dokumenttexte und keine Evidenzstellen.

## Klassifikationsschema

### Gruppe A: nie genannt

| Code | Bedeutung |
|---|---|
| A1 | Goldwert steht wörtlich im Fließtext (außerhalb einer Tabelle) |
| A2 | Goldwert steht nur in einer Markdown-Tabelle |
| A3 | Goldwert steht in keiner numerischen Form im vorliegenden Text |
| A4 | Mehrere Fundstellen mit unterschiedlichen Labels, keine eindeutige Stelle |

### Gruppe B: falsch genannt

| Code | Bedeutung |
|---|---|
| B1 | Falscher Arm (Goldwert gehört zum anderen Arm) |
| B2 | Falscher Zeitpunkt (Modellwert steht an einer anderen Zeitpunktangabe) |
| B3 | Falsches Outcome oder Feld (Modellwert gehört zu einer anderen Messung) |
| B4 | Falsche Tabellenzeile oder -spalte (Modellwert steht in derselben Tabelle, andere Zeile/Spalte) |
| B5 | Einheit oder Skalierung (Faktor 10/100/1000 oder Prozent vs. Anteil) |
| B6 | Goldstandard fraglich (Goldwert steht nicht im Text, Modellwert schon) |
| B7 | Mit den vorhandenen Daten nicht auflösbar |

### Gruppe C: korrekt (Kontrolle)

| Code | Bedeutung |
|---|---|
| C1 | Goldwert steht wörtlich im Fließtext |
| C2 | Goldwert steht in einer Tabelle |
| C3 | Goldwert steht an mehreren Stellen |
| C4 | Goldwert nicht wörtlich auffindbar (Kontrolle zeigt Grenze der Methode) |

## Evidenzregeln

- Numerische Formen: `12`, `12.0`, `12,0`, `12.00`, `1.234,5`, `1234.5`,
  maximal drei Nachkommastellen. Treffer nur mit Zahlengrenze (kein Treffer
  innerhalb einer längeren Zahl).
- Tabelle: eine Zeile, die `|` enthält. Der Tabellenblock ist der
  zusammenhängende Bereich solcher Zeilen.
- Fließtext: Treffer außerhalb eines Tabellenblocks.
- Zeitpunkt-, Arm- und Outcome-Labels werden nur aus dem unmittelbaren
  Kontext (Zeile, Tabellenkopf, ±200 Zeichen) übernommen. Fehlt das Label,
  wird keine Ursache behauptet.

## Auswertungsregeln

- Ausgezählt werden nur die 50 Fälle. Keine Hochrechnung, kein Konfidenzintervall.
- Eine Ursache wird nur vergeben, wenn der Kontext das nötige Label zeigt.
  Sonst `B7` bzw. `A4`.
- Die Kontrollgruppe C prüft die Methode: Findet die Evidenzsuche den Goldwert
  auch dort nicht, ist das ein Befund über die Suche, nicht über das Modell.
- Jeder Fall bekommt einen evidenz-Beleg (Datei, Zeile, Ausschnitt) im Bericht.

## Ablauf

1. Diesen Text committen.
2. `ziehe_stichprobe.py` ausführen, `stichprobe.csv` committen (nur IDs).
3. Dokumenttexte lesen, Evidenzstellen extrahieren, Fälle klassifizieren.
4. `phase2_bericht.md` schreiben, mit Falltabelle und Grenzen.
5. Stopp. Keine Modellaufrufe, kein Benchmark, keine Architekturänderung ohne
   Freigabe.

## Nachtrag 1 (2026-12-04, vor jeder Sichtung)

Die erste Ziehung umfasste in Gruppe A auch Zellen aus Records ohne nutzbare
Antwort. Diese 116 Zellen sind in Phase 1 bereits als technische Ausfälle
erklärt; sie beantworten die Frage „warum wird vorhandene Evidenz ausgelassen?“
nicht. Gruppe A wird deshalb auf die **273 nie genannten Zellen in Records der
Gruppe `vollstaendig`** begrenzt. B und C sind unverändert definiert (sie
setzen eine Antwort mit Zellen voraus). Seed, Rangverfahren und die
Ein-Record-Regel bleiben gleich. Die erste Ziehung ist damit ungültig; die
neue Ziehung ersetzt sie vollständig. Zu diesem Zeitpunkt wurde noch kein
Dokumenttext und kein Fall gesichtet.

## Nachtrag 2 (2026-12-04, nach der Sichtung)

Die Sichtung hat zwei Lücken offengelegt. Beide werden hier ausgewiesen; die
Stichprobe wird **nicht** neu gezogen.

1. **B8 — falsche Population.** Die vorgegebene Ursachenliste enthält
   „falsche Population“; das Schema oben nicht. B8 = der Modellwert stammt
   aus einer anderen (Sub-)Population als der Goldwert. Einziger Fall:
   yun2024:196 (Gold aus Tabelle 3, MMSE-J 20–23, Woche 28; Modell aus
   Tabelle 2, alle Patienten, Woche 24). Primärcode B8; B2 und B4 sind
   Nebenursachen. Die Zählung führt nur den Primärcode.
2. **Clusterung.** Die Ein-Record-Regel ist erfüllt, aber 50 Zellen stammen
   aus 35 Dokumenten; 12 Dokumente liefern mehr als eine Zelle. yun2024:372
   und yun2024:374 sind dieselbe Zelle (PMC1475568,
   `intervention_group_size` 59). Die Stichprobe bleibt unverändert; der
   Bericht weist die Clusterung aus und zählt 49 distinkte Zellen.

Die übrigen Codes, die Auswahl und die Auswertungsregeln bleiben unverändert.
