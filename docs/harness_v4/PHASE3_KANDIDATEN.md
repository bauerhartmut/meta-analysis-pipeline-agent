# Phase 3 — Recall-first Kandidatengenerierung (v4)

Stand: 23.11.2026 · Auftrag §4.3 und §11 Phase 3 · Abnahme: vier funktional
verschiedene Pfade, pfadweise Ablation, Candidate Recall, keine stillen
Verluste.

Gemessen auf dem **Dev-Split** (379 Records, 67 Dokumente, 1 471 numerische
Goldzellen). Kein Modellaufruf, kein Netzzugriff; Holdout und Validation
unberührt. Laufzeit: **11,2 s**.

## 1. Die vier Pfade

| Pfad | Aufgabe | Eingabe | Ausgabe | Metrik |
|---|---|---|---|---|
| `table` | jede numerische Zelle strukturell aufzählen | Dokumentmodell | Kandidat je Zahl, mit Kopfpfad, Zeilenschild, Fussnoten | Wert-, Arten-, Key-Recall |
| `prose` | Zahlen aus Prosa, satzweise typisiert | Prosa ohne Tabellenblock | Kandidat je Zahl mit Satz und Groessenart | dito |
| `endpoint` | je Zielfeld passende Spalten **vollständig** | Feld, Arm, Groessenart | alle Zellen der Spalte, kein Top-k | dito |
| `audit` | nicht abgedeckte numerische Stellen benennen | Dokument plus Kandidaten | Zählung und Beispielliste | Zell-/Prosa-Abdeckung |

Sie sind keine vier Namen für denselben Lauf: Der Tabellenpfad liest Zellen
einzeln, der Endpunktpfad geht vom Ziel aus und liefert ganze Spalten, der
Prosapfad arbeitet auf Sätzen ohne Tabellenblock. Die Vereinigung deckt 477
Goldzellen, die **genau ein** Pfad erreicht — die Pfade sind also nicht
redundant.

Mehrdeutigkeit bleibt erhalten: Ein Kandidat trägt null bis mehrere
`SemanticHypothesis` (Feld, Arm, Zeitpunkt, Groessenart) und bleibt
`unresolved` oder `ambiguous`. Entscheidungen trifft erst Phase 4.

## 2. Ergebnis (Dev 379)

| Umfang | Wert-Recall | Arten-Recall | Key-Recall |
|---|---:|---:|---:|
| **Vereinigung** | **0,8926** (1 313/1 471) | **0,4487** (660) | **0,3712** (546) |
| `table` allein | 0,6605 (646/978) | 0,2035 | 0,1043 |
| `prose` allein | 0,6608 (972/1 471) | 0,3379 | 0,2767 |
| `endpoint` allein | 0,4039 (328/812) | 0,1589 | 0,1539 |

- **Wert-Recall**: irgendein Kandidat trägt den Goldwert.
- **Arten-Recall**: zusätzlich passt die Groessenart (Arm noch offen).
- **Key-Recall**: zusätzlich Feld und Arm — die Bindungsarbeit der Phase 4.

Volumen und Vereinigung:

| Groesse | Wert |
|---|---:|
| Kandidaten gesamt | 205 638 |
| exakte Dubletten zusammengeführt | 39 543 |
| Stellen mit mehreren Kandidaten | 49 916 |
| numerische Zellen mit Kandidat | 44 355 / 44 355 |
| numerische Prosaabschnitte mit Kandidat | 5 659 / 5 702 (99,25 %) |
| Feld-Slots mit Hypothese | 1 976 / 3 032 (65,2 %) |

## 3. Was die Zahlen bedeuten

1. **Der Wert-Recall liegt über dem Retrieval** (0,8926 gegen 0,8715). Der
   Grund ist belegt: Zellen wie `68.3 (23.4)` enthalten zwei Zahlen; das
   Retrieval fand nur die erste, der Kandidatenpfad liest beide mit ihrer
   Rolle (Mittelwert, Streuung). Genau dafür ist die Phase da.
2. **158 Goldwerte bleiben ohne Kandidaten** (10,7 %). Sie stehen auch in
   keinem Kanal als Zahl — Null-Ereignisse, Abbildungen, Formatierung. Das ist
   kein Generatorfehler, sondern eine Grenze des Korpus.
3. **Arten-Recall 0,449 und Key-Recall 0,371** sind die offene Stelle. Der
   Grund ist messbar: In Prosa steht die Zahl oft ohne Arm und ohne
   Groessenwort im selben Satz („the analysis at 6 months disclosed …“). Der
   Kandidat ist da, die Bindung fehlt. Das ist Phase 4, nicht Phase 3.
4. **Die Pfade ergänzen sich.** 477 Goldzellen erreicht genau ein Pfad; die
   Vereinigung ist deutlich stärker als jeder Pfad allein (0,893 gegen 0,661).
5. **Dubletten werden zusammengeführt, Widersprüche nicht.** 39 543 exakte
   Dubletten (gleiche Stelle, gleicher Wert, gleiche Hypothesen) behalten beide
   Pfade in `generation_paths`. Gleiche Stelle mit anderem Wert oder anderer
   Hypothese bleibt getrennt; doppelte IDs brechen ab (`DuplicateCandidateId`).

## 4. Grenzen

- **Heuristiken, kein Modell.** Groessenart und Arm entstehen aus Kopfzeilen,
  Satzmustern und einem kleinen Lexikon. Falsche Hypothesen sind möglich und
  beabsichtigt: erinnern statt entscheiden.
- **SD impliziert Mittelwert.** Bei zusammengezogenen Köpfen (`% (SD)`) wird
  zusätzlich `mean` vorgeschlagen. Das erhöht den Recall und die Last der
  Phase 4.
- **Nur Markdown-Tabellen.** JATS-Pfad und Supplemente bleiben ungetestet.
- **Jahreszahlen werden verworfen**, andere Zahlen ohne Groessenart bleiben als
  Kandidat ohne Hypothese.
- **Nur Dev.** Holdout und Validation bleiben unangetastet; die Zahlen sind
  Entwicklungsdiagnose.

## 5. Abnahmekriterien Phase 3

| Kriterium | Beleg | Status |
|---|---|---|
| Vier funktional verschiedene Pfade | §1, Komplementarität 477 | erfüllt |
| Pfadweise Ablation | §2, `candidates.md` | erfüllt |
| Candidate Recall | §2, dreistufig getrennt | erfüllt |
| Keine stillen Verluste | Merge-Regeln, `assert_unique_candidate_ids`, Test | erfüllt |
| Reproduzierbare Artefakte | CLI `candidates`, 11,2 s, `candidates.json`/`.md` | erfüllt |
| Tests | 158 grün (7 neu) | erfüllt |

## 6. Empfehlung

Phase 4 (Evidenzbindung) beginnen. Die Kandidaten sind breit genug (Wert 0,893);
die Arbeit liegt jetzt in der Zuordnung: Arm, Zeitpunkt, Endpunkt und
Population aus dem Dokumentkontext binden, Widersprüche markieren, mehrere
Hypothesen gegeneinander prüfen. Erwartung: Key-Recall steigt von 0,371 auf
das Niveau des Arten-Recalls (0,449) und darüber, sobald der Arm aus
Tabellenkopf, Abschnitt und Studienkontext statt nur aus dem Satz kommt.

Erst danach lohnt ein neuer Korpus für die Zielwerte; die 158 nicht
digitalisierten Werte werden auch dort bleiben.
