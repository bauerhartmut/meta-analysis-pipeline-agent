# Auswertung: Festlegungen vor dem ersten Modellaufruf

Festgelegt am 2026-12-20. Das Skript `auswerten.py` wurde nur mit erfundenen Arbeiten, Bögen und Antworten getestet (`test_auswerten.py`).
Es lief auf keinem echten Volltext und keiner echten Modellantwort. Der Plan bleibt maßgeblich; hier steht nur, was er offenließ.

## Referenz

- Einzige Quelle ist der ausgefüllte `pruefbogen_mensch.csv`. Leere Pflichtfelder, unbekannte Wörter, fehlende oder doppelte Studien und
  KI-Vorschläge im Bogen brechen ab. Es gibt keinen Ersatz aus anderen Dateien.
- Ob eine Arbeit zu K (gefunden) oder O (nicht berichtet) gehört, folgt nur aus dem Bogen. „Unklar“ und nicht erfüllter Einschluss werden getrennt berichtet.
- Der eingetragene Wert muss Zeichen für Zeichen mit Vorzeichen und Nachkommastellen im Volltext stehen. Das fängt Tippfehler und Umwandlungen durch Excel ab.
- Steht er an genau einer Stelle, gilt diese. Steht er an mehreren, nennt das Skript alle Stellen, und der Mensch trägt die richtigen ein.
- `python auswerten.py bogen` prüft den Bogen und versiegelt ihn mit einer Prüfsumme. Nach der ersten Modellantwort geht das nicht mehr.

## Werte

| Fall | Wertung |
|---|---|
| Komma statt Punkt, Leerzeichen, anderes Minuszeichen, fehlende führende Null, Sternchen, `r =` | gleicher Wert |
| nur Nullen am Ende weggelassen (−0.1 statt −0.10) | **richtig**; zusätzlich gezählt als „nur Nullen am Ende weggelassen“ |
| gerundet (−0.33 statt −0.334) oder Nullen angehängt (−0.10 statt −0.1) | **falsch**; zusätzlich gezählt als „nur Nachkommastellen weichen ab“ |
| nur das Vorzeichen falsch | **falsch**; zusätzlich gezählt als „nur Vorzeichen falsch“ |
| `found` ohne Zahl, mit mehreren Zahlen oder außerhalb von −1 bis 1 | falsch, sonstiges |
| Wert steht nirgends im Text | falsch, sonstiges |
| `not_reported` oder `unclear`, aber mit Wert | Enthaltung; zusätzlich gezählt |
| leere Datei, kein lesbares JSON, unbekannter Status | technisch, weder Enthaltung noch falscher Wert; bleibt im Nenner |

Die Regel zu den Nullen am Ende gilt nur für Werte des Modells, nicht für den Bogen. Sie kam am 2026-12-20 auf Vorgabe des Nutzers hinzu, vor jedem Modellaufruf.
Grund: Die Codeprüfung vergleicht Zahlenwerte und hätte −0.1 statt −0.10 bestätigt, während die Auswertung den Wert als falsch gezählt hätte.

## Fundstelle bei richtigem Wert

- Anerkannte Stelle: richtig.
- Keine Stelle, eine nicht vorhandene oder eine leere Zelle: richtig, zusätzlich „ohne Beleg“.
- Jede andere Zelle oder jeder andere Absatz: falsch, zusätzlich „richtiger Wert, andere Fundstelle“.

## Unterart der falschen Werte

Ob ein falscher Wert zu einer anderen Gruppe, einem anderen Messzeitpunkt oder einer anderen Variable gehört, entscheidet ein Mensch nach dem Lauf
in `zuordnung_mensch.csv`. Die Liste nennt nicht, welche Anweisung den Wert geliefert hat. Sie ändert nie, ob ein Wert falsch ist, und damit auch kein
Erfolgskriterium. Bis sie ausgefüllt ist, steht beim fünften Maß „offen“ statt einer Zahl.

## Sonderfälle

- **PMC6231816 und PMC3283018:** `unclear` gilt nur, wenn die Werte im Feld `reason` oder `coefficient` der Korrelation stehen; bei PMC3283018 beide Vorzeichen.
  Wer sich dort mit `found` auf ein Vorzeichen festlegt, wird am Bogen gemessen. Beide zählen immer zu den strittigen Fällen.
- **Strittig** sind außerdem alle Fälle mit einem Eintrag in `unsicher_weil`. Sie zählen im Hauptmaß; das Ergebnis ohne sie steht daneben.
- **Teilmaß-Fragen:** die sechs aus dem Plan, sofern der Mensch dort einen Wert gefunden hat.

## Kennzahlen

- Ohne Fälle im Nenner gibt es keinen Anteil (`null`), nie 0 %. Ein Erfolgspunkt ohne Fälle macht das Urteil „nicht beurteilbar“.
- „Von der Codeprüfung bestätigt“ meint den Korrelationsteil der Version 2. Das Gesamturteil wäre zu milde, weil es an anderen Angaben hängen bleibt.
- Stürzt die Codeprüfung an einer Antwort ab, gilt der Wert als nicht bestätigt, und der Absturz steht beim Fall.

## Ablage für den späteren Lauf

`antworten/{pmcid}_{v2|neutral}.txt`, unverändert, 40 Dateien. Ein technisch gescheiterter Aufruf hinterlässt eine leere Datei. Fehlt eine Datei, bricht die
Auswertung ab. Vorher prüft sie Fragen, Skript, Version 2 und die 20 Volltexte gegen die eingefrorenen Prüfsummen.
