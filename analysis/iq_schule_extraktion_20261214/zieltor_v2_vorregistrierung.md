# Vorregistrierung: Zieltor v2 im Beobachtungspfad (14.12.2026, 23:30)

Festgelegt **vor** der Umsetzung. Anlass ist der Lauf 20261214_223217 (27B):
Er hat 69 r-Zeilen gelesen, aber nur PMC5175510 trägt n. Dazu kam ein
Fehlgriff: Bei PMC13230833 ging die Zeile „körperliche Aktivität ↔
Schulleistung“ als IQ-Zeile durch.

## Regeln

1. **Exposition nur in den Variablen.** Die Exposition wird nur in
   `outcome` und `comparison` der Zeile geprüft, nicht im Zitat. Das Zitat
   ist oft eine ganze Tabellenzeile oder ein ganzer Satz.
   - Expositionswörter sind die spezifischen Phrasen der Expositionsfamilie,
     etwa IQ, intelligence quotient, general intelligence, cognitive
     ability, intelligence test.
   - Einzelwörter wie „cognitive“ oder „abilities“ und Zeitphrasen wie
     „early childhood“ zählen nicht mehr. Greift keine Familie, bleibt das
     bisherige Verhalten.
2. **Leistungstests zählen als Schulleistung.** Die Entscheidung des
   Nutzers liegt vor. Ist die Outcome-Familie „bildung“ aktiv, zählen auch
   standardisierte Leistungstests. Gemeint sind reading comprehension,
   reading, math/mathematics, arithmetic, spelling, literacy, numeracy,
   written calculation und AC-MT. IQ- und Intelligenz-Subtests sind nie
   Outcome.
3. **Fallzahl aus dem Studientext.** Trägt eine r-Zeile kein n, wird n aus
   Titel und Abstract der Quelle übernommen. Die Bedingung: Es gibt genau
   **einen** eindeutigen Wert.
   - Gezählt werden „N = 212“ sowie „212 (university) students,
     participants, children, adolescents, pupils, subjects, individuals,
     schoolchildren“.
   - Mehrere verschiedene Werte bedeuten Abstinenz, ebenso kein Wert.
   - Die übernommene Zahl wird als `n_quelle = abstract` markiert.

## Abnahme (In-Sample, Lauf 20261214_223217, DB-Kopie)

Ein Prüfset gibt es hier nicht. Gemessen wird auf dem Lauf, aus dem die
Regeln stammen. Das Ergebnis ist deshalb **deskriptiv**, keine
Validierung.

- **Muss:** Keine Zieltor-Zeile mit einer Exposition, die nicht IQ oder
  kognitive Fähigkeit ist. Jede Zeile wird von Hand gegen ihr Zitat
  geprüft.
- **Muss:** Jedes übernommene n steht wörtlich im Abstract der Studie.
- **Bericht:** k, die gepoolten r-Werte und die Liste der verworfenen
  IQ-Zeilen mit Grund.
- **Bekannt vor der Regel:** Gelesen hatte ich die Abstracts von PMC9465416
  („212 university students“) und PMC13230833 („221 adolescents“). Die
  Abstracts von PMC9036222 und PMC7589140 hatte ich nicht gelesen.
