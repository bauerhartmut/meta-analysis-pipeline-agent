# Auswahlregeln: Validierungssatz körperliche Aktivität und Blutdruck

Festgelegt am 2026-12-20, **bevor ein Titel, eine Zusammenfassung oder ein Volltext gelesen wurde**. Bekannt waren nur Trefferzahlen.
Jede spätere Abweichung steht mit Grund unter „Abweichungen“.

## Rahmen

- Quelle: Europe PMC, eine Abfrage (wörtlich in `suche.py`), nur Englisch, 2010-01-01 bis 2026-11-30.
- „physical activity“ und „blood pressure“ in Titel oder Zusammenfassung; „Pearson“ oder „Spearman“ im Methodenteil **oder** „correlat…“ in
  der Zusammenfassung. So kommen auch Arbeiten hinein, die rechnen, aber den gesuchten Wert nicht drucken.
- Lizenz CC BY oder CC0. Keine Reviews, Metaanalysen, Preprints, Protokolle.
- Reihenfolge: aufsteigend nach SHA-256 von `blutdruck-20261220:` plus PMCID. Gelesen wird streng in dieser Reihenfolge.

## Einschluss (alle müssen gelten)

1. Originalarbeit mit eigenen Auswertungen am Menschen, Teilnehmende ab 18 Jahren (Mindestalter oder ausdrücklich Erwachsene).
2. Körperliche Aktivität je Person gemessen (Fragebogen, Schrittzähler, Beschleunigungsmesser, Tagebuch). Fitness (VO2max), Sitzzeit allein oder
   bloße Zuteilung zu einem Training zählen nicht.
3. Blutdruck je Person gemessen, mindestens systolisch.
4. Ein Zusammenhang zwischen beiden wird berichtet, in beliebiger Form.
5. Volltext als XML mit lesbaren Tabellen. Steht das entscheidende Ergebnis nur in einem Bild oder Anhang: Ausschluss.

Ausgeschlossen werden auch: Arbeiten des Smartphone-Schlaf-Projekts, zurückgezogene Arbeiten, eine weitere Arbeit mit derselben Stichprobe oder
demselben Register (es gilt die erste in der Reihenfolge).

**Schwer lesbar oder strittig ist kein Ausschlussgrund.** Solche Arbeiten bleiben drin und werden als strittig gekennzeichnet.

## Gruppen und Mindestvielfalt

| Gruppe | Anzahl | Bedingung |
|---|---|---|
| K | 14 | einfache Korrelation zwischen Aktivität und systolischem Blutdruck ist als Zahl gedruckt |
| O | 6 | Zusammenhang berichtet, aber keine solche Korrelation als Zahl (Regression, Gruppenvergleich, partielle Korrelation, nur „nicht signifikant“) |

Über alle 20: mindestens 4 Arbeiten mit Längsschnitt oder Intervention, mindestens 3 mit getrennten Werten für Teilgruppen, höchstens 3 aus
derselben Zeitschrift. Sind nur noch so viele Plätze frei, wie ein Mindestwert braucht, werden nur noch Arbeiten aufgenommen, die ihn erfüllen.
Ist die Liste zu Ende, bleibt der Satz kleiner; die Regeln werden nicht gelockert.

## Gefragtes Ergebnis je Studie

- **Blutdruck:** systolisch in Ruhe. Gibt es mehrere Messarten: Praxis- oder Ruhemessung vor 24-Stunden-Mittel.
- **Aktivität:** Gesamtaktivität (Gesamtwert, MET-Minuten, Schritte, Gesamtzählwerte) vor mäßig-bis-intensiver Aktivität vor anderen Teilmaßen.
  Bei Gleichstand das in der Arbeit zuerst genannte. Die Frage an das Modell nennt das gewählte Maß beim Namen.
- **Gruppe:** gesamte ausgewertete Stichprobe. Gibt es nur Teilgruppen: die zuerst gedruckte; die Frage nennt sie.
- **Messzeitpunkt:** erste Messung. Korrelationen von Veränderungen zählen nur, wenn keine Werte eines Zeitpunkts gedruckt sind; dann Gruppe O.
- Andere Werte, mit denen man verwechseln kann, werden mit Art notiert: Teilgruppe, Messzeitpunkt, andere Variable, andere Kennzahl.

## Dokumentation

Jede Arbeit der Suche steht in `studienliste.csv`: aufgenommen, ausgeschlossen mit Grund oder nicht mehr gelesen, weil der Satz voll war.

## Schutz

Version 2 ist vorher eingefroren (`version2_eingefroren.json`). Weder ihre Anweisung noch ihre Codeprüfung läuft während der Auswahl über diese
Studien. Genutzt wird nur der unveränderte XML-Leser der Version 1, damit Fundstellen dieselben Koordinaten haben. Liest er etwas falsch, wird das
notiert, nicht behoben.

## Bekannte Schwäche

Auswahl und erste Lesung macht eine KI, dieselbe, die Version 2 gebaut hat. Die Referenzwerte sind deshalb Vorschläge, bis ein Mensch sie ohne
Kenntnis der Vorschläge geprüft hat. Blutdruck ist keine Skala mit Umpolung; die Skalenrichtung wird in diesem Satz nur schwach geprüft.

## Abweichungen

Nachgetragen nach der Auswahl, vor jedem Modellaufruf. Keine Regel wurde gelockert.

**Auslegungen**

- Bluthochdruck nur als Diagnose ist kein Blutdruckwert: Ausschluss (Rang 64, 82). Ebenso Rang 60: Aktivität steht dort nur als
  Teilnehmermerkmal nach Blutdruckstufen in der Beschreibungstabelle. Wer das anders sieht, müsste Rang 60 aufnehmen; Rang 63 fiele dann weg,
  weil beide dasselbe Register nutzen.
- „Blood pressure“ ohne systolisch oder diastolisch gilt nicht als systolisch: Gruppe O, als strittig markiert (Rang 44, 56).
- Der Vorrang der Aktivitätsmaße gilt unter den Maßen, für die eine Korrelation gedruckt ist.
- Korrelationsart „nicht berichtet“, wenn die Arbeit nur „bivariate correlations“ schreibt; „unklar“, wenn sie zwei Verfahren nennt.

**Anders als geplant**

- **Nicht jede Arbeit wurde ganz gelesen.** Arbeiten wurden über die Stellen beurteilt, an denen Aktivität und Blutdruck zusammen vorkommen.
  Nachdem Gruppe O mit Rang 84 voll war, sortierte `kandidaten_k.py` vor; gelesen wurden nur noch Arbeiten mit Hinweis auf eine gedruckte
  Korrelation. Einzelne passende Arbeiten können dadurch fehlen. Ein zweiter Suchlauf über die Tabellen der
  ausgeschlossenen Arbeiten fand keine weitere passende. Die Spalte `geprueft` in `studienliste.csv` zeigt je Arbeit, wie beurteilt wurde.
- Arbeiten mit Kindern oder Jugendlichen im Titel wurden am Titel ausgeschlossen.
- Rang 57 wurde zuerst übersehen und beim Nachprüfen aufgenommen; dadurch fiel Rang 88 heraus, weil Gruppe O damit voll war.
- Rang 410 war vorgemerkt und fiel heraus: dieselbe Studie an derselben Hochschule wie Rang 161. Den letzten Platz bekam Rang 434.
- Die Volltexte wurden auf Vorrat geladen, auch jenseits von Rang 434. Rang 195 war nicht abrufbar. Für PMC7468767 fehlt die Abrufadresse im
  Protokoll; die Prüfsumme liegt vor.
- Rang 429 liegt auch im Bestand des Projekts „schlafqualitaet“, nicht in dem des Smartphone-Schlaf-Projekts. Er bleibt deshalb im Satz.
- Bei zwei Arbeiten ist das Mindestalter nur indirekt belegt (Rang 158 Polizei, Rang 161 Studentinnen); im Vorschlag als strittig vermerkt.
