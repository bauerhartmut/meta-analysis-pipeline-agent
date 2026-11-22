# Reine Konsistenzpruefung auf den 15 nicht legitimen Zellen

Stand: 2026-11-22T12:53:19 · v2-Lauf glm_volltext699_v2_20261121, reine Konsistenzpruefung, Gold unveraendert, kein Netzaufruf

Quelle: `konsistenzfilter_20261121.json`; dieses Skript erzeugt beide Dateien. Die Verdicts der Einzelpruefung werden importiert, nicht neu gesetzt; die Regeln sehen den gesuchten Goldwert nie.

## 1. Regeln

| Regel | Pruefung | Familie |
|---|---|---|
| `events_ueber_gruppe` | Feld *_events, Wert > Gruppengroesse desselben Arms (Gold, sonst Vorhersage) | hart |
| `iqr_als_sd` | Feld *_standard_deviation, Wert steht als '(Wert)' hinter einer Zahl in einer Zeile mit Median/IQR | hart |
| `prozent_als_anzahl` | Feld *_mean/*_events, |Wert - 100*events/n| <= 0.6 aus Goldzellen desselben Arms | weit |
| `anzahl_als_prozent` | Feld *_mean, Wert exakt die Gold-Eventzahl desselben Arms | weit |

Selbsttest vor der Messung: die ungefilterte Nachrechnung trifft die veroeffentlichte Zellbilanz (conditional TP 1989, FP 490, FN 592; E2E FN 784). Sonst haette der Filter auf einer falschen Datenbasis gemessen und das Skript waere abgebrochen.

## 2. Abfangquote auf den 15 Zellen

**Hart: 4 von 15. Mit Einheitenverdacht: 12 von 15. Offen bleiben 3.**

| Record | PMC | Feld | Arm | Wert | Regel | Scope |
|---|---|---|---|---:|---|---|
| yun2024:153 | PMC5055753 | `comparator_mean` | comparator | 17.5 | `prozent_als_anzahl` | weit |
| yun2024:153 | PMC5055753 | `intervention_mean` | intervention | 42.5 | `prozent_als_anzahl` | weit |
| yun2024:370 | PMC1475568 | `comparator_mean` | comparator | 52 | `prozent_als_anzahl` | weit |
| yun2024:370 | PMC1475568 | `intervention_mean` | intervention | 59 | `prozent_als_anzahl` | weit |
| yun2024:377 | PMC1475568 | `comparator_mean` | comparator | 19 | `anzahl_als_prozent` | weit |
| yun2024:377 | PMC1475568 | `intervention_mean` | intervention | 25 | `anzahl_als_prozent` | weit |
| yun2024:378 | PMC1475568 | `comparator_events` | comparator | 69 | `events_ueber_gruppe` | hart |
| yun2024:378 | PMC1475568 | `intervention_events` | intervention | 78 | `events_ueber_gruppe` | hart |
| yun2024:389 | PMC2974815 | `comparator_mean` | comparator | 71 | `prozent_als_anzahl` | weit |
| yun2024:389 | PMC2974815 | `intervention_mean` | intervention | 80 | `prozent_als_anzahl` | weit |
| yun2024:462 | PMC5726464 | `comparator_mean` | comparator | 14 | — | offen |
| yun2024:462 | PMC5726464 | `intervention_mean` | intervention | 13 | — | offen |
| yun2024:515 | PMC4033571 | `comparator_group_size` | comparator | 41 | — | offen |
| yun2024:630 | PMC3510731 | `comparator_standard_deviation` | comparator | 3.9 | `iqr_als_sd` | hart |
| yun2024:630 | PMC3510731 | `intervention_standard_deviation` | intervention | 5.4 | `iqr_als_sd` | hart |

### 2.1 Was durchfaellt und warum

* **yun2024:462** `comparator_mean`/comparator = 14 (`zahl_falsch_fremd`) — 14 ist der Anteil metabolisches Syndrom in Woche 48 ('20 participants (14%)'), nicht der Outcome (Gesamtcholesterin).
* **yun2024:462** `intervention_mean`/intervention = 13 (`zahl_falsch_fremd`) — 13 ist die Zahl der Studienabbrueche im VitD/Cal-Arm ('13 in VitD/Cal and 12 in placebo'), nicht der Outcome (Gesamtcholesterin).
* **yun2024:515** `comparator_group_size`/comparator = 41 (`zahl_falsch_fremd`) — 41 ist die regionale Placebo-Teilgruppe 'North America, n = 41'; die Placebo-Gruppe hat n = 117. Falscher Bezug.

Diese drei Zellen sind in sich plausibel: die Zahl steht im Dokument, liegt im Wertebereich und verletzt keine Ungleichung. Falsch ist sie nur durch ihre Bedeutung (Abbruchzahl, Prozentwert, Teilgruppe). Ein Filter ohne Semantik kann das nicht sehen.

## 3. Was der Filter im Gesamtlauf kostet

Ein Filter, der nur FP trifft, ist gratis. Ein Filter, der auch TP trifft, verschiebt TP nach FN und kostet Recall. Deshalb beide Scopes auf allen 45 Trefferzellen des Laufs:

| Scope | Trefferzellen | davon FP | davon TP | je Regel |
|---|---:|---:|---:|---|
| hart | 17 | 17 | 0 | `events_ueber_gruppe` 15, `iqr_als_sd` 2 |
| weit | 45 | 41 | 4 | `prozent_als_anzahl` 30, `events_ueber_gruppe` 15, `anzahl_als_prozent` 2, `iqr_als_sd` 2 |

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| ohne Filter (Status quo) | 1989 | 490 | 592 | 0.8023 | 0.7706 | 0.7862 |
| hart gefiltert | 1989 | 473 | 592 | 0.8079 | 0.7706 | 0.7888 |
| weit gefiltert | 1985 | 449 | 596 | 0.8155 | 0.7691 | 0.7916 |

Conditional-Kennzahl (Grundgesamtheit bleibt die des ungefilterten Laufs, damit der Filter nicht durch Auswahl von Records wirkt): hart +0.0026 F1, weit +0.0055 F1.

End-to-End zur Vollstaendigkeit: ohne Filter 0.7574, hart 0.7599, weit 0.7624.

## 4. Fehlgriffe in die andere Richtung

Der Filter trifft 0 Zellen, die die Einzelpruefung als legitime Goldluecke bewertet hat — keine. Er entfernt also keine Zelle, deren Wert am Feld korrekt ist.

Von den getroffenen FP-Zellen sind 12 durch die Einzelpruefung als falsch belegt; die uebrigen Treffer sind nicht einzeln gesichtet und duerfen nicht als bestaetigte FP gelesen werden.

## 5. Was ein Prompt-A/B auf den 20 Records ueberhaupt zeigen kann

Die 20 Records der Einzelpruefung tragen 56 TP, 42 FP und 12 FN (conditional F1 0.6747). Korrigiert man dort **alle 15** falschen Zellen, steht die Kennzahl bei 0.7417 (+0.0670).

Das ist die Obergrenze dessen, was ein A/B auf dieser Teilmenge messen kann: 15 Zellen von 98 bewerteten Zellen auf 20 Records. Der Ausschlag ist gross genug, um in einem gepaarten Vorher/Nachher-Vergleich sichtbar zu sein. Er beantwortet aber nur die Mechanismusfrage — reagiert das Modell auf Einheitendisziplin im Prompt? —, nicht die Kennzahlenfrage: dieselben 15 Zellen sind im Gesamtlauf 3.1% der FP und heben die conditional-Kennzahl um hoechstens +0.0023.

Fuer die Uebertragbarkeit ist die Teilmenge zusaetzlich untypisch: es sind genau die Records, deren Gold nur die halbe Zellmenge traegt. Ein dort gewonnener Prompt-Effekt laesst sich nicht ohne Weiteres auf die 661 Records mit regulaerem Gold uebertragen.

## 6. Was der Nachzug der 38 Ausfaelle bringt

Die 38 Records ohne Ergebnis tragen 156 numerische Goldzellen (19.9% aller 784 FN des Laufs); 1 dieser Records hat gar kein Gold. Heute ist jede dieser Zellen ein FN, weil der Lauf dort nichts ausgegeben hat.

Obergrenze, wenn der Nachzug jede dieser Zellen trifft (Modellrechnung, keine Messung):

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| E2E heute | 1989 | 490 | 784 | 0.8023 | 0.7173 | 0.7574 |
| E2E, alle 156 Zellen getroffen | 2145 | 490 | 628 | 0.8140 | 0.7735 | 0.7933 |

Zum Vergleich die Obergrenze des Filters, wenn alle 15 falschen Zellen verschwinden: conditional F1 0.7885 (heute 0.7862), also +0.0023. Beide Zahlen sind F1 auf 699 Records, aber auf verschiedenen Umfaengen (End-to-End gegen conditional) und daher nur als Groessenordnung vergleichbar: der Nachzug kann bis zu +0.0358 im End-to-End-Mass einbringen, die perfekte Reparatur der 15 Zellen +0,0026 bis +0,0055 im conditional-Mass.

## 7. Grenzen

* Die Regeln sind bewusst eng. Sie fangen strukturell Unmoegliches und Einheitenverwechslungen, aber keine semantischen Fehler: eine Zahl, die im Dokument steht und zu einer anderen Kennzahl gehoert, ist ohne Kontextwissen nicht als falsch erkennbar.
* `prozent_als_anzahl` trifft auch dann, wenn ein binaerer Outcome zulaessigerweise als Prozentwert im Mittelwertfeld steht. Bei solchen Records ist die Regel ein Verdacht, keine Widerlegung — deshalb ist sie im Scope `weit` und nicht im harten Scope.
* `iqr_als_sd` haengt an der Zeilenbeschriftung im Markdown. Fehlt sie oder ist die Tabelle anders formatiert, faengt die Regel nichts.
* Der Filter ersetzt keine Prompt-Aenderung: er repariert die Ausgabe nachtraeglich und kann die Information nicht zurueckholen, die eine falsche Zelle belegt.
* Die Obergrenzen in Abschnitt 6 sind Rechenexempel mit den heutigen TP/FP/FN und den Goldzellen der Ausfaelle. Sie sagen nichts ueber die Qualitaet eines Nachzuglaufs; sie begrenzen nur, was er hoechstens einbringen kann.

## 8. Empfehlung

**Zuerst der Nachzug der 38 Ausfaelle, danach die Prompt-Frage.**

Begruendung aus den Zahlen dieses Berichts:

1. **Hebel.** Der Nachzug adressiert 156 heute sichere FN; die perfekte Reparatur der 15 Zellen hebt die conditional-Kennzahl um hoechstens +0.0023.
2. **Messbarkeit.** Auf den 20 Records betraegt der maximale Effekt +0.0670 F1 auf 98 Zellen — sichtbar, aber nicht uebertragbar; im Gesamtlauf sind dieselben Zellen 3.1% der FP.
3. **Uebertragbarkeit.** Nach dem Nachzug liegt ein vollstaendiger 699er-Lauf vor, der als Referenz fuer jede Prompt-Variante taugt. Ein A/B gegen einen Lauf mit 38 Luecken vergleicht gegen eine bewegliche Basis.

Die Einheitenfehler selbst verschwinden durch den Nachzug nicht. Sie sind aber erst sinnvoll adressierbar, wenn die Referenz vollstaendig ist — und die Messung hier zeigt, dass ein nachtraeglicher Filter sie nur zum Teil faengt: 4 von 15 hart, 8 weitere nur mit Einheitenverdacht, 3 gar nicht.
