# Ergebnisse des v2-Volltextlaufs — Übersicht

Stand: 22.11.2026 · Lauf `glm_volltext699_v2_20261121` · Gold unverändert, keine Matchingregel gelockert.
Alle Zahlen stammen aus den unten genannten JSON-Dateien; Schätzungen sind keine enthalten.

## Kurzfassung

- **End-to-End auf allen 699 Records: F1 0,7633** (`TP 2027 / FP 511 / FN 746`) gegen **0,7389** für die
  Baseline — **+0,0244**. Der Gewinn ist Abdeckung: v2 beantwortet 648 Records, die Baseline 559.
- **Conditional: 0,7804** gegen 0,8152 (**−0,0348**). Das ist ein Zusammensetzungs-Effekt, kein
  Qualitätsverlust: auf den 629 Records, die schon der Hauptlauf beantwortet hat, steht die Kennzahl
  vorher wie nachher bei 0,7862.
- **Nachzug der 38 Ausfälle:** 19 Records gerettet, 60 Zellen, +38 TP, 230.682 Tokens. End-to-End
  steigt dadurch von 0,7574 auf 0,7633; conditional sinkt von 0,7862 auf 0,7804, weil die neu
  beantworteten Records schlechter treffen als der Schnitt.
- **Die FP-Differenz von +137** entsteht überwiegend dort, wo die Baseline gar nichts ausgegeben hat:
  126 der 194 zusätzlichen FP liegen auf Records, die nur v2 beantwortet hat.
- **38 Zellen mit Goldlücke** (`schluessel_ohne_gold`): 23 sind legitim, 15 sind Fehler. Ein reiner
  Konsistenzfilter fängt 4 davon ohne TP-Verlust und hebt conditional um +0,0030.

## 1. Datenbasis und Prüfpunkte

| Prüfpunkt | Wert |
|---|---|
| Records / Dokumente | 699 / 120 |
| Numerische Goldzellen | 2.773 (31 Records ohne Goldzelle) |
| Gold-Hash v2-Korpus = Original | `e46fb5a1…c67b`, **identisch** |
| Records ohne Original-Gegenstück | 0 |
| Korpus | 3.450.675 Zeichen, Median 28.761, Maximum 68.372 |
| Dokumente über der Prompt-Grenze (70.000 Zeichen) | 10 |
| Modell / Prompt | `gwdg/glm-5.3`, Temperatur 0,0, `v2_timepoint_cb` |
| Antwortbudget Hauptlauf | 32.000 Tokens, 3 Worker |
| Zellbilanz | Feld + Arm, Toleranz 1e-6, Greedy in Goldreihenfolge |

Der v2-Korpus enthält Tabellen aus `<floats-group>` und `<back>`; der Baseline-Korpus (Abstracts mit
Tabellenverweisen) nicht. Der Unterschied zwischen den Quellen ist deshalb **Textzugang plus
Prompt-Länge**, nicht das Modell.

## 2. Der v2-Hauptlauf

| Größe | Wert |
|---|---|
| Abgeschlossen | 699 / 699 |
| Fehlerklassen | `ok` 661, `length_ohne_ergebnis` 33, `json_kaputt` 5 |
| Ausgabe-Tokens | 2.663.786 |
| Modellzeit | 17.097,6 s = 24,46 s je Record (4,75 h je Thread) |
| Zeilenmenge | 737 roh → **699 zusammengeführt** (je `record_id` die letzte Zeile mit Zellen, sonst die erste) |

## 3. Ergebnis auf allen 699 Records

| Quelle | Records mit Zellen | TP | FP | FN | Precision | Recall | F1 E2E | F1 conditional | F1 `yun_alt` |
|---|---:|---:|---:|---:|---|---|---|---|---|
| **v2 (zusammengeführt)** | 648/699 | 2027 | 511 | 746 | 0,7987 | 0,7310 | **0,7633** | 0,7804 | 0,7853 |
| v2 Erstlauf (erste Zeile) | 629/699 | 1989 | 490 | 784 | 0,8023 | 0,7173 | 0,7574 | 0,7862 | 0,7791 |
| Baseline (Abstracts) | 559/699 | 1844 | 374 | 929 | 0,8314 | 0,6650 | 0,7389 | 0,8152 | 0,7519 |
| v1-Vorlauf (abgebrochen) | 286/699 | 782 | 154 | 1991 | 0,8355 | 0,2820 | 0,4217 | 0,7241 | 0,4247 |
| Hybrid v2 + P5 | 654/699 | 2041 | 522 | 732 | 0,7963 | 0,7360 | 0,7650 | 0,7781 | 0,7871 |

- Conditional zählt nur die 631 Records mit Vorhersagezellen (`FN 630`), End-to-End alle Goldzellen
  (`FN 746`, darunter 116 Goldzellen auf Records ohne jede Vorhersage).
- Der Hybrid ersetzt v2-Zeilen ohne Zellen durch die P5-Zeile und dient nur dem Anschluss an die
  früher berichtete 0,7661 — er ist keine eigene Messung.
- Gegenprobe conditional: auf der fixen Grundmenge von 629 Records **0,7862 → 0,7862**, also
  unverändert. Der Rückgang der Gesamtzahl kommt allein aus 19 neu bewerteten Records.

## 4. Teilmengen

### 4.1 Die 20 Referenz-Records (78 Goldzellen)

| Quelle | Records mit Zellen | TP | FP | FN | F1 E2E | F1 conditional | F1 `yun_alt` |
|---|---:|---:|---:|---:|---|---|---|
| v2 | 18/20 | 63 | 6 | 15 | 0,8571 | 0,8690 | 0,8750 |
| Baseline | 14/20 | 51 | 0 | 27 | 0,7907 | 0,9533 | 0,7907 |
| Lauf hinter der 0,8369 | 17/20 | 59 | 8 | 19 | 0,8138 | 0,8613 | 0,8369 |

Die Stichprobe ist geschichtet, kein unabhängiger Holdout; bei 78 Goldzellen sind Abstände unter
etwa 0,05 nicht belastbar. Die Baseline liegt conditional vorn, weil sie nur 14 der 20 Records
bewertet und auf diesen fast nichts falsch macht.

### 4.2 Die 103 P5-Records (Budget-Ausfälle der Baseline)

| Quelle | Records mit Zellen | TP | FP | FN | Precision | Recall | F1 E2E |
|---|---:|---:|---:|---:|---|---|---|
| v2 | 84/103 | 188 | 111 | 235 | 0,6288 | 0,4444 | **0,5208** |
| P5 mit 24.000 Tokens | 67/103 | 170 | 97 | 253 | 0,6367 | 0,4019 | 0,4928 |
| Baseline | 0/103 | — | — | — | — | — | n. d. |

Der Unterschied ist auch hier Abdeckung: Precision 0,6288 gegen 0,6367, Recall 0,4444 gegen 0,4019.

## 5. Nachzug der 38 Ausfälle

| Größe | Wert |
|---|---|
| Wiederholte Records | 38 |
| Records mit Zellen danach | 19 |
| Zellen | 60 (38 TP, 21 FP, 1 Zelle ohne bewertbares Gold) |
| Fehlerklassen | `ok` 19, `length_ohne_ergebnis` 9, `json_kaputt` 10 |
| Pfade | 21 Standard, 17 Reparatur |
| Tokens / Modellzeit | 230.682 / 4.327,3 s (6.070,6 Tokens je Record) |
| Budget | 8.000 statt 32.000 Antwort-Tokens |

| Umfang | vor dem Nachzug | nach dem Nachzug |
|---|---:|---:|
| End-to-End, alle 699 | 0,7574 | **0,7633** |
| Conditional, alle 699 | 0,7862 | 0,7804 |
| E2E auf den 38 Records | 0 (jede Goldzelle FN) | 0,3535 (TP 38, FP 21, FN 118) |

Weiterhin ohne Zellen: 19 Records (9 Antwortschleifen, 10 Timeouts mit 429/503 und 300-s-Read-Timeout).
Auf den 38 Records liegen 156 numerische Goldzellen; ein Record hat gar kein Gold.

## 6. Woher die FP kommen (`fp_zerlegung_20261121`)

| Größe | Wert |
|---|---:|
| FP v2 | 511 |
| FP Baseline | 374 |
| Differenz | **+137** |
| Zusätzliche FP gesamt | 194 |
| davon auf gemeinsam beantworteten Records | 68 |
| davon auf Records, die nur v2 beantwortet hat | 126 |

| Gruppe | Records | TP v2 | TP Baseline | FP v2 | FP Baseline |
|---|---:|---:|---:|---:|---:|
| beide antworten | 546 | 1823 | 1818 | 385 | 368 |
| nur v2 antwortet | 102 | 204 | 0 | 126 | 0 |
| nur Baseline antwortet | 13 | 0 | 26 | 0 | 6 |

Ursachen auf den 68 Zellen der Gruppe `gemeinsam`: `schluessel_ohne_gold` 38 (55,9 %),
`wert_im_dokument` 23 (33,8 %), `skalierung` 4 (5,9 %), `wert_nicht_im_dokument` 2 (2,9 %),
`wert_anderer_record` 1 (1,5 %). Auf den 126 Zellen von `nur_v2`: `wert_im_dokument` 62,
`schluessel_ohne_gold` 42, `wert_anderer_record` 12, `wert_anderer_schluessel` 6, `dublette` 3,
`wert_nicht_im_dokument` 1.

Zur Einordnung der alten Zahlen: auf dem Erstlauf (erste Zeile je Record, ohne die 19 geretteten
Records) waren es 490 FP, 175 zusätzliche FP und die Gruppen 539 / 90 / 20. Der Unterschied ist
der Nachzug, nicht eine geänderte Heuristik.

## 7. Die 38 Zellen mit Goldlücke (`sichtung_schluessel_ohne_gold_20261121`)

38 Zellen auf 20 Records, in denen der Schlüssel im Gold nicht als numerische Zelle existiert und
die v2-Zelle kein Baseline-Gegenstück hat.

| Merkmal | Zellen |
|---|---:|
| Feld fehlt im Gold vollständig | 38 |
| Zahl steht mit Wortgrenzen im Dokument | 38 |
| Quantität steht schon als andere Zelle im Gold | 8 |
| Wert gehört zu einem anderen Feld desselben Records | 3 |

| Verdict | Zellen | Bedeutung |
|---|---:|---|
| `legitim_goldluecke` | 23 | Wert gehört an diese Zelle, das Gold annotiert sie nicht |
| `zahl_richtig_feld_falsch` | 10 | Zahl steht im Dokument, aber am falschen Feld (Prozent statt Anzahl, IQR statt SD) |
| `zahl_falsch_fremd` | 5 | Zahl gehört zu einer anderen Kennzahl oder Teilgruppe |

Die 38 Zellen sind 7,44 % der 511 FP und 1,5 % der 2.538 Vorhersagezellen. Sensitivität auf
derselben conditional-Basis (2027/511/630, keine Neubewertung):

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Status quo | 2027 | 511 | 630 | 0,7987 | 0,7629 | 0,7804 |
| 23 legitime Zellen nicht gewertet | 2027 | 488 | 630 | 0,8060 | 0,7629 | 0,7838 |
| 23 Zellen als Gold + TP | 2050 | 488 | 630 | 0,8077 | 0,7649 | 0,7857 |

Die 0,7804 ist damit eine leicht zu strenge, aber keine falsche Zahl. Der Abstand zur Baseline
(0,8152) erklärt sich daraus nicht: selbst mit allen 23 Zellen als TP bleibt v2 darunter, weil die
Baseline nur 545 statt 631 Records bewertet.

## 8. Konsistenzfilter (`konsistenzfilter_20261121`)

Vier Regeln ohne Kenntnis des gesuchten Goldwerts: `events_ueber_gruppe` und `iqr_als_sd` (hart),
`prozent_als_anzahl` und `anzahl_als_prozent` (weiter Scope).

| Scope | Trefferzellen | davon FP | davon TP | Abfangquote der 15 Fehler | conditional F1 | E2E F1 |
|---|---:|---:|---:|---:|---|---|
| ohne Filter | — | — | — | — | 0,7804 | 0,7633 |
| hart | 20 | 20 | 0 | 4/15 (26,7 %) | **0,7834** (+0,0030) | 0,7662 |
| weit | 50 | 46 | 4 | 12/15 (80,0 %) | 0,7864 (+0,0060) | 0,7691 |

Fehlgriffe auf legitime Goldlücken: **0**. Offen bleiben 3 Zellen (Abbruchzahl, Prozentwert als
Mittelwert, regionale Teilgruppe) — ohne Semantik nicht erkennbar. Die 15 Fehler sind 2,94 % aller FP;
ein Prompt-A/B auf den 20 Records kann dort höchstens +0,0670 F1 zeigen (0,6747 → 0,7417).

## 9. Grenzen

- **19 Records liefern weiterhin keine Zellen** (9 Schleifen, 10 Timeouts). Alle 5 ursprünglichen
  Timeout-Records sind darunter.
- **164 Goldwerte stehen in keinem Dokument.** Die Recall-Obergrenze liegt damit bei 0,9409
  (= 1 − 164/2.773), unabhängig vom Modell. Für 162 dieser Werte ist der Volltext beschaffbar
  (119 von 120 Artikeln); ob sie dort gedruckt stehen, ist eine eigene Prüfung.
- **32 Records haben eine gültige, aber leere Antwort** — sie zählen als FN, nicht als Fehler.
- **Tabellenverlust der ersten Korpusfassung:** In 45 Dokumenten mit Tabellenbezug liegen 108
  Goldzellen; im v1-Korpus waren 27 auffindbar, im korrigierten v2-Korpus 98 (XML-Pfad 98,
  Abstract-Baseline 97). Zehn Dokumente liegen über der 70.000-Zeichen-Grenze.
- **Conditional-Zahlen ohne Deckungsangabe sind nicht vergleichbar.** v2 bewertet 631 Records,
  die Baseline 545, der P5-Lauf 66.
- Der Nachzug lief mit 8.000 statt 32.000 Tokens; er belegt, dass diese Records extrahierbar sind,
  nicht dass der Hauptlauf mit vollem Budget dasselbe geliefert hätte.
- Die Ursachen der FP-Zerlegung sind eine Heuristik in fester Reihenfolge; eine Zelle kann mehrere
  Merkmale tragen, gezählt wird das erste zutreffende.

## 10. Offene Punkte

1. **Prompt-A/B auf den 20 Records der Einzelprüfung** (Einheitendisziplin, gepaart gegen den festen
   699er-Stand). Obergrenze dort +0,0670 F1, Kosten ein Netzaufruf.
2. **Entscheidung über den harten Filter** als Nachtrag: +0,0030 F1, gratis, 4 von 15 Fehlern,
   0 Fehlgriffe. Nicht produktiv schalten ohne Freigabe.
3. **164 Goldwerte prüfen** oder das Ziel anpassen — kostet kein Guthaben und entscheidet, ob 0,95
   überhaupt erreichbar ist.
4. **Push** ist weiter blockiert: `master` ist hinter `origin/master` (non-fast-forward), ein Merge
   steht aus; Force-Push ist ausgeschlossen.

## Quellen

| Datei | Inhalt |
|---|---|
| `gesamtbilanz_v2_20261121.json/.md` | alle 699, 20 Referenz-, 103 P5-Records; Gold-Hash; Nachzug-Block; Fixpool |
| `nachzug_bilanz_20261122.json/.md` | Abrechnung der 38 wiederholten Records, Merge-Regel |
| `fp_zerlegung_20261121.json/.md` | FP-Differenz nach Gruppe, Feld, Arm, Ursache; Erstlauf-Vergleich |
| `sichtung_schluessel_ohne_gold_20261121.json/.md` | 38 Zellen, Verdicts, Sensitivität |
| `konsistenzfilter_20261121.json/.md` | harter und weiter Filter, Abfangquote, Kosten |
| `tabellen_verlust_20261121.json` | Tabellenverlust des ersten Korpus, gefundene Zellen je Fassung |
| `volltext_lauf_v2_20261121.json` | Korpus, Parameter, Budget |
| `volltext_verfuegbarkeit_20261121.json` | Beschaffbarkeit der 120 Artikel |
| `coverage_analysis.json` | Definitionen, Grundgesamtheit 699/2.773 |
| `ab_test_results.json` | früherer A/B auf den 20 Referenz-Records |
