# Warum der IQ-Schulleistungs-Lauf keine Zahl liefert

Lauf: `data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/laeufe/20261214_151250`
(Modus hybrid, max. 20 Studien). Diagnose read-only auf einer DB-Kopie mit
`diagnose.py`; alle Zahlen stehen in `diagnose.json`.

## Kurzfassung

Das Modell **hat extrahiert**: 277 Zeilen (237 distinkte Werte) aus 15 von
20 Volltexten. Verloren gingen sie danach, in der Auswertung. Die Auswertung
ist fest auf **RCT mit dichotomem Endpunkt (2x2-Tafel)** gebaut. Die Frage ist
beobachtend; die Studien drucken Korrelationen und Regressionsgewichte.
Drei Sperren wirken nacheinander, **jede allein reicht für 0 Zeilen**:

| # | Sperre | Ort | Wirkung im Lauf |
|---|---|---|---|
| 1 | Outcome-Tor | `meta/orchestrator.py::_zielzeilen` | 142 Zeilen (zum Teil berechtigt: EEG, BMI, Selbstkonzept) |
| 2 | Interventions-/Kontrolltor (Titel/Abstract) | ebenda, `_KONTROLLE` | 122 + 13 Zeilen |
| 3 | 2x2-Pflicht: `events`/`events_control` je Arm | ebenda | **277 von 277**, wenn 1 und 2 abgeschaltet sind |

Dazu kommen 9 Zeilen in Quarantäne (Zitat nicht zeichengleich). Sie stehen
im Review doppelt: 286 Abstinenzeinträge bei 277 Zeilen.

## Befunde im Einzelnen

**1. Die gelesenen Werte passen nicht zum Auswertungspfad.** Effekttypen: beta
134, r 77, other 58, OR 2, z 2, mean_diff 2, d 2. `events` und `events_control`
sind in **keiner** Zeile befüllt (0/277). Der echte Torcode mit abgeschalteten
PICO-Toren verwirft alle 277 mit „keine Ereigniszahlen für beide Arme“.

**2. Das Designflag erreicht die Auswertung nicht.** Die Suchstrategie erkennt
richtig `design = beobachtung`, `rct_filter = false`. Der Hinweis lautet sogar:
„das Pooling braucht meist Korrelationen“. Verwendet wird das Flag aber nur in
`_suchplan_aus_strategie` (RCT-Filter aus der Abfrage). Protokoll
(`00_protokoll.md`: „randomisierte kontrollierte Studie“, „dichotomer
Endpunkt“), Gatekeeper (`Ereignisse/N`-Paare) und `_zielzeilen` bleiben im
RCT-2x2-Modus. `pooling.py` hätte einen Fisher-z-Pfad für r (Z. 325), den
`_zielzeilen` aber nie erreicht.

**3. Das Interventionstor prüft das falsche Wort.** Aus der PICO-Intervention
`early childhood IQ` macht `pico_begriffe` die Wörter `["early", "childhood"]`.
`IQ` fällt als zu kurz heraus, die Comparison `IQ` wird zu `[]`. Das Tor fragt
also nur, ob im Abstract „early“ oder „childhood“ steht, und nicht, ob IQ
vorkommt. Das ist der Grund für die 122 Verwerfungen „Studie nennt die
Intervention nicht“.

**4. Das Kontrolltor setzt einen Kontrollarm voraus.** `_KONTROLLE` sucht
placebo/control/sham/usual care. Beobachtungsstudien haben keinen Kontrollarm.
Im Volltextanfang trifft das Muster 1 von 20 Quellen.

**5. Der Gatekeeper wählt nach 2x2-Mustern, nicht nach Relevanz.**
Eingeschlossen wurde, was viele `x/N`-Paare im Ergebnisfenster hat. Darunter
sind Studien zu EEG-Power, Sensorik bei Autismus/ADHS, Migration und
Bundesland-Intelligenz.

## Was ein Korrelationspfad heute fände (kontrafaktisch)

33 r-Zeilen mit n stammen aus 5 Quellen. Wirklich IQ→Schulleistung ist
**nur PMC5175510**: IQ-Perzentil gegen Arabisch r = 0,299 und Arithmetik
r = 0,186, n = 407. Durch die Doppellektüre sind das 4 Zeilen, aber **2
distinkte Werte aus 1 Studie**. Die übrigen r sind thematisch daneben (BMI–IQ,
Fehlzeiten, psychosoziale Skalen, Bundesland-Daten). Die 134 beta-Werte sind
adjustierte Koeffizienten und ohne weitere Arbeit nicht mit r poolbar. Eine
Tor-Korrektur allein liefert also **keine** Metaanalyse. Ebenso nötig ist eine
engere Suche.

## Nebenbefunde

- PMC7422740: `TypeError: '<=' not supported between 'float' and 'NoneType'`
  (4 Modellaufrufe, 0 Zeilen). Das ist ein Codefehler, kein Lesefehler.
- 0 Zeilen trotz Volltext: PMC6198503, PMC12812794, PMC13570906,
  PMC13241175. Nur hier hat das Modell tatsächlich nichts gelesen.
- `unbekannter Effekttyp 'd'` (2 Zeilen), obwohl ein d→g-Pfad existiert.
- Die Nachstellung des Tors mit dem echten Code ergibt 142/124/11 statt
  142/122/13 im Lauf. Der Grund: Die Abstracts der Suchantwort stehen nicht in
  der DB. Ersatzweise wurde `sources.content` verwendet.

## Nicht getan

Es gab keinen Netzlauf und keine Codeänderung. Die Tore sind in
`meta/orchestrator.py` (getrackt) implementiert. Eine Änderung braucht
Freigabe.

## Nachtrag: Korrelationspfad gebaut, Abnahme offline (14.12.2026)

Umgesetzt (ohne Netzlauf, `pooling.py` unverändert):

- **Wortfilter:** `IQ` bleibt erhalten (`literature._begriffe_aus`,
  `reading.outcome_muster`). Intervention ist jetzt `[early, childhood, IQ]`,
  Comparison `[IQ]`.
- **Designflag:** `suchstrategie.design` wird über `begriffe["design"]`
  weitergereicht und erreicht so auch den zweiten Aufruf nach der Freigabe.
- **Beobachtungspfad:**
  - Das Protokoll beschreibt Kohorte bzw. Querschnitt, r mit n und Fisher-z.
  - Der Gatekeeper sucht gedruckte Korrelationen (`r = .30`) oder
    Korrelationstabellen unter einer Caption, die mit „Correlation…“ beginnt.
  - Das Zieltor lässt nur r mit n > 3 durch und braucht die Exposition in der
    Zeile. Zeit- und Alterswörter wie `early` oder `childhood` zählen dabei
    nicht. Ein Kontrolltor gibt es nicht.
  - Die Armprüfung entfällt.
  - Die Stichprobe wird als Gesamt-n gespeichert.
  - Der Pool wird nach r zurücktransformiert (tanh).

Ergebnis auf der DB-Kopie mit dem echten Code (`diagnose.json`,
`korrelationspfad`):

| Grund | Zeilen |
|---|---|
| Outcome nennt nicht die Frage | 142 |
| Studie nennt die Intervention nicht | 77 |
| Effekttyp `beta` nicht poolbar | 30 |
| Effekttyp `other` nicht poolbar | 12 |
| Korrelation ohne Fallzahl | 11 |
| Korrelation nennt die Exposition nicht | 1 (PMC10850557, Bildungspolitik je Bundesland) |
| **Zielzeile** | **1**: PMC5175510, IQ-Perzentil gegen Arabisch, r = 0,299, n = 407 |

k = 1 bedeutet: Es gibt keinen Pool. Das ist das richtige Ergebnis, kein
Fehler. Vor der Verschärfung des Expositionstests lief die Zeile aus
PMC10850557 durch (`early` aus „early tracking“) und ergab einen falschen Pool
mit k = 2.

Der Gatekeeper-Detektor findet PMC5175510 erst mit der Tabellenerkennung, denn
die Studie druckt r nur in Table 5. Er trifft 35 von 64 PMC-Volltexten dieses
Laufs, ist also eine Anwesenheitsprüfung und keine Relevanzprüfung. Die
Auswahl sortiert weiter nach der Trefferzahl.

Näherung: Die DB enthält keine Abstracts. `quellen` ist deshalb Titel plus
Volltextanfang (4000 Zeichen). Im Lauf werden Titel und Abstract der
Suchantwort verwendet.

## Nachtrag 2: Ende-zu-Ende-Probe von `finalisiere` (Scratch-Kopie)

`e2e_probe.py` fügt auf einer zweiten Scratch-Kopie die synthetische Zeile
`SYNTH-1` ein (PMC9036222, r = 0,40, n = 300). Sie ist ein **Testdatum,
keine Lesung**, und dient nur dazu, k = 2 zu erzwingen. Danach läuft
`finalisiere` mit `llm=None` und ohne R.

Ergebnis:

- k = 2.
- Stichproben mit n = 407 und n = 300 werden gespeichert, `fehler` ist leer.
- `lauf_ergebnis.json` enthält `skala = fisher_z` und `g = None`.
- Die Bezeichnungen sind richtig: `05_validierung.md`, Audit-Tabelle und
  Manuskript nennen Fisher-z und r, nirgends g.
- Der Probelauf hat einen Fehler im Manuskript aufgedeckt (`TypeError`,
  doppeltes `+`). Er ist behoben.

Offen: Der 2x2-Methodenabsatz im Manuskript bleibt stehen. Davor steht der
Hinweis, dass er für diesen Lauf nicht gilt. Die Review-Oberfläche erhält
`effect`/`n`/`scale` jetzt in den Zeilendaten. Ob sie diese Felder auch
anzeigt, ist nicht geprüft.

## Nachtrag 3: Suche und Auswahl nach Relevanz (14.12.2026)

### Suche (Query-Builder 3, nur `design = beobachtung`)

- Die Zeitwörter fallen aus dem Expositionsblock (`early childhood IQ` wird
  zu `IQ`).
- Die weite Abfrage bekommt eigene Such-Familien. Für die Exposition sind das
  intelligence quotient, general intelligence, intelligence test und
  (general) cognitive ability. Für das Outcome sind es school/academic
  achievement/performance, educational attainment, school grades und GPA.
- Die Tor-Messbegriffe (math, reading, percentile) gehören nicht in die Suche.
- Messung mit drei Zählabfragen bei Europe PMC
  (`suche_messung_20261214.txt`):

  | Abfrage | Treffer |
  |---|---|
  | eng | 61, so viele wie bisher; die alte Modellabfrage enthielt `IQ` schon |
  | weit, mit nacktem `intelligence` | 1110 (emotional/artificial intelligence), verworfen |
  | weit, bereinigt | 466 |

- Für diese Frage wählt der Lauf weiter die enge Abfrage (61 ≥ Mindestzahl).
  Die Suche ist hier nicht der Engpass.
- Die Versionserhöhung erzwingt, dass ein neuer Lauf die neue Abfrage
  verwendet.

### Auswahl (vorregistriert in `relevanz_vorregistrierung.md`, Commit 4409663)

Ergebnis (`relevanz_abnahme.json`, In-Sample, 64 Volltexte, davon 32 mit
gedruckter Korrelation geeignet):

| Kriterium | Soll | Ist | |
|---|---|---|---|
| T-Titel in den Top 20 | ≥ 8 | **7** (alt: 2) | **verfehlt** |
| Übersichtsarbeiten in den Top 20 | 0 | 0 | erfüllt |
| Rang PMC5175510 | berichten | 2 | |
| Rang PMC10850557 | berichten | **1** | |

Warum Kriterium 1 verfehlt wird:

- **7 von 16 T-Studien werden gar nicht ausgewählt.** Der
  Korrelationsdetektor findet bei ihnen keine gedruckte Korrelation:
  PMC10532248, PMC7422740, PMC9583534, PMC9539936, PMC10453080, PMC9785841,
  PMC6963451. Sie drucken Regressionen oder Korrelationsmatrizen ohne
  Caption „Correlation…“, oder sie sind Essays. Das ist der größte Hebel,
  aber er muss neu vorregistriert werden.
- **PMC10850557 bleibt auf Rang 1.** Im Titel stehen „cognitive ability“ und
  „student achievement“. Dass die Daten auf Bundesländer aggregiert sind,
  erkennt der Score nicht. Das Zieltor verwirft die Zeile später trotzdem
  (Exposition fehlt in der Zeile), aber sie belegt einen Platz unter den 20
  ausgewählten Studien.

Den Score habe ich nach der Messung nicht nachjustiert. Er ist aktiv, weil
er auf demselben Maß klar besser abschneidet als die alte Sortierung nach
Trefferzahl (7 gegen 2 T-Titel, keine Übersicht). Das vorregistrierte Ziel
erreicht er aber nicht.

## Nachtrag 4: Korrelationsdetektor v2 (vorregistriert, 4fc32b7)

Was v2 ändert:

- **Caption vor der Tabelle:** Eine kurze Zeile mit „correlat…“ (höchstens
  250 Zeichen) zählt jetzt auch dann als Caption, wenn sie nicht mit
  „Correlation“ beginnt. Sie muss aber direkt, höchstens 2 Zeilen, vor einer
  Tabelle stehen, und die Tabelle muss mindestens 3 Koeffizientenzellen
  haben. Typischer Fall: „Means, standard deviations, and
  intercorrelations“.
- **Fließtext:** Zusätzlich werden `rs`, `r_s` und `ρ` erkannt.

Ablauf: Vorregistrierung (4fc32b7). Danach Annotation der Prüfstichprobe
(284aa8b). Die Commit-Nachricht nennt dort „7 Y, 13 N“, richtig sind laut
JSON 6 Y und 14 N. Erst danach habe ich v2 auf dem Entwicklungsset entworfen
und die Abnahme gerechnet. Die Schwelle von 3 Koeffizientenzellen kam nach
der ersten Abnahme hinzu. Auslöser war ein vorhandener Unit-Test (ein
Fließtextsatz vor einer p-Wert-Tabelle), nicht das Prüfset. Die neu
gerechnete Abnahme ist gleich geblieben.

Ergebnis (`detektor_abnahme.json`, alt = c8489c5):

| | TP | FN | FP | TN | Recall |
|---|---|---|---|---|---|
| alt | 6 | 0 | 1 | 13 | 1,0 |
| neu | 6 | 0 | 1 | 13 | 1,0 |

- **Formal bestanden:** Kriterium 1 über die Klausel „Recall = 1,0“,
  Kriterium 2 mit FP 1 ≤ 1 + 1.
- **Inhaltlich ohne Aussage:** Schon der alte Detektor erreicht auf der
  Prüfstichprobe Recall 1,0. Ein Unterschied zwischen den Fassungen lässt
  sich dort nicht messen.
- **Der „FP“ ist ein Annotationsfehler:** PMC9796500 druckt `r = −0.08` und
  `r = .94`, getrennt durch geschützte Leerzeichen. Die ASCII-Suche bei der
  Annotation hat das übersehen. Die committete Annotation bleibt unverändert.
  Korrigiert lautet das Ergebnis für beide Detektoren TP 7 und FP 0.
- **Entwicklungsset (deskriptiv):** 2 der 7 Fehlschläge werden jetzt erkannt
  (PMC9583534, PMC9539936). Die übrigen 5 drucken kein r: Regressionen, MDS,
  Chi-Quadrat oder Essay. Texte mit Treffer: 35, jetzt 38 von 64.
- **Relevanz-Rangliste mit v2 (In-Sample):** Weiterhin 7 T-Titel in den
  Top 20. Die 2 neu erkannten Studien rücken nicht unter die ersten 20, weil
  ihre Korrelationszeilen kein Expositionswort tragen (Matrixkürzel wie
  „MA“ oder „IPA“). PMC10850557 bleibt auf Rang 1.

Schluss: v2 schadet nicht und findet 2 echte Matrizen mehr. Der Engpass der
Auswahl liegt aber nicht mehr im Detektor. Er liegt (a) in Studien, die kein
r drucken, und (b) in der fehlenden Erkennung aggregierter Daten wie
PMC10850557.

Hinweis zu den Artefakten: In `relevanz_labels.json`,
`relevanz_abnahme.json` und `suche_messung_20261214.txt` sind einzelne
Wörter aus Studientiteln durch `[geschwaerzt]` ersetzt. Grund ist die
Sperrliste des Repos (`scripts/export_regeln.py`). Labels, Scores und
Ränge ändert das nicht, denn keines dieser Wörter ist ein Expositions- oder
Outcome-Begriff.

## Nachtrag 5: Regel gegen aggregierte Daten (vorregistriert, ea12d70)

**Regel** (`_AGGREGAT` in `research_agent/meta/orchestrator.py`, nur im
Beobachtungspfad): Ein Kandidat wird nicht ausgewählt, wenn Titel oder
Abstract eine **ausdrückliche** Aggregationsformel enthalten. Als solche
zählen:

- „at/to the X level“
- „at the level of (N) Xs“
- „X-level data/analyses/correlations/means/scores“
- „ecological study/analysis/design/correlation/relationship/association“

X ist dabei eine Gebietseinheit: Land, Bundesland, Provinz, Bezirk,
Schulbezirk, County, Gemeinde, Census Tract oder Stadt.

Bewusst **nicht** ausgeschlossen werden bloße Ländernennungen („data from
77 countries“), „ecological validity“, „at the school level“ (Zufallseffekt
in Mehrebenenmodellen) und „at the national level“. Der Grund steht in
`03_gatekeeper.md`, der RCT-Pfad bleibt unverändert.

**Ablauf:**

1. Vorregistrierung (ea12d70).
2. Annotation aller 53 Prüftexte (b40401d): 1 A, 52 I, 0 U.
3. Entwurf auf dem Entwicklungsset.

**Ergebnis** (`aggregat_abnahme.json`):

| Prüfset (53) | TP | FN | FP | TN |
|---|---|---|---|---|
| Regel | 1 | 0 | 0 | 52 |

- **Kriterium 1** (FP ≤ 1): bestanden mit 0 von 52.
- **Kriterium 2** (jeder A-Text): formal bestanden, 1 von 1. **Dieser
  Treffer ist nicht unabhängig.** „census tract“ kommt im Entwicklungsset
  nicht vor. Ich habe es in die Liste der Gebietseinheiten aufgenommen, als
  ich den A-Fall im Prüfset (PMC8934574, „at the census tract level“) aus der
  Annotation schon kannte. Belastbar ist damit nur Kriterium 1. Auch dort
  gilt eine Einschränkung: Die Abstracts der Prüftexte waren mir von der
  Annotation bekannt.
- **Entwicklungsset (deskriptiv):** 3 Texte ausgeschlossen.
  - PMC10850557: „at the level of 16 states“
  - PMC4274497: „Ecological Study“
  - PMC9994354: „to the country level“ (PISA-Länderdaten, N = 77)
- **Rangliste:** PMC5175510 steht jetzt auf Rang 1 (vorher Rang 2,
  PMC10850557 auf Rang 1). In den Top 20 stehen weiter 7 T-Titel; das
  Kriterium ≥ 8 aus Nachtrag 3 bleibt verfehlt. PMC9994354 trug selbst das
  Label T und fällt nun zu Recht heraus.
- **Messskript angeglichen:** `relevanz_abnahme.py` rechnete die Eignung mit
  der alten Bedingung (nur Übersicht). Es nutzt jetzt wie der Gatekeeper das
  Feld `grund`.

## Nachtrag 6: Lauf 20261214_223217 (27B) und Zieltor v2 (vorregistriert, dbb22f1)

**Lauf:** Modell `hessian.ai/Qwen3.8-27B`, übernommen aus den
Studio-Einstellungen.

- **Kandidaten:** 145, aus der engen Abfrage (61 Treffer) und der
  Zweitabfrage (480 Treffer, davon 84 Datensätze).
- **Gelesen:** Top 20.
- **Extrahiert:** 199 Zeilen, davon 69 r. Kein Fehlschlag beim Lesen.
- **Pool:** keiner. Der Lauf wartet im Hybridmodus auf die Review.

Nachgerechnet auf einer DB-Kopie: Das Modell hat die IQ-Korrelationen
gelesen. Verloren gingen sie danach im Code:

- 24 r-Zeilen ohne n
- Leistungstests (AC-MT, Lesen) nicht als Outcome erkannt
- ein Fehlgriff: bei PMC13230833 lief die Exposition über das Zitat statt
  über die Variablen

**Zieltor v2:**

1. Die Exposition wird nur in Outcome und Vergleich der Zeile geprüft,
   anhand der Phrasen der Expositionsfamilie.
2. Standardisierte Leistungstests zählen als Schulleistung. Das hat der
   Nutzer entschieden.
3. Fehlt n in der Zeile, wird es aus Titel und Abstract übernommen, aber
   nur bei einem einzigen eindeutigen Wert. Es wird als `reported` mit
   `n_quelle = abstract` markiert. `pooling.py` bleibt unverändert.

**Probe** (`zieltor_v2_probe.py`, In-Sample, deskriptiv):

| Studie | Zeile | r | n (Herkunft) |
|---|---|---|---|
| PMC9465416 | IQ ↔ academic achievement | 0,18 | 212 (Abstract) |
| PMC7589140 | IQ ↔ AC-MT written calculation | 0,22 | 82 (Abstract) |
| PMC5175510 | IQ percentile ↔ Mid-year Arabic | 0,299 | 407 (Zeile) |
| PMC9036222 | Cognitive ability T1 ↔ GPA T3 | 0,39 | 1964 (Abstract) |
| PMC13230833 | Cognitive abilities ↔ academic performance | 0,439 | 221 (Abstract) |

Ergebnis: **k = 5, r = 0,32** (REML 0,23–0,41; HKSJ 0,18–0,45), I² = 75 %.

Muss-Kriterien:

- Alle 4 übernommenen n stehen wörtlich im Abstract.
- Alle 5 Zeilen nennen IQ oder kognitive Fähigkeit als Variable.
- Die beiden Matrixwerte habe ich am Tabellenkopf geprüft: Spalte 2 = IQ
  bzw. Spalte 3 = cognitive abilities.
- Keine Quarantänezeile ist im Pool.

Einschränkungen:

- **In-Sample:** Die Regeln entstanden an diesem Lauf.
- **Gesamt-N statt Paar-N:** Das Abstract-N ist die Gesamtstichprobe. Für
  das Korrelationspaar kann es kleiner sein (PMC9036222 hat drei Wellen über
  fünf Jahre), dann ist der Standardfehler zu klein.
- **Heterogene Populationen:** darunter Frühgeborene (PMC7589140),
  Kinder mit hohem BMI (PMC13230833) und Studierende (PMC9465416).
- **Zeilenwahl je Studie deterministisch:** Bei PMC7589140 fiel sie auf
  written calculation (0,22), nicht auf reading comprehension (0,28).
- **Folge der Phrasenregel:** Eine Aggregatzeile mit „State cognitive
  ability“ besteht jetzt das Zeilentor. Solche Studien hält nur die
  Auswahlregel `_AGGREGAT` fern.

## Nachtrag 7: Review der 5 Zeilen und Fallzahl aus der Tabelle (15.12.2026)

**Gegenprüfung gegen den Volltext.** Geprüft habe ich, also Claude, nicht
die menschliche Review. Die Freigabe in der Oberfläche steht noch aus.

| Studie | r | n im Pool | Befund |
|---|---|---|---|
| PMC9465416 | 0,18 | 212 | ✓ 220 Bögen zurück, 8 ungültig |
| PMC7589140 | 0,22 | 82 | ✓ 22 + 60 Kinder |
| PMC5175510 | 0,299 | 407 | ✓ n aus der Zeile |
| PMC9036222 | 0,39 | 1964 | ✗ Tabellen-n der Note: 421 |
| PMC13230833 | 0,439 | 221 | ✓ auch in der Tabellenunterschrift |

**PMC9036222 nachgerechnet:** Mit n = 421 statt 1964 bleibt der Pool fast
gleich. r geht von 0,321 auf 0,318, das HKSJ-KI liegt bei 0,18–0,45, und I²
sinkt von 75 % auf 68 %.

**Review-Oberfläche (c2f0b2f).** Bei Korrelationszeilen ist n jetzt
korrigierbar. Eine Korrektur gilt nur mit Textbeleg: Die Zahl muss als
ganze Zahl im Volltext stehen. Sie wird als `n_quelle = hand` markiert.

**Tabellenregel (vorregistriert, 28ed704).** Die In-Sample-Abnahme steht in
`tabellen_n_abnahme.json`. Ihr Muss-Kriterium ist **nicht erfüllt**:
PMC9036222 bleibt bei 1964.
- Grund: Das Modell zitiert dort den Fließtextsatz, nicht die
  Tabellenzeile. Die Regel greift nur für Zitate in einer Pipe-Tabelle.
- Die anderen beiden Tabellenzitate haben keine N-Spalte. Die Regel
  abstiniert dort korrekt; eine falsche Zuordnung gab es nicht.
- Die Regel bleibt deshalb deaktiviert (`TABELLEN_N_AKTIV = False`).
- Sie wird nicht nachträglich auf den Entwicklungsfall angepasst. Eine
  Erweiterung auf Fließtextzitate bräuchte eine eigene Vorregistrierung.
- Die Out-of-Sample-Messung erfolgt offline auf einer Kopie der 397B-DB,
  als Vollerhebung nach der Vorregistrierung.

**Menschliche Review und Finalisierung (15.12.2026, 09:30 UTC).** Die Review
lief auf der Laufkopie `20261214_223217_zieltor_v2`.
- Vier Zeilen wurden freigegeben (`human_approved`).
- PMC9036222 wurde korrigiert (`human_edited`): n = 421, `n_quelle = hand`.
- Ergebnis (In-Sample, k = 5): r = **0,318**, 95 %-KI (HKSJ) 0,179–0,445,
  I² = 68,2 %, τ² = 0,0096 (z-Skala), Q = 12,58 (df = 4, p = 0,0135).
- Quelle: `berichte/metaanalyse_volltext.md` der Kopie.
- Offen: Der Methodenabsatz des Manuskripts nennt noch die
  2x2-Volltextprüfung. Das ist nur Text, die Zahlen sind nicht betroffen.

## Nachtrag 8: Offline-Klärung nach dem 397B-Lauf, Filter v3 (vorregistriert, 869bcce)

**Korrektur zu Nachtrag 6/7.** Das In-Sample-Ergebnis k = 5 (r = 0,318)
hätte der echte Lauf so nicht geliefert.
- Meine Proben nutzten als Quellentext Titel plus die ersten 4000 Zeichen
  des Volltexts. Der echte Lauf nutzt Titel plus Abstract.
- Im echten 27B-Lauf blockierte der Interventionsfilter auf Studienebene
  vier Studien: PMC9036222, PMC13230833, PMC11051028 und PMC13701648. Zwei
  davon (PMC9036222 und PMC13230833) sind Teil des k = 5-Pools.
- Ihre Abstracts sagen „cognitive ability“, nicht „IQ“.
- Die Nachstellung mit echten Abstracts (Europe PMC) und engen Begriffen
  reproduziert beide echten Läufe exakt (`filter_v3_abnahme.json`).

**(c) Abweichende Auswahl (5 von 20 gleich).** Die Ursache ist eine Störung
bei Europe PMC, nicht das Modell.
- Alle 12 Studien, die nur der 27B-Lauf auswählte, scheiterten im
  397B-Lauf am Volltextabruf: 11× Timeout, 1× HTTP 502.
- Ohne Volltext blieben im 397B-Lauf 46 Studien, im 27B-Lauf 21.
- Die Relevanzwerte der 56 gemeinsamen Studien sind in beiden Läufen
  identisch.
- **Folge:** Der 397B-Lauf ist kein sauberer Modellvergleich. Das Urteil
  „397B ist restriktiver“ ist **nicht belegt**: Die 16 leeren Studien hat
  27B größtenteils nie gelesen.

**(a) Interventionsfilter, Regel 1.** Im Beobachtungspfad zählt jetzt auch
die Expositionsfamilie.
- Szenario eng, 27B-Kopie: 3 → 5 poolbare Studien.
- Szenario eng, 397B-Kopie: 1 → 2.
- Muss erfüllt: Alle vier neu zugelassenen Studien führen „cognitive
  ability“ als Variable. Grenzfall: Bei PMC13701648 ist sie Outcome, nicht
  Exposition. Die Zeilenprüfung des Zieltors v2 bleibt als zweite Hürde.

**(b) Zitatrand, Regel 2.**
- 28 Zeilen bekommen einen Span: 8 im 27B-Lauf (PMC7589140) und 20 im
  397B-Lauf (PMC5175510).
- Muss erfüllt: Alle 28 Spans treffen die Wertzeile.
- PMC5175510 kommt im 397B-Lauf trotzdem nicht in den Pool. Die Zeilen
  tragen kein n, und das Abstract nennt mehrere Zahlen („407 students
  (210 … and 197 …)“). Die Regel abstiniert hier korrekt.
- Abweichung von der Vorregistrierung: Die Markierung `zitat_rand = 1`
  für nicht gerettete Zeilen ist nicht umgesetzt. `study_effects` hat
  diese Spalte nicht, und die Tabelle liegt in der geschützten Datenbank.
  Gerettete Zeilen meldet stattdessen das Lauf-Log.

**Regel 3.** Der Lauf schreibt `berichte/begriffe.json`. Die Modellbegriffe
der beiden bisherigen Läufe sind verloren. Deshalb arbeitet die
Nachstellung mit dem Ersatzszenario „eng“.

**Einordnung.** Beide Regeln sind an diesen Läufen entstanden. Die Abnahme
ist deskriptiv. Erst ein neuer Lauf ist eine Prüfung an neuen Daten.

## Nachtrag 9: Volltextabruf mit Lauf-Cache und Nachlauf (15.12.2026)

**Ausgangslage:** `abrufen` versucht jeden Abruf bereits bis zu 5-mal, mit
Backoff 2/5/12/25 s, zusammen etwa 45 s. Der Ausfall bei Europe PMC hielt
länger an. Im 397B-Lauf fehlten 47 Volltexte, im 27B-Lauf 22.

**Neu:**
- **Cache über Läufe.** Vor dem Abruf sucht der Lauf den Text in den
  `fulltext/`-Ordnern früherer Läufe desselben Projekts. Übernommen wird
  er nur ab 5000 Zeichen, dieselbe Schwelle wie beim eigenen Cache. Das
  Ergebnis trägt dann `herkunft = anderer_lauf`.
- **Nachlauf.** Gescheiterte Abrufe werden nach 30 s Pause einzeln
  wiederholt, mit Zeitlimit 30 s je Lesevorgang und 120 s gesamt. Scheitert
  auch der Nachlauf, nennt der Fehler beide Gründe.
- **Log.** Der Lauf meldet die Herkunft der Volltexte: Cache, anderer Lauf,
  Abruf, Nachlauf oder Fehler.

**Nachgerechnet:** Der Cache hätte im 397B-Lauf 43 der 47 fehlenden
Volltexte übernommen.

**Tests:** 5 neue, volle Suite 2184 bestanden, 2 übersprungen.

## Nachtrag 10: Finaler Lauf 20261215_115030 (27B), finalisiert 12:47 UTC+1

Details: `lauf_final_pruefung.md`.

**Review durch den Nutzer:**
- 4 Zeilen wurden freigegeben.
- PMC9036222 wurde korrigiert auf n = 421 (`hand`).
- Ergebnis (k = 5): r = **0,298**, 95 %-KI (HKSJ) 0,195–0,395, I² = 51,5 %.
- Die unabhängige Gegenrechnung in R `metafor` stimmt überein; die größte
  Abweichung ist 2,9e-06.

**Einschränkung:** Zwei der fünf gepoolten Zeilen sind nach der Prüfung
gegen den Volltext fehlerhaft. Finalisiert wurde vor der Prüfempfehlung.
- **PMC13230833, r = 0,306:** körperliche Aktivität ↔ kognitive Fähigkeit,
  also nicht IQ ↔ Schulleistung.
- **PMC12470879, r = 0,31:** Teilgruppe mit Migrationshintergrund
  (n ≈ 375), gepoolt mit dem n der Gesamtstichprobe (695).
- Ohne diese beiden Zeilen (k = 3): r = 0,278, HKSJ −0,04 bis 0,54.
  Gerechnet ist das mit dem Pooling-Modul auf denselben Werten, nicht im
  Lauf.

**Lücken für eine künftige Vorregistrierung:**
1. Das Zieltor prüft nicht, ob die Exposition eine der beiden
   korrelierten Variablen ist.
2. Schulfachnoten fehlen im Outcome-Tor („Mid-year Arabic score“). Die
   Benennung durch das Modell schwankt zwischen Läufen.
3. Ein Teilgruppen-r wird mit dem Gesamt-n kombiniert.

## Nachtrag 11: Endergebnis nach korrigierter Review (15.12.2026, 12:5x)

Die Review lief auf der Kopie `20261215_115030_review2` (Skript
`review_kopie_oeffnen.py`). Die Kopie nutzt dieselben Begriffe
(`begriffe.json`) und echten Abstracts wie der Lauf. Sie reproduziert die
5 Review-Zeilen des Laufs.

**Entscheidungen:**
- Freigegeben: PMC9465416 (r = 0,18; n = 212) und PMC7589140 (0,22; 82).
- Korrigiert: PMC9036222 (0,39; n = 421, `hand`).
- Abgelehnt: PMC12470879 (Teilgruppen-r mit Gesamt-n) und PMC13230833
  (falsches Variablenpaar).

**Endergebnis (k = 3):** r = **0,278**, 95 %-KI (HKSJ) **−0,036 bis
0,542**, I² = 75,7 %, τ² = 0,0134 (z-Skala).
- Das Intervall schließt 0 ein. Mit drei Studien ist der Befund schwach.
- Der Punktschätzer liegt im Bereich der Literatur zu IQ und
  Schulleistung, das Ergebnis ist aber nicht belastbar.
- Quelle: `berichte/metaanalyse_volltext.md` der Kopie. Gerechnet wurde
  lokal ohne R. Die drei Werte sind dieselben, die im Lauf mit `metafor`
  gegengerechnet wurden; dort waren sie Teil von k = 5.

**Vorfall:** Im ersten Durchgang auf der Kopie wurde PMC9036222 statt
PMC12470879 abgelehnt (r = 0,255). Zudem verwarf das Skript die frühere
Korrektur n = 421. Das Skript übernimmt Handkorrekturen jetzt aus
`review.json`.
