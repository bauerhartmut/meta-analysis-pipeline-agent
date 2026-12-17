# Vorregistrierung: Gleichstandsregel im Zieltor (Regel G)

Stand: 17.12.2026. Geschrieben vor jeder Messung mit Regel G. Gemessen
wird erst nach dem Commit dieser Datei.

## Anlass

Lauf 1 von achtsamkeit-und-stress (`20261217_104623`,
`analysis/achtsamkeit_20261217/ergebnis_lauf1.md`) zeigt: Bei 4 von 9
gepoolten Studien hatten mehrere Kandidaten denselben Rang nach Regel I,
aber verschiedene r. Gewählt wurde dann die zuerst gelesene Zeile.

| Studie | Fall (DB-Kopie von Lauf 1) |
|---|---|
| PMC8516329 | Vier FFMQ-Facetten × PSS (DES −0,321, AWA −0,367, NJ −0,483, NR −0,182), keine FFMQ-Gesamtskala. Gewählt: DES. Die Tabelle druckt CAMS-R × PSS = −0,686; diese Zeile wurde **nicht extrahiert**. |
| PMC13645706 | Zwei PSS-Dimensionen (PS_SE −0,70, PS_H −0,54), keine PSS-Gesamtskala. Gewählt: PS_H. |
| PMC13856045 | Manifest −0,381 und „(latent variables)“ −0,411. Gewählt: manifest, aber nur über die Reihenfolge. |
| PMC13506468 | −0,39 (n = 253) und −0,44 (n = 252). Laut Volltext ist −0,44 die latente Korrelation aus der CFA, aber das steht nicht im Variablentext. Gewählt: −0,39, und zwar über das größere n. |

**Methodischer Status:** Diese vier Studien sind die Entwurfsfälle. Im
Offline-Test zählen sie nur als Regressionstests, nicht als Bestätigung.
Die scharfe Prüfung kommt im nächsten neuen Projekt (Abschnitt
„Validierung“).

## Abgrenzung: Extraktionslücke ist nicht Gegenstand von Regel G

Regel G ordnet nur Zeilen, die extrahiert wurden und das Zieltor erreicht
haben. Sie kann keine Zeile wählen, die in der DB fehlt.

- **PMC8516329** ist für Regel G ein Fall „nicht lösbar (Extraktion)“. Die
  gedruckte Gesamtskala CAMS-R × PSS fehlt in der DB.
- Selbst wenn sie extrahiert wäre, gewänne nach Regel I2 weiterhin eine
  FFMQ-Facette. Die FFMQ-Facette hat Instrumentwert 2, CAMS-R × PSS nur 1,
  weil CAMS-R kein Kerninstrument ist.
- Die Frage „Gesamtmaß eines Nicht-Kerninstruments oder Facette eines
  Kerninstruments“ beantwortet Regel G ausdrücklich **nicht**. Regel I2
  behält Vorrang. Die Frage wird separat als offener Punkt geführt.
- Fälle dieser Art zählen in der Abnahme und in der Validierung **nicht**
  als Fehler von Regel G. Sie werden getrennt als Extraktionslücke gezählt.
- Ebenso nicht lösbar ist **PMC13506468**: Das Merkmal „latent“ steht nur
  im Fließtext vor dem Zitat, nicht im Variablentext.

## Regel G (`GLEICHSTAND_AKTIV`, Standard aus)

Die Regel gilt nur im Beobachtungspfad und nur für r-Zeilen, die alle
bisherigen Tore bestanden haben (Regeln A, K2, I an). Der RCT-Pfad bleibt
unverändert.

Geprüft wird wie bei Regel I nur der **Variablentext** (`outcome` und
`comparison`), nicht das Zitat.

### G1: Gesamtskala vor Teilskala (Präferenz, kein Ausschluss)

Jede Zeile bekommt einen **Skalenwert** von 0, 1 oder 2.

- **0 (Teilskala).** Mindestens eines gilt:
  - Ein Wort aus `subscale(s)`, `sub-scale(s)`, `facet(s)`,
    `dimension(s)`, `domain(s)`, `component(s)` (PSQI-Komponenten). Ausnahme: `facet` direkt nach `five`. Das
    ist der Name „Five Facet Mindfulness Questionnaire“, also eine
    Gesamtskala.
  - Eine Abkürzung mit Suffix `[A-Z]{2,}[-_][A-Z]{1,4}`, zum Beispiel
    `FFMQ-DES` oder `PS_H`. Nicht als Teilskala zählen die Suffixe `T`,
    `TOT` (Gesamtwert), `R` (revidierte Fassung) und `SF` (Kurzform).
    Ziffern sind Versionsangaben (`PSS-10`, `DASS-21`) und zählen nicht.
- **2 (Gesamtskala).** Kein Teilskalenmerkmal, und eines gilt:
  - ein Wort aus `total`, `overall`, `global`, `composite`, `sum score`
  - Suffix `T` oder `TOT` an einer Abkürzung (`FFMQ_T`, `CPSS-T`)
- **1 (neutral):** sonst.
- **Mischfall:** Hat eine Zeile ein Teilskalenmerkmal und ein
  Gesamtmerkmal, gilt 0. Ein Beispiel ist „CPSS-T and Observing
  (Mindfulness facet)“: Gesamtwert Stress, aber Facette Achtsamkeit.

### G2: manifest vor latent (Präferenz, kein Ausschluss)

**Latent** ist eine Zeile, wenn ihr Variablentext eines davon enthält:
- `latent`
- `CFA` (nur als ganzes Wort in Großbuchstaben)
- `SEM` (nur als ganzes Wort in Großbuchstaben)
- `structural model` oder `structural equation model`
- `disattenuat…`
- `corrected for attenuation` oder `corrected for unreliability`

Alle übrigen Zeilen gelten als manifest.

### G3: verbleibender Gleichstand wird ausgewiesen, nicht entschieden

- Ein **Gleichstand** liegt vor, wenn zwei Kandidaten in den
  **inhaltlichen** Rangteilen übereinstimmen: `einig`, `instrumentwert`,
  `nullter_ordnung`, `skalenwert` und `manifest`. Zusätzlich muss sich ihr r
  um mehr als 0,005 unterscheiden.
- `direkt` (Wortlaut oder Synonym) und `groesse` (n) bestimmen weiter den
  Gewinner. Sie heben einen Gleichstand aber nicht auf: Ein Unterschied von
  einer Person ist kein inhaltlicher Grund.
- Dann bleibt die bisherige Wahl: Die zuerst gelesene Zeile gewinnt. Die
  Studie wird aber als **Gleichstand** vermerkt, mit gewählter Zeile und
  allen Alternativwerten.
- **Prüfbarer Ort:** ein Feld `gleichstand` an der Zeile, die `_zielzeilen`
  zurückgibt, in `research_agent/meta/orchestrator.py` (versioniert). Es
  enthält eine Liste mit id und r der Alternativen.
- Die Anzeige in Review oder Bericht ist ein eigener späterer Schritt. Wenn
  sie eine geschützte Datei berührt, braucht sie ein Patch-Dokument.
- Der Vermerk ändert weder Auswahl noch Pooling. Er ist ein Prüfhinweis für
  die Review.
- Eine inhaltliche Wahl unter Teilskalen trifft das System nicht, also wird
  der Hinweis abstiniert statt geraten.

### Neue Rangfolge je Studie

- **Mit Regel I (bisher):** `(einig, instrumentwert, nullter_ordnung,
  direkt, groesse)`
- **Mit Regel G:** `(einig, instrumentwert, nullter_ordnung, skalenwert,
  manifest, direkt, groesse)`
- G1 und G2 stehen bewusst **nach** I2 und I3. Regel G entscheidet nur, wo
  Regel I gleichsteht.

## Erwartung vor der Messung

Abgeleitet aus den bekannten Entwurfsfällen, nicht gemessen:

| Studie | Erwartung mit Regel G |
|---|---|
| PMC13856045 | gewählt bleibt −0,381, jetzt aber über G2 |
| PMC10987724 | weiterhin r = −0,83 (Gesamtskalen-Zeile) |
| PMC8516329 | Wert unverändert (alles Facetten), Gleichstand vermerkt; Extraktionslücke |
| PMC13645706 | Wert unverändert (alles Dimensionen), Gleichstand vermerkt |
| PMC13506468 | unverändert −0,39 (über n), Gleichstand vermerkt mit −0,44 |

## Abnahme offline (ohne Modell, ohne Netz)

Die Prüfung läuft auf DB-Kopien, mit den Regeln A, K2 und I an. Verglichen
werden die Zieltore mit Regel G aus und mit Regel G an. Als
Kontrollbedingung muss das Zieltor mit G aus die Review-Zeilen des
jeweiligen Laufs exakt reproduzieren (`basis_reproduziert`). Tut es das
nicht, ist die Abnahme für diesen Datensatz ungültig, und das wird
berichtet.

Datensätze, festgelegt vor jeder Messung:

| Kürzel | Lauf | Status für Regel G |
|---|---|---|
| A1 | achtsamkeit-und-stress `20261217_104623` | Entwurfsdaten |
| S3 | schlafqualitaet `20261216_142219` | Entwurfsdaten für Regel I, für G ungesehen |
| S1, S2 | schlafqualitaet `20261216_110525`, `20261216_120450` | für G ungesehen |
| IQ | einfluss-von-iq-auf-schulleistung-2 `20261215_115030_review2` | Regression |

DB-Kopien werden per `sqlite3`-Backup erzeugt, nicht per Dateikopie, weil
S1 WAL-Dateien hat.

Für S1 und S2 gilt als Basis das Zieltor mit G aus, weil diese Läufe nicht
unter den heutigen Regeln liefen. `basis_reproduziert` entfällt dort und
wird als „nicht anwendbar“ ausgewiesen.

### M1 Regression bei den Entwurfsfällen (Muss)

- **PMC13856045:** Die gewählte Zeile ist nicht latent und hat r = −0,381.
- **PMC10987724:** Die gewählte Zeile hat r = −0,83.
- **PMC8516329, PMC13645706 und PMC13506468:** Der Wert ist unverändert,
  und das Feld `gleichstand` ist gesetzt (G3).

### M2 Keine Verschlechterung (Muss)

- In A1, S3 und IQ ist das Zieltor für alle übrigen Studien der Review
  identisch (Vergleich über die id der Zeile).
- **Jede Abweichung** in A1, S3, S1, S2 und IQ wird gegen den Volltext
  geprüft.
  - Muss: Keine Abweichung ist schlechter belegt als die bisherige Zeile.
    „Unklar“ zählt als schlechter.
  - Jede Abweichung wird einzeln dokumentiert.
- Keine Studie verliert durch Regel G ihre Zeile. G schließt nichts aus;
  ein Verlust wäre ein Fehler.

### M3 Klassifikationsgüte der Merkmale (Muss)

- Geprüft werden alle Zeilen in den Review-Studien von A1, S3 und IQ sowie
  die Studien mit Abweichung aus S1 und S2.
- Jede Zeile mit Skalenwert 0, Skalenwert 2 oder dem Merkmal latent wird
  am Variablentext und, wenn nötig, am Volltext geprüft.
- **Muss:** Keine Gesamtskala ist als Teilskala markiert, und keine
  manifeste Korrelation ist als latent markiert.
- Falsche Gesamt-Markierungen werden gezählt und berichtet. Sie sind kein
  Muss, weil 2 nur gegen 0 und 1 bevorzugt.

### M4 Beschreibung (kein Kriterium)

- Verteilung der Skalenwerte und der Latent-Markierungen über alle r-Zeilen
  der fünf Kopien
- Zahl der Gleichstands-Vermerke je Datensatz, mit Alternativwerten
- Zahl der Studien, deren Zeile sich durch G ändert
- Extraktionslücken (gedruckte Gesamtskala nicht in der DB), soweit bei der
  Prüfung von M2 und M3 aufgefallen. Sie werden nicht systematisch gesucht.

### M5 Tests (Muss)

- Die volle Testsuite läuft durch.
- Der RCT-Pfad ist unberührt: Die fünf RCT-Berichte sind byteidentisch zum
  Stand vor Regel G.

## Entscheidung

- **M1, M2, M3 und M5 erfüllt:** Der Schalter wird nach Freigabe durch den
  Nutzer mit eigenem Commit eingeschaltet.
- **Ein Muss verfehlt:** Die Regel bleibt aus und wird überarbeitet. Eine
  überarbeitete Regel braucht eine neue Vorregistrierung.

## Validierung im nächsten neuen Projekt (festgelegt vor dessen Lauf)

- Jede Umwahl durch G1 oder G2 im ersten Lauf des nächsten Projekts wird
  gegen den Volltext geprüft. Ebenso jeder Gleichstands-Vermerk aus G3.
- **Muss:** keine Fehlentscheidung. Als Fehlentscheidung zählt:
  - eine Teilskala, die einer gedruckten und extrahierten Gesamtskala
    vorgezogen wurde
  - eine latente Korrelation, die einer extrahierten manifesten vorgezogen
    wurde
  - eine Umwahl auf eine schlechter passende Zeile
- Extraktionslücken zählen getrennt, nicht als Fehler von G.
- Gibt es dort keinen einzigen Fall, gilt die Regel als „nicht geprüft“.
  Sie bleibt dann an, und die Prüfung geht ans übernächste Projekt.

## Nicht Gegenstand dieser Vorregistrierung

- **Freiheitsgrade des Prädiktionsintervalls.**
  - Die Pipeline rechnet mit t bei k − 2 Freiheitsgraden (Code:
    `pi_df = k - 2`). `metafor::predict()` rechnet nach Knapp-Hartung mit
    k − 1.
  - k − 2 gilt als gängige Konvention. Die Literaturangabe wird im
    eigenen Schritt geprüft, nicht hier aus dem Gedächtnis gesetzt.
  - Die Pipeline-Konvention bleibt. Sie wird in einem eigenen Schritt im
    Bericht benannt und in die Gegenrechnung aufgenommen.
  - Das geschieht in einem eigenen Commit, unabhängig von Regel G.
- **Konstrukt- und Populationsleck** (DASS-Stress über „psychological
  stress“; Schülerinnen und Schüler über „students“): eigener späterer
  Punkt.
