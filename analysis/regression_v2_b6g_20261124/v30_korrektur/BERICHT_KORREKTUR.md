# Experiment 16: modellgestuetzter Korrekturpass - Ergebnis

**Abnahmekriterium des Auftrags: F1 mindestens 0,80 auf Dev379.**
**Erreicht: nein. F1 0,7851 -> 0,7781 (-0,0070).**

## Bedingungen und ihre Einhaltung

| Bedingung | Umsetzung |
|---|---|
| 30 Kandidaten vorher einfrieren, SHA-256 | `kandidaten_frozen.json`, `sha256 6c498a7e37642b3fd48d41c753f4f459580236aba65d4502a47ff177e8230b21`, beim Auswerten erneut geprueft |
| kein Gold im Prompt | Prompt enthaelt nur Studienkontext, Feld, Zellkoordinaten, Zelltext, bisherigen Wert |
| nur drei Entscheidungen | `behalten` / `ersetzen` / `unentscheidbar` |
| Arm, Outcome, Zeitpunkt muessen passen | als Regel im Systemprompt, Zellkoordinaten mitgegeben |
| keine freien Zahlen | Ersatzwert nur akzeptiert, wenn er dem eingefrorenen Zellwert entspricht - `fremdwert: 0` |
| Temperatur 0, gleiches Modell | `temperature=0.0`, `gwdg/glm-5.3` (`t.DEFAULT_MODEL`) |
| Baseline, Scorer, Ergebnisdateien unveraendert | nur `predictions_v30.jsonl` neu; `pruefe_baseline.py` Exit 0 |

## Ergebnis

| Kennzahl | Wert |
|---|---:|
| Kandidaten | 30 |
| Korrekte Ersetzungen | **0** |
| Falsche Ersetzungen | **13** |
| Beibehaltungen | 11 |
| Unentscheidbar | 5 |
| Antwort ohne gueltiges JSON | 1 |

| Stand | TP | FP | FN | F1 |
|---|---:|---:|---:|---:|
| V2 + Pass 2B | 1127 | 273 | 344 | 0,7851 |
| + Korrekturpass | 1117 | 283 | 354 | 0,7781 |

Von 21 Kandidaten, bei denen der V2-Wert richtig war, hat das Modell **10 ersetzt** und
damit 10 TP zerstoert. Die 3 Kandidaten, deren Zellwert tatsaechlich richtig war, hat
es behalten (2) oder fuer unentscheidbar erklaert (1) - keinen davon ersetzt.

## Der eigentliche Befund: die Kandidatenmenge war zu klein

Von den 30 eingefrorenen Kandidaten hatten nur **3** einen Zellwert, der zum Gold
passt. Selbst ein Orakel, das alle 30 perfekt entscheidet, haette hoechstens

    (2254 + 2*3) / 2871 = 0,7872

erreicht. **Das Ziel 0,80 war aus dieser Kandidatenmenge heraus arithmetisch
unerreichbar** - unabhaengig von der Qualitaet der Modellentscheidungen. Das haette
vor dem Lauf klar sein muessen; es steht hier, damit die Zahl nicht als
Modellversagen fehlgedeutet wird.

Die Regel "genau eine strukturell gebundene Zelle widerspricht dem V2-Wert" waehlt
systematisch die falschen Faelle aus: in 27 von 30 Faellen lag V2 richtig. Zwei
Verwechslungen dominieren:

* **Niveau gegen Veraenderung.** `yun2024:296/298/300/301`: V2 hat -4,2 (Mittelwert
  der Veraenderung), der Binder bietet 5,1 (Niveau). Gold ist -4,2. Die Zelle ist
  echt, passt aber nicht zur Groesse.
* **Randomisiert gegen analysiert.** `yun2024:251/252/254/467`: Spaltenkopf nennt
  `n = 393` randomisierte Teilnehmer, die Zeile zeigt `41/388`; Gold ist 388.

In beiden Faellen hat das Modell der Zelle geglaubt, weil sie im Auszug schluessig
aussieht. Der Prompt kann das nicht heilen: die Information "welche Groesse ist
gemeint" fehlt, und das Modell erfindet sie nicht.

## Was daraus folgt

Der Engpass ist die **Kandidatengenerierung**, nicht die Entscheidung. Ein
modellgestuetzter Pass auf einer falsch ausgewaehlten Kandidatenmenge kann keinen
Gewinn erzeugen. Weitere Arbeit an der Entscheidungsregel (mehr Kontext, strengere
Regeln, anderes Modell) aendert daran nichts, solange die Kandidaten zu 90 Prozent
Fehlalarme sind.

## Grenzen

* Entwicklungsversuch, kein Generalisierungsnachweis: die 30 Kandidaten stammen aus
  einer goldfreien Regel, wurden aber anhand frueherer Auswertungen als interessant
  eingestuft.
* Eine Wiederholung bei Temperatur 0 kann bei diesem Modell abweichen (in
  Experiment 14 trat das bei identischer Zelle auf); der Lauf wurde nicht wiederholt.
* 30 Faelle, 13 Ersetzungen - die Precision 0,00 hat ein weites Konfidenzintervall.
  Die Aussage "das Modell folgt der Zelle" ist auf 13 Faelle gestuetzt.
* Kosten: 30 Aufrufe, 34.637 Prompt-Tokens, rund eine Minute.

## Empfehlung fuer den naechsten Schritt

Nicht weiter an der Zellwahl arbeiten. Der einzige gemessene Hebel mit grossem
Vorsprung liegt bei den **169 FN, die Pass 2 nie beauftragt hat** - alle mit einem
falschen V2-Wert, 80 Records, davon 85 in einer Tabellenzelle und 104 mit belegtem
Endpunkt.

Warum dieser Weg der richtige ist:

* **Strukturell schadensfrei.** Alle 169 Zielfelder sind bereits FN. Ein richtiger
  Wert ist reiner Gewinn, ein falscher bleibt ein FP - ein TP kann nicht verloren
  gehen.
* **Die Arithmetik ist guenstig.** `F1(k) = (2254 + 2k) / 2871`: 22 richtige von 169
  (13 Prozent) erreichen 0,80; bei der gemessenen Trefferquote von Pass 2 auf
  beauftragten Feldern (1127 richtig, 80 falsch, 33 nicht geliefert = 91 Prozent)
  waeren es rund 152 richtige und F1 etwa 0,89.
* **Es ist eine Harness-Aenderung, keine neue Infrastruktur.** Der Plan muss jedes
  anwendbare Feld beauftragen, statt Felder ohne vermutete Evidenz zu ueberspringen.

Aufwand: ein Lauf mit 169 Aufrufen, danach dieselbe Auswertung gegen die unveraenderte
Baseline. Braucht eine Freigabe, weil es ein Netzlauf ist.
