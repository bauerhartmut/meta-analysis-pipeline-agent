# Warum v3 einen niedrigeren F1 hat als v2 und die Baseline

Analyse auf **identischen Records** (kein Netzlauf): v2- und Baseline-Vorhersagen
wurden auf genau die Records gefiltert, auf denen v3 gemessen wurde. Gold,
Matching und Toleranz sind unverändert.

## Kurzantwort

v3 verliert **nicht wegen der Prüfungen**, sondern weil es (a) ohne eindeutigen,
wörtlich belegten Kandidaten **keine Zelle ausgibt** (v2 schreibt immer eine)
und (b) viele seiner ausgegebenen Zellen **den falschen Wert** tragen.

Auf den 125 Holdout-Records: v3 gibt **300 bewertbare Zellen** aus, v2 **450**
(bei 464 Goldzellen). Der Recall-Unterschied ist damit strukturell, nicht nur
eine Folge einzelner Fehlprüfungen.

## 1. Vergleich auf denselben Records

| Records | System | TP | FP | FN | Precision | Recall | F1 | Conditional F1 |
|---|---|---:|---:|---:|---|---|---|---|
| Holdout 125 | Baseline (v1) | 309 | 61 | 155 | 0,8351 | 0,6659 | **0,7410** | 0,8132 |
| Holdout 125 | v2 (699-Nachzug) | 354 | 96 | 110 | 0,7867 | 0,7629 | **0,7746** | 0,7797 |
| Holdout 125 | **v3 (E)** | 199 | 101 | 265 | 0,6633 | 0,4289 | **0,5209** | 0,5606 |
| Dev 40 | Baseline (v1) | 62 | 24 | 70 | 0,7209 | 0,4697 | **0,5688** | 0,7168 |
| Dev 40 | v2 (699-Nachzug) | 75 | 33 | 57 | 0,6944 | 0,5682 | **0,6250** | 0,6522 |
| Dev 40 | **v3 (E)** | 55 | 3 | 77 | 0,9483 | 0,4167 | **0,5789** | 0,7432 |
| Validation 195 | Baseline (v1) | 527 | 101 | 311 | 0,8392 | 0,6289 | **0,7190** | 0,8046 |
| Validation 195 | v2 (699-Nachzug) | 587 | 154 | 251 | 0,7922 | 0,7005 | **0,7435** | 0,7511 |
| Validation 195 | **v3 (E)** | 238 | 145 | 600 | 0,6214 | 0,2840 | **0,3898** | 0,4862 |

Zwei Dinge fallen auf:

1. **Der Dev-Slice täuscht.** Dort ist die Baseline mit 0,5688 selbst schwach
   (über alle 699: 0,7389), und v3 liegt mit 0,5789 sogar knapp davor. Auf dem
   Holdout, wo Baseline und v2 normal liefern, bricht v3 ein. Die frühere
   Lesart „v3 ist auf Dev vergleichbar“ war ein Slice-Effekt.
2. **v3 hat die beste Precision auf Dev (0,9483) und die schlechteste auf dem
   Holdout (0,6633).** Das Problem ist also nicht eine generell zu scharfe
   Prüfung, sondern die Trefferquote der Zellen, die v3 überhaupt ausgibt.
3. **Auf dem unabhängigen Validation-Split wächst der Abstand** (einmalig
   gemessen, `data/harness_v3/model_eval_validation195_20261122/ERGEBNIS.md`):
   v3 0,3898 gegen v2 0,7435 und Baseline 0,7190. Baseline und v2 liegen dort
   nur ~0,02 unter ihren 699er-Werten, der Split ist also nicht generell
   schwerer — v3 bricht ein, weil das Modell in 35 von 195 Antworten **keine**
   Zelle liefert. Dieselbe Ursache wie unten, nur stärker.

## 2. Wohin die 464 Holdout-Goldzellen gehen

Vergleich Zelle für Zelle (Feld + Arm + Wert):

| Kategorie | Zellen |
|---|---:|
| v3 und v2 richtig | 182 |
| v3 richtig, v2 nicht | 12 |
| **v2 richtig, v3 falsch** | **172** |
| beide falsch | 98 |

Die 172 verlorenen Zellen aufgeschlüsselt:

| Grund in v3 | Zellen |
|---|---:|
| keine Zelle, obwohl Kandidaten existieren (mehrdeutig/offen) | 73 |
| Zelle mit falschem Wert | 38 |
| verworfen: Wert nicht wörtlich in der Belegstelle | 31 |
| verworfen: Spaltenkopf gehört zum anderen Arm | 17 |
| verworfen: Zeile nennt anderen Endpunkt | 4 |
| verworfen: Zeile beschreibt Baseline-Eigenschaft | 4 |
| verworfen: Gruppengröße widerspricht der Prosa | 3 |
| verworfen: Prozentwert statt Mittelwert | 2 |

Nur **13 der 172** gehen auf die inhaltlichen Prüfungen (Endpunkt, Baseline,
Armplatz, Prozent). Die großen Posten sind Abstinenz, Evidenzzwang und falsche
Werte.

## 3. Die vier Ursachen mit Belegen

### 3.1 Evidenzzwang bestraft fehlzitierte Belege (31 Zellen)

v3 verlangt, dass der Wert **wörtlich in der vom Modell genannten Zelle**
steht. Zitiert das Modell die Nachbarzelle, fällt eine richtige Zahl:

```
yun2024:193 intervention_group_size 145
  Beleg PMC5360580_table_01_cell_08_01 enthält 145 nicht
  -> "wert_nicht_woertlich_in_der_quelle" -> REJECTED
```

v2 hat keine Evidenzpflicht und behält die 145. Hier wäre eine
**Evidenz-Reparatur** richtig (Wert im Dokument suchen und die Belegstelle
ersetzen), nicht eine Verwerfung.

### 3.2 Abstinenz statt Ausgabe (73 Zellen)

Wo kein eindeutiger Kandidat übrig bleibt, gibt v3 **keine** Zelle aus; v2
schreibt trotzdem einen Wert. Über alle Goldzellen ohne v3-Zelle (180) haben
**117 ausschließlich Tabellenkandidaten** — die Heuristik liefert für das Feld
mehrere Werte aus mehreren Tabellen, das Ergebnis ist `AMBIGUOUS`, und v3
schweigt. Nur 63 hatten einen Modellkandidaten.

Das ist die Designentscheidung „lieber keine Zelle als eine unbelegte“. Sie
kostet Recall und ist der größte Einzelposten.

### 3.3 Zusammengefasste Kopfzeilen ordnen den Arm falsch zu (17 Zellen)

```
yun2024:131 comparator_group_size 326
  Beleg PMC4574984_table_01_cell_00_02
  -> "spaltenkopf_gehoert_zu_intervention" -> REJECTED
```

Dieselbe Tabelle liefert im gleichen Dokument die Interventionsgröße 326,
obwohl Gold dort 110 sagt (`yun2024:134`). Der Fehler sitzt im Parser
(zusammengefasste Kopfzeilen), nicht in der Prüfung: die Prüfung verwirft,
was der Parser falsch zugeordnet hat.

### 3.4 Falsche Werte im Modellpfad (38 verlorene Zellen, 81 der 101 FP)

Von den 90 falschen Zellen mit Goldschlüssel stammen 81 aus
**Modellkandidaten**, nur 4 aus der Tabelle (5 ohne Zuordnung); die übrigen 11
der 101 FP sind Zellen zu Feldern, für die Gold gar keine Zelle hat. Beispiele: Gruppengröße 326 statt 110, SD 1,13
statt 1,69, Mean 61,50 statt 61,94. Das Modell greift die Zeile des falschen
Zeitpunkts oder der falschen Tabelle; v3 hat keinen zweiten Versuch, während
v2 mit einer anderen Prompt-Form häufiger daneben- und manchmal richtig liegt.

## 4. Was nicht die Ursache ist

- **Gold und Matching:** unverändert; beide Systeme werden auf denselben 464
  Goldzellen bewertet.
- **Der Split:** identische Record-IDs, dokumentdisjunkt.
- **Die Prüfungen als Ganzes:** Endpunktprüfung ist auf Dev und Holdout
  **metrikneutral** (1 655 Verwürfe, 0 TP/FP-Änderung). Armplatz 0/0,
  Prozent −3 FP, Baseline **+2 TP / −3 FP**. Die Prüfungen erklären maximal
  10 der 172 verlorenen Zellen.
- **Ein anderes Modell:** v2 und v3 nutzen beide GLM 5.3 (`gwdg/glm-5.3`);
  unterschiedlich sind Prompt, Kandidatenpfad und Evidenzpflicht.

## 5. Rechnerische Einordnung

v3 gibt 300 von 464 Goldzellen bewertbar aus (64,7 %). Selbst wenn **alle**
richtig wären, läge der Recall bei 0,647 und F1 bei 0,786 — v2 (0,775) wäre
knapp geschlagen. Mit der tatsächlichen Precision von 0,663 bleibt es bei
0,521. Der Abstand ist also **beides**: zu wenige Zellen (Abstinenz,
Evidenzverwerfung) und zu viele falsche unter den ausgegebenen.

## 6. Hebel, nach erwartetem Nutzen

| Hebel | betroffene Zellen | Art | Aufwand |
|---|---:|---|---|
| Evidenz-Reparatur statt Verwerfung | 31 (v2-correct, verbatim) | Regel, kein Modell | klein, offline prüfbar |
| Parser: zusammengefasste Kopfzeilen | 17 | Parser | mittel, betrifft auch FPs |
| Tabellen-Mehrdeutigkeit auflösen (Modell bevorzugen, sonst abstinent) | bis 73 | Regel | mittel, FP-Risiko |
| Modell-Wertfehler (Zeile/Zeitpunkt) | 38 + 81 FP | Prompt/Retrieval | groß, nur mit Netzlauf messbar |

Alle Zahlen sind **Obergrenzen**: sie zeigen, wie viele der von v2 korrekt
beantworteten Zellen überhaupt im verlorenen Topf liegen, nicht wie viele ein
Fix tatsächlich zurückholt. Ein Fix, der nur die Evidenz repariert, kann
höchstens 31 Zellen zurückbringen (+0,067 Recall) — das ist eine Schätzung aus
der Zellmenge, keine Messung.

## 7. Grenzen

- Analyse auf dem **verbrauchten Holdout**; sie erklärt den Abstand, liefert
  aber keine unabhängige Zahl.
- Der Dev-Slice (40 Records, alle `yun2024`) ist nicht repräsentativ; die
  Baseline fällt dort selbst auf 0,5688.
- Kein neuer Modellaufruf, keine Regel geändert, kein Gold angefasst.
- v2 und v3 haben unterschiedliche Prompts; ein Teil des Abstands ist
  Prompt-Design und nicht mit derselben Antwort messbar.

Reproduktion ohne Netz: Holdout-Antworten durch `run_pipeline`, v2 und
Baseline per `merge_predictions` aus
`analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl` bzw.
`runs/glm_auswertung_20261117/predictions.jsonl`, beide auf die Holdout-IDs
gefiltert und mit `score_cells` gegen dasselbe Gold bewertet.

## 8. Empfehlung

Zuerst die **Evidenz-Reparatur** bauen (31 Zellen, reine Regel, offline auf den
vorhandenen Holdout-Antworten messbar, kein Netzaufruf), danach den
Kopfzeilen-Parser. Beides zusammen adressiert 48 der 172 verlorenen Zellen,
ohne das Modell anzufassen. Die Modell-Wertfehler (81 FP) sind der teuerste
Posten und brauchen einen neuen Prompt-Lauf — der sollte erst nach der
offenen Validierungsmessung kommen.
