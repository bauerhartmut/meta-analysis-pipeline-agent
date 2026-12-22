# Pilot: Ergibt „Rohdaten liegen bei“ genug Testfälle?

Festgelegt am 2026-12-22, **vor dem ersten Abruf**. Kein Modellaufruf. Version 2, 3 und v3s bleiben unverändert und ausgeschaltet.

**Idee:** Freie Arbeiten, die ihre Rohdaten mitliefern. Code rechnet die Korrelationen aus den Daten nach und sucht sie in der gedruckten Matrix. Die Referenz ist damit maschinenlesbar,
nicht von einer KI gelesen und nicht mit dem Ableser von Version 3 gewonnen.

**Warum nicht `benchmark_v2`:** Dort stehen Gruppenwerte aus einem Studienregister. Version 3 liest nur Korrelationen und könnte keine dieser Fragen beantworten.

## Ablauf

1. Suche in Europe PMC mit den wörtlichen Abfragen in `quelle.py`. Arbeiten, deren PMCID irgendwo im Repo steht, fallen weg, auch die 30 ungesehenen.
2. Pilot sind die 120 Arbeiten mit der kleinsten SHA-256 von `pilot:` + PMCID. **Sie sind danach verbraucht** und kommen nie in den Testsatz.
3. Gezählt wird: Volltext → Korrelationsmatrix → Datendatei (sav, csv, tsv, xlsx) → lesbar → Matrix durch die Daten bestätigt.

**Bestätigt** heißt: Mindestens 4 Variablen der Matrix lassen sich so auf Datenspalten legen, dass mindestens 90 % aller gedruckten Werte zwischen ihnen, und mindestens 6, auf die gedruckte Stelle genau
der nachgerechneten Pearson- oder Spearman-Korrelation gleichen, mit Vorzeichen. Namen spielen dabei keine Rolle.

**Gegenprobe:** dieselbe Suche mit um +0,07, +0,11, +0,13 und −0,07 verschobenen Werten.

## Entscheidung

Nötig sind etwa 75 Arbeiten mit gedrucktem Wert. Reicht der hochgerechnete Vorrat nicht für 75, oder gelingt eine einzige Gegenprobe, wird neu überlegt statt gelockert.
Der Abgleich darf am Pilot verbessert werden; dafür ist er da.
