# Methodik der Meta-Analyse: Rekonstruktionsstand (META-REBUILD-01)

Fall: Wu et al. (2019), *Effects of sodium-glucose cotransporter 2 inhibitors
in addition to insulin therapy on cardiovascular risk factors in type 2
diabetes patients*, Journal of Diabetes Investigation, DOI
`10.1111/jdi.12876`, PMC `PMC6400156`.

## Zweck dieses Dokuments

Phase 1 verlangt den publizierten Analyseplan, nicht eine eigene, ähnliche
Meta-Analyse. Dieses Dokument hält deshalb **jedes Feld fest, das aus dem
Original belegt werden muss**, samt der Stelle, an der der Beleg zu holen
ist. Es enthält bewusst keine Aussage über die Methodik des Originals,
solange der Volltext nicht gelesen ist: Ein aus dem Gedächtnis ergänzter
Abschnitt wäre genau der Fehler, den der Nachbau aufdecken soll.

**Stand: kein Feld belegt.** Der Artikel liegt nicht lokal vor, und ein
Netzabruf war für diesen Arbeitsschritt nicht freigegeben.

## 1. Belegpflicht je Feld

Legende: `OFFEN` = nicht belegt; `BELEGT` = Zitat mit Abschnitt und
Zeichenposition liegt vor.

| Feld | Was genau zu belegen ist | Belegstelle im Original | Stand |
|---|---|---|---|
| PICO-Frage | Wortlaut der Forschungsfrage und der Population | Abstract, Introduction Ende | OFFEN |
| Ein-/Ausschlusskriterien | Studien-Design, Population, Intervention, Vergleich, Sprache, Publikationszeitraum | Methods, Abschnitt zur Studienauswahl | OFFEN |
| Suchstrategie | Datenbanken, Suchstrings, Suchdatum | Methods, Abschnitt zur Literatursuche | OFFEN |
| Anzahl Screening | gefunden / geprüft / eingeschlossen, mit Flussdiagramm | Results, erster Absatz und Abbildung 1 | OFFEN |
| Studiencharakteristik | Zuordnung der zehn Kürzel zu Publikationen | Ergebnisse, Tabelle 1 und Literaturverzeichnis | OFFEN |
| Outcome-Definition HbA1c | Einheit, Zeitpunkt, Änderungs- oder Endwert | Methods, Abschnitt zu den Endpunkten | OFFEN |
| Outcome-Definition Nüchternblutzucker | Einheit (mmol/L oder mg/dL), Umrechnung | Methods | OFFEN |
| Outcome-Definition Blutdruck | systolisch/diastolisch, Messmethode | Methods | OFFEN |
| Outcome-Definition Gewicht | Einheit, Ausgangswertbezug | Methods | OFFEN |
| Outcome-Definition Hypoglykämie | Definition (jede, dokumentierte, schwere), Zeitfenster | Methods | OFFEN |
| Outcome-Definition Infektionen | welche Infektionen, Urogenital vs. genital | Methods | OFFEN |
| Zeitpunkte | zulässige Studienlänge, Umgang mit Zwischenzeitpunkten | Methods | OFFEN |
| Effektmaß kontinuierlich | MD oder SMD, gepoolt oder Endwert | Methods, Abschnitt zur Synthese | OFFEN |
| Effektmaß binär | RR, OR oder RD, mit welcher Varianzformel | Methods | OFFEN |
| Modell | Fixed oder Random Effects, welches τ²-Verfahren | Methods | OFFEN |
| Software | z. B. Review Manager oder R, mit Version | Methods | OFFEN |
| Heterogenität | I², Q, τ², Schwellen für „erheblich" | Methods und Results | OFFEN |
| Datenkonvertierung | Median/IQR zu Mittelwert/SD, SE zu SD, KI zu SD | Methods, ggf. Supplement | OFFEN |
| Mehrere Dosierungsarme | Kombinieren, aufteilen, einen Arm wählen oder Kontrollarm teilen | Methods, ausdrücklich suchen | OFFEN |
| Mehrere Publikationen je Studie | Zusammenfassen oder getrennt führen | Methods | OFFEN |
| Sensitivitätsanalysen | welche, mit welcher Begründung | Methods und Results | OFFEN |
| Subgruppen | welche Moderatoren, vorab festgelegt oder post hoc | Methods | OFFEN |
| Publikationsbias | Egger, Begg, Funnel Plot, ab welchem k | Methods | OFFEN |
| Risk of Bias | Instrument, Anzahl Bewerter, Darstellung | Methods und Abbildung | OFFEN |
| GRADE | falls vorhanden: Herabstufungsgründe | Results oder Diskussion | OFFEN |

## 2. Die kritischen Felder dieses Falls

Fünf Felder entscheiden, ob ein Nachbau überhaupt aussagekräftig ist. Sie
sind in Tabelle 1 mit `OFFEN` geführt und werden hier begründet.

1. **Mehrere Dosierungsarme.** Enthält eine Studie zwei oder mehr
   SGLT2-Dosierungen gegen denselben Kontrollarm, darf die Kontrollgruppe
   nicht zweimal in den Pool eingehen. Die Lösungen (Arme mitteln, Kontrolle
   splitten, höchste Dosis wählen) ergeben unterschiedliche Zahlen. Ohne
   die Originalentscheidung ist jede Abweichung im gepoolten Effekt
   mehrdeutig.
2. **Zeitpunkte von 12 bis 104 Wochen.** Werden Endwerte verschiedener
   Studiendauern gepoolt, misst der Pool einen gemittelten Zeithorizont.
   Der Nachbau muss denselben Zeithorizont je Studie verwenden, sonst
   vergleicht er zwei verschiedene Fragen.
3. **Datenkonvertierungen.** Sobald Mittelwerte oder SD aus Medianen,
   Interquartilsabständen oder Konfidenzintervallen rekonstruiert werden,
   ist die Zahl nicht mehr abgelesen, sondern berechnet. Solche Zellen
   brauchen eine eigene Kennzeichnung und eine eigene Prüfung.
4. **Partielle Outcomes.** Meldet nicht jede Studie jeden Parameter, ist
   die Studienzahl je Outcome unterschiedlich. Ein gepoolter Effekt ohne
   sein k ist nicht interpretierbar, und ein k von 10 gilt nur für das
   Outcome, das alle zehn berichten.
5. **Originalmethodik statt Nachbau.** Ein mit anderem τ²-Verfahren, anderer
   Effektskala oder anderer Armauswahl gerechneter Pool kann zufällig nahe
   am publizierten Wert liegen und trotzdem die falsche Rechnung sein. Die
   Abweichungsanalyse in Phase 6 ist nur aussagekräftig, wenn Phase 4 die
   dokumentierte Methode nachbildet.

## 3. Reihenfolge der Belegarbeit

1. Volltext der Meta-Analyse beschaffen (G0-Voraussetzung, ein Abruf).
2. Literaturverzeichnis und Tabelle 1 lesen, zehn Kürzel auflösen, in
   `study_linkage.csv` eintragen.
3. Methods vollständig in Tabelle 1 abarbeiten; jede Zeile bekommt ein
   Zitat oder bleibt `OFFEN` mit Grund.
4. Erst wenn Tabelle 1 keine `OFFEN`-Zeile mehr hat, beginnt Phase 2.

## 4. Abgrenzung

Dieses Dokument beschreibt **nicht** unsere geplante Auswertung. Unsere
Effektmaße, unser τ²-Verfahren und unsere Konvertierungsregeln werden in
Phase 4 festgelegt und dort begründet, auch wenn sie vom Original abweichen.
Die Abweichung ist zulässig, solange sie benannt ist; unzulässig ist, eine
eigene Rechnung als Nachbau der publizierten auszugeben.

## 5. Referenzwerte des Auftraggebers (unverifiziert)

Diese Werte stammen aus der Auftragsbeschreibung mit Verweis auf PMC6400156.
Sie sind **weder nachgerechnet noch gegen den Artikel geprüft** und dürfen
nicht als Zielwert, Toleranz oder Erwartungswert in die Extraktion oder in
einen Modellprompt gelangen.

| Outcome | Einheit | berichteter Effekt |
|---|---|---:|
| HbA1c | Prozentpunkte | −0,49 |
| Nüchternblutzucker | mmol/L | −1,10 |
| Systolischer Blutdruck | mmHg | −3,17 |
| Körpergewicht | kg | −2,13 |
| Hypoglykämie | RR | 1,09 |
| Genitalinfektionen | RR | 5,25 |

Sie stehen in `studien.json` unter `publizierte_referenzwerte` mit
`"verifiziert": false`. Erst nach dem Volltextabgleich dürfen sie als
Referenz in Phase 6 verwendet werden.
