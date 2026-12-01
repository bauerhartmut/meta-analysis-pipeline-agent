# Phase 23 — Vorbereitung des präregistrierten Vergleichs

**Kein Modellaufruf.** Die Präregistrierung liegt als eigener Commit vor
(`data/meta_nachbau/phase23_vergleich/praeregistrierung.md`), die Architektur
ist über Hashes eingefroren. Eine Änderung vor dem ersten Aufruf ist als
Abweichung dokumentiert (`abweichung_01.md`): Die Auswahl musste die
Vertragszeile berücksichtigen, sonst hätte Bedingung B auf realen Tabellen
mechanisch versagt. Dieses Dokument berichtet die drei
Absicherungen und den Aufrufplan — nicht ein Ergebnis.

## Die Stichprobe ist kleiner als geplant — und das ist ein Befund

Vier Zeilen sind vertragsfähig. Nur **zwei** davon haben ein PDF im Bestand:

| Effekt | Vertrag | PDF | im Vergleich |
|---|---|---|---|
| S001/R001 | ja | ja | **ja** |
| S004/R001 | ja | ja | **ja** |
| S007/R001 | ja | **nein** (nur `.txt`/`.xml`) | nein |
| S007/R002 | ja | **nein** | nein |

Ein Vision-Lauf kann S007 nicht rendern. Ein gerendertes Textlayer wäre eine
andere Eingabe und würde die Bedingungen verzerren. Die Präregistrierung
nennt deshalb **n = 2**, nicht 4 — festgehalten, bevor ein Wert gelesen wird.

Das ist die zweite Konsequenz derselben Lücke: Erst fehlten die Fundstellen,
jetzt fehlen die Dokumente. Die Referenz ist der Engpass, nicht der Validator.

## A — Vertragsqualität unabhängig vom Modell

Jede Anforderung in den zwölf Verträgen ist jetzt klassifiziert:

| Herkunft | Anzahl | Bedeutung |
|---|---:|---|
| `protokoll` | 48 | Review-Frage bzw. Auswertungsverfahren (Methode, Pflichtfelder, erlaubte Herkunft) |
| `quelle` | 70 | unabhängig verifizierte Quellenbeschreibung (Phase 21) |
| `unbekannt` | 3 | nicht belegt, Quelle vorhanden |
| `nur_originalpublikation` | 11 | kein PDF im Bestand, nur am Original klärbar |

Die 48 Protokoll-Anforderungen sind bei allen zwölf Zeilen identisch: vier je
Vertrag, unabhängig vom Paper. Die 70 Quellenangaben verteilen sich
unterschiedlich — S001 und S004/R001 haben je sieben, S005 und S006 je vier.

**Blindcheck: sauber.** Für jede Zeile wurden alle Goldwerte mit mindestens
drei Stellen gegen den Vertragstext geprüft — ganze Zahlen wie `n = 354`
eingeschlossen, nicht nur Dezimalzahlen. **Kein Treffer.** Die Verträge
enthalten keine Zielwerte; maschinell geprüft, nicht behauptet. Die Funktion
liegt einmal in `scripts/phase23_blind.py`.

Drei Anforderungen bleiben `unbekannt`: S002/R001 (Zeile), S002/R002
(Zeitpunkt), S004/R002 (Zeile). Elf sind nur am Original klärbar — das sind
die Zeilen ohne PDF.

## B — Kandidatenauswahl gegen plausible Alternativen

Sieben Gegenbeispiele, **7/7 bestanden**. Jedes ist ein vollständiger,
kohärenter Kandidatensatz, der nur an einem Merkmal scheitert:

| Fall | Erwartet | Ergebnis |
|---|---|---|
| B1 richtige Tabelle, falsche Zeile | Ablehnung | V4 |
| B2 richtige Zeile, falscher Zeitpunkt | Ablehnung | V5 |
| B3 richtige Arme, falscher Kontrast | Ablehnung | V6, V15, V18 |
| B4 richtige Statistik, falsches Outcome | Ablehnung | V4 |
| **B5a zwei kohärente Sätze, Zeile entscheidet** | Freigabe der richtigen | **0,04 / 0,0433** |
| **B5b zwei kohärente Kontrastspalten, eine passt** | Freigabe der richtigen | **0,014 / 0,020** |
| **B5c zwei Sätze ohne Zeilenlabel** | Enthaltung | **V4** |

B5 ist der entscheidende Fall, den du genannt hast. Er zerfällt in drei
Situationen:

- **B5a**: Zwei vollständige Paare (`Policy Support` und `Transportation`)
  liegen in denselben Armspalten. Die Vertragszeile entscheidet eindeutig:
  Der Validator gibt das richtige Paar frei — `0,04 / 0,0433`.
- **B5b**: Zwei vollständige Kontrastspalten (`Chatbot vs. Human` und
  `Chatbot vs. Placebo`). Der Resolver erkennt das Vertragspaar, verwirft die
  Placebo-Spalte und konstruiert aus `0,014 / 0,020` — nicht aus
  `0,125 / 0,016`.
- **B5c**: Zwei vollständige Paare ohne Zeilenlabel. Hier gibt es keine
  Evidenz für eine Wahl, also **enthält sich** der Validator (`V4`).

Damit ist beides gezeigt: Er entscheidet, wenn die Evidenz reicht, und
enthält sich, wenn nicht. Die erste Fassung von B5a hat noch die Enthaltung
als Erfolg gewertet — das war die schwächere Anforderung und ist korrigiert
(siehe `abweichung_01.md`).

## C — Fehler nicht nur als Ablehnung zählen

Die fünf Phase-19-Antworten durch dieselbe Logik, in fünf Klassen:

| Klasse | Anzahl | Effekte |
|---|---:|---|
| 1 korrekte Freigabe | **0** | – |
| 2 korrekte Ablehnung | 2 | S001/R001, S004/R001 |
| 3 falsche Freigabe | **0** | – |
| 4 unnötige Ablehnung | **0** | – |
| 5 nicht entscheidbar | 3 | S002/R001, S002/R002, S004/R002 |

Kennzahlen: Abdeckung 0,0, korrekte Enthaltung 1,0, Präzision und
Fehlfreigaberate nicht definiert (keine Freigabe).

Die wichtigen Nullen sind Klasse 3 und 4. **Keine falsche Freigabe** heißt:
Der Validator hat nichts durchgelassen, was falsch war. **Keine unnötige
Ablehnung** heißt: Er hat nicht aus Vorsicht alles verworfen — die zwei
Ablehnungen sind inhaltlich begründet (`n` aus df; F statt Mittelwerten).

Klasse 5 ist keine Modellschuld: Dort fehlt die Quelleninformation, nicht die
Leistung. Sie verdeckt aber etwas — zwei der drei Fälle (S002/R001 und
S002/R002) sind nachweislich falsche Spaltenwahlen des Modells. Sie bleiben
in Phase 20/21 dokumentiert, zählen hier aber nicht als Fehler, weil der
Vertrag die Zielzeile nicht hergibt.

**Abdeckung der Stichprobe:** Von den vier vertragsfähigen Zeilen haben zwei
eine Phase-19-Antwort. S007 wurde nie extrahiert. Der Rückvergleich deckt
also 2 von 4 ab — das steht so im Bericht, nicht in einer Fußnote.

## Der Aufrufplan

`scripts/phase23_plan.py` baut beide Bedingungen und prüft die
Voraussetzungen, ohne Netz:

| Aufruf | Bedingung | Prompt-Hash | PNG |
|---|---|---|---|
| S001/R001#A1 | A, Schritt 1 | `cb9db0c1…` | 348.504 B |
| S001/R001#A2 | A, Schritt 2 | aus A1 | 348.504 B |
| S001/R001#B1 | B, Schritt 1 | `35b414bf…` | 348.504 B |
| S001/R001#B2 | B, Schritt 2 | aus Vertrag | 348.504 B |
| S004/R001#A1 | A, Schritt 1 | `d30dab15…` | 346.226 B |
| S004/R001#A2 | A, Schritt 2 | aus A1 | 346.226 B |
| S004/R001#B1 | B, Schritt 1 | `ba16120d…` | 346.226 B |
| S004/R001#B2 | B, Schritt 2 | aus Vertrag | 346.226 B |

Der Hash `cb9db0c1…` stimmt **exakt** mit dem in Phase 19 gespeicherten
`prompt_sha256` überein. Bedingung A ist damit nachweislich der alte Prompt,
keine Rekonstruktion. Für die Aufrufe A2 und B2 ist der Prompt erst zur
Laufzeit vollständig (er übernimmt Tabelle und Zeile aus Schritt 1); deshalb
steht dort der Hash der **Vorlage** — `b9cec708…` bzw. `a0f176f8…` — und der
instanziierte Prompt wird beim Lauf mitgeschrieben. Alle acht Aufrufe sind
damit prüfbar, keiner ist prose.

Acht Aufrufe, Obergrenze zehn. Der Trockenlauf (gespeicherte Antworten,
ohne Netz) lehnt beide Effekte mit denselben Codes ab wie Phase 22 — die
Kette ist damit geprüft, nicht nur beschrieben. Der Blindcheck der B-Prompts ist im Plan
enthalten und leer.

## Was jetzt bewiesen ist — und was nicht

| Aussage | Status |
|---|---|
| Duplikate gelangen nicht in die Konstruktion | durch Tests gestützt |
| Armvertauschung wird erkannt | durch Tests gestützt |
| Unpassende Kontrastspalten werden ausgeschlossen | durch Tests gestützt (B3, B5b) |
| Bei zwei kohärenten Kandidaten wird entschieden oder abgestanden | **neu gestützt (B5a/B5b)** |
| Verträge enthalten keine Goldwerte | **maschinell geprüft** |
| Die richtige Interpretation realer Paper wird zuverlässig gefunden | **nicht belegt** |
| Die Architektur verbessert die Extraktionsleistung | **nicht getestet** |

Die letzten zwei Zeilen brauchen den Lauf. Bis dahin bleibt Phase 22 ein
Architekturprototyp, kein Wirksamkeitsnachweis.

## Was vor dem Lauf geprüft wurde

| Prüfung | Ergebnis |
|---|---|
| Phase 22, T1–T15 | **16/16** |
| Phase 23, Gegenbeispiele | **7/7** |
| Provenienz + Blindcheck | sauber, 0 Treffer |
| Trockenlauf (gespeicherte Antworten) | 2 × Klasse 2, keine Freigabe |
| `--go` ohne Freigabe | Abbruch, Exit 2 |
| Duplikate (B1 + B2) | 6 Kandidaten, Freigabe, Effekt 0,04 / 0,043348 |

Der Duplikatfall war der letzte echte Fehler: Zwei Prompts nennen dieselben
Zellen, ohne Dedupe kippte ein **perfekter** Satz in `V14`. Behoben in
`kandidaten_bauen`, festgehalten in T15 (`abweichung_03.md`).

**Grenze der Primärmetrik:** Sie misst die Eingaben (einheitenbewusst) plus
bestandene Konstruktion, nicht die Gleichheit mit dem Gold-Effekt. Grund:
S001 trägt im Gold den bekannten Einheitenfehler (`SD_control = 19,44` in
Prozent), ein SE-Vergleich würde dort auch eine perfekte Extraktion
bestrafen. Der Fehler bleibt dokumentiert, nicht korrigiert.

## Empfehlung

Der Runner existiert (`scripts/phase23_lauf.py`), der Trockenlauf fährt die
ganze Kette ohne Netz, und der Aufruf kostet acht Aufrufe. **Ich habe ihn
nicht gestartet** — die Präregistrierung verlangt eine ausdrückliche Freigabe,
und die Regel des Repos ist: kein Netzlauf ohne sie.

`--go` läuft nur mit `PHASE23_FREIGABE=1`. Ein versehentlicher Start ist damit
ausgeschlossen, nicht nur durch Disziplin.

Zwei sinnvolle Reihenfolgen:

1. **Freigabe für den Acht-Aufrufe-Lauf.** Er beantwortet die einzige offene
   Frage, die ohne Modell nicht beantwortbar ist: ob der Vertrag die
   Extraktion verbessert. Risiko: gering, weil beide Bedingungen dieselbe
   nachgelagerte Prüfung haben und ein Fehlschlag nichts überschreibt.
2. **Erst S007-PDF beschaffen.** Dann wächst die Stichprobe von 2 auf 4 und
   der Vergleich hätte die geplante Größe. Kosten: Beschaffung, null Tokens.

Ich würde **2 vor 1** empfehlen: Ein Vergleich mit n = 2 kann einen
Unterschied zeigen, aber keinen belegen. Mit vier Effekten wäre die Aussage
belastbar, und die Beschaffung kostet kein Guthaben.
