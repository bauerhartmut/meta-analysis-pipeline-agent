# Ergebnis der Entwicklung: dritte Fassung von Version 3 mit Skill

Stand 2026-12-26, nach [PLAN.md](PLAN.md). Kein Modellaufruf. Version 2, Version 3, Anweisung und Skilltext unverändert, alles bleibt ausgeschaltet.

**Alle Zahlen stammen von Studien, an denen entwickelt wurde. Sie zeigen, dass die Korrekturen wirken, nicht, wie gut die Fassung auf neuen Studien ist. Das 5-%-Ziel ist damit nicht belegt.**

## Gespeicherte Antworten, alt (`d973047`) gegen neu, jeweils erste Antwort

| Antworten | alt richtig | neu richtig | neu falsch dazu | verloren |
|---|---|---|---|---|
| zweiter Testsatz (135) | 109 | **129** | 0 | 0 |
| erster Testsatz (100) | 95 | 95 | 0 | 0 |
| Entwicklungssatz (43) | 39 | 40 | 0 | 0 |

Im zweiten Testsatz werden damit 105 statt 85 von 110 gedruckten Werten gelesen, keiner davon falsch. Der eine falsche Wert (PMC4860298) wird jetzt `offen`. Auf den älteren Antworten von Version 3 ohne Skill verschwinden zwei von sieben falschen Werten.

**20 der 21 Fälle sind gelöst.** Offen bleibt PMC12798192 („Facts“ gegen „COVID-19 concerning post“): Dafür bräuchte es eine Sonderregel für diese eine Tabelle. Weiter offen sind die zwei abgeschnittenen Antworten und die zwei falschen Enthaltungen; sie waren nicht Teil dieses Schritts.

## Liest der Code die richtige Zelle?

- **Matrizen, die Rohdaten bestätigt haben** (364 Arbeiten): 6.921 statt 6.462 Paare richtig, keines verloren. Drei Abweichungen stehen in PMC12721532. Sie sind bekannt und am Original richtig gelesen; dort irrt der Vergleichsleser.
- **Breite Prüfung** (27.685 Arbeiten, 12.339 Korrelationstabellen): 57 Tabellen sind neu lesbar oder vollständiger benannt. 1.426 Zellen stimmen mit dem unabhängigen Leser überein, 13 weichen ab, alle in PMC9012377. Dort liest der neue Code richtig, der Vergleichsleser verrutscht um eine Spalte. Wo auch Version 3 liest, ist der Wert immer gleich.
- Der erste Entwurf fiel hier auf: Er hätte neun Tabellen nicht mehr oder nur teilweise benannt, weil `1.00**` abseits der Diagonale störte und eine Treppe um eine Zeile verrutscht sein konnte. Beides ist behoben und durch Tests abgedeckt.

## Hält die Zuordnungsprüfung?

- **Absichtlich falsche Griffe:** In Tabellen, die vorher schon lesbar waren, kommt keiner zusätzlich durch. In den 20 neu lesbaren Tabellen werden 29 weitere Griffe gelesen. 24 davon sind dieselbe Beschriftung in anderer Schreibweise, 5 sind echte falsche Griffe (PMC12950182 einer, PMC11759370 vier).
- **Fremde Fragen:** In 175 richtig gelesenen Antworten wurde eine Variable durch eine aus einer anderen Arbeit ersetzt (4.174 Proben). Richtig wäre immer „kein Wert“.

| | trotzdem gelesen | verloren, von 16 betroffenen echten Werten |
|---|---|---|
| alte Fassung | 3.551 (85 %) | |
| neue Fassung | 2.536 (61 %) | 0 |
| schärfere Form, **nicht aktiv** | 1.810 (43 %) | 0 |

Die Regel wirkt nur bei `unbelegt`; das waren 16 der 175 echten Werte. 0 von 16 schließt einen Verlust von bis zu 17 % solcher Werte nicht aus (einseitige 95-%-Grenze). Auch deshalb bleibt die schärfere Form aus.

**Das ist die wichtigste Schwäche:** Greift das Modell nach einer Variable, die nicht gefragt war, fängt der Code das oft nicht ab. Die Probe ist künstlich, denn das Modell nennt bei fremden Fragen meist gar keine Stelle (24 von 25 Kontrollfragen richtig). Sie misst nur, was der Code allein auffängt.

## Grenzen

- Die Regel gegen fehlende Variablen wurde nach einem einzigen Fehler gebaut.
- Die Fragen stammen im Wortlaut meist aus den Arbeiten selbst. Fragt jemand mit einem Synonym, das in der Arbeit nicht vorkommt, bleibt ein richtiger Wert offen. Das kann hier niemand sehen, weil solche Fragen fehlen.
- **Sprache:** Die Regel vergleicht Wörter der Frage mit dem Text der Arbeit. Eine deutsch gestellte Frage zu einer englischen Arbeit trifft meist kein Wort, ein richtiger Wert kann dann offen bleiben. Bedingung vor jedem Einschalten: Die Variablen kommen in der Sprache der Arbeit an, oder es gibt einen Übersetzungsschritt.
- Intervalle und Nummern als weitere Beschriftung sind nur an Tests und an den Fällen beider Sätze geprüft, nicht breit.
- Die 18 ungesehenen Fälle waren in keiner Prüfung, ebenso keine der 550 Kennungen aus `validierung_v3_20261221` (Kennungen verglichen, keine Inhalte gelesen).
- Auf neuen Arbeiten ist weniger zu erwarten: Die vorige Fassung hatte 95 von 100 auf ihrem Entwicklungssatz und danach 109 von 135 (81 %) auf dem ungesehenen Satz.

## Nachrechnen

`python pruefung.py nachspielen | bestaetigt | griffe | fremd | breit`; je Aufruf unter zwei Minuten, ohne Netz.
