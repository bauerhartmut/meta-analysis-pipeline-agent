# PAGR-02: Qualitaet der CT.gov/PMC-Verknuepfungen

Geprueft: 23 Verknuepfungen (alle Studien des Validierungsbenchmarks).
Jede Klasse ist an ein woertliches Zitat aus dem lokalen Volltext gebunden;
das Skript bricht ab, wenn ein Zitat nicht im Volltext steht.

| NCT | PMCID | Klasse | Publikationsart | NCT im Text | Goldzellen |
|---|---|---|---|---|---|
| NCT00139997 | PMC1971065 | A - identisch verifiziert | RCT-Bericht | ja | 6 |
| NCT01617434 | PMC5054929 | A - identisch verifiziert | RCT-Bericht | ja | 2 |
| NCT02145949 | PMC6145559 | A - identisch verifiziert | RCT-Bericht | ja | 6 |
| NCT02207946 | PMC7766785 | A - identisch verifiziert | RCT-Bericht | ja | 0 |
| NCT02384993 | PMC6971821 | A - identisch verifiziert | RCT-Bericht | ja | 0 |
| NCT02963935 | PMC7065111 | A - identisch verifiziert | RCT-Bericht | ja | 2 |
| NCT03028896 | PMC6555754 | A - identisch verifiziert | RCT-Bericht | ja | 4 |
| NCT03569202 | PMC7216857 | A - identisch verifiziert | RCT-Bericht | ja | 6 |
| NCT03646487 | PMC9966742 | A - identisch verifiziert | RCT-Bericht | ja | 6 |
| NCT03689374 | PMC9545869 | A - identisch verifiziert | RCT-Bericht | ja | 2 |
| NCT05708976 | PMC12553885 | A - identisch verifiziert | RCT-Bericht | ja | 0 |
| NCT05965713 | PMC13549587 | A - identisch verifiziert | RCT-Bericht | ja | 0 |
| NCT03047629 | PMC8288812 | B - inhaltlich verifiziert (NCT nicht gedruckt) | RCT-Bericht | nein | 0 |
| NCT04179149 | PMC9846621 | B - inhaltlich verifiziert (NCT nicht gedruckt) | RCT-Bericht | nein | 0 |
| NCT04817176 | PMC10223314 | B - inhaltlich verifiziert (NCT nicht gedruckt) | RCT-Bericht | nein | 4 |
| NCT00982228 | PMC3752969 | C - eingeschraenkt (Aggregat/Plattform/andere Registrierung) | Meta-Analyse | nein | 2 |
| NCT05367674 | PMC13292121 | C - eingeschraenkt (Aggregat/Plattform/andere Registrierung) | Nebenpublikation (Methodenarbeit) | ja | 0 |
| NCT05780424 | PMC8700279 | C - eingeschraenkt (Aggregat/Plattform/andere Registrierung) | Plattformstudie | nein | 4 |
| NCT06606587 | PMC8638438 | C - eingeschraenkt (Aggregat/Plattform/andere Registrierung) | RCT-Bericht (andere Registrierung) | nein | 0 |
| NCT03161314 | PMC2547889 | D - sachfremder Volltext | Praevalenzstudie | nein | 0 |
| NCT01532986 | PMC4681014 | E - Protokoll/Design ohne Ergebnisse | Studienprotokoll | ja | 0 |
| NCT01816061 | PMC4675019 | E - Protokoll/Design ohne Ergebnisse | Design-/Rekrutierungsbericht | ja | 0 |
| NCT03887936 | PMC7933702 | E - Protokoll/Design ohne Ergebnisse | Studienprotokoll | ja | 0 |

## Verteilung

* A - identisch verifiziert: 12 Studien
* B - inhaltlich verifiziert (NCT nicht gedruckt): 3 Studien
* C - eingeschraenkt (Aggregat/Plattform/andere Registrierung): 4 Studien
* D - sachfremder Volltext: 1 Studien
* E - Protokoll/Design ohne Ergebnisse: 3 Studien

Goldzellen nach Verknuepfungsqualitaet: {'A_identisch': 34, 'B_inhaltlich': 4, 'C_eingeschraenkt': 6}

## Die fuenf bereits auffaelligen Faelle

| NCT | Befund |
|---|---|
| NCT03161314 | sachfremd: Praevalenzstudie Fusschmerzen statt Interventionsstudie |
| NCT05367674 | Nebenpublikation derselben Studie (Stuhlproben-Methodik), keine Ergebniswerte |
| NCT01532986 | Protokollpublikation (CHAPS), keine Ergebniswerte |
| NCT01816061 | Design-/Rekrutierungsbericht (20 % rekrutiert), keine Ergebniswerte |
| NCT03887936 | Protokollpublikation (Testosteron/Knochen), keine Ergebniswerte |

Nachpruefung: NCT05367674 ist **kein** sachfremder PMID. Der Artikel nennt die
NCT selbst als Registrierung, ist aber eine Nebenpublikation zur Stuhlproben-
Methodik ohne Ergebniswerte des Register-Outcomes -> Klasse C, nicht D.

## Zusaetzliche Befunde dieser Pruefung

* **NCT00982228** ist mit einer Meta-Analyse ueber sieben Phase-3-Studien verknuepft,
  nicht mit dem Studienbericht. Die zwei Goldzellen (472/157) stehen in der
  Trial-Tabelle der Meta-Analyse. Inhaltlich richtig gelesen, aber die Publikation
  ist keine Studienpublikation.
* **NCT05780424** ist eine Plattformpublikation (TICO, NCT04501978). Die vier
  Goldzellen stehen in der BRII-Spalte; die eigene NCT ist nicht gedruckt.
* **NCT06606587** verweist auf einen Artikel, der NCT04653974 und NCT04682080 als
  Registrierungen nennt. Inhaltlich passend, Identifier-Konflikt; keine Goldzelle.
* **NCT05708976** nennt zwei Registrierungen derselben Studie (NCT05041361 und
  NCT05708976). Kein Defekt, aber ein Hinweis fuer die Dokumentidentifikation.

## Konsequenz fuer den Benchmark

Von 23 Verknuepfungen sind 4 unbrauchbar
und 4 nur eingeschraenkt verwendbar.
Sauber verknuepft sind 15 Studien.
Von den 44 Goldzellen stammen 6 aus eingeschraenkt
verknuepften Publikationen und 38 aus sauber verknuepften.
Die Extraktionsfaehigkeit darf nicht mit der Dokumentidentifikation vermischt werden;
fuer Benchmark A sind die C-Faelle zu markieren oder auszuschliessen.
