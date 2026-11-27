# Experiment 20 — kontrollierte Kandidatenselektion

Datum: 2026-11-27 · Strang: `v34_exp20` · Status: **NO-GO** (kein Schaden, aber Präzision zu niedrig)

## 1. Auftrag

Prüfen, ob ein Modell aus den in E19 vollständig qualifizierten Kandidaten zusätzliche
richtige Werte auswählen kann, ohne bestehende True Positives zu beschädigen. Reine
Auswahl, keine neue Extraktion, keine Änderung an Arm- oder Typzuordnung, kein Gold im
Prompt, Enthaltung als Standard.

## 2. Eine bewusste Abweichung vom Auftrag

Der Auftrag nennt die 33 goldhaltigen Zellen als Eingabe. Die Auswahl dieser 33 Zellen
setzt jedoch Gold voraus und wäre damit goldgesteuert; außerdem liegt genau in den 19
anderen qualifizierten Zellen das Risiko, das E20 prüfen soll (Befüllen ohne Goldkandidat).

E20 läuft deshalb auf allen **52 Zellen mit mindestens einem qualifizierten Kandidaten**
(goldfreies Kriterium). Die Auswertung weist beide Gruppen getrennt aus. Die
Predictionsdateien sind identisch, weil alle 11 Auswahlen auf Zellen mit Goldziel fielen.

## 3. Eingabe

| Kennzahl | Wert |
| --- | --- |
| Zellen | 52 |
| Kandidatenwerte | 683 (Median 8, max 74) |
| Zellen mit Gold unter den Kandidaten | 33 |
| Zellen mit Goldziel, aber ohne Goldkandidat | 19 |
| Gold im Prompt | nein |

Jeder Kandidat trägt Tabelle, Zeile, Spalte, Spaltenpfad und Zelltext; je Zelle kommen
Outcome, Armnamen und die Zeitpunktregel des Records dazu (aus `context`/`timepoint`,
beides goldfrei). Qualifikationsbasis ist exakt E19: 0 Abweichungen in allen 52
Kandidatenmengen.

## 4. Ein Prompt-Defekt im ersten Lauf

Der erste Lauf (52 Zellen × 2) endete mit **52 von 52 Enthaltungen**. Ursache war nicht
das Modell, sondern der Prompt: ohne Outcome-Namen und Zeitpunktregel war nicht
entscheidbar, welcher von mehreren Messzeitpunkten gemeint ist. Der Prompt wurde um
`context.outcome`, Interventions-/Kontrollnamen und `timepoint.target` ergänzt
(„primärer Zeitpunkt des RCT, sonst der zuletzt berichtete“), dann wurden alle 104
Aufrufe mit identischem Material wiederholt. Der erste Lauf ist verworfen, nicht
umgedeutet; die verworfene Datei ist nicht archiviert, die Zahl steht in diesem Bericht.

Zusätzlich waren im ersten Lauf 8 Antworten durch `max_tokens=400` mitten im JSON
abgeschnitten. `max_tokens` steht jetzt auf 1500; nach dem Nachlauf sind 0 von 104
Antworten unvollständig oder fehlerhaft.

## 5. Lauf

| | Wert |
| --- | --- |
| Modell | `gwdg/glm-5.3` (`DEFAULT_MODEL`) |
| Temperatur | 0,0 |
| reasoning_effort | low |
| max_tokens | 1500 |
| Aufrufe | 104 (52 Zellen × Lauf A/B, unabhängige Anfragen) |
| Fehler | 0 |
| finish_reason | 96 × leer, 6 × `stop` (Feld wird erst seit dem Nachlauf geschrieben) |

Lauf A und Lauf B sehen identisches Material, teilen aber kein Ergebnis. Bei
unterschiedlicher Wahl wird nicht entschieden, sondern enthalten.

## 6. Ergebnis

| Kennzahl | Wert |
| --- | --- |
| Auswahlen | 11 |
| Enthaltungen | 32 |
| uneinig (A ≠ B) | 9 |
| ungültige Antworten | 0 |
| **Präzision der Auswahlen** | **3/11 = 27,3 %** |
| geschützte TP (nicht angefasst) | 3 |
| beschädigte TP | 0 |

Aufschlüsselung nach Ausgangslage:

| Gruppe | Auswahl | Enthaltung | uneinig |
| --- | --- | --- | --- |
| Gold unter den Kandidaten (33) | 8 (3 richtig, 5 falsch) | 18 | 7 |
| Gold nicht unter den Kandidaten (19) | 3 (alle falsch) | 14 | 2 |

Die drei richtigen Auswahlen liegen alle bei Standardabweichungen
(PMC4215531 SD 16,0; PMC5777419 SD 14,6 und 14,8). Alle acht falschen Auswahlen sind
Kontextfehler, keine Zahlenfehler: gewählt wurde ein anderer Messzeitpunkt, eine
Nachbarzeile oder eine Clusterzahl (320, 98) statt der Gruppengröße.

## 7. Gesamt-F1

| Stand | TP | FP | FN | F1 |
| --- | --- | --- | --- | --- |
| Baseline | 1127 | 273 | 344 | 0,7851 |
| Filter + Coverage (E17, Ausgangspunkt) | 1130 | 262 | 341 | 0,7894 |
| E20 angewandt | 1133 | 259 | 338 | **0,7915** |

Neu gewonnen: 3 TP. Neu erzeugt: 0 FP (die 8 falschen Auswahlen ersetzten bereits
falsche Werte und blieben FP). Differenz zur gefilterten Baseline: +0,0021; zur
ursprünglichen Baseline: +0,0064.

## 8. Bewertung der Entscheidungskriterien

| Kriterium | Ergebnis |
| --- | --- |
| zusätzliche TP ohne Schaden an bestehenden TP | erfüllt (+3, 0 beschädigt) |
| überzeugende Präzision der Auswahlen | **nicht erfüllt** (27,3 %) |
| Enthaltung funktioniert | ja: in den 19 Zellen ohne Goldkandidat nur 3 Auswahlen, alle falsch; 9 Uneinigkeiten wurden korrekt zu Enthaltung |
| Reproduzierbarkeit | Auswertung byte-identisch, alle Rohantworten archiviert |

**NO-GO.** Der Lauf zeigt, dass das Modell unsichere Fälle mehrheitlich erkennt
(32 Enthaltungen, 9 Uneinigkeiten), aber wenn es wählt, liegt es in 73 % der Fälle
falsch. Ein F1-Gewinn von 0,0021 rechtfertigt keine Übernahme in die Pipeline.

## 9. Reproduzierbarkeit und Hashes

| Datei | SHA-256 |
| --- | --- |
| `e20_auswahl.py` | `66397705766e8b51af815548969bbc8ad6dd2dfcb0fc8f51c3be50b353b6bcfc` |
| `e20_eingabe.jsonl` | `d3f3b80ddce37014b062c02d34ebf7186173de6288e7ab91f22e145d7a83d358` |
| `e20_prompts.json` | `beca176d4675747d17947e58715bcc8ead414612cdf22314f4dfcd66505fbad6` |
| `e20_antworten.jsonl` | `d363edacefdfce478db5a2b35dc2a1a051456f9ff901be59d3e4e73a44b91a03` |
| `predictions_e20_alle.jsonl` | `dd7429d77d7af8e4f4f7cd9436987c6366b36d16662174faab2a600168667221` |
| `e20_auswertung.json` | `91a796d31bbf8de74c929f2a09421832d681ae9a2e0b82838e4a203e653cc086` |

Eingabe-SHA (Zellliste, goldfrei): `1cb8ee9f3c77695ba9f52093fd7f6160c52f88c3d4f73fbbd0a5bffd31b57535`.
`predictions_e20_goldzellen.jsonl` ist byte-identisch zu `predictions_e20_alle.jsonl`
(alle Auswahlen fielen auf Zellen mit Goldziel).

Unverändert: E17-, E18-, E19-Artefakte, Baseline, Scorer, Gold.

## 10. Empfehlung für Experiment 21

E20 nicht wiederholen, sondern zwei Hebel getrennt prüfen:

1. **Zeitpunkt explizit machen.** Der häufigste Fehlergrund war der Messzeitpunkt. Wo
   `XmlTabelle.kopfpfad` einen Zeitpunkt liefert, ihn in den Prompt aufnehmen; wo nicht,
   die Zelle als nicht entscheidbar markieren. Das ist eine Kontextverbesserung, keine
   Modelländerung.
2. **Konfidenzstufe vorab festlegen.** Nach den 11 Auswahlen zeigt sich post hoc, dass
   Zellen mit höchstens 8 Kandidaten 3 von 4 richtig trafen, Zellen mit mehr als 8
   Kandidaten 0 von 7. Diese Grenze ist eine Hypothese aus 11 Fällen, kein Ergebnis; sie
   muss in E21 vorab fixiert und auf denselben 52 Zellen geprüft werden.

Nicht empfohlen: mehr Zellen, mehr Kandidaten oder ein freieres Modell. Der Engpass ist
die Belegsituation der Zelle, nicht die Zahl der Kandidaten.
