# Vorregistrierung: Gleichstandsvermerk allein (Regel V)

Stand: 17.12.2026. Geschrieben vor jeder Messung mit Regel V. Gemessen wird
erst nach dem Commit dieser Datei.

## Anlass

Die Abnahme von Regel G (`ergebnis.md`, `cd17b4c`) ist an M2 und M3
gescheitert, und zwar an G1 und G2: `total sample` und die Kürzel-Suffixe
`AC-MT` und `SAS-SV` führten zu Umwahlen, die am Volltext schlechter sind.
G3, der Vermerk, hat keine Auswahl geändert und kann es nicht. Regel V löst
G3 heraus. Regel G (G1, G2) bleibt aus, `GLEICHSTAND_AKTIV = False`.

## Regel V (`GLEICHSTAND_VERMERK_AKTIV`, Standard aus)

Die Regel gilt nur im Beobachtungspfad, nur für r-Zeilen, die alle
bisherigen Tore bestanden haben (Regeln A, K2, I an). Der RCT-Pfad bleibt
unverändert.

### V1: Auswahl bleibt, wie sie ist

- Die gewählte Zeile je Studie ist **identisch** mit der Wahl bei
  ausgeschaltetem Schalter. Regel V ändert keinen Rang und verwirft keine
  Zeile. Gleichstandsschlüssel und Rangfolge bleiben die von Regel I:
  `(einig, instrumentwert, nullter_ordnung, direkt, groesse)`.
- Skalenwert (G1) und Latent-Erkennung (G2) gehen **nicht** in den
  Schlüssel ein.

### V2: Gleichstand

- Ein **Gleichstand** liegt vor, wenn eine andere Zeile derselben Studie in
  `einig`, `instrumentwert` und `nullter_ordnung` mit der gewählten
  übereinstimmt und ihr r sich um mehr als 0,005 unterscheidet.
- `direkt` und `groesse` heben einen Gleichstand nicht auf. Ein
  Unterschied von einer Person ist kein inhaltlicher Grund.
- Duplikate (gleiches r innerhalb 0,005) zählen nicht.

### V3: Vermerk

- Die zurückgegebene Zeile bekommt das Feld `gleichstand`: eine Liste mit
  je `id`, `effect` und `variablentext` der Alternativen, dazu das Feld
  `latent` (bool, aus `_ist_latent`). Die Angabe `latent` ist nur eine
  Information für die Review und geht in keine Entscheidung ein.
- Das Feld steht in `research_agent/meta/orchestrator.py` (versioniert).
- Die Anzeige in der Review und im Bericht ist ein **eigener späterer
  Schritt** mit eigenem Commit. Berührt er eine geschützte Datei, braucht
  er ein Patch-Dokument und `python scripts/pruefe_report_patch.py`.

## Erwartung vor der Messung

Nicht gemessen, aus den bekannten Fällen abgeleitet:

| Studie | Erwartung |
|---|---|
| PMC8516329 | Gleichstand (vier FFMQ-Facetten) |
| PMC13645706 | Gleichstand (PS_SE gegen PS_H) |
| PMC13506468 | Gleichstand (−0,39 gegen −0,44), Alternative mit `latent` = wahr |
| PMC13856045 | Gleichstand (manifest gegen latent), Alternative mit `latent` = wahr |

Mit dem Schlüssel von Regel G waren PMC13856045 und PMC10987724 keine
Gleichstände. Mit dem Schlüssel von Regel V kann sich die Menge der
gemeldeten Fälle ändern. Das ist beabsichtigt und wird in M3 beschrieben.

## Abnahme offline (ohne Modell, ohne Netz)

DB-Kopien per `sqlite3`-Backup, mit Volltexten. Datensätze wie in der
Vorregistrierung von Regel G: A1, S3, S2, IQ. S1 hat keine Zieltor-Zeilen
und entfällt. Die Basis-Kontrolle von Regel G (`basis_reproduziert`)
gilt hier unverändert: Mit Regel V aus muss das Zieltor genau dem Zieltor
entsprechen, das `abnahme.py` bei Regel G aus liefert.

### M1 Auswahl unverändert (Muss)

- In allen vier Datensätzen sind die ids der gewählten Zeilen mit Regel V
  an und aus gleich. Jede Abweichung ist ein Fehler.
- Außer dem Feld `gleichstand` ist jede Zeile mit Regel V an gleich der
  Zeile mit Regel V aus.
- Keine Studie geht verloren.

### M2 Entwurfsfälle (Muss)

- PMC8516329, PMC13645706, PMC13506468 und PMC13856045 sind als
  Gleichstand vermerkt, mit den Alternativwerten aus der Tabelle oben.

### M3 Güte der Vermerke (Soll, mit Prüfung am Volltext)

- Jeder Vermerk in den Studien der Review (A1, S3, IQ) und jeder Vermerk in
  S2 wird am Volltext geprüft und einer Klasse zugeordnet:
  - **berechtigt:** Die Alternative misst dasselbe Variablenpaar der Frage
    mit einem anderen Wert (andere Facette, andere Dimension, latent
    gegen manifest, anderes Maß).
  - **Rauschen:** Die Alternative gehört nicht zur Frage (anderes
    Konstrukt, andere Stichprobe) oder ist ein Duplikat, das V2 nicht
    erkannt hat.
- **Soll:** Mindestens die Hälfte der Vermerke ist berechtigt.
- Die Zahl der Vermerke je Datensatz und der Anteil an der Zahl der Studien
  im Zieltor werden berichtet. Ein Vermerk bei fast jeder Studie wäre für die
  Review wertlos; dann wird die Regel überarbeitet, nicht eingeschaltet.
- Die Klassen werden vor dem Lesen des Volltexts nach Fall nicht
  vorgegeben. Jeder Fall wird einzeln begründet. „Unklar“ zählt als
  Rauschen.

### M4 Tests (Muss)

- Die volle Testsuite läuft durch.
- Die fünf RCT-Berichte sind byteidentisch zum Stand vor Regel V.

## Entscheidung

- **M1, M2 und M4 erfüllt, M3 erfüllt:** Der Schalter wird nach Freigabe
  durch den Nutzer mit eigenem Commit eingeschaltet. Die Review-Anzeige
  folgt als eigener Schritt.
- **M1, M2 oder M4 verfehlt:** Die Regel bleibt aus und wird überarbeitet.
- **Nur M3 verfehlt:** Die Regel bleibt aus. Sie wird nur mit einer
  engeren Definition von V2 neu vorregistriert, und das an einem
  ungesehenen Datensatz.

## Validierung im nächsten neuen Projekt (festgelegt vor dessen Lauf)

- Jeder Vermerk im ersten Lauf des nächsten Projekts wird am Volltext in
  berechtigt oder Rauschen eingeordnet. Ein Fall, in dem eine
  Gleichstandsstudie nicht vermerkt wurde, obwohl der Volltext
  gleichrangige Alternativen mit anderem r zeigt, wird getrennt gezählt.
- **Muss:** Die gewählte Zeile ist identisch mit der Wahl ohne Regel V.
- **Soll:** mindestens die Hälfte der Vermerke berechtigt.
- Gibt es dort keinen Vermerk, gilt die Regel als „nicht geprüft“ und bleibt
  an.

## Nicht Gegenstand dieser Vorregistrierung

- G1 und G2 (Gesamtskala vor Teilskala, manifest vor latent als
  Rangregel). Eine engere G1 (`total score`, `total scale`, kein
  Kürzel-Suffix) braucht eine eigene Vorregistrierung und einen ungesehenen
  Prüfdatensatz.
- Die Anzeige in Review und Bericht.
- Die Freiheitsgrade des Prädiktionsintervalls.
- Extraktionslücken (zum Beispiel CAMS-R × PSS in PMC8516329).
