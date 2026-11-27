# PAGR-02: Zweitpruefung der 44 Goldzellen

## Verfahren

Geprueft wurde gegen das blinde Paket `pruefpaket_v2/` (nur Outcome, Feld,
beide Armnamen, Zielzeitpunkt, PMCID) und den lokalen Volltext. Jede Zelle
wurde neu gelesen; Wert, Stelle und Status stammen aus dieser Lesung.
Drei Gates sind maschinell erzwungen: Zitat woertlich im Volltext, gedruckte
Zahl im Zitat, negatives Vorzeichen gedruckt oder durch ein Richtungswort
belegt. Ein Verstoss bricht das Skript ab.

**Wichtige Einschraenkung.** Reviewer 2 ist dieselbe Agenteninstanz wie
Reviewer 1. Das blinde Paket verhindert die Verankerung ueber die Vorlage,
nicht ueber das Gedaechtnis. Die Uebereinstimmung unten ist deshalb **kein**
Unabhaengigkeitsnachweis; sie zeigt nur, dass die Zellen aus dem Text
reproduzierbar sind.

## Ergebnis

* Zellen: 44
* Wert uebereinstimmend: 44/44
* Status uebereinstimmend: 44/44
* Dissens (Wert oder Status): 0
* Befunde ohne Wertdissens: 15

## Befunde der Zweitlesung

* `NCT00982228:1` (intervention_group_size): Aggregatpublikation (Meta-Analyse); Gruppengroesse aus der Trial-Tabelle, nicht aus dem Studienbericht.
* `NCT00982228:2` (comparator_group_size): Aggregatpublikation (Meta-Analyse); Gruppengroesse aus der Trial-Tabelle, nicht aus dem Studienbericht.
* `NCT02145949:1` (intervention_group_size): Analysepopulation (19/20), nicht randomisierte Zahl.
* `NCT02145949:2` (comparator_group_size): Analysepopulation (19/20), nicht randomisierte Zahl.
* `NCT02145949:3` (intervention_mean): Spaltenfolge Placebo|Placebo|EAA|EAA durch die Kopfzeile bestaetigt; Baseline 48.66 nicht verwendet.
* `NCT03028896:3` (intervention_events): Text: 65/66 = 98,5 %.
* `NCT03028896:4` (comparator_events): Text: 59/63 = 93,7 %.
* `NCT03646487:1` (intervention_group_size): Analysepopulation mit Adhaerenzdaten; 12 randomisiert, eine Teilnehmerin ausgeschlossen.
* `NCT03646487:3` (intervention_mean): Overall (72) und Completer-Spalten sind andere Populationen.
* `NCT03689374:3` (intervention_mean): Betrag gedruckt, Richtung nur ueber 'decreased'; Vorzeichen rekonstruiert.
* `NCT03689374:5` (comparator_mean): Betrag gedruckt, Richtung nur ueber 'decreased'; Vorzeichen rekonstruiert.
* `NCT04817176:3` (intervention_mean): Dimension 'quality of the service' verwendet, nicht 'satisfaction' (3.63).
* `NCT04817176:5` (comparator_mean): Eine Dezimalstelle gedruckt (3.6), SD dagegen zweistellig (0.50).
* `NCT05780424:1` (intervention_group_size): Tag-5-Analysepopulation; die Kopfzeile nennt 176 randomisiert.
* `NCT05780424:2` (comparator_group_size): Register nennt 177; das Paper druckt 178 durchgehend (Kopfzeile und Nenner).

## Was diese Pruefung nicht leistet

* Sie kann systematische Fehler des Erstlaufs nicht aufdecken, weil beide
  Lesungen von derselben Instanz stammen.
* Die 86 Nicht-Gold-Zellen (U3) wurden nicht einzeln nachgeprueft; das
  blinde Blatt liegt vor, die Pruefung steht aus.
* Eine Zelle ohne unabhaengige Bestaetigung ist weiterhin einfach geprueft.

## Konsequenz

Das Gate "alle Goldzellen unabhaengig geprueft" ist **nicht erfuellt**.
Fuer die Freigabe braucht es einen Pruefer ausserhalb dieser Instanz mit
`pruefpaket_v2/pruefblatt_gold_blind.csv`.
