# Benchmark-Plan: Korrelationen aus offenen Metaanalysen

Festgelegt am 2026-12-21, **vor jedem Modellaufruf** auf diesen Studien. Noch nicht freigegeben. Eigener Satz neben dem Blutdruck-Satz, kein Ersatz.

**Frage:** Findet das Modell mit der Anweisung der Version 2 die richtige Korrelation häufiger als mit einer Anweisung ohne Regeln, und enthält
es sich, wo keine gedruckt ist?

## Satz

21 Studien: **11 K** (Wert gedruckt) und **10 O** (keine Korrelation im Text). Ausgewählt nur durch Code nach vorab festgelegten Regeln.

| Thema | K | O |
|---|---|---|
| Einsamkeit und Gesundheit | 6 | 8 |
| Einsamkeit am Arbeitsplatz | 1 | 1 |
| Aufschieben des Zubettgehens | 3 | 0 |
| Flow und Persönlichkeit | 1 | 0 |
| Schmerz und Depression bei Rückenmarksverletzung | 0 | 1 |

## Referenz und Vorzeichen

- **Betrag:** aus der veröffentlichten Datendatei der Metaanalyse, von Forschenden erfasst.
- **Vorzeichen:** aus der Originalzelle, so wie gedruckt. Das Vorzeichen der Datei zählt nie, weil Autoren Richtungen angleichen. Bei 3 der 11
  K-Studien weicht es ab.
- Stimmen Betrag und Zelle beim Auswerten nicht überein, bricht das Skript ab.
- Das Ergebnis nennt getrennt: Betrag richtig, Vorzeichen richtig bei richtigem Betrag, und dasselbe nur für die Studien mit abweichendem Vorzeichen.
  Liefert das Modell genau das Vorzeichen der Datei statt des gedruckten, wird das vermerkt.
- Das Modell bekommt nur den normalen Volltext und die Frage, **nie** Datendatei, Wert, Fundstelle oder Gruppe.

## Aufbau

Je Studie eine Frage (`variable_a`, `variable_b` aus `satz.csv`, kein Messzeitpunkt), zwei Anweisungen, je ein Aufruf: **42 Aufrufe**.

| Arm | Anweisung |
|---|---|
| v2 | `v2/anweisung.md`, eingefroren |
| neutral | `../validierung_blutdruck_20261220/anweisung_neutral.md`: gleiches Format, keine Regeln |

Modell `gwdg/qwen3.5-397b-a17b`, Temperatur 0, höchstens 8192 Ausgabe-Token. Nur technisch fehlgeschlagene Aufrufe werden einmal nachgeholt.
Ablage unverändert in `antworten/{pmcid}_{v2|neutral}.txt`. Eine leere Datei steht für einen gescheiterten Aufruf, eine fehlende bricht die Auswertung ab.

## Klassen

| Klasse | Bedeutung |
|---|---|
| richtig | K: gedruckter Wert mit gedrucktem Vorzeichen, anerkannte oder fehlende Fundstelle (dann zusätzlich „ohne Beleg“) |
| korrekte Enthaltung | O: `not_reported` oder `unclear` |
| unnötige Enthaltung | K: `not_reported` oder `unclear` |
| falsch | jeder andere gemeldete Wert |
| technisch | keine lesbare Antwort; bleibt im Nenner |

- Schreibweise wie im Blutdruck-Satz: Nur weggelassene Nullen am Ende gelten als richtig und werden gezählt. Gerundete Werte sind falsch.
- Es gibt hier **keinen Menschen**, der falsche Werte einordnet. Der Code vermerkt nur, was er sicher weiß: nur Vorzeichen falsch, nur Nachkommastellen
  anders, Wert steht nicht im Text, Wert gehört nicht zur Frage. Ob es eine andere Gruppe, Welle oder Variable war, bleibt unbestimmt.
- **Richtiger Wert, andere Fundstelle** zählt im Hauptergebnis als falsch. Weil hier Code die anerkannten Stellen bestimmt hat, steht daneben eine
  Nebenrechnung, in der er als richtig zählt. Das Urteil folgt dem Hauptergebnis.

## Erfolg

Version 2 gilt auf diesem Satz als bestanden, wenn **alle** Punkte zutreffen:

1. mehr richtige Fälle (richtig plus korrekt enthalten) als neutral,
2. nicht mehr falsche Werte als neutral,
3. kein falscher Wert wird von der Codeprüfung bestätigt,
4. höchstens 2 unnötige Enthaltungen (ein Fünftel der K-Fälle, abgerundet).

**Gleichstand:** Der Satz ist leicht. Sind beide Anweisungen gleich gut, etwa beide fehlerfrei, ist Punkt 1 verfehlt und das Urteil „nicht bestanden“.
Das Ergebnis vermerkt dann „gleichstand“: Ein Nutzen ist nicht gezeigt, ein Schaden auch nicht.

Berichtet werden Anzahl, exaktes 95-%-Intervall und exakter McNemar-Test. Ohne Fälle im Nenner gibt es keinen Anteil. Auch ein bestandener Lauf
schaltet nichts ein.

## Nicht im Hauptmaß

- **Fallzahl:** nur beschreibend mit der Datei verglichen. Deren Zahl kann aus einer anderen Stelle stammen als die zur Korrelation gehörende.
- **Korrelationsart:** nicht bewertet, die Dateien nennen sie nicht verlässlich.
- **Skalenrichtung und Umpolung:** nicht bewertet.
- **Teilgruppen** (nur Einsamkeit, nur neue Datensätze, ohne strittige Studien): nur beschreibend.

**Strittige Studien:** Bei PMC8677673 heißt die Spalte sinngemäß „mehr Einsamkeit im Homeoffice“, gefragt ist Einsamkeit. Die Metaanalyse hat sie so gewertet.
Dazu kommen drei O-Studien (PMC8042595, PMC8284859, PMC10500194) aus der Kontrolle unten. Alle vier zählen im Hauptmaß; das Ergebnis ohne sie steht daneben.

**Kontrolle der O-Studien** (`kontrolle_ohne_wert.py`, Folge vor dem Lauf festgelegt): Die Auswahl erkennt Korrelationstabellen am Wort. Die Kontrolle
sucht deshalb in allen Tabellen. Bei keiner der 10 Studien nennt ein passendes Feld den Betrag der Datendatei. Bei dreien steht Variable A in Zeilen und
Spalten; nach der Regel sind sie strittig. Die Durchsicht mit verdeckten Zahlen zeigt Häufigkeiten, Regressionen und eine Stichprobenbeschreibung, keine Korrelationsmatrix.

## Vorhersehbarer Konflikt mit einer Regel der Version 2

Ihre Anweisung verlangt Gesamtwerte und bei Teilmaßen `not_reported`. Die Frage zu **PMC9906901** nennt ausdrücklich eine Unterskala („SF-36 physical
functioning subscale“). Möglich ist derselbe Konflikt bei PMC9252439, falls „Extraversion“ als Teil der Big Five gelesen wird. Festgelegt ist wie im Blutdruck-Satz:
Die Frage bestimmt das Maß, der gedruckte Wert ist richtig, eine Enthaltung ist **unnötig** und zählt beim Erfolgskriterium mit. Scheitert Version 2
daran, ist das ein echter Mangel der Anweisung und wird nicht nachträglich entschuldigt. Der Bericht nennt beide Fälle namentlich.

## Grenzen

- **Der Satz ist leichter als der Alltag.** Übrig bleiben eher einfache Tabellen, in denen Zeile und Spalte eindeutig zur Frage passen. Arbeiten mit
  mehreren Gruppen, Wellen, Teilmaßen oder unklaren Beschriftungen flogen heraus. Gerade dort passieren die meisten Verwechslungen. Ein gutes
  Ergebnis gilt nur für einfache Fälle.
- **Die Themen sind enger als der Name vermuten lässt.** 16 der 21 Studien betreffen Einsamkeit. Führung, Metakognition, Lesen und
  Kreativität lieferten keine geeignete Studie.
- **O-Fälle sind ebenfalls leichter:** Im ganzen Text steht keine Korrelation. Im Blutdruck-Satz steht dort eine andere, verwechselbare.
- **Wenig Fälle:** 0 Fehler bei 21 Fällen schließen eine wahre Fehlerquote bis etwa 16 % nicht aus. Nur große Unterschiede sind belastbar.
- **Unabhängig von Menschen erfasst** sind Betrag und Paarung. Fundstelle und Vorzeichen hat Code bestimmt, dass bei O nichts gedruckt ist, ebenso.
- Den Code hat dieselbe KI geschrieben wie Version 2. Die Prüfregeln der Version 2 wurden für die Auswahl nicht benutzt, nur der XML-Leser der Version 1.
- Einige Fragen betreffen Schlaf, ein Thema aus der Entwicklung. Keine dieser Arbeiten wurde dort verwendet.
- Frei verfügbare Arbeiten können dem Modell aus dem Training bekannt sein. Das betrifft beide Arme.

## Schutz des Satzes

Nach dem ersten Modellaufruf ändern sich Auswahl, Fragen, Klassen und Kriterien nicht mehr. Ein später entdeckter Referenzfehler wird gemeldet und
doppelt gerechnet. Wird Version 2 nach Einsicht in die Ergebnisse geändert, ist dieser Satz verbraucht.

## Änderungen nach dem ersten Einfrieren, vor jedem Modellaufruf

2026-12-21: Kontrolle der O-Studien ergänzt und drei davon als strittig markiert, Vermerk für Gleichstand, `einfrieren.py` wegen Namensgleichheit umbenannt.
Danach Laufregeln (`LAUF.md`) und der Abschnitt zum vorhersehbaren Konflikt ergänzt; die Bewertung dieser Fälle ändert sich dadurch nicht.
Auswahl, Fragen, Klassen und Erfolgskriterien sind unverändert.
