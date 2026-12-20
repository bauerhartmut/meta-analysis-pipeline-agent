# Abschlussbericht: Regelwerk im Schattenbetrieb und getrennte Kopie v2

Stand: 2026-12-20. Es wurde **keine Meta-Analyse gerechnet**. Ein neues
gepooltes r gibt es nicht. Der Originallauf `20261219_231601` ist unverändert
(293 Dateien, Prüfsummen gleich).

Gelesen und beurteilt hat die Texte eine KI. "Handurteil" in den
Dateinamen heißt: aus dem Text gelesen statt per Regel bestimmt. Es ist **keine
menschliche Prüfung** und ersetzt keine zwei unabhängigen Prüfer.

## 1. Was die Regeln gefunden haben

Version 0.2, alle 109 Volltexte, 777 Audit-Einträge
(`lauf_v02/audit.jsonl`: Zeit, Regelversion, Code-Prüfsumme, Urteil, Grund,
Stelle). Der Code dazu steht in Commit `e50d474`.

| Urteil | Studien |
|---|---|
| Ausschluss | 39 |
| unsicher, ein Mensch muss entscheiden | 40 |
| keine passende Korrelation | 18 |
| klarer Kandidat, Pearson | 10 |
| klarer Kandidat, Spearman | 2 |

Beanstandungen je Regel (eine Studie kann mehrere haben):

| Regel | Beanstandungen |
|---|---|
| Status | 3: ein Rückzug (S03), zwei Korrekturen |
| Population | 49: 38 falsche Population oder Übersichtsarbeit, 11 unklar |
| Korrelation nicht eindeutig | 40 |
| Korrelationsart unklar | 24 |
| Fallzahl unklar | 17 |
| Skalenrichtung unklar | 20 |
| Tabelle nennt nur "Nutzung" | 1 |
| Mittelwert außerhalb der Skala | 8 Meldungen, davon 1 echt (S11) und 7 Fehlalarme |
| Überschneidung | 1 Paar |

Expressions of Concern: keine. Quelle für den Status: Artikelkopf und PubMed,
abgefragt am 2026-12-20, alle 109 gefunden (`status_pubmed.json`).

## 2. Wie gut die Regeln sind

| Datensatz | Version | richtig | zurückhaltend | übersehen | falsch |
|---|---|---|---|---|---|
| Prüfsatz, 20 Studien, vorab festgelegt | 0.1 | 16 | 1 | 3 | 0 |
| übrige 59 Studien | 0.1 | 46 | 5 | 7 | 1 |
| Prüfsatz | 0.2 | 15 | 5 | 0 | 0 |
| übrige 59 Studien | 0.2 | 46 | 13 | 0 | 0 |

- **Nur die erste Zeile ist ein unabhängiger Test.** Danach habe ich die
  Regeln geändert; der Prüfsatz ist damit verbraucht. Die Zeilen zu 0.2 zeigen
  nur, dass die Regeln zu bereits gelesenen Texten passen.
- **Version 0.2 entstand in zwei Schritten.** Der erste war vorab beschrieben
  (`05_aenderung_v02.md`). Den zweiten, eine breitere Suche nach Hinweisen,
  habe ich erst ergänzt, nachdem ich das erste Ergebnis gesehen hatte.
- Version 0.1 hat insgesamt 10 Studien mit Korrelation stumm verworfen und
  einen geschätzten Wert (PMC12373386) als klar angenommen.
- Version 0.2 fragt stattdessen nach. Der Preis sind mehr Rückfragen: 40 statt 19.
- Auf den 30 Audit-Studien weicht 0.2 viermal ab, jedes Mal zu `unsicher`
  (S07, S15, S18, S20).
- **Die Regeln allein finden zu wenig.** Von 12 neuen geeigneten Studien hat
  Version 0.2 nur 3 selbst als klar erkannt. Bei den anderen 9 hat sie nur
  nachgefragt; erst das Lesen hat sie bestätigt.
- Die Regel für Überschneidungen meldet nur Studien mit eigenem Wert. Das Paar
  PMC10690946 und PMC13008961 fand erst die Nachprüfung.

Die Tabelle oben vergleicht Urteile. Getrennt davon habe ich jeden notierten
r-Wert verglichen, auch bei `unsicher` und `ausschluss` (`werte_vergleich.py`).
Bei 35 Studien liegt beides vor:

| Notierter Wert | Studien |
|---|---|
| gleich | 31, davon 12 klare Kandidaten |
| richtiger Wert, dazu fremde Werte | 3: PMC10599697, PMC12513410, PMC13183832, alle `unsicher` |
| falscher Wert | 1: PMC10914330, 0,362 gehört zur Internetsucht, richtig ist 0,291; Ausschluss |

Bei 11 weiteren Studien fehlt der Regel ein Wert, den die Lesung hat. Bei 10
notiert die Regel Werte, zu denen es keinen einzelnen Lesewert gibt. **Werte
aus unsicheren oder ausgeschlossenen Fällen dürfen deshalb nicht ungeprüft
übernommen werden.** In der Kopie stehen die Werte aus der Lesung.

Die Regeln taugen also als Warnsystem, nicht als alleinige Entscheidung.

## 3. Neu als geeignet vorgeschlagen (12, KI-Lesung, nicht freigegeben)

| Studie | Art | r | n | Regel 0.2 |
|---|---|---|---|---|
| S13 PMC12450477 | Pearson | 0,248 | 391 | klar |
| PMC12012957 | Pearson | 0,39 | 1905 | klar |
| PMC10690946 | Pearson | 0,291 | 2948 | unsicher |
| PMC10900446 | Pearson | 0,243 | 138 | unsicher |
| PMC11390167 | Pearson | 0,272 | 142 | unsicher |
| PMC11583478 | Pearson | 0,286 | 443 | unsicher |
| PMC12220172 | Pearson | 0,18 | 346 | unsicher |
| PMC12431251 | Pearson | 0,157 | 407 | unsicher |
| PMC12624815 | Pearson | 0,172 | 314 | unsicher |
| PMC12900322 | Pearson | 0,259 | 2317 | unsicher |
| PMC13196963 | Pearson | 0,464 | 1842 | unsicher |
| S30 PMC8611562 | Spearman | 0,388 | 500 | klar |

S13 und S30 hatte der Originallauf gelesen, aber nicht gepoolt. Die anderen
zehn lagen im Ordner und wurden wegen der Grenze von 30 Studien nie gelesen.

## 4. Ausgeschlossen

- **S03 PMC13018123** (r = 0,235, n = 1276): zurückgezogen am 2026-09-08,
  Mitteilung PMC13595562.
- 68 weitere Volltexte sind nicht geeignet (falsche Population, kein
  passender Wert, Übersichtsarbeit). Keiner davon war im Pool.

## 5. Korrigierte Effektgrößen

- **Kein r-Wert der 12 alten Studien ändert sich.**
- **S11 PMC12003382:** n = 527 statt 719. Beleg im Text: "a total of 527 valid
  questionnaires were collected". Offen bleibt, dass die gedruckten Mittelwerte
  außerhalb der Skalen liegen; vermutlich sind zwei Zeilen vertauscht.
- S05 und S15 sind Spearman und werden getrennt geführt.

## 6. Ungeklärte Fälle (18)

| Studie | Wert | Was fehlt |
|---|---|---|
| S23 PMC11280214, bisher im Pool | 0,287, n 4670 | Korrelationsart nicht genannt |
| S27 PMC10624267 | 0,355, n 5075 | Korrelationsart nicht genannt |
| S14 PMC12513410 | 0,126 oder 0,023, n 89 | Zusammenfassung und Text widersprechen sich |
| PMC13635312 und PMC13183832 | 0,320, n 1130 | gleiche Daten in zwei Arbeiten, höchstens eine zählt; Art nicht genannt |
| PMC13295543 | 0,31, n 1124 | Korrelationsart nicht genannt |
| PMC10599697 | 0,45, n 160 | Korrelationsart nicht genannt |
| PMC9958870 | -0,278, n 587 | Art nicht genannt; hoher Wert = besserer Schlaf |
| PMC12341427 | -0,40, n 514 | Vorzeichen passt nicht zur Skala, Art nicht genannt |
| PMC12373386 | 0,60, n 321 | Wert heißt "estimated r" |
| PMC11446206 | 0,231 und 0,411 | zwei Wellen |
| PMC13833705 | T1 0,254, n 2253 | drei Wellen, nur Nutzer von Fitness-Apps |
| PMC13499313 | mehrere, n 6153 | drei Wellen, Schlafstörung statt Schlafqualität |
| PMC11995044 | 0,38, n 384 | Minderjährige ab 16 dabei |
| PMC11687160 | 0,462, n 213 | Skala: hoch = besser, trotzdem positives r; auch Absolventen |
| PMC12475987, PMC13412029 | -0,13 und -0,111 | Schlaf nur mit einer Einzelfrage, Spearman |
| PMC7794119 | rho 0,242 | Methode nicht genannt, n 1545 oder 1539 |

S27 wurde wie verlangt neu geprüft. Weil die Korrelationsart fehlt, ist die
Studie kein klarer Kandidat. S23 und S27 stammen laut Text von verschiedenen
Hochschulen; eine Überschneidung ist nicht zu sehen.

## 7. Original und neuer Datensatz

| | Original | Kopie v2 (alles noch ohne Freigabe) |
|---|---|---|
| Ausgewertete Volltexte | 30 von 109 | 109 von 109 |
| Studien im Pool oder vorgemerkt | 12, gemischt | 19 Pearson, 3 Spearman, getrennt |
| davon aus dem alten Pool | 12 | 8 Pearson, 2 Spearman |
| Zurückgezogene Studie enthalten | ja (S03) | nein |
| S11 | n = 719 | n = 527 |
| Ungeklärt | nicht ausgewiesen | 18, davon S23 aus dem alten Pool |
| Gepooltes Ergebnis | r = 0,364 | nicht berechnet |

Das alte Ergebnis enthält eine zurückgezogene Studie, mischt zwei
Korrelationsarten und beruht auf weniger als einem Drittel der Volltexte. Es
sollte nicht verwendet werden.

Die Kopie liegt lokal unter
`data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2`.
Sie hat eine eigene Datenbank, eigene Ergebnisdateien und eine eigene Historie,
deren Einträge sich nicht ändern oder löschen lassen. Alle 402 alten
Extraktionen und 16 alten Entscheidungen sind erhalten. Sie liegt außerhalb
von `laeufe/` und taucht im Studio weder als Projekt
noch als Lauf auf (geprüft).

## 8. Tests

- 15 Tests zum Regelwerk, darunter einer, der sicherstellt, dass kein anderes
  Modul es benutzt.
- Gesamte Testsuite: alle 8 Teile ohne Fehler, 2451 Tests bestanden
- Datenbank der Kopie: Integritätsprüfung ok. Original: Prüfsummen gleich.

## 9. Berichtigungen zum Audit

- S07: Die Korrelationsart ist laut Tabellenfuß Pearson, nicht "unklar". Die
  Studie bleibt wegen der gemischten Stichprobe draußen.
- S29: Tabelle 12 ist im XML vorhanden; das Audit nannte sie fehlend.
- S15: Die Korrektur (PMC12621403) betrifft nur einen Autorennamen.
- PMC13635312: Die Korrektur (PMC13678480) betrifft nur eine Beschriftung in
  Figure 2.

## 10. Was ein Mensch entscheiden muss

1. Die 22 vorgemerkten Werte (19 Pearson, 3 Spearman) am Text prüfen und freigeben.
2. Ungenannte Korrelationsart: ausschließen, Autoren anschreiben oder nur in
   einer Sensitivitätsanalyse verwenden? Das betrifft vor allem S23 und S27.
3. Mehrere Wellen: welche zählt?
4. Einzelfragen zum Schlaf und umgekehrte Skalen: zulassen und umpolen oder nicht?
5. PMC13635312 und PMC13183832: welche der beiden Arbeiten zählt?
6. S11 trotz unplausibler Mittelwerte behalten?
7. Minderjährige an Hochschulen (PMC11995044): zulassen?
8. Erst danach: neue Meta-Analyse ja oder nein.

Nicht abgedeckt: Datenbanken außer der bisherigen Suche, Volltexte außerhalb
von PMC, Bewertung des Verzerrungsrisikos und GRADE.
