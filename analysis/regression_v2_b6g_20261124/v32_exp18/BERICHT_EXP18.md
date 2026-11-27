# Experiment 18: Structural Candidate Recovery

Stand: 27.11.2026 · Dev379 · offline, kein Modellaufruf, kein Netz
Zielmenge: die 169 eingefrorenen FN aus Experiment 17
(`kandidaten_e17_frozen.json`, `sha256 85d17a99…55ad7e2`, unveraendert)
Baseline, Gold und Scorer unveraendert; `pruefe_baseline.py` Exit 0.

## Ergebnis in einer Zeile

Die strukturelle Generierung hebt den Kandidatenrecall von **29 auf 46**
(armfrei, Typ aus Kopf oder Zeile) und die SD-Abdeckung von **0 auf 24 von
35**. Der Erfolg ist aber an die Bindung gekoppelt: Nur **17** der 46 Treffer
tragen Typ **und** Zielarm. 17 richtige Ersetzungen ergeben F1 **0,797** —
also unter 0,80. Der Engpass ist damit exakt quantifiziert: Es fehlen
armbelegte Kandidaten, nicht Zahlen.

## Drei Obergrenzen getrennt

| Obergrenze | Wert | Anteil |
|---|---:|---:|
| 1 Information Recall (Goldwert in irgendeiner XML-Zelle) | 103 / 169 | 60,9 % |
| 2a Candidate Recall E18-A (armfrei, typisiert) | 46 / 169 | 27,2 % |
| 2b Candidate Recall E18-B (nur SD-Felder) | 24 / 35 | 68,6 % |
| 3 Decision Accuracy (Typ **und** Zielarm belegt) | **17 / 169** | 10,1 % |

Die drei Zahlen sind bewusst getrennt: Ein hoher Candidate Recall mit 212
Kandidaten je Zelle ist keine Entscheidung, und eine Entscheidung ohne Arm
ist keine Zelle.

## E18-A — Armfreier Generator

Alle typisierten Zahlen relevanter XML-Zeilen; Arm nur als Attribut.

| Kennzahl | Wert |
|---|---:|
| Zellen mit mindestens einem Kandidaten | 73 / 169 |
| Treffer (Gold im Angebot) | **46** |
| Treffer mit Typbeleg | 46 |
| Treffer mit Zielarm | 17 |
| Treffer ohne jede Armzuordnung | 26 |
| Kandidaten gesamt | 2.940 |
| Kandidaten je Zelle (Median / Max) | 0 / 212 |
| distinkte Werte je Zelle (Max) | 113 |
| Zellen mit mehr als einem Wert | 73 (43,2 %) |
| Wert-Precision (Treffer / alle Werte) | 0,0157 |

Nach Feld: `mean` 14 von 60, `standard_deviation` 24 von 35, `group_size`
8 von 68, `events` **0 von 6**.

Gegen E17: 29 → **46** (+17). Der Gewinn kommt aus dem Typ in der
Zeilenbeschriftung (`Posttreatment (mean±SD)`) und aus Change-Spalten, die
E17 verworfen hat.

Die 46 Typbelege sind konstruktionsbedingt; die echte Aussage ist die
Armspalte: **26 der 46 Treffer haben keinen Arm**. Zeitbelege sind 46, aber
schwach: In den meisten dieser Tabellen nennt nur ein Zeitpunkt, also ist
`zeit_ok` trivial wahr.

## E18-B — SD/SE/CI

| Kennzahl | Wert |
|---|---:|
| SD-Zielzellen | 35 |
| Treffer | **24** (E17: 0) |
| davon Typbeleg `kopf_oder_zeile` bzw. `plusminus` | 24 |
| Treffer mit Zielarm | 4 |
| Kandidaten je Zelle (Median / Max) | 15 / 94 |
| Wert-Precision | 0,0215 |

Typisierung: `SD`/`standard deviation` in Kopf oder Zeile oder `±` in der
Zelle. Klammer ohne SD-Merkmal wird **nicht** angeboten; `SE` und
`95 % CI` werden ausgeschlossen. 11 der 35 bleiben ohne Kandidat, weil die
Zelle nur einen Wert hat oder die Spalte als SE/CI ausgewiesen ist.

Der Recall ist hoch, die Armbindung fast null: SD-Werte stehen meist in
`mean±SD`-Zellen, deren Spalte den Arm nicht nennt. Genau dort braucht E19
den Zeilenarm.

## E18-C — Hierarchische Koepfe

| Kennzahl | Wert |
|---|---:|
| Dokumente | 34 |
| XML-Tabellen | 117 |
| Markdown-Tabellen | 74 |
| Tabellen ohne Kopf | 18 |
| Spalten | 541 |
| Spalten mit Pfad | 493 (91,1 %) |
| Spalten mit Typ im Pfad | 226 (41,8 %) |
| Spalten mit Arm im Pfad | 69 (12,8 %) |
| vergleichbare Tabellen (XML gegen Markdown) | 71 |
| davon mit abweichenden Pfaden | **53 (74,6 %)** |
| identische Spalten | 158 von 541 |

Der XML-Pfad ist die belastbare Quelle: 117 Tabellen gegen 74 im Markdown,
und drei Viertel der vergleichbaren Tabellen haben abweichende Pfade. Die
Markdown-Ebene verliert Gruppierungen; wer dort Arm oder Typ sucht, sucht an
der falschen Stelle. Das erklaert, warum 87 der 103 Information-Recall-Zellen
keinen Typ im Spaltenkopf tragen.

## E18-D — Zeilenachse

| Kennzahl | Wert |
|---|---:|
| Zellen mit Kandidat | 73 |
| Arm aus der Zeile aufgeloest | 23 |
| Arm nur aus dem Kopf aufgeloest | 32 |
| Zellen mit Kandidat, aber ohne Arm | 25 |
| Treffer | 46 |
| davon mit Zielarm | 17 |
| davon Arm aus der Zeile | 14 |

Die Zeilenachse rettet 14 der 46 Treffer. Sie loest aber nicht die grossen
Gruppenlabels (`Group I`, `Group II`, `20 h group`): Dort fehlt die
Verbindung zum Record-Armnamen, und Raten ist ausgeschlossen.

## Go/No-Go je Teilversuch

| Teil | Kriterium | Befund | Entscheidung |
|---|---|---|---|
| A | > 29 Goldwerte, ambit. >= 44 | 46 | **GO** fuer Generierung, **NO-GO** fuer Pipeline (Arm) |
| B | SD-Recall > 0, typkorrekt | 24/35, Typ belegt | **GO**, Arm offen |
| C | XML-Struktur nutzbar | 91 % Pfade, 75 % MD-Abweichung | **GO** (Befund) |
| D | Arm aus Zeile | 23 Zellen, 14 Treffer | **GO**, reicht nicht allein |

Gesamt: **GO fuer die Kandidatengenerierung, NO-GO fuer eine Uebernahme.**
E18 hat den Recall erhoeht, aber die entscheidungsfaehige Menge (Typ und
Zielarm) nur auf 17 gebracht.

## Die Arithmetik fuer E19

    F1(k) = (2254 + 2k) / 2871

| qualifizierte Treffer | F1 |
|---:|---:|
| 17 (heute) | 0,7969 |
| 22 | 0,8006 |
| 30 | 0,8060 |
| 43 | 0,8150 |

Mit der heutigen Decision Accuracy ist 0,80 **nicht** erreichbar, selbst
wenn ein Modell alle 17 qualifizierten Zellen richtig ersetzt. Fuer 0,815
muessten 43 der 169 Zellen Typ und Zielarm tragen. Die 26 armfreien Treffer
aus E18-A sind deshalb der naechste Angriffspunkt, nicht die restlichen 57
Zellen ohne Kandidat.

## Empfehlung fuer Experiment 19

Kein Modell auf 46 oder 212 Kandidaten; das waere derselbe Fehler wie
Experiment 16 mit umgekehrtem Vorzeichen. Zuerst die Armattribute heben:

1. **Gruppenlabels anbinden.** `Group I/II`, `20 h group`, `ACVC-HA group`
   ueber die Prosa des Records aufloesen (Satz mit Armname und Gruppenlabel),
   nicht ueber Wortgleichheit. Das ist eine belegbare Regel, kein Raten.
2. **`mean±SD`-Zellen mit Zeilenarm paaren.** Die Zelle traegt den Typ, die
   Zeile den Arm; beides zusammen ist ein qualifizierter Kandidat.
3. **Erst danach E19:** Entscheidung nur auf Zellen mit Typ und Zielarm,
   Zielgroesse 22-43, nicht 169.

Erwartung, ausdruecklich als Ziel und nicht als Prognose: Wenn die 26
armfreien Treffer zur Haelfte gebunden werden, sind es 30 qualifizierte
Zellen und F1 etwa 0,806. Fuer 0,815 braucht es 43, also fast alle.

## Dateien und Hashes

| Datei | Inhalt | sha256 |
|---|---|---|
| `e18_struktur.py` | alle vier Generatoren und die Messung | - |
| `e18_a_kandidaten.jsonl` | 169 Zellen, armfreies Angebot (goldfrei) | `02b0f884…9a5a2bfc` |
| `e18_a.json` | Kennzahlen A | dito |
| `e18_b_kandidaten.jsonl` | 35 SD-Zellen, typisiertes Angebot (goldfrei) | `e971f734…09bac19` |
| `e18_b.json` | Kennzahlen B | dito |
| `e18_c_kopf.json` | Spaltenaudit XML gegen Markdown | `928323ae…e1388aef` |
| `e18_d_zeile.json` | Armherkunft und Treffer | `4c74c8cd…10d08` |
| `e18_messung.json` | alle vier Teilmessungen | - |

Reproduktion:

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v32_exp18/e18_struktur.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v32_exp18/e18_struktur.py --teil B
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/pruefe_baseline.py
```

## Grenzen

- Nur die 169 eingefrorenen FN; keine Aussage ueber die uebrigen 175 FN oder
  ueber andere Dokumente.
- Die Typ- und Armzuordnung stammt aus Regeln und dem vorhandenen
  Armlexikon; `ueberlappung > 0` ist eine schwache Relevanzschwelle.
- `zeit_ok` ist in E18-A fast ueberall trivial wahr, weil die Tabellen nur
  einen Zeitpunkt nennen; das ist kein Zeitpunktnachweis.
- Der Kandidatenrecall ist kein F1: E18 hat keine Zelle ersetzt und keine
  Prediction geschrieben.
- Die Lastzahlen (bis 212 Kandidaten, 113 distinkte Werte) sind ein
  Ausschlusskriterium fuer eine unveraenderte Modellentscheidung, keine
  Empfehlung, sie zu verwenden.
