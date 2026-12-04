# Phase 1: Wo gehen die Goldzellen verloren?

Read-only-Diagnose über alle 699 Records. Keine Modellaufrufe, keine Netzverbindung, keine Änderung an Goldstandard, Predictions oder Scorer. Stand 2026-12-04.

## Kernbefund

- v7: 467 von 652 Auslassungen (71,63 %) stecken in den 140 Records ohne nutzbare Antwort; davon 423 im Tokenlimit (64,88 % aller Auslassungen).
- V2: 116 von 389 Auslassungen (29,82 %) stecken in den 51 Records ohne nutzbare Antwort; davon 66 im Tokenlimit (16,97 %).
- Der Betriebsanteil hängt also stark am Lauf: 71,63 % bei v7 (8k, kleinerer Korpus), 29,82 % bei V2 (32k, Volltext). Für die Architekturentscheidung zählt V2, weil es das aktuelle System ist — nicht weil der Vergleich den Budgeteffekt isoliert.

## Datenbasis und Reproduktion

- v7 (8k): `public_benchmark/extended_benchmark/runs/glm_auswertung_20261117/predictions.jsonl`, Records `public_benchmark/extended_benchmark/yun_full/records/yun699.jsonl`. Eingefrorene Kopie; der Live-Lauf enthält Nachzüge und reproduziert die veröffentlichte Bilanz nicht mehr.
- V2 (32k, Volltext): `public_benchmark/extended_benchmark/runs/glm_volltext699_v2_20261121/predictions.jsonl`, Records `public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`. Retries je Record zusammengeführt (letzte Zeile mit Zellen).
- Zustand je Goldzelle: `korrekt` (Feld genannt, Wert exakt), `falsch` (Feld genannt, Wert abweichend), `nie_genannt` (Feld fehlt). Feld-zuerst-Regel wie in `auswerte_yun699.py`; sie reproduziert für v7 1.840/281/652/115 exakt.
- Statusgruppe je Record: `vollstaendig`, `token_limit`, `technischer_fehler`, `leer`.
- Status, Tokens und Abbruchgrund kommen aus den Laufzeilen (`predictions.jsonl`); die Konsolen- und Nachzugslogs wurden nicht gejoint, weil sie dieselben Felder nur unstrukturiert wiederholen.

## Gesamtbilanz

| Lauf | Records | Goldzellen | korrekt | falsch | nie genannt | Auslassungsrate |
|---|---:|---:|---:|---:|---:|---:|
| v7 (8k, Lauf 20261117) | 699 | 2773 | 1840 | 281 | 652 | 23,51 % |
| V2 (32k, Volltext) | 699 | 2773 | 2025 | 359 | 389 | 14,03 % |

Für V2 zählt der Harness 2.027 Treffer und 746 nicht korrekt getroffene Zellen; die Feld-zuerst-Regel kommt auf 2.025, weil zwei Zellen den richtigen Wert erst an zweiter Stelle derselben Mehrfachmeldung tragen. Die Zahl der nie genannten Zellen ist in beiden Regeln 389. Die 511 FP des Harness zählen auch Vorhersagezellen ohne Goldzelle; die Tabelle oben klassifiziert nur Goldzellen.

Hinweis zur Statusgruppe: Die veröffentlichte Formulierung „104 mit `length`“ ist um eine Zeile ungenau. Die 104 technischen Ausfälle bestehen aus 103 Token-Limit-Abbrüchen und einem Zeitabbruch (300 s, kein JSON); dazu kommen 36 Antworten ohne Zellen.

## Auslassungen nach Antwortstatus

| Gruppe | Records | Goldzellen | nie genannt | Auslassungsrate | Anteil aller Auslassungen | Tokens (inkl. Retry/Repair) |
|---|---:|---:|---:|---:|---:|---:|
| **v7 (8k, Lauf 20261117)** | | | | | | |
| vollstaendig | 559 | 2306 | 185 | 8,02 % | 28,37 % | 1.055.068 |
| token_limit | 103 | 423 | 423 | 100,00 % | 64,88 % | 824.000 |
| technischer_fehler | 1 | 4 | 4 | 100,00 % | 0,61 % | 0 |
| leer | 36 | 40 | 40 | 100,00 % | 6,13 % | 55.011 |
| **V2 (32k, Volltext)** | | | | | | |
| vollstaendig | 648 | 2657 | 273 | 10,27 % | 70,18 % | 1.706.890 |
| token_limit | 14 | 66 | 66 | 100,00 % | 16,97 % | 448.000 |
| technischer_fehler | 5 | 14 | 14 | 100,00 % | 3,60 % | 0 |
| leer | 32 | 36 | 36 | 100,00 % | 9,25 % | 54.837 |

Die Auslassungsrate ist in Records ohne nutzbare Antwort per Definition 100 %; entscheidend ist der Anteil an allen Auslassungen und die Rate in den vollständigen Records.

`leer` ist die Runner-Klasse „leere Antwort“ und heißt: keine verwertbaren Zellen. Die 36 v7-Records dieser Gruppe haben zusammen 55.011 Tokens verbraucht, also Text produziert, aber keine Zelle geliefert. Die 5 technischen Fehler in V2 sind Zeitabbrüche (300 s, kein Output).

## Befund

- **v7:** 467 von 652 Auslassungen (71,63 %) liegen in den 140 Records ohne nutzbare Antwort. In den 559 vollständigen Records fehlen nur 185 Zellen (8,02 % der dortigen Goldzellen).
- **V2:** 116 von 389 Auslassungen (29,82 %) liegen in den 51 Records ohne nutzbare Antwort; in den 648 vollständigen Records fehlen 273 Zellen (10,27 %).
- Bezogen auf alle nicht korrekt getroffenen Zellen: v7 50,05 %, V2 15,55 % aus Records ohne nutzbare Antwort.
- Der Unterschied zwischen den Läufen ist Budget **und** Korpus: v7 lief mit 8.000 Tokens auf dem kleineren Korpus (Median 14.179 Zeichen), V2 mit 32.000 Tokens auf dem Volltext (Median 29.181 Zeichen). Ein kontrollierter Budgetvergleich ist das nicht.

## Falsche Werte: woher kommen sie?

| Lauf | falsch | anderer Arm | anderes Feld | sonstiges |
|---|---:|---:|---:|---:|
| v7 (8k, Lauf 20261117) | 281 | 31 | 1 | 249 |
| V2 (32k, Volltext) | 359 | 37 | 0 | 322 |

„Anderer Arm“ heißt: der genannte Wert ist der Goldwert derselben Messung im anderen Arm. Der Rest ist mit den Golddaten allein nicht erklärbar — Zeitpunkt, Einheit, Skalierung oder eine falsche Zahl aus dem Text. Das braucht Phase 2 mit Evidenzstellen.

## Kosten der Ausfälle

| Lauf | Tokens gesamt (inkl. Retry/Repair) | Tokens in Records ohne nutzbare Antwort | Anteil |
|---|---:|---:|---:|
| v7 (8k, Lauf 20261117) | 1.934.079 | 879.011 | 45,45 % |
| V2 (32k, Volltext) | 2.209.727 | 502.837 | 22,76 % |

Diese Tokens haben keine verwertbare Zelle erzeugt; Text ohne parsebare Zellen ist eingeschlossen. Bei v7 sind es 45,45 % der Completion- plus Retry-/Repair-Tokens.

## Grenzen

- Die Diagnose ist feldbasiert. Sie sagt nicht, ob eine falsche Zahl aus dem richtigen Absatz stammt; dafür braucht es Phase 2.
- „Nie genannt“ heißt nicht „nicht im Text“. Der v7-Korpus ist kleiner als der Volltext; ein Teil der 652 kann korpusbedingt sein.
- Die Statusgruppen kommen aus den Laufzeilen. Ein abgeschnittener Record kann vor dem Abbruch Zellen geliefert haben; dann zählt er als vollständig, weil die Zellen nutzbar sind.
- Zeitpunkte: Yun annotiert keine Zeitpunktklassen. Von den 2.254 v7-Vorhersagezellen tragen 1.649 einen Zeitpunkt, darunter 248 der 281 falschen Zellen. Ohne Gold-Zeitpunkt lässt sich daraus keine Genauigkeit ableiten. V2 trägt keinen Zeitpunkt je Zelle.
- Der Vergleich v7/V2 ist kein Budgetexperiment: Promptversion, Korpusgröße und Tokenbudget ändern sich gemeinsam. Er zeigt die Spannweite des Betriebsanteils, nicht dessen Ursache.
- Evidenzstellen fehlen: keine Zelle beider Läufe trägt Evidence-IDs (2.254 v7- und 2.581 V2-Zellen geprüft). Belegzitate sind deshalb erst in Phase 2 verfügbar.

## Nächster Schritt

Phase 2: 50 nie genannte Zellen, vorab per Seed und Kriterien ausgewählt und committet, darauf prüfen, ob die Evidenz im bereits vorliegenden Text, in Tabellen oder nur in Supplementen steht. Read-only, keine Modellaufrufe.
