# Phase 23 — Vorbereitung des präregistrierten Vergleichs

**Kein Modellaufruf.** Die Präregistrierung liegt als eigener Commit vor
(`data/meta_nachbau/phase23_vergleich/praeregistrierung.md`), die Architektur
ist über Hashes eingefroren. Dieses Dokument berichtet die drei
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
drei Stellen (M, SD, n, F, OR, CI, df) gegen den Vertragstext geprüft —
**kein Treffer**. Die Verträge enthalten keine Zielwerte. Das ist maschinell
geprüft, nicht behauptet.

Drei Anforderungen bleiben `unbekannt`: S002/R001 (Zeile), S002/R002
(Zeitpunkt), S004/R002 (Zeile). Elf sind nur am Original klärbar — das sind
die Zeilen ohne PDF.

## B — Kandidatenauswahl gegen plausible Alternativen

Sechs Gegenbeispiele, **6/6 bestanden**. Jedes ist ein vollständiger,
kohärenter Kandidatensatz, der nur an einem Merkmal scheitert:

| Fall | Erwartet | Ergebnis |
|---|---|---|
| B1 richtige Tabelle, falsche Zeile | Ablehnung | V4 |
| B2 richtige Zeile, falscher Zeitpunkt | Ablehnung | V5 |
| B3 richtige Arme, falscher Kontrast | Ablehnung | V6, V15, V18 |
| B4 richtige Statistik, falsches Outcome | Ablehnung | V4 |
| **B5a zwei kohärente Sätze, nur einer passt** | Enthaltung | **V14** |
| **B5b zwei kohärente Kontrastspalten, eine passt** | Freigabe der richtigen | **0,014 / 0,020** |

B5 ist der entscheidende Fall, den du genannt hast. Er zerfällt in zwei
Situationen:

- **B5a**: Zwei vollständige Paare (Policy Support und Transportation) liegen
  in denselben Armspalten. Der Validator wählt nicht das erste, sondern
  **enthält sich** (`V14_mehrdeutig`). Das ist die gewünschte Antwort, wenn
  die Evidenz nicht reicht.
- **B5b**: Zwei vollständige Kontrastspalten (`Chatbot vs. Human` und
  `Chatbot vs. Placebo`). Hier reicht die Evidenz: Der Resolver erkennt das
  Vertragspaar, die Placebo-Spalte wird verworfen, und der Effekt entsteht
  aus `0,014 / 0,020` — nicht aus `0,125 / 0,016`.

Damit ist gezeigt, dass der Validator **nicht nur ablehnt**: Er entscheidet,
wenn die Evidenz eindeutig ist, und enthält sich, wenn nicht.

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
Leistung.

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
keine Rekonstruktion.

Acht Aufrufe, Obergrenze zehn. Der Blindcheck der B-Prompts ist im Plan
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

## Empfehlung

Der Vergleich ist bereit und kostet acht Aufrufe. **Ich habe ihn nicht
gestartet** — die Präregistrierung verlangt eine ausdrückliche Freigabe, und
die Regel des Repos ist: kein Netzlauf ohne sie.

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
