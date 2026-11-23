# Phase 5 — Arm-Evidenz, Reparatur und E1/E2/E3 (v4)

Stand: 23.11.2026 · Auftrag §4.5/§5.2 und §11 Phase 5 · Abnahme:
E1/E2/E3-Tests, Reparaturprotokoll, Evidence Accuracy.

Gemessen auf dem **Dev-Split** (379 Records, 1 471 Goldzellen). Kein
Modellaufruf, kein Netzzugang; Holdout und Validation unberührt. Laufzeit:
**55,3 s**.

## 1. Was gebaut wurde

`harness_v4/evidence/` repariert die Arm-Evidenz und belegt sie:

| Weg | Stufe | Quelle | Evidenz |
|---|---|---|---|
| direkte Zelle | 1 | Wert und Struktur passen | **E1** |
| Armdefinition aus Fußnote | 3 | Fußnotentext | **E3** (Wertstelle + Fußnote) |
| Armdefinition aus Methode/Unterschrift | 5 | Abschnitt, Tabellenunterschrift | **E3** |
| satzinterne Paarung | 7 | Armname neben der Zahl im selben Satz | **E2** mit Endpunkt+Zeitpunkt, sonst **E3** |
| keine Evidenz | 8 | — | `unsupported`, kein Raten |

Jede Aktion ist eine `RepairAction` mit Stufe, Suchauftrag, Fund, Begründung,
`semantic_ok` und Source-IDs. Beim E3-Beleg stehen **beide** IDs im Verdikt:
die Wertstelle (Zelle/Satz) und die Definitionsstelle (Fußnote/Abschnitt/
Unterschrift).

Die Definitionssuche arbeitet **segmentweise**: Eine Fußnote mit beiden Armen
(„Group A: cooling; Group B: normothermia“) wird nicht verworfen, sondern in
Segmente geteilt; jedes Segment mit genau einem Arm liefert `group a →
intervention`. Die satzinterne Paarung nimmt den **nächstgelegenen** Armnamen
innerhalb von 120 Zeichen und nur dann, wenn kein zweiter Arm gleich nah steht.

## 2. Wirkung (Dev 379)

| Größe | Phase 4 | Phase 5 | Änderung |
|---|---:|---:|---:|
| **Key-Recall (entschieden)** | 0,1387 | **0,3046** (448/1 471) | **+0,166** |
| Precision (entschieden, werttreffend) | 0,3083 | **0,4037** (838/2 076) | +0,095 |
| Key-Recall inkl. mehrdeutig | 0,4997 | 0,4949 | −0,005 |
| entschieden | 62 651 | 67 979 | +5 328 |
| mehrdeutig | 43 466 | 38 473 | −4 993 |
| ungelöst | 99 521 | 99 186 | −335 |

Die 5 328 zusätzlichen Entscheidungen sind genau die Reparaturen: 1 414 über
Armdefinitionen (Stufe 5), 3 914 über satzinterne Paarung (Stufe 7).
Stufe 3 (Fußnote) feuerte im Korpus nicht — die vorhandenen Fußnoten definieren
keine Arme; der Weg ist über einen Fixture-Test abgedeckt.

Evidenzklassen der 67 979 akzeptierten Zuordnungen:

| Klasse | Anzahl |
|---|---:|
| E1 Zelle | 25 608 |
| E2 Satz | 1 122 |
| E3 zusammengesetzt | 41 249 |
| `verified` | 25 608 |
| `verified_with_context` | 42 371 |

Je Feld (Gold / entschieden / mehrdeutig):

| Feld | Gold | entschieden | mehrdeutig |
|---|---:|---:|---:|
| intervention_group_size | 364 | 193 | 101 |
| comparator_group_size | 364 | 184 | 84 |
| intervention_mean | 163 | 17 | 24 |
| comparator_mean | 164 | 12 | 21 |
| intervention_standard_deviation | 137 | 21 | 15 |
| comparator_standard_deviation | 137 | 17 | 22 |
| intervention_events | 71 | 0 | 5 |
| comparator_events | 71 | 4 | 8 |

## 3. Was die Zahlen bedeuten

1. **Die Armreparatur ist der Hebel, wie erwartet.** Key-Recall mehr als
   verdoppelt (0,139 → 0,305), Precision von 0,308 auf 0,404. Gruppengrößen
   profitieren am stärksten (82 → 193 bzw. 72 → 184), weil Armnamen und
   Gruppenzahlen häufig im selben Satz oder in der Unterschrift stehen.
2. **Die Mehrdeutigkeit sinkt nur leicht** (0,500 → 0,495). Reparatur
   entscheidet mehr, erreicht aber kaum neue Zellen: Die erreichbare Menge war
   schon vorher da. Das ist die erwartete Grenze eines regelbasierten Schritts.
3. **Mittelwerte bleiben schwach** (17 + 12 von 327). Sie stehen oft in Sätzen
   ohne Arm und ohne Gruppenname; die Paarung braucht einen Armnamen in
   Reichweite. Ereignisse bleiben bei 0 bzw. 4 — binäre Outcomes stehen im
   Korpus meist als Prozentwerte, nicht als Zähler.
4. **Reparaturerfolg 100 % ist keine Leistungszahl.** Jeder Versuch, der eine
   Definition oder einen Armnamen findet, hebt den Status auf `resolved`; die
   Quote misst also die Trefferquote der Suche, nicht die inhaltliche
   Richtigkeit. Die Precision ist der ehrliche Prüfstein — und sie ist eine
   untere Schranke, weil Zahlenkoinzidenzen im Nenner bleiben.
5. **Evidence Accuracy ist hier ein Proxy.** yun699 annotiert keinen Kontext;
   gemessen wird Feld und Wert unter den akzeptierten, werttreffenden
   Zuordnungen. Sie ist deshalb identisch mit der Precision und nicht
   unabhängig.

## 4. Grenzen und Risiken

- **Unterschrift kann überzeichnen.** Nennt eine Tabellenunterschrift nur
  einen Arm, werden alle Zellen der Tabelle diesem Arm zugeordnet, auch wenn
  die Tabelle beide Arme zeigt. Die Precision ist nicht gefallen, das Risiko
  bleibt und gehört in die Konfliktauflösung.
- **Satzpaarung ist naiv.** Sie nimmt Nähe, keine Grammatik; bei
  Aufzählungen mit vielen Zahlen kann der falsche Arm gewinnen.
- **Fußnoten im Korpus definieren keine Arme.** Stufe 3 ist implementiert und
  getestet, aber auf yun699 nicht wirksam.
- **„Gleiche Zahl an falscher Stelle“ ist noch kein Testfall.** Der
  Reparaturpfad schützt davor nur insoweit, als er Arm-Evidenz verlangt.
- **Nur Dev.** Holdout und Validation bleiben unangetastet.

## 5. Abnahmekriterien Phase 5

| Kriterium | Beleg | Status |
|---|---|---|
| E1 Zellbeleg | `test_e1_fuer_strukturell_belegte_tabellenzelle` | erfüllt |
| E3 Wert + Kontext aus Fußnote, beide IDs | `test_fussnote_liefert_arm_als_e3_mit_beiden_source_ids` | erfüllt |
| E3 aus Tabellenunterschrift | `test_tabellenunterschrift_liefert_arm_als_e3` | erfüllt |
| Arm aus Methoden | `test_methodenabschnitt_liefert_arm` | erfüllt |
| Satz mit zwei Armen gepaart | `test_satz_mit_zwei_armen_wird_satzintern_gepaart` | erfüllt |
| Kein Raten ohne Evidenz | `test_ohne_armevidenz_wird_nicht_geraten` | erfüllt |
| RepairAction-Protokoll | `evidence.json` → `repair_actions`, `repair_steps` | erfüllt |
| Key-Recall und Precision erneut gemessen | §2 | erfüllt |
| Tests | 176 grün (8 neu) | erfüllt |

## 6. Empfehlung

Weiter mit der **Konfliktauflösung** (Stufe 6), nicht mit neuen Reparaturwegen:

1. Widersprüche zwischen entschiedenen Zuordnungen desselben Feldes belegen
   und auflösen (Tabelle schlägt Prosa, Volltext schlägt Abstract, Zeitpunkt
   passt).
2. Das Unterschrift-Risiko dort absichern: eine Definition gilt nur für die
   Zellen, deren Kopf keinen eigenen Arm nennt.
3. Danach die Ereignisse gezielt prüfen — 0 von 71 entschieden ist kein
   Reparaturproblem, sondern ein Kandidaten-/Formatproblem (Prozent statt
   Zähler).

Das kostet keinen Netzlauf und keinen Modellaufruf. Ein neuer Korpus bleibt
Phase 6.
