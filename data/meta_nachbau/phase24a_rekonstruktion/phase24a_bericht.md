# Phase 24A — Automatische Tabellenrekonstruktion aus den Original-PDFs

**Status:** rein lokal, **0 Modellaufrufe, 0 Netzzugriff, kein OCR, keine
Produktionsintegration**. Phase 23, Phase 24 und der Goldstandard bleiben
byte-gleich (Test A19). Die Präregistrierung wurde vor der ersten
Parserausführung committet.

**Commits**

| Commit | Inhalt |
|---|---|
| `d28b6cc` | Präregistrierung: Testfälle, Mehrdeutigkeitszustände, Prüfstandard, M1–M7 |
| `cb5ad9f` | Nachtrag vor der Ausführung: S004/T2 hat 22 Zeilen (5/9/8), nicht 11 je Block |
| `fc41443` | Parser, Auswertung, 21 Regressionstests, Prüfstandard, Maschinenausgaben |

## 1. Ergebnis in einem Satz

Der deterministische Layout-Parser rekonstruiert **8 von 8 Tabellen**,
**573 Zellen** und **193 M/SD-Paare** aus den beiden Original-PDFs; beide
Zielzeilen sind mit Seite, x, y und Rohtext belegt. **Sechs der sieben
präregistrierten Metriken erreichen 1,0; M6 (Provenienz mit eigener
Zell-x) erreicht 0,7557 und verfehlt das Abnahmekriterium.** 140 Zellen
stammen aus Ganzzeilen-Textoperatoren und sind nur über Run-Position plus
Zeichenoffset belegt; die Zusatzmetrik M6b belegt sie mit 1,0, ersetzt M6
aber nicht.

## 2. Was der Parser tut

Zwei unabhängige Schichten, die sich gegenseitig prüfen:

1. **Textlayer.** `pypdf` liefert Textruns mit Textmatrix, Fontgröße und
   Fontbreiten. Die Gerätekoordinaten entstehen aus `tm × cm` (S001 skaliert
   mit 0,24 und verschiebt um 14/584,92; S004 ist identisch). Hochgestellte
   Zeichen (η², `***`) werden an die Grundzeile geheftet.
2. **Geometrie.** Zeilen entstehen durch y-Clustering (±2,5 pt). Spalten
   entstehen aus den x-Positionen der Zahlenruns aller Datenzeilen, nicht aus
   der Überschrift; die Überschrift wird den so gewonnenen Spalten zugeordnet.
   Das ist nötig, weil Überschriften wie „Claude M (SD)“ über 350 pt laufen,
   während die Zelle nur 40 pt breit ist.

Darauf aufbauend:

- **Zeilenidentität:** Eine Zeile endet mit einer Folge von Zahlenruns; alles
  davor ist Label. Mehrzeilige Labels („Attribution – / Social Cause“) werden
  über die Nähe zur Zahlenzeile zusammengesetzt, nicht geraten.
- **Studienidentität:** `Study 1/2/3`-Zeilen eröffnen Blöcke; jede Datenzeile
  erbt den letzten Block oberhalb ihrer y-Position.
- **Armidentität:** Der Arm kommt aus dem Headerpfad der Spalte
  (`Message Source / Human / M (SD)`), der Faktor aus der zusammenhängenden
  Armgruppe. Die Annotation nennt nur die Faktornamen, keine Werte.
- **M/SD-Paarung:** M und SD sind eine Zelle. Ein M ohne SD erzeugt kein Paar;
  „—“ ist ein Platzhalter, kein Wert.
- **Mehrdeutigkeit:** doppelte Zeilenlabels, doppelte `(M, SD, Arm)`, falsche
  Zellenzahl, verschobene Spalte und Seitenfortsetzung sind Zustände, keine
  Auswahl.

**Keine Goldworteingabe.** Der Parser liest nur das PDF; Test A18 prüft, dass
weder `354` noch `174` noch `4.17`/`4.21` im Parsercode stehen.

## 3. Tabelleninventar

| Tabelle | Seite | Status | Studien | Zeilen | Zellen | M/SD-Paare |
|---|---:|---|---|---:|---:|---:|
| S001/T1 Compliance | 7 | ok | – | 3 | 15 | 6 |
| S001/T2 Accuracy | 9 | ok | – | 5 | 25 | 5 |
| S001/T3 Linguistic Complexity | 17 | ohne_m_sd | – | 13 | 39 | 0 |
| S001/S1 Repetitious Features | 38 | ok | – | 3 | 15 | 3 |
| S001/S2 Robustness Checks | 43 | unvollstaendig (`keine_zahlenzeilen`) | – | 0 | 0 | 0 |
| S004/T1 Demographics | 5 | seitenuebergreifend | – | 13 | 39 | 3 |
| S004/T2 ANOVA | 7 | ok | 1, 2, 3 | 22 | 220 | 88 |
| S004/T3 ANOVA | 11 | ok | 1, 2, 3 | 22 | 220 | 88 |

S004/T2 und T3 enthalten je **5/9/8** Zeilen in Study 1/2/3. S001/S1 trägt
eine n-Spalte mit 351/353/374; S001/T2 trägt eine n-Spalte mit
180/354/353/354/353. Beide werden als eigene Evidenz ausgegeben und **nicht**
in einen Effekt übernommen.

## 4. Die drei Fehlerklassen, konkret

| Klasse | Was Phase 24A prüft | Ergebnis |
|---|---|---|
| **Zahlenerkennung** | Ist der gedruckte Wert vollständig und unverändert gelesen? Sterne, Vorzeichen, Zellhälften, Platzhalter. | 260/260 Zellen der Referenztabellen exakt; M4 99/99 Paare |
| **Semantische Zuordnung** | Tabelle, Studie, Zeile, Faktor, Arm — getrennt geprüft. | 30/30 Zeilen; 94/94 Arme; Zielzeilen exakt |
| **Provenienz** | Seite, y, Rohtext und (Zell-x oder Run-x + Offset). | 573/573 belegt; 433/573 mit eigener Zell-x |

### 4.1 Zahlenerkennung

Der Parser löst vier konkrete PDF-Eigenheiten, die in Phase 23 zu falschen
Zusammensetzungen führen konnten:

- **Signifikanzsterne:** `15.57***` ist ein Wert mit Sternen, kein Text. Der
  Rohtext bleibt erhalten, der Wert ist 15,57. Ohne diese Trennung brach die
  Zahlenfolge ab und die halbe Zeile wurde zum Label.
- **Zellhälften:** `2.44` und `(0.82)` stehen als zwei Runs in derselben
  Zelle. Sie werden zusammengeführt, aber nur wenn das zweite Stück eine
  Klammerzahl ist.
- **Vorzeichen als eigener Run:** `- 15.1 (2.6)` wird zu `-15.1 (2.6)`
  verbunden, wenn beide Runs weniger als 12 pt auseinanderliegen.
- **Gedankenstrich:** Eine Zeile, die nur aus `—` besteht, ist kein
  Datenanfang. Vorher entstand daraus eine Phantomzeile mit einem Wert.

### 4.2 Semantische Zuordnung

Drei Fälle zeigen, warum die Trennung nötig ist:

1. **Mehrzeilige Zeilenlabels.** `Attribution –` steht über der Zahlenzeile,
   `Social Cause` darunter. Der Parser ordnet beide Teile derselben Zeile zu,
   weil die Labelzeile näher an dieser Zahlenzeile liegt als an der nächsten.
2. **Gleiche Armnamen in zwei Faktoren.** In S004/T2 heißt die erste
   Armspalte `Message Source / Human`, die fünfte `Message Label / Human`.
   Beide tragen den Arm `Human`, aber verschiedene Zellen. Eine Auswahl nur
   über den Arm ist mehrdeutig; Test A5 zeigt beide Human-Zellen
   (4,21/0,51 und 4,22/0,53) und dass der Faktor sie trennt.
3. **Zielzeile.** `Study 2 / Policy Support / Message Source` ergibt
   Human 4,21 (0,51) und AI 4,17 (0,62). Dieselbe Zeile trägt unter
   `Message Label` Human 4,22 (0,53) und AI 4,16 (0,60) — die richtige Zeile
   allein genügt nicht, der Faktor muss mitgeprüft werden.

### 4.3 Provenienz

Jede Zelle trägt `seite`, `y`, `rohtext` und entweder `x` (eigene
Zellposition) oder `run_x` + `offset` (Position des Runs und Zeichenoffset
im Run). Die zweite Form ist nötig, weil `pypdf` sieben Zeilen je
S004-Tabelle als **einen** Textoperator liefert:

`Attitudes towards character (Noni)`, `Attitudes towards character (Nimuk)`,
`Attribution – Social Cause`, `Attribution – Individual Cause`,
`Attribution – Social Solution`, `Attribution – Individual Solution`,
`Attitudes toward Skin Protection`.

Für diese Zeilen ist die Reihenfolge der Zellen belegt, die einzelne
Zell-x aber nicht. Der Parser markiert sie mit
`spaltenpruefung = "reihenfolge"` und erfindet keine Koordinate. Deshalb:

- **M6 (präregistriert, eigene Zell-x):** 433/573 = **0,7557**.
- **M6b (Zusatz: Zell-x *oder* Run-x + Zeichenoffset):** 573/573 = 1,0.

M6 ist die präregistrierte Metrik; sie wird nicht nachträglich umdefiniert.
M6b erklärt, warum die Lücke entsteht, und belegt, dass kein Wert ohne
Textstelle dasteht — aber sie ersetzt M6 nicht. Das Abnahmekriterium
„M6 = 1,0“ ist **nicht erfüllt**.

## 5. Metriken

Prüfstandard: `pruefstandard.json`, handgeschrieben aus Textlayer und
gerenderter Seite, **nicht** aus Parserausgaben. Referenztabellen für M2–M5:
S001/T1, S001/T2, S004/T2 (30 Zeilen, 260 Zellen, 99 M/SD-Paare).

| Nr. | Metrik | Wert | Treffer/Soll | Anmerkung |
|---|---|---:|---|---|
| M1 | Tabellen-Recall | 1,0000 | 8/8 | Seite und ID korrekt |
| M2 | Zeilen-Recall | 1,0000 | 30/30 | Labels normalisiert |
| M3 | Spaltenzuordnungsgenauigkeit | 1,0000 | 260/260 | Rohtext exakt |
| M4 | M/SD-Paarungsgenauigkeit | 1,0000 | 99/99 | beide Zahlen aus derselben Zelle |
| M5 | Armzuordnungsgenauigkeit | 1,0000 | 94/94 | nur Zellen mit Arm |
| M6 | Provenienzvollständigkeit (präregistriert) | **0,7557** | 433/573 | eigene Zell-x fehlt bei 140 Zellen |
| M6b | Zusatz: Beleg über Run + Offset | 1,0000 | 573/573 | ersetzt M6 nicht |
| M7 | Anteil korrekter Enthaltungen | 1,0000 | 25/25 | 13 Zeilen S001/T3, 12 Zeilen S004/T1 |

**Abnahmekriterium 2 ist nicht erfüllt.** Es verlangte M6 = 1,0; die
präregistrierte Metrik steht bei 0,7557. Die Ursache ist eine Eigenschaft
des Textlayers, kein fehlender Beleg: Für sieben Zeilen je S004-Tabelle
liefert das PDF die Zahlen als einen Textoperator, sodass keine eigene
Zell-x existiert. Der Parser erfindet sie nicht. Eine Lösung wäre ein
zweiter Extraktionspfad (Geometrie aus dem Content-Stream oder OCR), der in
Phase 24A nicht gebaut wurde.

**Was 1,0 hier nicht bedeutet.** Der Prüfstandard ist klein und wurde mit
Kenntnis dieser beiden PDFs geschrieben; er ist kein Held-out-Test. Die
Metriken zeigen, dass der Parser **diese** Tabellen vollständig und
nachvollziehbar rekonstruiert, nicht, dass er unbekannte Layouts beherrscht.
Ein bestandener synthetischer Test ersetzt die Evaluation an den PDFs nicht;
beide werden getrennt berichtet.

## 6. Zielzeilen (vollständige manuelle Prüfung)

| Zielzeile | Arm/Faktor | M | SD | Seite | x | y | Rohtext | Urteil |
|---|---|---:|---:|---:|---:|---:|---|---|
| S001/T1 Overall | Claude | 67,52 | 20,21 | 7 | 136,16 | 332,68 | `67.52 (20.21)` | ok |
| S001/T1 Overall | Human | 59,91 | 19,44 | 7 | 212,72 | 332,68 | `59.91 (19.44)` | ok |
| S004/T2 Study 2 Policy Support | Message Source / Human | 4,21 | 0,51 | 7 | 174,84 | 215,88 | `4.21 (0.51)` | ok |
| S004/T2 Study 2 Policy Support | Message Source / AI | 4,17 | 0,62 | 7 | 230,28 | 215,88 | `4.17 (0.62)` | ok |

Gegenprobe an der gerenderten Seite (`seiten/S004_p7.png`): Die Spaltenfolge
ist Human, AI; die Policy-Support-Zeile steht direkt über `Study 3`. Die
visuelle Prüfung stimmt mit dem Textlayer überein. Die Gegenzeile unter
`Message Label` (4,22/0,53 und 4,16/0,60) ist im Bericht ausgewiesen, damit
die Verwechslung nicht unbemerkt bleibt.

## 7. Neue Befunde

### 7.1 `354` ist gedruckt — aber in der falschen Tabelle

Phase 24 hatte festgehalten: „Table 1 druckt keine Arm-n-Spalte“ und daraus
„kein Tabellen-n“ abgeleitet. Der erste Satz bleibt richtig, der zweite ist
zu weit:

- **S001/T1** (Compliance) hat keine n-Spalte. `t(695)` impliziert bei
  gleichen Varianzen 697 Beobachtungen.
- **S001/T2** (Accuracy) druckt `n` je Bedingung: 180, **354**, 353, 354, 353.
- **S001/S1** („Number of Repetitious Syntactic or Rhetorical Features by
  Persuader“) druckt 351, 353, 374 — das sind **Meldungen**, keine Personen;
  S001/T3 nennt für dieselben Persuader 3.414/3.598/3.107 Meldungen.
- Die OSF-Nachrechnung des Compliance-Datensatzes nennt 351 LLM und 346
  Mensch; 351 + 346 = 697, konsistent mit `t(695)`.

**Folgerung:** `354` ist kein fehlender Wert, sondern ein Wert aus einem
**anderen Outcome**. 354 + 346 = 700 und 354 + 351 = 705 passen nicht zu
`t(695)`. Die Gold-n 354 ist damit wahrscheinlich aus Tabelle 2 (Accuracy)
übernommen worden. Das ist eine Hypothese mit Indizien, keine
Umklassifikation; der Goldstandard bleibt unverändert.

Für S004 gilt weiter: `F(1,343)` ist ein Freiheitsgrad. Bei einer
zweifaktoriellen 2×2-ANOVA folgt daraus N = 347, also etwa 173,5 je Arm.
`174` ist nicht gedruckt und liegt nur gerundet in dieser Nähe; die Herkunft
bleibt offen. Als belegt gilt sie nicht.

### 7.2 S004/T2 und T3 tragen dieselben M/SD

Beide Tabellen haben 22 Zeilen und **88 identische M/SD-Zellen**; keine
weicht ab. Sie unterscheiden sich in vier Zeilen bei F/η², also in
verschiedenen ANOVA-Modellen. Die M/SD sind damit **keine unabhängige zweite
Evidenz**. Der Parser weist das als `identische_msd` aus; eine spätere
Extraktion darf T3 nicht als Bestätigung von T2 zählen.

### 7.3 Seitenübergreifende Tabelle

S004/T1 endet auf Seite 5 bei y = 66,36 und setzt auf Seite 6 mit **11
weiteren Datenzeilen** fort. Der Parser kürzt nicht still, sondern setzt
`status = "seitenuebergreifend"` und `fortsetzung = {seite: 6, zeilen: 11}`.
Die Fortsetzung wird derzeit nicht in dieselbe Tabelle integriert; das ist
eine ausgewiesene Grenze, kein vollständiges Inventar.

### 7.4 Tabelle ohne Zahlenzeilen

S001/S2 („Summary of Robustness Checks“) enthält keine Zeile mit einer
Zahlenfolge am Zeilenende. Der Parser erzeugt deshalb keine Spalten und keine
Zeilen und setzt `unvollstaendig` / `keine_zahlenzeilen`. Das ist eine
korrekte Enthaltung, aber keine Rekonstruktion.

## 8. Fehlerfälle und Grenzen

| Fall | Zustand | Konsequenz |
|---|---|---|
| S004/T1 Fortsetzung Seite 6 | `seitenuebergreifend` | 11 Zeilen nicht im Inventar; ausgewiesen |
| S001/S2 ohne Zahlenzeilen | `unvollstaendig`, `keine_zahlenzeilen` | 0 Zeilen; ausgewiesen |
| 140 Zellen ohne eigene Zell-x | `spaltenpruefung = "reihenfolge"` | Reihenfolge belegt, Geometrie nicht |
| Überlappende Tabellenbereiche | in diesen PDFs nicht beobachtet | nicht getestet |
| Fehlende Unterschrift | Tabelle wird nicht erzeugt | keine stille Tabelle |
| Mehrdeutige Zeile/Zelle | `mehrdeutig_zeile` / `duplikat` | kein Effekt aus mehrdeutigen Zeilen |
| Andere Verlage/Scans | nicht untersucht | keine Aussage |

Weitere Grenzen: nur zwei PDFs, ein Layouttyp (Landscape-Preprint bzw.
Portrait-Preprint), keine OCR, keine Produktionsfreigabe, keine Extraktion
von F/p/η² als Effektgröße.

## 9. Testprotokoll

`scripts/phase24a_tests.py`: **21/21 bestanden** (`tests.json`).

| Test | Prüfung |
|---|---|
| A1 | 8 Tabellen mit korrekter Seite und ID |
| A2 | S004/T2: Studien 1/2/3, Zeilen 5/9/8 |
| A3 | S001/T1 Overall: Claude 67,52/20,21, Human 59,91/19,44 |
| A4 | S004/T2 Study 2 Policy Support: Message Source 4,21/0,51 und 4,17/0,62 |
| A5 | Arm allein ist mehrdeutig; der Faktor trennt die Human-Zellen |
| A6 | n-Spalte S001/T2: 180/354/353/354/353 |
| A7 | n nur aus derselben Tabelle; S1 zählt Meldungen (351/353/374) |
| A8 | T2/T3: 88 identische M/SD-Zellen |
| A9 | Idempotenz: zweimaliges Lesen derselben Zeile ändert nichts |
| A10 | `15.57***` ist 15,57 mit erhaltenem Rohtext |
| A11 | Zellhälften `2.44` + `(0.82)` werden eine Zelle |
| A12 | Ganzzeilenrun `Word Count 69.87 51.07 14.18` wird korrekt zerlegt |
| A13 | Gedankenstrichzeile ist kein Datenanfang |
| A14 | jede Zelle hat Seite, y, Rohtext und Zell-x oder Run-x+Offset |
| A15 | S001/T3: 13 Zeilen, keine M/SD-Spalte, keine Paare |
| A16 | „Table 2 shows …“ ist keine Unterschrift, „Table 2“ schon |
| A17 | M1–M5 und M7 = 1,0; M6 = 0,7557; M6b = 1,0 |
| A18 | kein `354`, `174`, `4.17`, `4.21` im Parsercode |
| A19 | Phase 23/24 und Gold per `git status` unverändert |
| A20 | zwei Läufe erzeugen byte-gleiches `rekonstruktion.json` |
| A21 | S004/T1 wird als seitenübergreifend ausgewiesen (11 Zeilen Seite 6) |

Der Idempotenztest A9 ist kein Beiwerk: Er hat einen echten Fehler gefunden.
Die erste Fassung veränderte beim Zusammenführen von `2.44` und `(0.82)` den
Original-Run; beim zweiten Lesen entstand dadurch eine andere Zeile. Der
Fehler ist behoben, der Test schützt die Behebung.

## 10. Reproduktion

```bash
python scripts/phase24a_parser.py --dump
python scripts/phase24a_auswertung.py
python scripts/phase24a_tests.py
```

Erwartet: 8 Tabellen, 573 Zellen, 193 M/SD-Paare; M1–M5 und M7 = 1,0,
M6 = 0,7557, M6b = 1,0; 21/21 Tests. Die Ausgaben stehen in
`rekonstruktion.json`, `metriken.json` und `tests.json`.

## 11. Nächster Schritt

**Phase 24B — n-Provenienz.** Die n-Frage ist jetzt schärfer als vorher:
Es gibt vier Zustände (direkt belegt, rechnerisch impliziert,
widersprüchlich, fehlend), und `354` zeigt, dass ein gedruckter Wert am
falschen Outcome hängen kann. Nötig ist eine Quelle mit Zitat und Fundstelle
(Protokoll, Supplement, Register) **und** eine Prüfung, ob die Einheit
(Personen vs. Meldungen) und die Tabelle zum Effekt passen. Die
OSF-Nachrechnung (351/346) ist eine eigene Provenienzart
(`rohdaten_reanalyse`), nicht ein gedrucktes Tabellen-n.

**Danach** ein neuer, präregistrierter Modelllauf mit mehr Studien. Phase 23
bleibt als 0/2-Pilot unverändert archiviert; Phase 24 bleibt als
Study-2-Prototyp unverändert. Die neue Architektur zeigt, welche Fehler sie
behebt, ohne die alten Ergebnisse zu überschreiben.
