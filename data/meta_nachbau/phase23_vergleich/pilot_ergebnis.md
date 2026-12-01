# Phase 23 — Pilotlauf: Ergebnis und Quellenprüfung

**Status:** ausgeführt am 2026-12-01. **8 Aufrufe**, keine Wiederholung.
**Modell:** `hessian.ai/qwen3-vl-30b-a3b-instruct-awq`, Temperatur 0,0,
max_tokens 900. **Ergebnis:** A **0/2**, B **0/2** Freigaben; beide Effekte
in beiden Bedingungen **Klasse 4**. Das ist ein **Pilot zur Diagnose der
Interpretationsarchitektur**, kein Wirksamkeitsnachweis.

Der Hash-Freeze blieb unverändert: 19 Pflichtdateien, Preflight nach dem Lauf
`[]`. Es gab keine Regeländerung nach dem ersten Aufruf. `ergebnis.json` hat
den Status `abgeschlossen` und `versuche = 8`.

## 1. Abgrenzung

Der Lauf beantwortet nur die Frage, ob der vorbereitete Vergleich technisch
durchläuft und welche Fehlerbilder auf den zwei Effekten auftreten. Er belegt
**nicht**, dass B besser interpretiert, dass die Architektur zuverlässig ist
oder dass der Vertrag allein wirkt. Die Stichprobe ist **n = 2 aus zwei
Studien**; vier Effekte wären auch mit S007 nur vier Effekte aus drei
Studien.

## 2. Aufrufe und Kosten

Je Effekt wurden A1, A2, B1 und B2 ausgeführt; A2 wurde nicht übersprungen.

| Effekt | Aufrufe | Prompt-Tokens | Completion-Tokens | Gesamt |
|---|---:|---:|---:|---:|
| S001/R001 | 4 | 9.456 | 1.102 | 10.558 |
| S004/R001 | 4 | 9.451 | 1.556 | 11.007 |
| **Summe** | **8** | **18.907** | **2.658** | **21.565** |

Die Zahlen stammen aus den `usage`-Blöcken in `ergebnis.json`. Es gab keinen
Retry; `versuche = 8` entspricht den acht geplanten Aufrufen.

## 3. Ergebnis je Effekt und Bedingung

| Effekt | A Klasse | A Freigabe | A Kandidaten | A `pool_korrekt` | B Klasse | B Freigabe | B Kandidaten | B `pool_korrekt` | Quelle belegbar |
|---|---:|---|---:|---|---:|---|---:|---|---|
| S001/R001 | 4 | nein | 6 | nein | 4 | nein | 7 | nein | ja |
| S004/R001 | 4 | nein | 2 | nein | 4 | nein | 7 | nein | ja |

Weitere Diagnosewerte:

| Effekt | A `auswahl_korrekt` | B `auswahl_korrekt` | A Tabelle belegt | B Tabelle belegt | A Tabelle prüfbar | B Tabelle prüfbar |
|---|---|---|---|---|---|---|
| S001/R001 | nein | nein | ja | ja | ja | ja |
| S004/R001 | nein | nein | nein | nein | nein | ja |

Klasse 4 heißt: Die Quelle trägt den Vertrag nach dem Gold, aber es wurde
kein vollständiger korrekter Effekt freigegeben. Klasse 2 (korrekte
Enthaltung) liegt nicht vor, weil die Quelle die Pflichtfelder trägt. Klasse
3 (falsche Freigabe) liegt nicht vor, weil nichts freigegeben wurde.

## 4. Getrennte Kennzahlen

### 4.1 Vertragskonformität

**Definition:** Erfüllt die Auswahl die Anforderungen des Vertrags? Das ist
die automatische Klasse 1, geprüft gegen Vertrag, ausgewählte Kandidaten,
Tabelle, Zeitpunkt und Werte.

| Bedingung | Freigaben | Klasse 1 | Klasse 3 | Klasse 4 |
|---|---:|---:|---:|---:|
| A | 0/2 | 0 | 0 | 2 |
| B | 0/2 | 0 | 0 | 2 |

**Ergebnis:** 0/2 in beiden Bedingungen. Keine falsche Freigabe, aber auch
keine korrekte. Die Vertragskonformität ist damit für keinen der beiden
Effekte nachgewiesen.

### 4.2 Quellenrichtigkeit

**Definition:** Stimmen Tabelle, Zeile, Spalte und Zeitpunkt tatsächlich mit
dem Originaldokument überein? Diese Prüfung ist unabhängig von der
automatischen Klasse 1 und wird hier separat ausgewiesen.

**0 Freigaben → 0 freigegebene Effekte am Original-PDF geprüft.** Die
Kennzahl ist für diesen Lauf **nicht anwendbar**, nicht „0/2 richtig“. Es gibt
keine Freigabe, die man als quellenrichtig oder quellenfalsch bezeichnen
könnte. Die Bedingung „jede Freigabe anschließend unabhängig prüfen“ ist
damit leer erfüllt; sie ist kein Beleg für Quellenrichtigkeit.

**Diagnostische Kandidatenprüfung** (nicht die Primärmetrik, sondern die
Ursache der Klasse 4):

- **S001/R001, A und B:** Die ausgewählten Werte `67.52 (20.21)` und
  `59.91 (19.44)` stehen so in Table 1, Zeile `Overall`
  (`S001.txt`, Zeile 251). Table 1 druckt aber **keine Arm-n**; die `695` in
  den Antworten sind `t(df)`, nicht `n`. A2 und B2 kennzeichnen sie als
  `abgeleitet`; B1 führt sie dagegen im Sammelfeld mit
  `herkunft: berichtet` und der Spalte `Claude M (SD)|Human M (SD)` und
  etikettiert eine `t(df)`-Zahl als Arm-n. Auch das ist ein B1-Modellfehler.
  Das Gold-n ist 354. Damit fehlt das Pflichtfeld `n`; das ist ein
  Vertrags-/Quellenproblem, kein Beweis für eine falsche Zeile.
- **S004/R001, B:** B nennt die Vertragszeile `Policy Support`, nimmt aber
  `3.98 (1.07)` aus `Attribution - Social Solution` (Study 2; visuell
  S. 7; die Textlayer-Zeile 368 ist verschoben) und `381` aus `F(1,381)`
  (Study 3), nicht aus einem Arm-n. Die Tabelle fuehrt `Human` vor `AI`:
  Policy Support ist Human `4.21 (0.51)` und AI `4.17 (0.62)`. B legt das
  Human-Paar in `M_treatment` und das Social-Solution-AI-Paar in
  `M_control`/`Human`; `174` ist nicht gedruckt. Das ist eine **falsche
  Zeilen- und Armzuordnung im Kandidatenpool**, die der Validator
  abgelehnt hat. Wäre sie freigegeben worden, wäre sie Klasse 3.
- **S004/R001, A:** A1 wählt die Struktur `f` (ANOVA) statt `mean_sd`; A2
  liefert nur `F_value` und `df`, keine Mittelwerte/SDs. Die Ablehnung ist
  ein Strukturfehler, keine korrekte Enthaltung.

Die Quellenprüfung stützt sich auf den Textlayer des Original-PDF, nicht auf
den Goldstandard. Die Seite wurde nicht zusätzlich visuell nachkontrolliert.

## 5. Was der Lauf beantwortet

| Frage | Antwort |
|---|---|
| Verbessert Vertrag + Kandidatenprompt die Ergebnisse gegenüber dem alten Prompt? | **Nein, in diesem Pilot nicht.** A und B haben je 0/2 korrekte Freigaben. B erzeugt bei S004 mehr Kandidaten, aber mit falschen Werten. |
| Verhindert der Resolver bekannte Fehlzuordnungen? | **Für die geprüften Fälle ja:** S004/B wurde trotz der Vertragszeile nicht freigegeben, weil Werte/Arme nicht stimmten; S001 wurde wegen fehlendem `n` nicht freigegeben. |
| Ist die Interpretation jetzt zuverlässig? | **Nein.** 0/2 Freigaben, und die eine auffällige Kandidatenzuordnung war falsch. |
| Ist der Vertrag allein für eine Verbesserung verantwortlich? | **Nicht testbar.** B verändert Prompt und Kandidatenmenge; der Vergleich ist „Prompt allein“ gegen „Prompt plus Vertrag“, nicht Vertrag isoliert. |
| Lässt sich die Verbesserung verallgemeinern? | **Nein.** n = 2 aus zwei Studien, ein Modell, keine Signifikanzaussage. |

Zusätzlich: A scheitert bei S004 bereits an der Struktur (`f` statt
`mean_sd`). B scheitert bei S004 an der Wertezuordnung. Bei S001 scheitern
beide am nicht gedruckten `n`. Das sind **drei verschiedene Fehlerbilder**,
nicht ein einheitlicher B-Effekt.

## 6. Was daraus nicht folgt

- **Keine Produktionsfreigabe.** Ein besseres B-Ergebnis wäre auch dann kein
  GO; dieser Pilot liefert nicht einmal das.
- **Keine Aussage „B ist schlechter“.** Dafür ist n zu klein; B zeigt bei
  S004 einen anderen, teilweise vollständigeren Kandidatenpool, aber mit
  falscher Zeile.
- **Keine Aussage „der Vertrag hilft“.** B hat mehr Kandidatenquellen
  (B1+B2) und einen anderen Prompt; der Vertrag ist nicht isoliert.
- **Keine nachträgliche Regeländerung.** Die Klassifikation bleibt wie
  präregistriert; die falschen S004/B-Werte werden nicht nachträglich als
  „korrekt“ umetikettiert.

## 7. Grenzen

- **n = 2, zwei Studien.** Keine Verallgemeinerung; vier Effekte wären keine
  vier unabhängigen Studien.
- **B-Konfundierung:** B erhält den Vertrag und zwei Kandidatenquellen; A
  erhält den Phase-19-Prompt und eine Wertequelle.
- **Zeile, Spalte und Zeitpunkt sind Modellangaben.** Die automatische
  Klasse 1 prüft ihre Konsistenz mit dem Vertrag; unabhängig gegen das PDF
  geprüft wird nur die Tabelle. Ein Modell, das die Vertragszeile nennt und
  zufällig passende Werte aus einer anderen Zeile liefert, könnte weiterhin
  Klasse 1 werden. Der S004/B-Fall zeigt die Richtung, wird aber durch die
  Werteprüfung abgefangen.
- **Ein Modell, eine Stichprobe.** Die Aussage gilt für `qwen3-vl-30b` bei
  Temperatur 0,0 und für S001/S004.
- **Kein zweiter Annotator.** Die Quellenprüfung ist read-only gegen den
  Textlayer; sie ersetzt keine unabhängige menschliche Doppelcodierung.
- **S007 fehlt.** Kein PDF und abgeleiteter SE; S007 ist eine Erweiterung,
  keine Voraussetzung.

## 8. Nächster Schritt

**Phase 23 einfrieren und das Ergebnis als 0/2-Pilot akzeptieren.** Keine
Regeländerung, keine nachträgliche Freigabe, keine Produktionsintegration.

**Unabhängiger Test mit weiteren Studien:** neue Präregistrierung, mehr
Studien mit PDF, mindestens eine Tabelle mit gedrucktem Arm-n, ein
unabhängiger Zweitcheck der Zeilen/Spalten. S007-PDF nur als Erweiterung;
eine Regel für abgeleitete SEs wäre ein neues Design.

**Kosten/Risiko:** Der Pilot kostet acht Aufrufe und 21.565 Tokens; ein
breiterer Test kostet mehr, ist aber die einzige Grundlage für eine
Belastbarkeitsaussage. Das Risiko einer vorschnellen Produktionsfreigabe ist
größer als der Nutzen eines zweiten Piloten mit derselben kleinen Stichprobe.
