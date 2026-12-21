# Auswahlregeln: Validierungssatz Einsamkeit und Gesundheit

Festgelegt am 2026-12-21, **bevor eine Zelle oder ein Wert ausgewählt wurde**. Eigener zweiter Satz neben dem Blutdruck-Satz; er ersetzt ihn nicht.

**Schon bekannt war** aus der Bestandsaufnahme (`analysis/referenz_csv_20261221/`): welche 46 Studien einen Volltext haben, wie viele in welche Gruppe fallen,
und dass Vorzeichen oft umgekehrt sind. Korrelationswerte und einzelne Zellen wurden nicht ausgegeben.

## Quellen

- **Betrag:** `Health meta_Updates_FINAL_detailed version.csv` der Metaanalyse PMC12683082 (OSF 8ab56, Datei jm72s), von Forschenden erfasst.
  Beide CSV ohne ausgewiesene Lizenz, deshalb nur lokal; im Repo stehen Prüfsumme und Zeilenkennung.
- **Abgleich:** Dieselbe Zeile (`effect_id`, `ri`, `ni`) muss auch in der veröffentlichten Analysedatei `Health meta_Updates_FINAL.csv` stehen.
- **Vorzeichen:** die Zelle im Original. Das Vorzeichen der CSV zählt nicht, weil die Autoren Richtungen angeglichen haben.
- **Texte:** Volltext-XML aus PMC, unverändert, nur lokal.

## Wer in den Rahmen kommt

1. Zuordnung über Erstautor, Jahr und Titel gelungen, Volltext mit Text in PMC, frei lizenziert.
2. Die PMC-Nummer kommt in keinem bisherigen Projekt, Benchmark oder Testsatz vor (`data/projekte`, `data/bench`, `data/meta_nachbau`,
   `benchmark_v2`, `public_benchmark`, `analysis`, außer der Kandidatenliste der Bestandsaufnahme).
3. CSV-Zeilen mit lesbarem r, einer genau einmal vergebenen `effect_id` und ohne Löschvermerk („delete“ in Notiz oder Zusatzspalte).
4. Gesundheitsmaß der CSV höchstens 60 Zeichen und ohne Klammer, außer einer reinen Abkürzung wie „(PSQI)“. Sonst sähe das Modell Kommentare
   der Codierenden.

## Gruppe K: Wert ist gedruckt

Eine CSV-Zeile zählt nur, wenn der Code **alles** bestätigt:

1. Die Tabelle nennt in Titel, Fußnote oder Kopf eine Korrelation. Tabellen mit Regression, partiellen Korrelationen, Ladungen oder Odds Ratios
   im Titel zählen nicht.
2. Der Betrag steht mit denselben Nachkommastellen in einer Zelle. Einzige Ausnahme: In der CSV fehlen Nullen am Ende.
3. **Einsamkeit:** Zeile oder Spalte der Zelle heißt nach Einsamkeit (`lonel…`, `UCLA`). Nur eine der beiden.
   Teilmaße (`social`, `emotional`, `romantic`, `family`, `item`, `subscale` in der Beschriftung) zählen nicht. Beschriftungen mit Messzeitpunkt
   (`T1`, `wave`, `baseline`, `follow-up`, `time 1` …) ebenfalls nicht. So entstehen keine Enthaltungen allein durch die Frage.4. **Gesundheitsmaß:** Die andere Beschriftung passt zum Maß der CSV-Zeile: gemeinsames Inhaltswort oder Kürzel, das im Artikel selbst als Abkürzung eines
   solchen Wortes eingeführt wird. Wörter gelten als gleich, wenn ihre ersten fünf Buchstaben gleich sind.
   Diese allgemeinen Wörter zählen nie als Inhaltswort: `health, self, rated, reported, report, score, scores, scale, scales, total, index, item, items, single,
   measure, measures, questionnaire, inventory, survey, status, general, overall, physical, level, levels, number, symptoms, problems, quality, functional,
   subscale, with, from, based, test, time, times, past, year, years, the, and, for, of, in, on`. Ausnahme: „self-rated/-reported/-perceived health“ passt zu
   „self-rated/-reported/-perceived/general/subjective health“ und „health status“.
5. **Eindeutig:** In allen Korrelationstabellen der Arbeit passt genau ein Zahlenfeld zu diesem Paar; die Spiegelzelle derselben Tabelle zählt nicht als zweites.
   Mehrere Einsamkeitszeilen, Gruppen, Wellen oder passende Gesundheitsmaße führen zum Ausschluss.

**Gegenprobe mit Abbruch:** Dieselben Regeln laufen mit absichtlich verschobenen Beträgen (+0.07, +0.11, +0.13, −0.07) auf allen Zeilen des Rahmens.
Bestehen mehr als 2 % dieser Proben, unterscheidet die Zuordnung nicht scharf genug. Dann wird gestoppt.

Nummerierte Spalten werden nur über eine gleich nummerierte Zeile derselben Tabelle aufgelöst, nie über die Reihenfolge.

## Gruppe O: Wert ist nicht gedruckt

1. Keine Tabelle nennt eine Korrelation.
2. Der Text nennt weder „correlation coefficient“ noch einen Koeffizienten (`r = `, `ρ = `, `rs = `), und kein Satz mit „correlat…“ enthält eine Dezimalzahl.

Dann enthält der Text, den das Modell bekommt, keine einfache Korrelation, und Enthaltung ist die richtige Antwort. Der CSV-Wert stammt dort aus einer
Umrechnung oder einer anderen Quelle.

## Auswahl

- Je Studie eine CSV-Zeile. Unter den Zeilen, die alle Prüfungen ihrer Gruppe bestehen, entscheidet die kleinste SHA-256 von `einsamkeit:` plus `effect_id`.
- **Alle** Studien, die die Regeln erfüllen, kommen in den Satz. Keine Obergrenze und kein Nachrücken. Jeder Ausschluss steht mit Grund in der Studienliste.
- Die Regeln wendet nur Code an. Die KI entscheidet keinen Einzelfall und ändert keine Regel, um mehr Studien zu bekommen. Programmfehler dürfen
  behoben werden; jede solche Änderung wird hier unten mit Anlass vermerkt.
- Ergeben sich weniger als 8 K oder weniger als 5 O, wird das berichtet und gestoppt, statt die Regeln zu lockern.

## Frage an das Modell

`variable_a` = „loneliness“, `variable_b` = das Gesundheitsmaß im Wortlaut der CSV. Fundstelle, Wert und CSV gehen nie an das Modell.

## Anerkannte Fundstellen

Die gefundene Zelle, ihre ausgefüllte Spiegelzelle und jeder Absatz, der den Wert mit dem gedruckten Vorzeichen und in demselben Satz Einsamkeit nennt.

## Änderungen nach dem Festlegen

Keine.
