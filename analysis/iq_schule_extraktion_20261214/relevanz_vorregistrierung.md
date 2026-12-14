# Vorregistrierung: Auswahl nach Relevanz (14.12.2026)

Festgelegt **vor** der ersten Rangierung. Es wurde noch kein Score berechnet.

## Bewertungsregel (Beobachtungspfad, deterministisch)

Je Volltext, der die Vorprüfung besteht:

- **E** (Exposition in Titel/Abstract): 2 Punkte, wenn ein Expositionswort im
  Titel steht; 1 Punkt, wenn es nur im Abstract steht; sonst 0.
  - Expositionswörter sind die Interventionsbegriffe ohne Zeit-, Alters- und
    Richtungswörter, ergänzt um die Such-Familie
    (`EXPOSITIONS_SUCHFAMILIEN`).
- **O** (Outcome in Titel/Abstract): gleiche Punkte für Outcome-Begriffe der
  Frage plus `OUTCOME_SUCHFAMILIEN`.
- **K**: Zahl der gedruckten Korrelationszeilen, deren Zeile oder
  Tabellen-Caption ein Expositionswort trägt, gedeckelt bei 3.
- **Übersichtsarbeit**: Steht im Titel „review“, „meta-analy…“ oder
  „systematic“, wird die Arbeit nicht ausgewählt. Der Grund wird angegeben.
  Sie würde Primärstudien doppelt zählen.
- **Sortierung**: (E > 0 und O > 0) absteigend, dann K, dann E + O, dann
  rohe Trefferzahl, dann Jahr.

Die Gewichte sind nicht auf einzelne bekannte Studien abgestimmt. Das gilt
ausdrücklich auch für PMC5175510.

## Prüfrahmen

- **Korpus:** die 64 PMC-Volltexte des Laufs 20261214_151250.
- **Ersatz für das Abstract:** Volltextanfang (4000 Zeichen), wie in der
  Diagnose.
- **Labels:** `relevanz_labels.json`. Sie werden per mechanischer Titelregel
  vergeben, bevor gerangiert wird.
- **Titelregel für „themennah“ (T):**
  - Der Titel nennt Intelligenz, IQ, intelligence quotient, cognitive
    ability/abilities, general ability oder WISC. Ausgenommen sind
    „emotional“ und „multiple intelligences“.
  - Der Titel nennt außerdem eine Schulleistung: academic
    achievement/performance/success/underachievement, school performance,
    student achievement oder achievement scores.
  - Es ist keine Übersicht (review, meta-analy…, systematic).
  - Die Analyseeinheit ist nicht ausdrücklich aggregiert (z. B.
    Bundesländer oder Schulbezirke im Titel).
- **Vergleich:** die 20 Studien, die der Lauf ausgewählt hat (alte
  Sortierung nach 2x2-Treffern), gegen die neuen Top 20.

## Abnahmekriterium

1. Unter den neuen Top 20 sind mindestens 8 T-Titel. Die alte Auswahl hat 2.
2. Unter den neuen Top 20 ist keine Übersichtsarbeit.
3. Berichtet werden die volle Rangliste und die Ränge von PMC5175510 (Label F,
   weil IQ nicht im Titel steht) und PMC10850557 (Label F, aggregiert).

## Bekannte Schwäche

Die Labels beruhen auf den Titeln, und E und O lesen ebenfalls den Titel.
Teile der Abnahme sind daher zirkulär. Was die Abnahme eigentlich prüft:
Die Zahl der rohen r-Zeilen darf die Auswahl nicht mehr bestimmen, und
Übersichtsarbeiten fallen heraus. Das Ergebnis ist In-Sample. Ob ein Lauf
damit auf k ≥ 2 kommt, zeigt erst ein Netzlauf.
