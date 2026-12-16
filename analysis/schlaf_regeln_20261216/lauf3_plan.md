# Plan für den dritten und letzten Lauf „schlafqualitaet“ (16.12.2026)

Dieser Plan steht fest, bevor der Lauf startet. Laut AGENTS.md sind
höchstens 2 bis 3 Netzläufe je Untersuchungsfrage erlaubt; dies ist der
letzte.

## Einstellungen

- **Code-Stand:** Branch sprint48, Commit 75d9b74 oder später, ohne
  Änderungen an der Logik.
- **Schalter:**
  - an: Regel A (`VARIABLENPAAR_AKTIV`), Regel K2
    (`KONSTRUKT_PHRASEN_AKTIV`), Lesefenster V2 (`LESEFENSTER_V2_AKTIV`,
    Budget 32000)
  - aus: Regel B, Regel C, Regel D1
- **Modell:** gwdg/qwen3.5-397b-a17b, eingestellt nur im Speicher des
  Startskripts. Die Einstellungen im Studio bleiben unverändert.
- **max_studien:** 50, bisher 20.
- **Suchstrategie:** eigene Begriffe, `quelle = bearbeitet`, mit
  `population_in_query = true`. Die Begriffe für Intervention und Outcome
  sind dieselben wie in Lauf 20261216_120450, neu ist nur der
  Population-Block „students“ ODER „undergraduates“.
  - Enge Query mit 218 Treffern (gezählt am 16.12.2026, vor dem Start):
    `(TITLE_ABS:"sleep quality" OR (TITLE_ABS:sleep AND TITLE_ABS:quality))
    AND (TITLE_ABS:"perceived stress" OR (TITLE_ABS:perceived AND
    TITLE_ABS:stress)) AND (TITLE_ABS:"students" OR
    TITLE_ABS:"undergraduates") AND OPEN_ACCESS:Y AND HAS_FT:Y`
  - Zum Vergleich ohne Population: 1088 Treffer.
- **Modus:** hybrid. Die Review-Entscheidungen trifft der Nutzer.

## Was ausgewertet wird

Keine Muss-Kriterien, nur Beschreibung. Ausgewertet wird nach Abschluss
der Review, ohne erneuten Lauf.

1. **Trichter:** Treffer, Volltexte, Studien im Gatekeeper mit Korrelation,
   gelesene Studien, Studien mit Zeilen, Zeilen im Zieltor, Review,
   gepoolt.
2. **Unabhängige Prüfung von K2 und V2:**
   - Bei wie vielen gelesenen Studien mit Zielstelle lag die Zielstelle im
     Lesefenster? Gemessen wird mit dem Messskript.
   - Wie viele Zeilen im Zieltor hat der Nutzer abgelehnt, und warum?
3. **Neue Kollisionen:** Zieltor-Zeilen, deren Konstrukte nicht zu
   „Schlafqualität“ und „wahrgenommenem Stress“ passen. Diese Zeilen werden
   von Hand gezählt.
4. **Ergebnis:** k, gepooltes r, KI nach HKSJ und I². Bei k < 3 wird keine
   Aussage zur Effektstärke gemacht.

## Start

Lauf `20261216_142219` wurde am 16.12.2026 um 14:22 gestartet, HEAD
`0ca73a4`.

Vorab geprüft:

- `MINDEST_TREFFER` ist 3, die enge Query gilt also.
- Das gespeicherte Design ist `beobachtung`.
- Die K2-Phrasen sind gesetzt: sleep quality, PSQI, perceived stress, PSS,
  stress level, psychological stress.
- Die Schalter stehen wie oben, und `research_agent/` hat keine lokalen
  Änderungen.
- Das Log bestätigt: Die Strategie wurde übernommen (bearbeitet), die enge
  Query hat 218 Treffer.

Nachtrag zu Auswertungspunkt 3, festgelegt vor jeder Auswertung: Der Block
„students“ trifft auch Schülerinnen und Schüler, und das Zieltor prüft die
Population nicht. Deshalb werden Zieltor-Zeilen, deren Population keine
Studierenden sind, getrennt gezählt. Sie gelten weder als Erfolg noch als
Fehler von K2 oder V2.
