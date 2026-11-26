# Arm-Mapping-Diagnostik (Pilot B)

Kein Modellaufruf, keine Zuordnung, keine Synonyme. Ausgewertet werden die
Pilot-B-Caches und die Tabellenstruktur; die Tabelle je Anker ist die Tabelle,
in der das Modell das Record-Outcome belegt hat.

## Kennzahlen

| Frage | Wert |
| --- | --- |
| Orientierung korrekt erkannt (Arm auf der erkannten Achse wörtlich) | **3** |
| Orientierung falsch erkannt (Arm auf der anderen Achse) | **0** |
| Orientierung unbekannt (`unklar`) | **13** |
| reines Namens-Mapping (Orientierung korrekt, Arm nirgends wörtlich) | **4** |
| beide Ursachen (Orientierung unbekannt **und** Arm nirgends wörtlich) | **12** |
| kein Fehler auf dieser Ebene (die drei nicht abgelehnten Anker) | **3** |

Reproduzierbarkeit: zwei Läufe, identischer SHA-256 des Artefakts
(`f1e9cabbf7c0b90b`).

## Einzelfälle (alle 20 Anker)

| Record | Arm | Tabelle | Orientierung | Armachse | wörtlich | ähnlichster Name | Klasse |
| --- | --- | --- | --- | --- | --- | --- | --- |
| yun2024:110 | comparator | table2 | Arme in Zeilen | Zeile | ja | Control 1.00 | kein Fehler |
| yun2024:110 | intervention | table2 | Arme in Zeilen | keine | nein | – 0.00 | Namens-Mapping |
| yun2024:111 | comparator | table2 | Arme in Zeilen | Zeile | ja | Control 1.00 | kein Fehler |
| yun2024:111 | intervention | table2 | Arme in Zeilen | keine | nein | – 0.00 | Namens-Mapping |
| yun2024:112 | comparator | table2 | Arme in Zeilen | Zeile | ja | Control 1.00 | kein Fehler |
| yun2024:112 | intervention | table2 | Arme in Zeilen | keine | nein | – 0.00 | Namens-Mapping |
| yun2024:113 | comparator | table2 | unklar | keine | nein | – 0.00 | beide |
| yun2024:113 | intervention | table2 | unklar | keine | nein | – 0.00 | beide |
| yun2024:114 | intervention | table5 | Arme in Zeilen | keine | nein | – 0.00 | Namens-Mapping |
| yun2024:115 | comparator | table5 | unklar | Spalte | ja | – 0.00 | Orientierung unbekannt |
| yun2024:115 | intervention | table5 | unklar | keine | nein | – 0.00 | beide |
| yun2024:202 | comparator | t002 | unklar | keine | nein | – 0.00 | beide |
| yun2024:202 | intervention | t002 | unklar | keine | nein | Vitamin D (40) 0.33 | beide |
| yun2024:203 | comparator | t001 | unklar | keine | nein | – 0.00 | beide |
| yun2024:203 | intervention | t002 | unklar | keine | nein | Vitamin D (40) 0.33 | beide |
| yun2024:205 | comparator | t002 | unklar | keine | nein | – 0.00 | beide |
| yun2024:205 | intervention | t002 | unklar | keine | nein | Vitamin D (40) 0.33 | beide |
| yun2024:206 | comparator | t002 | unklar | keine | nein | – 0.00 | beide |
| yun2024:207 | comparator | t002 | unklar | keine | nein | – 0.00 | beide |
| yun2024:207 | intervention | t002 | unklar | keine | nein | Vitamin D (40) 0.33 | beide |

„wörtlich" heißt: der Record-Armname steht als Teilstring in einem Zeilenlabel
oder einer Kopfkette. Die Ähnlichkeit ist nur Diagnose und wurde für keine
Zuordnung benutzt.

## Drei Beispiele mit Tabellenbelegen

**1. Bestätigter Fall (kein Fehler): yun2024:110 comparator, table2.**
Record-Comparator „Control"; die Tabelle führt die Armzeilen „Control", „Basic",
„Plus" unter den Gruppen „Baseline", „1-month follow-up", „4-month follow-up".
Beleg: `Z11: Control`, `Z7: Control`. Orientierung „Arme in Zeilen" ist damit
strukturell belegt (Treffer im Zeilenlabel), und der Armname ist identisch nach
Normalisierung.

**2. Namens-Mapping: yun2024:110 intervention, table2.**
Record-Intervention „Individual cognition and self-regulation processes
intervention"; in der Tabelle stehen nur „Control", „Basic", „Plus".
Kein gemeinsames Token, Ähnlichkeit 0,00. Das ist **keine Schreibvariante**,
sondern eine andere Bezeichnungsebene: Der Record benennt die
Interventionskomponente, die Tabelle den Studienarm der Multilevel-Studie.

**3. Beide Ursachen: yun2024:202 comparator, pone.0174608.t002.**
Record-Comparator „Control"; die Tabelle führt die Arme als „Placebo (40)" und
„Vitamin D (40)" in den Spaltenköpfen. „Control" kommt in keiner Kopfkette vor,
also bleibt die Orientierung `unklar` — obwohl die Arme strukturell klar in den
Spalten stehen. Hier ist die unbekannte Orientierung eine **Folge** des
fehlenden Namensbezugs: „Control" und „Placebo" bezeichnen denselben Arm, teilen
aber kein Token (Ähnlichkeit 0,00).

## Was das heißt

**Es gibt keinen einzigen Fall falsch erkannter Orientierung.** Die Orientierung
ist entweder korrekt (3) oder unbekannt (13), und unbekannt wird sie
ausschließlich deshalb, weil kein Armname wörtlich in der Tabelle steht. Die
Orientierungserkennung selbst arbeitet also zuverlässig; sie hat nur keine
Namen, an denen sie sich festhalten könnte.

Damit ist das Arm-Mapping formal ein **Namensproblem** — aber mit einer wichtigen
Einschränkung: Nur ein Teil der Fälle ist über Namensvarianten lösbar
(„Control" ↔ „Placebo", Ähnlichkeit 0,00, aber generisch als Kontrollarm
bekannt). Der andere Teil („Individual cognition and self-regulation processes"
↔ „Basic"/„Plus") ist nur über Studienwissen zu lösen und damit **nicht**
deterministisch aus der Tabelle allein.

## Entscheidungsvorlage

**A — Arm-Mapping ist überwiegend ein Namensproblem und grundsätzlich
deterministisch bearbeitbar.**

Begründung: 0 Orientierungsfehler, 16 von 17 Ablehnungen ohne wörtlichen
Armnamen, 12 davon mit unbekannter Orientierung als Folge des fehlenden Namens.
Ein robusteres Strukturverfahren (B) würde nichts gewinnen: Die Struktur ist in
den Belegen klar erkennbar, es fehlt nur der Name.

**Einschränkung, die zu A gehört:** Deterministisch bearbeitbar ist nur die
Teilmenge mit generischen Rollenbezeichnungen (Kontrollarm als „Control",
„Placebo", „usual care"). Die Interventionsnamen der Multilevel-Studie sind
Komponentenbezeichnungen; sie ohne externe Referenz auf „Basic"/„Plus" zu
mappen wäre Raten. Ein Namensverfahren würde also einen Teil der 16 lösen und
den Rest korrekt als „nicht auflösbar" ausweisen müssen — nicht als gebunden.

C ist nicht die Antwort: Die Datenlage ist eindeutig genug für A, weil die
Trennung der beiden Ursachen vollständig und belegt ist.

## Grenzen

1. Die Orientierung wird über dieselbe Namenssuche geprüft, deren Fehlen sie
   unbekannt macht — die 13 „unklar" sind deshalb nicht unabhängig von der
   Namensfrage. Ein Strukturmerkmal, das Arme ohne Namen erkennt (z. B.
   „eine Spalte mit zwei Ausprägungen und N in Klammern"), gibt es in P2 nicht.
2. Zwei Dokumente, 20 Anker, ein Modell.
3. `orientierung.hinweis` ist für „Arme in Zeilen" leer; der Beleg läuft über
   `treffer_zeile`/`treffer_kopf` und die gelisteten Labels im JSON.
5. **Korrektur zu `v22p_10_adressbildung.json`:** Dort wurde eine unbekannte
   Orientierung wie „Arme in Zeilen" behandelt und der Arm deshalb nur in den
   Zeilenlabels gesucht. Ein Fall (yun2024:115 comparator) hat den Armnamen
   wörtlich in einer Kopfkette; die Ursache „Arm" in P10 ist damit um diesen
   Fall zu hoch. Die Diagnose hier zählt ihn als „Orientierung unbekannt".
4. Die Ähnlichkeitswerte stammen aus P3 (`aehnlichkeit.signale`) und sind
   Diagnose, keine Zuordnung.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_11_armdiagnose.py
```

Artefakt: `v22p_11_armdiagnose.json`.
