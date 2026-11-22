# Reine Konsistenzpruefung auf den 15 nicht legitimen Zellen

Stand: 2026-11-22T16:17:40 · v2-Lauf glm_volltext699_v2_20261121 auf der zusammengefuehrten Zeilenmenge (699 Zeilen, eine je Record), reine Konsistenzpruefung, Gold unveraendert, kein Netzaufruf

Quelle: `konsistenzfilter_20261121.json`; dieses Skript erzeugt beide Dateien. Die Verdicts der Einzelpruefung werden importiert, nicht neu gesetzt; die Regeln sehen den gesuchten Goldwert nie.

## 1. Regeln

| Regel | Pruefung | Familie |
|---|---|---|
| `events_ueber_gruppe` | Feld *_events, Wert > Gruppengroesse desselben Arms (Gold, sonst Vorhersage) | hart |
| `iqr_als_sd` | Feld *_standard_deviation, Wert steht als '(Wert)' hinter einer Zahl in einer Zeile mit Median/IQR | hart |
| `prozent_als_anzahl` | Feld *_mean/*_events, |Wert - 100*events/n| <= 0.6 aus Goldzellen desselben Arms | weit |
| `anzahl_als_prozent` | Feld *_mean, Wert exakt die Gold-Eventzahl desselben Arms | weit |

Selbsttest vor der Messung: die ungefilterte Nachrechnung trifft die veroeffentlichte Zellbilanz (conditional TP 2027, FP 511, FN 630; E2E FN 746). Sonst haette der Filter auf einer falschen Datenbasis gemessen und das Skript waere abgebrochen.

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

Ein Filter, der nur FP trifft, ist gratis. Ein Filter, der auch TP trifft, verschiebt TP nach FN und kostet Recall. Deshalb beide Scopes auf allen 50 Trefferzellen des Laufs:

| Scope | Trefferzellen | davon FP | davon TP | je Regel |
|---|---:|---:|---:|---|
| hart | 20 | 20 | 0 | `events_ueber_gruppe` 18, `iqr_als_sd` 2 |
| weit | 50 | 46 | 4 | `prozent_als_anzahl` 34, `events_ueber_gruppe` 18, `anzahl_als_prozent` 2, `iqr_als_sd` 2 |

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| ohne Filter (Status quo) | 2027 | 511 | 630 | 0.7987 | 0.7629 | 0.7804 |
| hart gefiltert | 2027 | 491 | 630 | 0.8050 | 0.7629 | 0.7834 |
| weit gefiltert | 2023 | 465 | 634 | 0.8131 | 0.7614 | 0.7864 |

Conditional-Kennzahl (Grundgesamtheit bleibt die des ungefilterten Laufs, damit der Filter nicht durch Auswahl von Records wirkt): hart +0.0030 F1, weit +0.0060 F1.

End-to-End zur Vollstaendigkeit: ohne Filter 0.7633, hart 0.7662, weit 0.7691.

## 4. Fehlgriffe in die andere Richtung

Der Filter trifft 0 Zellen, die die Einzelpruefung als legitime Goldluecke bewertet hat — keine. Er entfernt also keine Zelle, deren Wert am Feld korrekt ist.

Von den 50 Trefferzellen sind 12 durch die Einzelpruefung als falsch belegt; die uebrigen Treffer sind nicht einzeln gesichtet und duerfen nicht als bestaetigte FP gelesen werden.

## 5. Was ein Prompt-A/B auf den 20 Records ueberhaupt zeigen kann

Die 20 Records der Einzelpruefung tragen 56 TP, 42 FP und 12 FN (conditional F1 0.6747). Korrigiert man dort **alle 15** falschen Zellen, steht die Kennzahl bei 0.7417 (+0.0670).

Das ist die Obergrenze dessen, was ein A/B auf dieser Teilmenge messen kann: 15 Zellen von 98 bewerteten Zellen auf 20 Records. Der Ausschlag ist gross genug, um in einem gepaarten Vorher/Nachher-Vergleich sichtbar zu sein. Er beantwortet aber nur die Mechanismusfrage — reagiert das Modell auf Einheitendisziplin im Prompt? —, nicht die Kennzahlenfrage: dieselben 15 Zellen sind im Gesamtlauf 2.9% der FP und heben die conditional-Kennzahl um hoechstens +0.0023.

Fuer die Uebertragbarkeit ist die Teilmenge zusaetzlich untypisch: es sind genau die Records, deren Gold nur die halbe Zellmenge traegt. Ein dort gewonnener Prompt-Effekt laesst sich nicht ohne Weiteres auf die 661 Records mit regulaerem Gold uebertragen.

## 6. Der Nachzug der 38 Ausfaelle (gemessen)

Die 38 Records ohne Ergebnis im Hauptlauf tragen 156 numerische Goldzellen; 1 dieser Records hat gar kein Gold. Der Nachzug wiederholt genau diese Records in derselben Datei mit derselben `--run-id`, aber 8.000 statt 32.000 Antwort-Tokens und dem gedeckelten Reparaturaufruf; die Abrechnung steht in `nachzug_bilanz_20261122.md`.

**19 von 38 Records liefern jetzt Zellen, 19 bleiben ohne** (9 Antwortschleifen, 10 Timeouts). Auf den 38 Records: TP 38, FP 21, FN 118 → E2E-F1 0.3535. Vorher war dort jede Zelle FN; FN kann durch den Nachzug nicht steigen.

| Umfang | vor dem Nachzug | nach dem Nachzug |
|---|---:|---:|
| E2E, alle 699 | 0.7574 | **0.7633** |
| Conditional, alle 699 | 0.7862 | 0.7804 |

Die conditional-Zahl sinkt, weil die neu beantworteten Records neu in die Grundgesamtheit kommen und dort mit Precision 0.6441 schlechter treffen als der Hauptlauf (0.7987). Auf der unveraenderten Grundmenge der schon beantworteten Records bewegt sich nichts; die Gegenprobe steht in `nachzug_bilanz_20261122.md`.

## 7. Grenzen

* Die Regeln sind bewusst eng. Sie fangen strukturell Unmoegliches und Einheitenverwechslungen, aber keine semantischen Fehler: eine Zahl, die im Dokument steht und zu einer anderen Kennzahl gehoert, ist ohne Kontextwissen nicht als falsch erkennbar.
* `prozent_als_anzahl` trifft auch dann, wenn ein binaerer Outcome zulaessigerweise als Prozentwert im Mittelwertfeld steht. Bei solchen Records ist die Regel ein Verdacht, keine Widerlegung — deshalb ist sie im Scope `weit` und nicht im harten Scope.
* `iqr_als_sd` haengt an der Zeilenbeschriftung im Markdown. Fehlt sie oder ist die Tabelle anders formatiert, faengt die Regel nichts.
* Der Filter ersetzt keine Prompt-Aenderung: er repariert die Ausgabe nachtraeglich und kann die Information nicht zurueckholen, die eine falsche Zelle belegt.
* Die Zahlen in Abschnitt 6 sind gemessen, nicht hochgerechnet: der Nachzug hatte ein anderes Antwortbudget als der Hauptlauf und belegt nur, dass diese Records ueberhaupt extrahierbar sind. Er ist kein Beleg dafuer, dass der Hauptlauf mit 32.000 Tokens dasselbe geliefert haette.

## 8. Empfehlung

**Auf der zusammengefuehrten Basis: harten Filter als Nachtrag messen, danach Prompt-A/B.**

1. **Filter.** Der harte Scope trifft 20 Zellen, davon 20 FP und 0 TP, und verschiebt conditional um +0.0030 F1; von den 15 gesichteten Zellen faengt er 4. Ein Filter ohne TP-Verlust ist der einzige, der als Nachtrag vertretbar ist.
2. **Prompt.** Die 15 gesichteten Zellen sind im Gesamtlauf 2.9% der FP; ein A/B auf den 20 Records kann dort hoechstens +0.0670 F1 zeigen.
3. **Reihenfolge.** Der 699er-Lauf ist mit dem Nachzug die feste Referenz (2538 bewertete Zellen, E2E-F1 0.7633). Ein A/B gegen den Stand davor wuerde gegen eine bewegliche Basis messen.

Kosten: der Filter kostet keinen Nettoaufruf, das A/B einen Lauf auf 20 Records. Risiko des Filters: er entfernt Zellen, die im Einzelfall korrekt sein koennen — gemessen 0 Fehlgriffe auf legitimen Goldluecken.
