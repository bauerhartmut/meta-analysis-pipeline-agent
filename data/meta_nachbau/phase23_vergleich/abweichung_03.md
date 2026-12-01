# Abweichung 03 von der Präregistrierung

**Zeitpunkt:** vor dem ersten Modellaufruf. Es gab keinen Aufruf.
**Betroffen:** `scripts/phase22_kern.py` (Dedupe), `scripts/phase23_lauf.py`
(Klassen, Prompt-Protokoll), `scripts/phase23_auswertung.py` (`lade_gold`).
**Neuer Hash `scripts/phase22_kern.py`:**
`38bbf79ffa6e5c829bd21fe005f16a9b9b7901f526af85363defa0b6f058f31e`

## 1. Der Lauf hätte sich selbst zerstört

Bedingung B besteht aus zwei Aufrufen: B1 listet alle Kandidatenzellen, B2
liest die Werte. Beide nennen **dieselben Zellen**. `kandidaten_bauen`
deduplizierte nicht, also enthielt der Pool jede Zelle doppelt — und die
Auswahl meldete für einen **perfekten** Satz `V14_mehrdeutig`.

Empirisch vor dem Fix: ein Satz allein → Freigabe, derselbe Satz doppelt →
`V14`. Da der Runner genau `b1 + "\n" + b2` übergibt, wäre Bedingung B für
beide Effekte auf 0 gefallen, aus einem Grund ohne Bezug zur
Extraktionsqualität.

Fix in `kandidaten_bauen`: Identität über
`(feld, spalte, zeile, wert, herkunft)`. Nach dem Fix:

| Eingabe | Kandidaten | Freigabe | Effekt |
|---|---:|---|---|
| einmal | 6 | ja | 0,04 / 0,043348 |
| doppelt | 6 | ja | 0,04 / 0,043348 |

Neuer Test **T15** hält das fest (16/16).

## 2. Die fünf Klassen werden jetzt im Vergleich selbst berechnet

`abweichung_02.md` beschrieb eine Klasse-5-Regel, die nur im alten
Auswertungsskript existierte. Der Runner schreibt jetzt je Bedingung ein
`klasse`-Feld (1–5) nach denselben Definitionen, mit den Goldwerten aus
`effects_raw.csv` (`lade_gold()`, nur zur Bewertung).

Trockenlauf: beide Effekte Klasse 2 — dasselbe Ergebnis wie
`phase23_auswertung.py`. Die beiden Wege stimmen überein.

## 3. Prompts werden mitgeschrieben

Für jeden der acht Aufrufe schreibt der Runner den **instanziierten** Prompt
(`rohdaten/<id>_<A1|A2|B1|B2>.prompt.txt`), dessen SHA-256, die Rohantwort
und die `usage`. Damit ist `bericht.md` korrekt: A2 und B2 sind nach dem Lauf
replaybar, nicht nur als Vorlage.

## 4. A2 entfällt, wenn A1 keine Struktur liefert

Antwortet A1 mit `struktur: unbestimmt`, wurde A2 mit leerem Feldkatalog
aufgerufen — ein bezahlter Aufruf ohne Ergebnis. Jetzt wird A2 übersprungen
und A als nicht verwertbar geführt. Der Vergleich spart im Fehlerfall einen
Aufruf von acht.

## 5. Grenze der Primärmetrik

Die Konstruktion nutzt die Eingaben des Kandidaten, nicht die Goldwerte. Für
S001 trägt der Golddatensatz den bekannten Einheitenfehler
(`SD_control = 19,44` in Prozent, während die Mittelwerte Proportionen sind).
Ein Vergleich der **konstruierten SE** gegen den Goldwert würde S001 daher
selbst bei perfekter Extraktion bestrafen.

Deshalb misst die Primärmetrik die **Eingaben** (einheitenbewusst, wie in
Phase 21 festgelegt) und verlangt zusätzlich eine bestandene Konstruktion.
Der Gold-Fehler bleibt dokumentiert und wird nicht nachträglich korrigiert.
