# Vorregistrierung: Instrumentwahl im Zieltor (Regel I)

Stand: 16.12.2026. Geschrieben vor jeder Messung mit Regel I.

## Anlass

Lauf 3 (`20261216_142219`, `lauf3_ergebnis.md`) hat zwei Studien mit
abweichenden Maßen in die Review gebracht. Beide Zeilen hat der Nutzer
freigegeben.

| Studie | Fall | Belegt in der DB-Kopie von Lauf 3 |
|---|---|---|
| PMC10594478 | Gewählt wurde AIS × PSS mit r = 0,441. | Es gibt 6 r-Zeilen: AIS × PSS (0,441, zweimal), **PSQI × PSS (0,531, zweimal)** und zwei partielle Korrelationen „controlling …“ (0,26 AIS, 0,279 PSQI). Bei gleichem Rang gewinnt im Zieltor die zuerst gelesene Zeile. |
| PMC13362819 | Gewählt wurde PSQI × ΔPSS mit r = 0,33, also Veränderungswerte aus einer einarmigen Prä-Post-Studie. | Es gibt 2 r-Zeilen, beide mit „ΔPSS“ im Vergleich. |

**Methodischer Status:** Beide Studien sind die Entwurfsfälle der Regel. Im
Offline-Test zählen sie nur als Regressionstests, nicht als Bestätigung. Die
scharfe Prüfung kommt im nächsten neuen Projekt (Abschnitt „Validierung“).

## Regel I (`INSTRUMENTWAHL_AKTIV`, Standard aus)

Die Regel gilt nur im Beobachtungspfad und nur für r-Zeilen, die alle
bisherigen Tore bestanden haben (Regel A und Regel K2 an). Der RCT-Pfad
bleibt unverändert.

Geprüft wird nur der **Variablentext** einer Zeile: `outcome` und
`comparison`. Das Zitat zählt nicht, weil Fließtext, der von Änderungen
spricht, keine Variable beschreibt.

### I1: Veränderungswerte ausschließen

- Eine r-Zeile wird verworfen, wenn ihr Variablentext einen dieser Marker
  enthält:
  - `Δ` oder `∆`
  - `change in`, `change score(s)`, `changes in`
  - `difference score(s)`
  - `pre-post` bzw. `pre–post`
  - `from baseline`
- Grund im Protokoll: „Korrelation von Veraenderungswerten (Regel I1)“.
- Ausschluss heißt: Die Zeile erreicht die Review nicht. Bleibt einer
  Studie danach keine Zeile, fehlt die Studie in der Review. Sie steht dann
  mit diesem Grund in der Liste der verworfenen Zeilen.

### I2: Kerninstrumente bevorzugen (keine Ausschlussregel)

- **Kerninstrumente** sind die Abkürzungen in den K2-Phrasen
  (`intervention_phrasen`, `outcome_phrasen`). Es zählen nur Einträge, die
  `_ABKUERZUNG` erfüllen, zum Beispiel `PSQI` und `PSS`.
- **Instrumentwert** einer Zeile: die Zahl der Konstrukte (Exposition,
  Outcome), deren Kerninstrument im Variablentext steht. Er ist 0, 1 oder 2.
  Beispiele: PSQI × PSS ergibt 2, AIS × PSS ergibt 1.
- Der Instrumentwert entscheidet nur zwischen Zeilen **derselben Studie**.
  Eine Zeile ohne Kerninstrument bleibt zulässig, wenn die Studie keine
  andere hat (zum Beispiel PMC12554725 mit AIS × PSS-14).

### I3: nullter Ordnung vor partiell (Schutzregel für I2)

- **Partiell** ist eine Zeile, wenn ihr Variablentext `controlling`,
  `controlled for`, `adjusted`, `partial` oder `covariat` enthält.
- Ohne I3 könnte I2 eine partielle PSQI-Zeile einer unbereinigten
  vorziehen.
- I3 ist eine Präferenz, kein Ausschluss.

### Neue Rangfolge je Studie

- **Bisher:** `(einig, direkt, groesse)`
- **Mit Regel I:** `(einig, instrumentwert, nullter_ordnung, direkt,
  groesse)`
- Bei Gleichstand bleibt die bisherige Regel: Die zuerst gelesene Zeile
  gewinnt.

## Abnahme offline (ohne Modell, ohne Netz)

Geprüft wird auf der DB-Kopie von Lauf 3, mit Regel A an und Regel K2 an.

### M1 Regression bei den Entwurfsfällen (Muss)

- PMC10594478: Gewählt wird PSQI × PSS mit **r = 0,531**, also die Zeile
  nullter Ordnung.
- PMC13362819: Keine Zeile erreicht die Review, weil I1 sie verwirft.

### M2 Keine Nebenwirkung auf die übrigen 18 Studien (Muss)

- Die Zeilen im Zieltor sind für alle anderen 18 Studien der Review
  identisch. Verglichen wird über die id der Zeile.
- **Jede Abweichung wird gegen den Volltext geprüft.**
  - Muss: Keine Abweichung ist schlechter belegt als die bisherige Zeile.
    „Unklar“ zählt als schlechter.
  - Jede Abweichung wird einzeln dokumentiert.
- Zusätzlich gilt: Keine Studie, die bisher in der Review stand, verliert
  durch I1 ihre einzige Zeile. Ausgenommen ist PMC13362819.

### M3 Beschreibung (kein Kriterium)

- Wie viele r-Zeilen der gesamten Lauf-Kopie verwirft I1? Liste mit
  Variablentext.
- Wie viele Studien bekommen durch I2 oder I3 eine andere Zeile?

### M4 Regression IQ-Projekt (Muss)

- Auf der Kopie `20261215_115030_review2`, mit Regel I an:
  - Die drei freigegebenen Zeilen bleiben im Zieltor (PMC9465416,
    PMC7589140, PMC9036222).
  - Das Zieltor ist identisch mit der Lage ohne Regel I. Jede Abweichung
    wird dokumentiert.
- Alle Tests laufen durch.

### Folge-Sensitivität (nur beschreibend)

Gepoolt wird mit den 20 freigegebenen Zeilen und den Änderungen aus M1:
PMC10594478 mit 0,531, PMC13362819 entfällt. Das entspricht der Variante
S1b ohne PMC13362819. Gerechnet wird, um zu zeigen, wie die Regel auf das
Ergebnis von Lauf 3 gewirkt hätte. Ein Kriterium ist das nicht.

## Entscheidung

- **M1, M2 und M4 erfüllt:** Der Schalter wird nach Freigabe durch den
  Nutzer mit eigenem Commit eingeschaltet.
- **Ein Muss verfehlt:** Die Regel bleibt aus und wird überarbeitet.

## Validierung im nächsten neuen Projekt (festgelegt vor dessen Lauf)

- Jede Zeile, die Regel I im ersten Lauf des nächsten Projekts verwirft
  oder umwählt, wird gegen den Volltext geprüft. Das ist im Lauf-Log und in
  `begriffe.json` nachvollziehbar.
- **Muss:** keine Fehlentscheidung. Als Fehlentscheidung zählt:
  - eine Querschnittskorrelation, die als Veränderungswert verworfen wurde
  - eine Umwahl auf ein schlechter passendes Instrument
- Gibt es dort keinen einzigen Fall, gilt die Regel als „nicht geprüft“.
  Sie bleibt dann an, und die Prüfung geht ans übernächste Projekt.
