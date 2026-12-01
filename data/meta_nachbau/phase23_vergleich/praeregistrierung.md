# Präregistrierung Phase 23 — Vergleich zweier Extraktionsbedingungen

Dieses Dokument wird **vor** dem ersten Modellaufruf geschrieben und
committet. Es legt Stichprobe, Bedingungen, Prompts, Metriken,
Auswertungsregeln und Abbruchkriterien fest. Änderungen danach sind
Abweichungen und werden als solche dokumentiert; die Präregistrierung selbst
bleibt unverändert.

**Status: kein Aufruf erfolgt.** Dieses Commit enthält nur das Dokument.

## 1. Frage

Verbessert ein Extraktionsauftrag, der den gesuchten Effekt vorab als Vertrag
formuliert (Zielgröße, Zeitpunkt, Arme, Pflichtfelder), die Zahl der Effekte,
die nach unabhängiger Prüfung korrekt konstruiert werden können — gegenüber
dem bisherigen Prompt aus Phase 19?

Die nachgelagerte Prüfung (Phase-22-Resolver und -Validator) ist in **beiden**
Bedingungen identisch. Damit misst der Vergleich die Extraktion, nicht die
Prüfung.

## 2. Stichprobe

**n = 2 Effekte:** `S001/R001` (S001.pdf, Seite 7, Table 1) und
`S004/R001` (S004.pdf, Seite 7, Table 2).

Begründung der Verkleinerung gegenüber den vier vertragsfähigen Zeilen:
`S007/R001` und `S007/R002` haben **kein PDF** im Bestand (nur `.txt`/`.xml`).
Ein Vision-Lauf kann sie nicht rendern; ein gerendertes Textlayer wäre eine
andere Eingabe und würde die Bedingungen verzerren. Die Stichprobe umfasst
deshalb nur Zeilen mit vollständigem Vertrag **und** vorhandenem PDF.

Damit ist die Stichprobe kleiner als geplant. Das ist eine Einschränkung der
Aussagekraft, keine nachträgliche Auswahl: Sie folgt aus der Datenlage vor
dem Lauf und wird hier festgehalten, bevor ein Wert gelesen wird.

## 3. Bedingungen

| | A (bisherig) | B (Vertrag) |
|---|---|---|
| Aufruf 1 | Phase-19-Prompt A: Struktur aus der Tabelle ableiten | Vertragsprompt: alle Kandidatenzellen zum Vertrag |
| Aufruf 2 | Phase-19-Prompt B: Werte zur **eigenen** Struktur | Werteprompt: Pflichtfelder zum **Vertrag** |
| Aufrufe je Effekt | 2 | 2 |
| Nachgelagert | Phase-22-Resolver + Validator, identisch | dito |

Prompt A und B des Aufrufs 1/2 in Bedingung A sind die unveränderten Prompts
aus `scripts/phase19_vision.py` (Datei-Hash `434251e0…`). Bedingung B
verwendet den unten abgedruckten Vertragsprompt und denselben Werteprompt wie
A, jedoch mit der Vertragsstruktur statt der Modellstruktur.

Modell, Temperatur, `max_tokens`, Seitenrenderung (150 dpi) und
Auswertungsskript sind in beiden Bedingungen identisch.

### Vertragsprompt (Bedingung B, Aufruf 1)

```
You see one page of an academic paper. A meta-analysis needs exactly one
effect with this contract:

- target outcome: {zielgroesse}
- timepoint: {zeitpunkt}
- treatment arm: {treatment}
- control arm: {control}
- required statistics: {benoetigt}
- calculation method: {methode}

List every candidate cell on this page that could serve this contract.
Do not compute anything. Do not choose a "best" value.

Answer ONLY with one JSON object per line, no wrapper, no commentary:
{"id":"<effect id>","feld":"<M_treatment|SD_treatment|n_treatment|M_control|SD_control|n_control|M_diff|SE_diff|odds_ratio|F_value|df>","wert":"<value exactly as printed>","einheit":"<unit as printed>","tabelle":"<caption exactly as printed>","zeile":"<row label exactly as printed>","spalte":"<column header exactly as printed>","zeitpunkt":"<pre|post|unbestimmt>","herkunft":"<berichtet|abgeleitet|nicht_verfuegbar>"}

Rules: `berichtet` only if the number is printed in that cell. If a required
statistic does not appear on the page, answer
{"id":"<effect id>","nicht_verfuegbar":true,"grund":"<one sentence>"}.
Never infer a unit from the size of a number.
```

Der Prompt enthält **keine Zielwerte**. Das wird in Phase 23A maschinell
geprüft (Blindcheck gegen `effects_raw.csv`).

## 4. Primäre Metrik

**Anteil der Effekte mit korrekter vollständiger Quellenzuordnung und
korrekter Effektkonstruktion.**

Ein Effekt gilt als korrekt, wenn alle drei Bedingungen erfüllt sind:

1. Der Validator gibt ihn frei (`freigabe: true`).
2. Die konstruierten Werte stimmen mit dem Goldwert überein (einheitenbewusst,
   Toleranz `max(5e-4, |gold|·1e-6)`).
3. Die Quellenzuordnung stimmt: Tabelle, Zeile, Spalte und Kontrast
   entsprechen dem Vertrag.

## 5. Sekundäre Metriken

Jeder Effekt wird in **genau eine** der fünf Klassen eingeordnet:

| # | Klasse | Definition |
|---|---|---|
| 1 | korrekte Freigabe | freigegeben und vollständig korrekt |
| 2 | korrekte Ablehnung | abgelehnt, obwohl keine korrekte Konstruktion möglich war |
| 3 | falsche Freigabe | freigegeben, aber Wert oder Zuordnung falsch |
| 4 | unnötige Ablehnung | abgelehnt, obwohl eine korrekte Konstruktion möglich gewesen wäre |
| 5 | nicht entscheidbar | Vertrag unvollständig oder Quelle fehlt — kein Modellfehler |

Daraus: Freigabepräzision (1 / (1+3)), Abdeckungsrate ((1+3) / bewertbare),
korrekte Enthaltung (2 / (2+4)), Fehlfreigaberate (3 / (1+3)).

Klasse 5 zählt **nie** als Fehler. Ein konservativer Validator, der alles
ablehnt, verbessert dadurch weder Abdeckung noch Präzision.

## 6. Auswertungsregeln

- Die Auswertung läuft über `scripts/phase22_kern.py` (Hash `1f76c2f9…`) —
  dieselbe Logik für A und B und für die alten Phase-19-Antworten.
- Die alten Antworten werden zusätzlich durch denselben Resolver geführt.
  Damit lässt sich trennen, ob eine Verbesserung aus der Extraktion oder aus
  der nachgelagerten Prüfung stammt.
- Goldwerte werden erst nach der Konstruktion gelesen, nie im Prompt.
- Nicht bewertbare Zeilen werden ausgewiesen, nicht als Fehler gezählt.

## 7. Entscheidungsregel

Bedingung B gilt als besser, wenn **beides** gilt:

1. `korrekte Freigaben(B) > korrekte Freigaben(A)`, und
2. `falsche Freigaben(B) = 0`.

Ist das Ergebnis in beiden Bedingungen 0 korrekte Freigaben, ist der Vergleich
**uninformativ**: Dann wird kein weiterer Lauf ohne neue Hypothese gestartet.

Bei Gleichstand ohne Fehlfreigabe gilt: kein Unterschied nachweisbar; die
Entscheidung fällt über die Fehlerklassen (wo entstehen die Fehler?), nicht
über die Trefferzahl.

## 8. Kosten und Abbruch

- 2 Effekte × 2 Bedingungen × 2 Aufrufe = **8 Aufrufe**.
- Obergrenze 10 (ein Wiederholungsversuch je Aufruf bei HTTP-Fehler).
- Abbruch bei: HTTP-Fehler ohne Wiederholung, leerer Antwort, oder wenn ein
  Prompt nachweislich Goldwerte enthält.
- Kein Lauf ohne ausdrückliche Freigabe. Dieses Dokument allein startet
  nichts.

## 9. Eingefrorene Grundlagen

| Datei | SHA-256 |
|---|---|
| `scripts/phase22_kern.py` | `1f76c2f9bcad95908fb39006ef8339e4df4bbde5482bd3c3a85ce8dd2d6f5c7a` |
| `scripts/phase22_lauf.py` | `181250f17561000fe5caeb4a026443f7a449d16446108182752ed87178cf046f` |
| `scripts/phase22_tests.py` | `eb5cc2d761990285ff15d2802ab2be9a22ed5641036d13505af373beff23155a` |
| `scripts/phase19_vision.py` | `434251e0967571ff6db5c80201f8755d9731931de706bc763d38c9993a77fe65` |
| `data/meta_nachbau/phase21_gold_v4/referenz_v4.json` | `05d160064e403640f815cc44cf098df1e53720c5b1f9d04dd99defb7464131c4` |
| `data/meta_nachbau/phase20_definition/definitionen.json` | `7c07c2f100095dc5f8976b23ce351fc2b1b736918f6ad171809615a170dda1fa` |
| `data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv` | `8f28e8e0bfdea628580dc0cb998867be86110ae3a892cd202c60e3bcac09cfcd` |

Die Architektur wird für diesen Vergleich **eingefroren**: keine neuen
Validatorregeln, keine Toleranzänderung, keine Promptänderung nach diesem
Commit.

## 10. Was dieser Vergleich nicht beantwortet

- Ob die Architektur auf **mehrdeutigen realen Tabellen** die richtige
  Kandidatenkombination wählt. Bei n = 2 und je einer Tabelle pro Effekt ist
  die Stichprobe zu klein für eine Aussage über Tabellenvielfalt.
- Ob die Verbesserung auf andere Modelle überträgt.
- Ob die vier vertragsfähigen Zeilen repräsentativ für die zwölf sind — sie
  sind es nachweislich nicht (acht Zeilen haben keinen vollständigen Vertrag).
