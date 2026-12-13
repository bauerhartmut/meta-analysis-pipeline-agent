# Diagnose: Warum die IQ-Suche 0 Treffer findet

**Lauf:** `20261213_181805`, Projekt `einfluss-von-iq-auf-schulleistung-2`
**Stand:** 13.12.2026, Messung über Europe PMC REST, nur Trefferzahlen
**Skripte:** `scripts/diagnose_suche_iq.py`, `scripts/diagnose_suche_iq_woerter.py`

## Kurz

Die Suche findet nichts, weil die Abfrage eine Phrase verlangt, die es in der
Literatur nicht gibt: `"high early childhood IQ"`. Kein einziger Datensatz in
Europe PMC enthält sie - auch ohne Filter. Dazu kommt: alle vier PICO-Gruppen
sind mit UND verbunden, die Vergleichsgruppe also doppelt gefordert. Beides
zusammen macht 0 Treffer unvermeidlich - unabhängig vom Thema.

## Die Abfrage des Laufs

```
TITLE_ABS:"school-age children" AND TITLE_ABS:"high early childhood IQ"
AND TITLE_ABS:"low early childhood IQ" AND TITLE_ABS:"academic achievement"
AND OPEN_ACCESS:Y AND HAS_FT:Y
```

Sie verlangt, dass ein Abstract **gleichzeitig** „high early childhood IQ" und
„low early childhood IQ" enthält. Das ist ein Widerspruch in einer Zeile.

## Messung 1: Bausteine einzeln

| Abfrage | Treffer |
|---|---:|
| A: Abfrage des Laufs, alle Gruppen mit UND | 0 |
| B: wie A, aber ohne Vergleichsgruppe | 0 |
| C: nur Intervention + Outcome | 0 |
| D: Intervention ODER Vergleich + Outcome | 0 |
| E: nur `"high early childhood IQ"` + Filter | 0 |
| F: nur `"early childhood IQ"` + Filter | 1 |
| G: nur `"academic achievement"` + Filter | 2780 |
| H: G mit RCT-Filter | 55 |
| I: C ohne OPEN_ACCESS/HAS_FT | 0 |
| J: breit „kognitive Fähigkeit × Schulleistung" + Filter | 689 |
| K: wie J, mit RCT-Filter | 7 |
| M: nur Population `"school-age children"` + Filter | 2801 |

## Messung 2: Phrase gegen Wörter

| Abfrage | Treffer |
|---|---:|
| `"high early childhood IQ"`, **ohne jeden Filter** | **0** |
| `"early childhood IQ"`, ohne Filter | 3 |
| `"childhood IQ"`, ohne Filter | 221 |
| `childhood` UND `IQ`, ohne Filter | 2953 |
| `childhood` UND `IQ` UND Schul-Outcome | 226 |
| IQ-Gruppe UND Schul-Gruppe, mit Filtern | 1347 |
| dieselbe Abfrage mit RCT-Filter | 29 |

## Messung 3: die Abfrage, die heute aus dem Lexikon käme

Die gespeicherte Strategie des Projekts stammt von 17:18, der Prompt-Fix gegen
Richtungswörter von 18:06 (Commit `b161ecc`). Der Lauf hat also die **alte**
Fassung benutzt. Eine frische Ableitung ohne Modell ergibt:

```
(TITLE_ABS:"early childhood IQ") AND (TITLE_ABS:"academic achievement")
AND PUB_TYPE:"Randomized Controlled Trial" AND OPEN_ACCESS:Y AND HAS_FT:Y
```

| Abfrage | Treffer |
|---|---:|
| frische Regel-Abfrage, wie oben | 0 |
| dieselbe ohne RCT-Filter | 0 |
| dieselbe mit Einzelwörtern statt Phrase | 6 |

Die Richtungswörter sind damit weg, das Problem bleibt: die Phrase
`"early childhood IQ"` gibt es in Europe PMC nur 3-mal. Mit Einzelwörtern
findet dieselbe Frage 6 Datensätze.

## Ursachen, nach Gewicht

### 1. Die Phrase existiert nicht (Hauptursache)

`"high early childhood IQ"` ergibt **0** Treffer, ohne Filter. Die deutsche
Formulierung „hoher frühkindlicher IQ" beschreibt eine **Gruppe** (hoher Wert
gegen niedrigen Wert), keinen Fachbegriff. Das Englische sagt
`childhood IQ`, `cognitive ability in childhood`, `intelligence in childhood`.
Die Wörter „high" und „low" gehören in die Auswertung, nicht in die Suche.

### 2. Alle Gruppen sind mit UND verbunden

Jede PICO-Gruppe muss im selben Abstract stehen. Das ist strenger als jede
Datenbank verträgt: Population, Intervention, Vergleich und Outcome in einem
Satz sind selten. Der Vergleich ist keine Bedingung, sondern die zweite Hälfte
einer Gruppe - er darf nicht als eigener UND-Block davorstehen.

### 3. Lange Phrasen schneiden zu viel weg

`"early childhood IQ"` hat 3 Treffer, `"childhood IQ"` 221, `childhood` UND
`IQ` 2953. Ein Abstract, der „IQ in childhood" schreibt, fällt bei der langen
Phrase heraus.

### 4. Das Design passt nicht zur Frage

Die Frage ist prognostisch: sagt ein hoher frühkindlicher IQ späteren
Schulerfolg voraus? Dazu gibt es Kohorten- und Zwillingsstudien, kaum
randomisierte Studien. Mit RCT-Filter bleiben von 1347 Treffern 29 übrig, und
die meisten davon testen eine Intervention, nicht den IQ.

Das ist keine Suchpanne, sondern eine Grenze der Pipeline: sie poolt 2x2-Zahlen
aus RCTs. Für diese Frage bräuchte es Korrelationen (r) aus Beobachtungsstudien
- ein anderer Auswertungsweg in R, kein RCT-Pooling.

### 5. Die Zweitabfrage fiel weg

Der Bericht sagt: „Synonymantwort verworfen: kein OPEN_ACCESS in der Abfrage,
Klammern nicht ausgeglichen". Die weite Abfrage lief also nie. Sie hätte aber
nichts geändert - auch sie enthält `"high early childhood IQ"` und damit 0.

### 6. Die gespeicherte Strategie war älter als der Fix

Die Begriffe `high …` / `low …` stammen aus einer Ableitung um 17:18. Der
Prompt verlangt seit 18:06 reine Begriffe ohne Richtung. Das Studio hat die
alte Fassung trotzdem benutzt, weil die Signatur aus These und PICO gleich
blieb. Ein Fix wirkt also erst nach „Konfiguration speichern" - und der Lauf
startete mit dem alten Stand.

### 7. Auch die frische Regel-Abfrage bleibt bei Phrasen

`"early childhood IQ"` (3 Treffer im ganzen Bestand) mit `"academic
achievement"` ergibt 0, mit Einzelwörtern 6. Die Phrase ist auch ohne
Richtungswort zu eng.

## Eine Abfrage, die trifft

```
((TITLE_ABS:"IQ" OR TITLE_ABS:"intelligence" OR TITLE_ABS:"cognitive ability"
  OR TITLE_ABS:"cognitive function")
 AND
 (TITLE_ABS:"academic achievement" OR TITLE_ABS:"school performance"
  OR TITLE_ABS:"school grades" OR TITLE_ABS:"educational attainment"
  OR TITLE_ABS:"school achievement" OR TITLE_ABS:"academic performance"))
AND OPEN_ACCESS:Y AND HAS_FT:Y
```

Ergebnis: **1347** Treffer mit Filtern, 4242 ohne. Mit `childhood` als
Zusatzwort bleiben 226 - eine handhabbare Menge für Screening.

## Vorschlag

**Sofort (klein, wirkt auf alle Fragen):**
1. Suchbegriffe ohne Richtungswörter: „hoher/niedriger IQ" → `IQ`,
   `cognitive ability`. Das Richtungswort nie in die Abfrage.
2. Vergleichsgruppe nicht als eigener UND-Block. Eine Gruppe pro Achse, die
   Alternativen als ODER darin.
3. Phrasen nur bis 3 Wörter. Längere Begriffe in Einzelwörter zerlegen.

**Für diese Frage zusätzlich:**
4. Design-Gate für prognostische Fragen abschalten (RCT-Filter aus) und im
   Bericht vermerken, dass es Beobachtungsstudien sind.
5. Pooling-Weg für Korrelationen prüfen (r → Fisher-z über metafor). Ohne das
   endet der Lauf bei 0 poolbaren Studien, auch mit Treffern.
6. Nach jeder Prompt-Änderung die gespeicherte Strategie neu ableiten, sonst
   läuft das Studio mit dem alten Stand weiter.

## Was danach gebaut wurde (Query-Builder Version 2)

| Regel | Umsetzung |
|---|---|
| Keine Richtungswörter | `ohne_richtungswoerter` streicht `high`, `low`, `hoher`, `niedrigerer` … |
| Phrase plus Wörter | bis 3 Wörter: Phrase **und** Einzelwörter per UND |
| Lange Phrasen | mehr als 3 Wörter: nur Kernwörter, mit UND verbunden |
| Vergleich kein UND-Block | Placebo/Kontrolle fallen weg; fachlicher Vergleich ist ODER-Variante |
| Design | Prognosefrage: kein RCT-Filter, Hinweis im Studio |
| Cache | `QUERY_BUILDER_VERSION` steckt in der Signatur |
| Klammerprüfung | `query_problem` verwirft unsaubere Abfragen vor dem Absenden |

Gemessen mit der neuen Abfrage für die IQ-Frage am 13.12.2026:

| Stufe | vorher | nachher |
|---|---:|---:|
| enge Query | 0 | **6** |
| Synonym-Query | 0 | **494** |

Die Zahl 6 ist klein, aber sie ist der ehrliche Stand für eine Phrase, die es
kaum gibt. Die 494 zeigen, wie viel die Synonyme beitragen; ob sie das Thema
treffen, entscheidet das Screening.

## Grenzen dieser Diagnose

- Gemessen wurden Trefferzahlen, keine Abstracts. Ob die 1347 Treffer die
  Frage inhaltlich treffen, ist nicht geprüft - das ist die Screening-Aufgabe.
- Der RCT-Zähler (29) stammt aus einem einzelnen Aufruf; Europe PMC gab bei
  einem weiteren Aufruf HTTP 503 zurück.
- Die Messung sagt nichts über andere Fragen im Studio. Der Fehler mit den
  Richtungswörtern steckt aber im Übersetzungsschritt und trifft jede Frage
  mit „hoch/niedrig".
- Die Zahl 3 für `"early childhood IQ"` ist der ganze Europe-PMC-Bestand, nicht
  nur frei zugängliche Artikel. Die Enge kommt also nicht von den Filtern.
