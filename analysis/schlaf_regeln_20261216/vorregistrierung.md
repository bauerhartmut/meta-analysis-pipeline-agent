# Vorregistrierung: drei Zieltor-Regeln aus dem IQ-Projekt

Stand: 16.12.2026, geschrieben während Lauf `schlafqualitaet/20261216_110525`
in „Suche und Screening“ stand. Bis zum Commit dieser Datei wurde keine
extrahierte Zeile, kein Effektwert und kein Volltext dieses Laufs gelesen.
Bekannt waren nur die Telemetrie (Modell `gwdg/glm-5.3`, Lexikon-Übersetzung,
höchstens 20 Studien) und die Trefferzahlen der Vorschau (eng 183, weit 688).

## Ausgangslage

Der Lauf ist **ohne** die Regeln gestartet. Geprüft wird deshalb offline: auf
einer Kopie der Lauf-DB wird `_zielzeilen` einmal ohne und einmal mit jeder
Regel ausgeführt (gleiche `begriffe.json`, gleiche Quellentexte aus Titel und
Abstract). Gemessen wird nur der Unterschied zwischen den beiden Ausgaben. Das
Vorgehen ist dasselbe wie bei `filter_v3_abnahme.py`.

Die Fehlfälle aus dem IQ-Projekt (PMC13230833, PMC5175510, PMC12470879)
dienen nur als Regressionstests. Als Validierung zählen sie nicht, denn die
Regeln wurden an ihnen entworfen.

## Die drei Regeln

Jede Regel hängt an einem eigenen Schalter in `research_agent/meta/
orchestrator.py`. Alle drei Schalter stehen auf `False`, bis die Abnahme
unten bestanden ist.

### Regel A: Variablenpaar-Bindung (`VARIABLENPAAR_AKTIV`)

Nur im Beobachtungspfad, nur für Zeilen mit `effect_type == "r"`.

- **Bisher:** Das Outcome-Tor prüft `outcome` **oder** `quote`. Die
  Exposition prüft `outcome` und `comparison`.
- **Neu:** Auch das Outcome muss in den **Variablenfeldern der Zeile**
  stehen, also in `outcome` oder `comparison`. Der Treffer allein im Zitat
  zählt nicht mehr.
- **Grund im Ausschluss:** „Korrelation nennt das Outcome nicht (Zeile)“.
- **Anlass:** In PMC13230833 kamen Outcome-Wörter nur im Zitat vor. Die
  Variablen der Zeile waren körperliche Aktivität und kognitive Fähigkeit.

### Regel B: Fachspezifische Leistungsmaße (`FACHNOTEN_AKTIV`)

Nur wenn die Outcome-Familie `bildung` greift, also nicht bei Stress.

- **Neu:** Zu `_LEISTUNGSTESTS` kommen Fachnoten und Fachscores. Das Muster
  ist ein Schulfach aus einer festen Liste, gefolgt von `score`, `grade`,
  `mark` oder `achievement`, jeweils auch im Plural.
- **Fachliste:** mathematics, math, maths, arithmetic, reading, writing,
  spelling, language, English, Arabic, German, French, Spanish, Chinese,
  science, biology, chemistry, physics, history, geography.
- **Zusätzlich:** `GPA`, `grade point average` und `school grades`.
- **Anlass:** PMC5175510 („Mid-year Arabic score“) fiel aus dem Tor.

### Regel C: Teilgruppen-Schutz beim Abstract-n (`TEILGRUPPEN_N_AKTIV`)

Nur im Beobachtungspfad, nur wenn die Zeile kein eigenes n hat und n aus
dem Abstract käme.

- **Neu:** Kein Abstract-n, wenn `outcome`, `comparison` oder `quote` der
  Zeile einen Teilgruppenmarker enthält. Die Zeile bleibt dann ohne n
  (`GRUND_KORRELATION`) und kann in der Review mit belegtem n korrigiert
  werden.
- **Marker:**
  - Wörter: boys, girls, male(s), female(s), men, women, subgroup,
    subsample, stratified, migrant, migration background, native,
    first-year, freshmen, sophomore(s), junior(s), senior(s).
  - Muster: `grade \d+`, `year \d+`, `sample \d+`, `study \d+`, `cohort \d+`,
    `wave \d+`, `group [A-Z\d]`, `aged? \d+`.
- **Anlass:** PMC12470879. Dort galt r für die Teilgruppe mit
  Migrationshintergrund, gepoolt wurde mit dem Gesamt-n aus dem Abstract.

## Abnahme auf Lauf 20261216_110525

### Stichprobe

Die Stichprobe steht vor dem Lesen fest: alle Zeilen, deren Status (Kandidat
oder verworfen) oder deren n sich durch eine Regel ändert. Dazu kommen alle
Zeilen, die ohne Regeln in die Review gelangen. Gezogen wird nichts, es gibt
keine Auswahl über bekannte Treffer.

### Handprüfung

Jede Zeile der Stichprobe wird gegen den Volltext geprüft.

- **Regel A:** Sind die beiden korrelierten Variablen Schlafqualität (PSQI
  oder sleep quality) und wahrgenommener Stress (PSS oder perceived stress)?
  Ergebnis ist „richtiges Paar“, „falsches Paar“ oder „unklar“.
- **Regel C:** Gilt r für die Gesamtstichprobe, deren n im Abstract steht?
  Ergebnis ist „Gesamt“, „Teilgruppe“ oder „unklar“.

„Unklar“ zählt bei beiden Regeln gegen die Regel.

### Kriterien

**Regel A**

- **Muss:** Die Regel entfernt **keine** Zeile mit richtigem Paar.
- **Soll:** Mindestens eine entfernte Zeile hat ein falsches Paar.
- Entfernt die Regel gar nichts, ist sie hier „nicht prüfbar“.

**Regel C**

- **Muss:** Nach der Regel trägt **keine** Review-Zeile ein Abstract-n zu
  einem Teilgruppen-r.
- **Soll:** Höchstens ein Drittel der blockierten Zeilen ist in Wahrheit
  „Gesamt“. Abstinenz kostet Daten, ist aber kein Fehler.
- Blockiert die Regel nichts, ist sie hier „nicht prüfbar“.

**Regel B**

Bei Stress als Outcome greift die Familie `bildung` nicht. Die Regel ist in
diesem Lauf **voraussichtlich nicht prüfbar**. Ein fehlender Treffer gilt
nicht als Bestätigung. Sie bleibt aus, bis ein Lauf mit Notenbezug sie prüft.

### Entscheidung

- **Muss und Soll erfüllt:** Der Schalter geht mit eigenem Commit auf
  `True`.
- **Muss erfüllt, „nicht prüfbar“:** Der Schalter bleibt `False`, das wird
  dokumentiert.
- **Muss verfehlt:** Der Schalter bleibt `False`, und die Regel wird
  überarbeitet und neu vorregistriert.

## Nicht Teil der Regeln

- **Vorzeichenrisiko:** Ein höherer PSQI-Wert heißt schlechterer Schlaf, ein
  höherer PSS-Wert mehr Stress. Erwartet ist also ein positives r. Berichtet
  eine Studie eine Schlafqualitätsskala, auf der „höher = besser“ gilt, kehrt
  sich das Vorzeichen um. Das wird in der Review je Zeile geprüft und
  vermerkt. Eine automatische Regel dafür ist hier nicht vorregistriert.
- **Population:** Die Query schränkt nicht auf Studierende ein. Studien mit
  anderer Population werden in der Review abgelehnt. Gezählt wird das als
  „Population passt nicht“, nicht als Regelwirkung.

## Abweichung 1 (16.12.2026, 12:28, vor Einsicht in Zeilen)

Lauf `20261216_110525` (`gwdg/glm-5.3`) wurde um 12:03 abgebrochen. Das
Modell war überlastet („All instances … at max capacity“, 503 und leere
Antworten), und die Extraktion kam nicht voran. Mit Freigabe des Nutzers
wurde der Lauf neu gestartet:

- **Neuer Lauf:** `20261216_120450`, Modell `gwdg/qwen3.5-397b-a17b`. Das
  Modell ist nur im Speicher des Startskripts gesetzt; die Studio-Einstellung
  bleibt unverändert.
- **Andere Query:** Diesmal gelang die Modellübersetzung. Gesucht wurde
  `"sleep quality"` AND `"perceived stress"` (1087 Treffer) statt
  `"PSQI"` AND `"PSS"` (183 Treffer).
- **Volltexte:** 57 aus dem Cache, 58 neu geladen, 1 fehlgeschlagen.

Die Abnahme gilt für den neuen Lauf. Regeln, Stichprobe und Kriterien
bleiben unverändert. Bis zu diesem Eintrag wurde keine Zeile und kein
Effektwert des neuen Laufs gelesen; bekannt war nur die Telemetrie (u. a.
„Zitatrand: 9 Zeilen“).

## Regel D1: Paarwahl im Zitat (Fließtext) (`PAARWAHL_D1_AKTIV`)

Nachgetragen am 16.12.2026 nach Sicht der 3 Review-Zeilen von Lauf
`20261216_120450`. Diese 3 Zeilen sind bekannt. Alle anderen Zeilen des
Laufs waren beim Commit dieses Abschnitts ungelesen.

### Anwendungsbereich

- Nur im Beobachtungspfad.
- Nur auf r-Zeilen, deren Variablenpaar Regel A **nicht** besteht.
- Das Zitat der Zeile ist bereits im Volltext gefunden; ohne Span greift die
  Regel nicht.
- D1 ändert die Extraktion nicht. `extraction.py` bleibt unberührt, es gibt
  keine Modellaufrufe.

### Zerlegung

Das Zitat wird in Paare (Variable 1, Variable 2, Maß, Wert) zerlegt.
Zulässig sind nur diese drei expliziten Muster, jeweils innerhalb eines
Satzes:

1. `between A and B (was|were|of)? (r|ρ|rho) = v`
2. `A and B were (positively|negatively)? correlated (… r|ρ|rho = v)`
3. `A (was|were)? correlated with B (… r|ρ|rho = v)`

Weitere Regeln für die Zerlegung:

- Als Maß gelten nur r und ρ (rho). Kendalls τ, β, OR und alles andere
  zerlegt die Regel nicht. ρ wird als `mass="rho"` markiert.
- Ein Muster mit mehreren Werten (`r = .40 and .35`) gilt als nicht
  eindeutig und wird nicht zerlegt.

### Auswahl

- Jedes Paar wird gegen die Konstrukte der Frage geprüft. Konstrukte sind
  ausschließlich die Begriffe aus `berichte/begriffe.json` des Laufs.
  Exposition sind die Interventionsbegriffe (deutsch und englisch),
  Outcome die Outcome-Begriffe (deutsch, englisch und Synonyme). Neue
  Synonyme kommen nicht hinzu.
- Exposition und Outcome dürfen in beliebiger Reihenfolge stehen. Jedes
  muss in genau einer der beiden Variablen des Paares stehen.
- **Genau ein** Paar trifft beide Konstrukte: Es ersetzt Wert, `comparison`
  und `outcome` der Zeile. Die Zeile trägt dann `paar_quelle="zitat_d1"`
  und `mass` und durchläuft das Zieltor erneut, einschließlich Regel A.
- **Null oder mehr als ein** Treffer: Die Regel abstiniert, und die Zeile
  bleibt verworfen.
- Größe, Vorzeichen und Signifikanz des Werts spielen bei der Auswahl
  keine Rolle.

### Fallzahl

Regel C gilt unverändert. Ein n aus dem Abstract gibt es nur ohne
Teilgruppenmarker in `outcome`, `comparison` oder `quote`.

### Abnahme auf einer Kopie von Lauf 20261216_120450

**Stichprobe:** alle Zeilen, die D1 neu paart. Gezogen wird nichts.

**Handprüfung** gegen den Volltext, je Zeile:

- Sind die beiden Variablen des Paares Schlafqualität und wahrgenommener
  Stress?
- Gehört der Wert zu genau diesem Paar?
- Ergebnis ist „richtig“, „falsch“ oder „unklar“. „Unklar“ zählt als
  „falsch“.

**Muss:** **0** falsche Paare unter allen neu gepaarten Zeilen.

**Soll:** mindestens **3** neu gewonnene, von Hand als richtig bestätigte
Paare.

- **Gezählt wird ohne PMC12235964.** Diese Studie war der Entwicklungsfall
  der Regel. Sie zählt nur als Regressionstest, weder für das Soll noch für
  das Muss.
- Gezählt werden distinkte Studien, nicht Zeilen. Mehrere neu gepaarte
  Zeilen derselben Studie zählen als ein Paar.

**Entscheidung:**

- Muss verfehlt: Der Schalter bleibt aus, und die Regel wird überarbeitet
  und neu vorregistriert.
- Muss erfüllt, aber weniger als 3 Paare: Die Regel gilt als „nicht
  prüfbar“ und bleibt aus.
- Muss und Soll erfüllt: Der Schalter wird mit eigenem Commit
  eingeschaltet.

### Nicht Teil von D1

- **D2:** Korrelationsmatrizen und Tabellen (Zeilenlabel, Spalte,
  Fußnoten). Fall PMC13463745.
- **Mehrpaar-Extraktion im Prompt:** Sie ändert den geschützten Kern und
  braucht Modellaufrufe.

Beides wird gesondert vorregistriert.
