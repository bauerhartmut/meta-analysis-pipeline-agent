# Vorregistrierung: Konstrukt-Phrasen statt Einzelwörter (Regel K)

Stand: 16.12.2026. Geschrieben vor jeder Messung mit Phrasen-Konstrukten.

## Befund

`literature.pico_begriffe` zerlegt die englische PICO des Laufs (`pico_en`)
in Einzelwörter. In Lauf `20261216_120450` wurde so aus „sleep quality“ das
Paar „sleep“/„quality“ und aus „perceived stress“ das Paar
„perceived“/„stress“. Die Abkürzungen gingen dabei verloren, obwohl sie
zweimal vorliegen:

- in `suchstrategie.pico_original`: „Schlafqualität (PSQI, sleep quality)“
  und „wahrgenommener Stress (PSS, perceived stress)“
- in `suchstrategie.begriffe`: `PSQI` und `PSS`

Die Folgen:

- **Zu breit:** „quality of life“ gilt als Exposition (`abnahme.md`,
  Befund 2).
- **Zu eng:** Tabellen und Sätze, die nur „PSQI“ und „PSS“ nennen, werden
  nicht erkannt. Lesefenster V2 fällt dadurch von 42 auf 34 Studien
  (`lesefenster_ergebnis.md`, Nachtrag).

## Regel K (`KONSTRUKT_PHRASEN_AKTIV`)

Gilt nur im Beobachtungspfad. Der RCT-Pfad bleibt unverändert.

Je Konstrukt entsteht eine Liste `*_phrasen`, für Exposition aus dem Feld
`intervention`, für das Outcome aus `outcome`. Sie wird aus genau diesen
Quellen gebildet:

1. **Englische PICO des Laufs:** das Feld aus `pico_en`, ganz, ohne
   Zerlegung.
2. **Klammerinhalte und Kommateile aus `pico_original`:** jeder Teil, der
   **nicht** deutsch aussieht (`literature.sieht_deutsch_aus`), als Phrase.
3. **Abkürzungen aus `suchstrategie.begriffe`:** Einträge aus 2 bis 6
   Großbuchstaben oder Ziffern, etwa `PSQI` oder `PSS`.

Was nicht in die Liste kommt:

- Die weiteren Synonyme des Modells aus `suchstrategie.begriffe`, etwa
  „sleep disturbance“ oder „psychological stress“. Sie dienen der Suche und
  sind nicht dasselbe Konstrukt.
- Einzelwörter, die nur durch Zerlegung entstehen.

Wie die Liste geprüft wird:

- Phrasen ohne Rücksicht auf Groß- und Kleinschreibung, mit Wortgrenzen.
  Abkürzungen mit Rücksicht auf Groß- und Kleinschreibung, mit Wortgrenzen;
  `PSS-10` trifft also `PSS`.
- **Exposition** = Phrasen von `intervention`. Greift die
  Expositionsfamilie (IQ-Projekt), bleibt sie wie bisher und kommt hinzu.
- **Outcome** = Phrasen von `outcome`. Die kuratierten Listen bleiben
  zusätzlich bestehen: Outcome-Familie, `outcome_synonyme` und
  Leistungstests.
- Ist eine Phrasenliste leer, gilt das bisherige Verhalten.

Wo die Regel wirkt:

- im Zieltor, auf Ebene der Studie (Interventionsfilter) und der Zeile
  (Outcome, Regel A)
- in Regel D1
- im Lesefenster V2

`begriffe.json` speichert die Phrasenlisten, damit Läufe offline
nachgestellt werden können.

## Abnahme (offline, ohne Modell)

### M1: Lesefenster V2

Auf den 61 Gatekeeper-Studien von Lauf `20261216_120450`, gemessen mit
`lesefenster_umsetzung_check.py`. Die Phrasen werden aus der gespeicherten
Strategie des Projekts gebildet.

- **Muss:** mindestens 40 von 47 Studien sind abgedeckt.
- **Soll:** 42 von 47, also die Abdeckung der Messung.

### M2: Zieltor und Regel A

Auf der Kopie von Lauf `20261216_120450`, mit Regel A an und Regel K an.

**Muss**, gegen die Handprüfung in `abnahme.md`:

- Die drei bestätigten richtigen Paare erreichen das Zieltor:
  - PMC12235964 mit r = 0,40
  - PMC13463745 mit r = 0,475
  - PMC13163972 mit ρ = 0,235
- Die zwei falschen Paare bleiben draußen:
  - Burnout mit r = 0,35
  - Achtsamkeit mit r = −0,353
- Jede weitere Änderung am Zieltor gegenüber „Regel A mit Einzelwörtern“
  wird gegen den Volltext geprüft. Dabei darf **kein** falsches Paar neu
  hinzukommen; „unklar“ zählt als falsch.

### M3: Kollisionen (nur beschreibend)

Gezählt werden die Zeilen der Kopie, deren Variablen die
Einzelwort-Konstrukte treffen, die Phrasen-Konstrukte aber nicht. Beispiele
werden aufgelistet, ein Kriterium gibt es dafür nicht.

### M4: Regression

- **Muss:** Alle Tests laufen durch.
- **Muss:** Auf der Kopie `20261215_115030_review2` (IQ-Projekt) mit Regel
  K an verliert das Zieltor keine der drei freigegebenen Zeilen:
  PMC9465416, PMC7589140 und PMC9036222.
- **Soll:** Die Review-Zeilen sind identisch mit der Lage ohne Regel K.
  Jede Abweichung wird dokumentiert.

### Entscheidung

- **Alle Muss erfüllt:** Regel K geht nach Freigabe durch den Nutzer mit
  eigenem Commit an.
- **Muss verfehlt:** Regel K bleibt aus und wird überarbeitet.
- **V2:** Das Lesefenster V2 wird erst eingeschaltet, wenn M1 mit
  eingeschalteter Regel K erfüllt ist.

---

# K2: Überarbeitung nach verfehltem M4 (16.12.2026)

Anlass ist `konstrukte_ergebnis.md`. Die Phrase `academic achievement` traf
„Secondary academic performance“ nicht (PMC9036222, IQ-Projekt).

**Methodischer Status:** Der Fehlfall ist bekannt. Das IQ-Projekt ist für K2
deshalb nur noch ein **Regressionstest** und keine unabhängige Prüfung. Die
unabhängige Prüfung ist der dritte Schlaf-Lauf.

## Änderung gegenüber K (Schalter bleibt `KONSTRUKT_PHRASEN_AKTIV`)

- **Exposition:** unverändert. Phrasen und Abkürzungen nach K, dazu die
  Expositionsfamilie, falls sie greift.
- **Outcome:** Zu den Phrasen nach K kommen hinzu:
  1. **alle Outcome-Begriffe der Strategie** (`suchstrategie.begriffe.
     outcome`), ganz, ohne Zerlegung, zum Beispiel „stress level“ und
     „psychological stress“. Bei der Exposition bleiben die Synonyme des
     Modells weiterhin draußen.
  2. **die Phrasen der ausgelösten Outcome-Suchfamilie**
     (`literature.OUTCOME_SUCHFAMILIEN`, Auslöser wie bisher). Die Familie
     „bildung“ enthält schon „academic performance“, „school performance“,
     „educational attainment“ und weitere. Die gemeinsame Liste wird nicht
     geändert, Läufe ohne K2 bleiben gleich.
  3. wie bisher `outcome_synonyme` und die Leistungstests.
- In `begriffe.json` steht die erweiterte Liste als `outcome_phrasen`.

## Abnahme K2

Kriterien wie bei K (M1 bis M4), mit derselben Grenze, demselben Skript
`konstrukte_abnahme.py` und denselben Kopien.

- **M1:** Muss mindestens 40, Soll 42 von 47.
- **M2:** wie K. Zusätzlich gilt: Jede Zeile, die durch die breitere
  Outcome-Liste neu ins Zieltor kommt, wird von Hand geprüft. Kein falsches
  Paar darf neu hinzukommen.
- **M4 (Regression):** Die drei freigegebenen IQ-Zeilen bleiben im
  Zieltor, und alle Tests laufen durch.

## Entscheidung

- **Alle Muss erfüllt:** Mit Freigabe des Nutzers (erteilt am 16.12.2026
  für den Fall, dass die Prüfung besteht) werden K2 und V2 eingeschaltet,
  jeder Schalter mit eigenem Commit.
- **Muss verfehlt:** Beide Schalter bleiben aus.
