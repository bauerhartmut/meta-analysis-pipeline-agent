# Phase 18: Kontrollierter Vorher-nachher-Vergleich — Präregistrierung

Committet und gehasht **vor** dem ersten Modellaufruf. Danach unverändert.

## Design

| Lauf | Konfiguration | Prompt |
|---|---|---|
| 1 (alt) | ohne Schema | bittet um die Effektdaten als Wertzeilen |
| 2 (neu) | mit Schema | zusätzlich: Struktur deklarieren, Status je Feld, Einheit, Zitat |

Alles andere ist identisch: Modell `hessian.ai/qwen3-vl-30b-a3b-instruct-awq`,
`temperature 0.0`, `max_tokens 1200`, dieselbe Textbasis, dieselbe Reihenfolge.
Kein Vision-Pfad: beide Läufe lesen denselben `S00x.txt`-Ausschnitt, damit der
einzige Unterschied der Prompt ist.

## Textbasis und Fenster (deterministisch, vor dem Lauf festgelegt)

* Quelle: `primaerstudien/S00x.txt`.
* Fenster: 40 Zeilen vor bis 25 Zeilen nach dem Anker. Der Anker benennt die
  **Tabelle**, nicht die Werte.
* Anker, hier festgelegt und vor dem ersten Aufruf eingefroren:

| Effekt | Datei | Zeile | Tabelle |
|---|---|---:|---|
| S001/R001 | S001.txt | 251 | Table 1 |
| S002/R001 | S002.txt | 356 | Tabelle A.11 |
| S002/R002 | S002.txt | 357 | Tabelle A.11 |
| S004/R001 | S004.txt | 337 | Table 2 |
| S004/R002 | S004.txt | 337 | Table 2 |

**Lauffähig sind 5 Effekte.** Die übrigen 7 werden nicht nach Ergebnis
ausgeschlossen, sondern aus dokumentierten Quellengründen:

| Effekt | Grund | Behandlung |
|---|---|---|
| S003/R001, S003/R002 | Zahlen stehen nicht im Textlayer (Tabelle ist Bild) | `UNSCORABLE` |
| S005/R001 | Zahlen stehen nicht im Textlayer | `UNSCORABLE` |
| S006/R001, S006/R002 | kein Dokument vorhanden | `UNSCORABLE` |
| S007/R001, S007/R002 | kein Tabellenanker im Textlayer | `UNSCORABLE` |

Diese Ausschlüsse beruhen auf der Verfügbarkeit der Quelle, nicht auf den
Werten: `UNSCORABLE` heißt **nicht** FN und **nicht** Fehler des Agenten.
Der Vergleich ist damit n = 5 — eine Machbarkeitsmessung, keine Schätzung der
allgemeinen Extraktionsqualität.

## Leckage-Regel (Prüfung A)

Der Agent darf keine Goldstruktur erhalten. Geprüft wird deterministisch,
dass im Prompt-Payload **nicht** vorkommen:

1. Werte aus `effects_raw.csv` bzw. `referenz_v3.json` (als Zahlzeichenfolge),
   sofern sie nicht ohnehin im Paper-Fenster stehen;
2. Feldnamen des Referenzschemas (`M_treatment`, `SD_control`, `odds_ratio`, …);
3. Strukturbezeichner (`mean_sd`, `md_se`, `or`, `f`) — außer als
   Auswahlmenü im **neuen** Prompt, wo sie die Antwortform definieren und
   keine Zuordnung verraten;
4. `calculation_method`, `gold`, `hedges_g`, `cohens_d`.

Der neue Prompt nennt das Auswahlmenü der Strukturen, aber **keine** Zuordnung
eines Effekts zu einer Struktur.

### Nachtrag vor dem ersten Aufruf

Die Fassung oben verbietet Feldnamen im Payload. Der neue Prompt muss sie
aber nennen, sonst kann das Modell die Antwortform nicht treffen. Präzisierung
(kein Datenkontakt, kein Aufruf dazwischen):

* Erlaubt ist ein **Menü aller Felder aller Strukturen** — es verrät keine
  Zuordnung, weil jeder Effekt dieselbe Liste sieht.
* Verboten bleibt jede **effektspezifische** Vorauswahl: kein Prompt darf nur
  die Felder der Goldstruktur dieses Effekts enthalten.
* Geprüft wird das mechanisch: Beide Prompts enthalten denselben Feldsatz,
  und der neue Prompt enthält **alle vier** Strukturen.

## Unabhängigkeits-Regel (Prüfung B)

Der Schema-Validator (`validiere` aus Phase 17) darf keine Goldwerte
benötigen. Nachweis: Der Validator wird mit blockiertem Zugriff auf
`effects_raw.csv`, `referenz_v3.json` und `referenz_schema_v1.json`
ausgeführt. Läuft er durch, ist er goldunabhängig. Die Gold-CSV wird
ausschließlich in der nachgelagerten Auswertung gelesen.

## Statusmetriken (Prüfung C)

| Metrik | Definition |
|---|---|
| Schema-Accuracy | deklarierte Struktur == Gold-Struktur, über bewertbare Effekte |
| Pflichtfeld-Recall | gelieferte Pflichtfelder / erforderliche Pflichtfelder |
| Pflichtfeld-Precision | gelieferte Pflichtfelder / alle gelieferten Felder |
| Status-Accuracy | exakte Übereinstimmung des Status je Feld, wo Gold einen Status hat |
| Stillschweigende Auslassung | Felder ohne Wert **und** ohne expliziten Status / erforderliche Felder |
| F1 der Effektwerte | Phase-16-Ebene B, Toleranz 0,5 %, **unverändert** |

Ein Feld gilt als „geliefert", wenn es im Output steht und sein Status nicht
`missing` ist. `not_applicable`, `unverified` und `unresolved` zählen als
geliefert — sie sind Aussagen, keine Lücken.

## Erfolgskriterien (alle fünf müssen erfüllt sein)

1. Strukturelle Vollständigkeit steigt (Pflichtfeld-Recall Lauf 2 > Lauf 1).
2. Statusklassifikation korrekt (Status-Accuracy Lauf 2 über Zufall hinaus,
   berichtet als Zahl, nicht als Behauptung).
3. Extraktions-F1 sinkt nicht (Lauf 2 ≥ Lauf 1 auf Ebene B).
4. Keine zusätzlichen falschen Werte durch erzwungene Feldbelegung
   (FP auf Ebene A in Lauf 2 ≤ Lauf 1).
5. `unresolved` und `unverified` werden nicht als Fehler oder fehlende Werte
   behandelt (sie zählen als geliefert, nie als FP).

Wird ein Kriterium verfehlt, gilt Phase 18 als **nicht bestanden** — das wird
so berichtet, nicht umgedeutet.

## Die 13 `unverified` sind keine 13 Fehler

Sie sind Felder mit unzureichender Beleglage. Der Vergleich bewertet, ob der
Agent diese Lage **korrekt ausdrückt** — nicht, ob er sie behebt.

## Grenzen

* n = 10 Effekte, ein Modell, ein Durchgang je Konfiguration. Das ist eine
  Machbarkeits- und Strukturmessung, keine Schätzung der allgemeinen
  Extraktionsqualität.
* Keine Wiederholungsläufe: Temperatur 0, aber keine Streuungsmessung.
* S006 bleibt ohne Dokument außen vor.
* Referenz v3 und die Phase-16-Metriken werden nicht verändert.
