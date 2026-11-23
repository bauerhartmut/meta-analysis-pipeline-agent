# Phase 0 — Audit und Fehlerdiagnose (v4)

Stand: 23.11.2026 · Auftrag §16 Schritte 1–2 · Abnahme §11 Phase 0

Dieses Dokument belegt den Ausgangspunkt für v4 aus den vorhandenen Artefakten.
Es wurde **kein** Modellaufruf gemacht, keine Regel geändert, kein Gold
angetastet. Gold wird ausschließlich im Diagnoseskript gelesen; von dort führt
kein Pfad in einen Produktivpfad.

## 1. Vorgehen und Reproduktion

| Schritt | Werkzeug | Ausgabe |
|---|---|---|
| Inventar, Git-Zustand, Hashes | `scripts/v4_phase0_inventar.py` | `data/harness_v4/phase0/inventar.json` |
| Einzelfallmatrix der Verluste | `scripts/v4_phase0_diagnose.py` | `data/harness_v4/phase0/zellmatrix.{json,md}` |

Der Diagnoselauf spielt die gespeicherten Holdout-Antworten
(`model_run_holdout125_20261122/answers.jsonl`) durch die volle v3-Pipeline
(alle vier Prüfungen) und vergleicht Zelle für Zelle mit Gold und mit v2
(`predictions_nachzug_20261122.jsonl`, auf dieselben Records gefiltert).

**Reproduktion der eingefrorenen Holdout-Zahl: getroffen.**
199 TP / 101 FP / 265 FN, Precision 0,6633, Recall 0,4289, F1 0,5209 —
identisch mit `model_eval_holdout125c_20261122`. Ohne diese Übereinstimmung
wäre die Diagnose auf einem anderen Stand.

## 2. Repository- und Dateninventar

| Größe | Wert |
|---|---|
| Branch / HEAD | `master` / `058c131` |
| Tracking | 854 Commits voraus, 1 hinter `origin/master` (nicht gepusht) |
| Uncommitted entries | 41, alle vorbestehend; keine wurde angefasst |
| Records / Dokumente | 699 / 120 (`yun699_volltext_v2.jsonl`) |
| Splits | dev 379, validation 195, holdout 125 (dokumentbasiert) |
| Goldzellen Holdout | 464 numerische Zellen |
| Holdout-Antworten | 125, alle `ok`, 295 767 Prompt-/21 527 Antwort-Tokens |

Hashes (SHA-256, gekürzt) der geschützten Träger:

| Datei | SHA-256 | Bytes |
|---|---|---:|
| `records/yun699_volltext_v2.jsonl` | `2359112a4e046d95…` | 1 168 008 |
| `predictions_nachzug_20261122.jsonl` | `86fa4eb0ce36050a…` | 1 307 356 |
| `model_run_holdout125/answers.jsonl` | `cc88c371b3c403fa…` | 180 028 |
| `model_run_validation195/answers.jsonl` | `e6d42e37d1d92e80…` | 263 190 |
| `model_eval_holdout125c/eval.json` | `057371e666e1c4d6…` | 268 236 |
| `model_eval_validation195/eval.json` | `2451b1ed47494e6b…` | 391 996 |

Die geschützten Kernbausteine (`orchestrator.py`, `config.py`, `report.py`,
`meta/pooling.py`, `research/table_extractor.py`, `llm/engine.py`) sind
unverändert; ihre Hashes stehen im Inventar. v4 importiert sie höchstens,
ändert sie nicht.

## 3. Korrektur der Zellzerlegung: 167 statt 172

Die dokumentierte Analyse nennt 172 Zellen, die v2 richtig und v3 falsch habe.
Diese Zahl ist unter der Greedy-Zuordnung des Metrik-Ports **nicht exakt
reproduzierbar**. Die vier Kategorien der alten Tabelle summieren sich auf 464
Goldzellen, ergeben aber nur 194 v3-Treffer statt der gemessenen 199:

```
182 beide richtig + 12 nur v3 + 98 beide falsch + 172 nur v2 = 464
182 + 12 = 194  ≠  199 (v3-TP)
```

Die reproduzierte Zerlegung (Greedy in Goldreihenfolge, Toleranz 1e-6, wie
`evaluation.bilanz`):

| Kategorie | Zellen |
|---|---:|
| beide richtig | 187 |
| nur v3 richtig | 12 |
| **nur v2 richtig (verloren)** | **167** |
| beide falsch | 98 |
| Summe | **464** |
| v3-TP (beide + nur v3) | **199** |

Damit ist die Verlustmenge 167, nicht 172. Die Differenz von 5 sitzt im Posten
„falscher Wert“ (33 statt 38). Die sechs geprüften Einzelklassen stimmen
dagegen exakt: 31 / 17 / 4 / 4 / 3 / 2, und die 73 „keine Zelle“ ebenfalls.
Fünf Zellen der alten Ad-hoc-Zuordnung waren doppelt oder gar nicht zugeordnet;
ein reproduzierbares Skript gab es dafür nicht. Für v4 gilt die Zahl **167**.

## 4. Fehlerursachenmatrix (Einzelfälle, nicht Aggregate)

167 verlorene Zellen auf **68 Records**. Jede Zeile ist aus
`zellmatrix.json` nachzählbar; „Quelle“ ist der Extraktionspfad des
Kandidaten, der die Zelle hätte tragen müssen.

| Ursache | n | Stufe | Quelle | Modellwert richtig | Wert in Tabellenzelle | Armhinweis | dokumentiert |
|---|---:|---|---|---:|---:|---:|---:|
| kein Kandidat, Wert steht im Dokument | 55 | 3 Kandidatengenerierung | keine | 0 | 14 | 9 | Teil der 73 |
| Konflikt/Mehrdeutigkeit aus Tabellen | 14 | 6 Konfliktauflösung | Tabelle | 0 | 3 | 1 | Teil der 73 |
| kein Kandidat, Wert nicht gefunden | 4 | 2 Retrieval | keine | 0 | 0 | 0 | Teil der 73 |
| falscher Wert ausgegeben | 33 | 7 Ausgabe | Modell | 0 | 17 | 13 | 38 |
| Wert nicht wörtlich in der Belegstelle | 31 | 5 Evidenz | Modell | **29** | 0 | 1 | 31 |
| Spaltenkopf gehört zum anderen Arm | 17 | 4 Semantik (Arm) | Modell | **17** | 7 | 3 | 17 |
| Zeile nennt anderen Endpunkt | 4 | 4 Semantik (Endpunkt) | Tabelle | 0 | 4 | 2 | 4 |
| Zeile beschreibt Baseline-Eigenschaft | 4 | 4 Semantik (Endpunkt) | Tabelle | 0 | 0 | 0 | 4 |
| Gruppengröße widerspricht der Prosa | 3 | 4 Semantik (Armplatz) | Tabelle | 0 | 0 | 0 | 3 |
| Prozentwert statt Mittelwert | 2 | 4 Semantik (Statistik) | Modell | 0 | 2 | 0 | 2 |
| **Summe** | **167** | | | | | | 172 |

Stufenverteilung: Kandidatengenerierung 55, Evidenz 31, Ausgabewert 33,
Konfliktauflösung 14, Semantik 30 (Arm 17, Endpunkt 8, Armplatz 3, Statistik 2),
Retrieval 4.

### 4.1 Die 73 „keine Zelle“ zerfallen in drei verschiedene Fehler

- **55 ohne jeden Kandidaten, obwohl der Wert im Dokument steht.** Kein
  Modellkandidat, kein Tabellenkandidat. Bei 14 steht die Zahl zusätzlich in
  einer Tabellenzelle, bei 41 nur im Fließtext/Section-Text. Das ist der
  größte Einzelposten und **kein** Filterproblem: Der Wert wird nie zum
  Kandidaten. v3 hat für diese Felder keinen Prosa-Extraktionspfad.
- **14 Konflikte aus Tabellenkandidaten.** Mehrere Tabellenwerte für denselben
  Schlüssel, keiner verifiziert; v3 gibt `AMBIGUOUS`/`CONFLICTING_EVIDENCE`
  aus und schweigt. Genau der Fall, den §5.4 mit typisierten Hypothesen
  auflösen soll.
- **4 Null-Ereignisse** (`yun2024:93/94`, `intervention_events` und
  `comparator_events` = 0). Die Null steht nicht als Zahlzeichen im Text
  („no events“/„none“). Das ist eine Null-/Negations-Semantik-Lücke, keine
  Retrieval-Schwäche im engeren Sinn.

### 4.2 Die 31 Evidenzfälle sind reparierbar, aber nicht trivial

29 der 31 tragen einen **Modellkandidaten mit dem richtigen Wert**, der an
einer Belegstelle scheitert, die den Wert nicht wörtlich enthält. Beispiel:

```
yun2024:194  intervention_group_size = 169
  Modellkandidat 145, Beleg PMC5360580_table_06_header
  -> wert_nicht_woertlich_in_der_quelle  -> REJECTED
```

Der Wert 169 steht im Dokument (Treffer in `PMC5360580_section_tabellen_073`
und im Tabellenkopf), die Belegstelle zeigt aber auf 145. Eine Reparatur, die
nur „irgendwo im Dokument“ sucht, wäre falsch: §5.2 verlangt, Endpunkt, Arm,
Zeitpunkt, Population, Statistik und Einheit mitzuprüfen. Keiner der 31 Fälle
hat eine alternative **Tabellenzelle** mit dem Goldwert; die Reparatur muss
also Prosa und Tabellenkopf-Kontext lesen.

### 4.3 Die 17 Armfälle sind ein Parserproblem, kein Prüfproblem

Alle 17 haben einen Modellkandidaten mit dem richtigen Wert; verworfen wurden
sie, weil der Spaltenkopf den anderen Arm nennt (`spaltenkopf_gehoert_zu_*`).
Bei 7 steht der Wert zusätzlich in einer Tabellenzelle. Der Fehler sitzt in
der Kopfzeilen-Rekonstruktion (zusammengefasste/mehrstufige Köpfe), nicht in
der Armplatzprüfung.

### 4.4 Die 33 falschen Werte sind Modellfehler

Alle 33 stammen aus Modellkandidaten, keiner hat den Goldwert als Kandidat.
Das Modell liest die Zahl der falschen Zeile oder des falschen Zeitpunkts.
Das ist mit Regeln nicht reparierbar; es braucht Kandidatenbindung an die
Originalzelle (Wert muss in der genannten Zelle stehen) plus einen zweiten
Kandidatenpfad, der die Zeile über den Endpunkt findet.

## 5. Reparaturpotenzial (Obergrenzen, keine Versprechen)

| Befund | Zellen |
|---|---:|
| Goldwert steht irgendwo im Dokument | 163 von 167 |
| Goldwert steht in einer Tabellenzelle | 47 |
| Armhinweis in Kopf/Zeile der Fundstelle | 29 |
| keine Fundstelle im Index | 4 (die Null-Ereignisse) |

Die 163 sind eine **Obergrenze der Verfügbarkeit**, kein Beweis der richtigen
Stelle: geprüft wird, ob die Zahl im Text vorkommt. Ein bloßes Vorkommen ist
nach §5.2 kein Beleg. Die 47 Tabellenzellen sind die belastbarste Teilmenge
für eine aktive Reparatur, weil dort Struktur (Kopf, Zeile) mitgeprüft werden
kann.

## 6. Konzentration

Die Verluste sind nicht gleichmäßig verteilt: 68 Records tragen 167 Zellen,
acht Records je 6 Zellen (`yun2024:239`, `243`, `550`–`555`). Die Familie
`yun2024:550`–`555` ist `PMC3648394` — dieselbe zusammengefasste
Baseline-Tabelle, deren Heuristikfehler am 22.11. bewusst nicht behoben wurde.
Ein Parserfix dort wirkt also mehrfach, nicht einmal.

## 7. Was das für v4 bedeutet

| Befund | Konsequenz für die Architektur |
|---|---|
| 55 Zellen ohne Kandidat bei vorhandenem Wert | eigener **Prosa-Kanal** und recall-first Kandidatengenerierung (§4.2/§4.3) |
| 14 Tabellenzellen ohne Kandidat | Tabellenpfad deckt nicht alle Zellen ab; Kandidatengenerierung von der Verifikation trennen |
| 14 Konflikte | typisierte Hypothesen statt Schweigen; Konfliktauflösung mit belegter Ursache |
| 31 Belegstellen ohne Wert | **aktive Evidenz-Reparatur** vor `REJECTED` (§5.2) |
| 17 Armfälle | hierarchische Kopfzeilen und Zeilenkontext im Dokumentmodell (§4.1) |
| 33 Modellwertfehler | Wert an Originalzelle binden, nicht an Modellbehauptung |
| 4 Null-Ereignisse | Null-/Negationssemantik eigener Fall, nicht „kein Kandidat“ |

## 8. Risiken und Grenzen

- **Holdout ist verbraucht.** Die Diagnose erklärt Verluste, liefert aber
  keine unabhängige Zahl. v4 darf daraus keine Targets ableiten.
- **Kein Netzlauf.** Alles basiert auf gespeicherten Antworten eines
  Modells (GLM 5.3, `low`); ein anderes Modell kann andere Fehler haben.
- **Greedy-Zuordnung.** Die 167 gelten unter der Metrikregel des Ports
  (Goldreihenfolge, erster passender Treffer, Toleranz 1e-6). Eine
  mengenbasierte Zuordnung kann um wenige Zellen abweichen; die Regel ist
  dokumentiert und reproduzierbar.
- **„Wert im Dokument“ ist eine Obergrenze.** Section-Einheiten enthalten
  teils Tabellentext; ein Treffer dort beweist keine lesbare Stelle.
- **Supplemente fehlen als Dokumente.** 213 der 699 Records erwähnen
  Supplemente, im Korpus liegen aber nur 120 Hauptdokumente. Kanal E ist für
  diesen Korpus `not_available` und wird nicht simuliert.
- **Neuer Korpus nötig.** Die Zielwerte (§1 des Auftrags) verlangen einen
  neuen, unabhängigen Evaluationskorpus; Holdout und Validation sind
  verbraucht. Beschaffung ist ein eigener, freigabepflichtiger Schritt.

## 9. Abnahmekriterien Phase 0

| Kriterium | Beleg | Status |
|---|---|---|
| Ursachenmatrix mit belegten Fällen | §4, `zellmatrix.json` (167 Fälle einzeln) | erfüllt |
| Reproduktion der Ausgangsmessung | §1: 199/101/265 exakt | erfüllt |
| Bestands-Hashes unverändert | `inventar.json`, §2 | erfüllt |
| Architekturentscheidung | `SPEZIFIKATION.md` §1–2 | erfüllt |
| Risiken benannt | §8 | erfüllt |
| Keine Gold-/Regeländerung | nur Lesezugriff, Skripte ohne Schreibpfad in Produktion | erfüllt |

## 10. Empfehlung

Phase 1 (Dokument- und Quellenmodell) beginnen, aber den Umfang eng halten:
stabile Source-IDs, hierarchische Kopfzeilen, Tabellenfortsetzungen, Fußnoten —
und Tests, die genau die 17 Armfälle und die 14 Tabellenzellen-Fälle als
Fixtures nachbilden. Der größte Hebel liegt danach in Phase 3 (Prosa-Kanal):
55 der 167 Verluste haben heute überhaupt keinen Kandidaten.
