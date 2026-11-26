# Architekturentscheidung nach dem Ankerlauf (26.11.2026)

Grundlage: P6-Nachtrag (Zellen) und Ankerlauf `v22p_07_anker.json`. Keine
weiteren Heuristiken, bis diese Entscheidung steht.

## Befund

| Kennzahl | Wert |
| --- | --- |
| SE-Anker | 20 |
| Zahl als Kandidat im XML | 20 / 20 |
| vollständig gebunden (Zahl + Arm + Outcome + Zeitpunkt) | **0 / 20** |
| falsch gebunden | 0 |
| mehrdeutig | 20 |
| Kandidaten je Prüfwert | 6 bis 42 |
| Ankerdokumente | **2** (PMC4319071: 11, PMC5380326: 9) |
| gebundene Zuordnungen / eindeutige Zellen | 32 / **17** |

Alle 20 Prüfwerte stehen im XML. Keiner wird gebunden, keiner falsch gebunden.
Die Bindung scheitert vollständig an der Mehrdeutigkeit.

## Entscheidungsgrenzen (vereinbart, nicht statistisch validiert)

| vollständige Anker | Folge |
| --- | --- |
| 0–2 | regelbasierte Zuordnung in dieser Form nicht ausreichend, keine weiteren kleinen Heuristiken |
| 3–9 | Ansatzpunkt vorhanden, Fehlerursachen gezielt untersuchen |
| 10–20 | größerer unabhängiger Validierungslauf |

**Ist-Wert: 0.** Damit greift Zeile 1.

## Einschränkung, die zur Entscheidung gehört

Die 20 Anker sind **keine 20 unabhängigen Fälle**: sie stammen aus zwei
Dokumenten, also aus zwei Tabellenlayouts. Das 0/20 ist ein belastbarer Befund
über diese zwei Layouts und ein schwacher Befund über die Architektur insgesamt.
Es rechtfertigt, den Ausbau der Regelarchitektur zu stoppen; es rechtfertigt
nicht die Aussage, die Architektur könne generell keine Tabellen binden.

## Entscheidung

1. **Die regelbasierte Zuordnung (P2) wird nicht weiter ausgebaut.** Keine
   neuen Muster, keine weiteren Schwellen, keine P7/P8/P9-Heuristik.
2. **P2, P3, P5, P6 bleiben eingefroren** als Stand mit 29/32 Bindungen und
   17 Zellen. Sie sind der Referenzpunkt für jeden neuen Ansatz, nicht mehr das
   Arbeitsfeld.
3. **Die 32 Bindungen gelten nicht als Extraktionserfolg.** Sie sind
   strukturell geprüft, inhaltlich ungeprüft; keine berührt eine Ankerzelle.
4. **Der nächste Schritt ist eine Architekturentscheidung, keine Implementierung.**

## Optionen (nach Aufwand und Aussagekraft)

**A – Hybrid: Struktur deterministisch, Semantik durch ein Sprachmodell.**
Die Tabellenstruktur (Zeilen, Spalten, Zellrollen, Zahlenextraktion) bleibt
deterministisch und unverändert. Das Modell bekommt nur die Frage, welche Zeile
zu welchem Arm, welchem Outcome und welchem Zeitpunkt gehört, und liefert eine
Zuordnung mit Fundstelle, die deterministisch gegen die Zelle geprüft wird.
Kosten: Modellaufrufe je Tabelle, Freigabe nötig (Netz/Modell), Reproduzierbarkeit
nur mit Antwort-Cache. Aussagekraft: beantwortet direkt, ob die zwei Layouts
semantisch auflösbar sind. Risiko: Modell kann plausibel falsch zuordnen –
deshalb Zelle und Zahl deterministisch gegenprüfen, nie den Modelltext als Wert
übernehmen.

**B – Layoutspezifische Adapter für die zwei Ankerdokumente.**
Handgebaute Regeln für genau diese Tabellen. Kosten: gering. Aussagekraft:
zeigt, dass die Information im XML vorhanden ist – was bereits bekannt ist
(20/20 Kandidaten). Risiko: Overfitting an 20 bekannte Anker, kein
Generalisierungsnachweis. Als Lösung nicht empfohlen; als Machbarkeitsbeweis
nur, wenn A nicht freigegeben wird.

**C – Prüfmenge verbreitern.**
Unabhängige Anker aus weiteren Dokumenten, damit die Entscheidungsgrenze
überhaupt trägt. Kosten: manuelle Referenzarbeit, kein Netz. Aussagekraft:
macht künftige Entscheidungen belastbar. Risiko: kein Extraktionsfortschritt,
nur eine bessere Messlatte.

## Empfehlung

**A als Pilot an genau diesen zwei Dokumenten; C nur, wenn A scheitert.** Begründung: A ist der einzige
Ansatz, der die eigentliche offene Frage beantwortet – ob die semantische
Zuordnung mit einem anderen Verfahren lösbar ist. C verbessert die Messlatte,
aber nicht die Extraktion, und 0/20 bei zwei Layouts ist bereits eindeutig genug
für „so nicht weiter". B würde nur die bekannten 20 Fälle treffen.

Ist-Wert für die Entscheidung: 0 von 20 vollständig, 20 von 20 mehrdeutig,
0 falsch gebunden. Zahlen aus `v22p_07_anker.json` und `v22p_06b_zellen.json`.

Was für A gebraucht wird: eine Freigabe für Modellaufrufe auf den Tabellen der
zwei Dokumente (PMC4319071, PMC5380326), ein Antwort-Cache für
Reproduzierbarkeit und die Regel, dass jeder Modellvorschlag deterministisch
gegen Zelle und Zahl geprüft wird. Ohne diese Freigabe bleibt das Projekt an
diesem Punkt stehen – weitere Regelarbeit würde nur die bekannten 20 Fälle
umschreiben.
