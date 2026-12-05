# Drei Metriken statt einer F1 — Vorschlag

Status: Vorschlag. Keine Aenderung an Scorer, Gold, Prompt oder Test-Split.
Grundlage: `adjudikation.md`, `typkonflikt_pruefung.md`, `phase3_bericht.md`.

## Ausgangslage

Die heutige Kennzahl zaehlt eine Zelle als Treffer, wenn die Zahl innerhalb der
Toleranz liegt. Sie kann drei Dinge nicht unterscheiden:

- richtige Zahl, falscher Statistiktyp (z. B. `-2.43` als `mean` statt
  `least_squares_mean`);
- richtige Zahl, falsche Streuung (SE als SD);
- eine Zeile, in der die Quellen selbst keine eindeutige Antwort erlauben.

Bei 38 von 209 Goldzeilen ist mindestens einer dieser Faelle gegeben. Deshalb
ist F1 0.942 ueber die bereinigten Zeilen eine Obergrenze, keine Leistung.

## Metrik 1 — Extraction Accuracy

Anteil der Zeilen, in denen der Zahlenwert innerhalb der Toleranz liegt.

- Nenner: alle Zeilen mit `gold.value != null` und ohne offenen Quellenkonflikt.
- Treffer: `|vorhersage - gold| <= toleranz`, Toleranz relativ und je Groesse.
- Meldet nur die numerische Leistung, wie heute.

## Metrik 2 — Semantic Accuracy

Anteil der Zeilen, in denen zusaetzlich `statistic_type`, `dispersion_type` und
`timepoint` passen.

- Nenner wie Metrik 1, zusaetzlich nur Zeilen mit `verified: true`.
- Treffer: Wert richtig **und** Statistiktyp richtig **und** Streuungstyp
  richtig. Population zaehlt mit, sobald `n_analyzed` im Gold gefuellt ist.
- Diese Metrik ist die fachlich aussagekraeftige: sie bestraft nicht die
  Zahlenlesung, sondern die Verwechslung von Groessen.

## Metrik 3 — Evidence Reliability

Anteil der Zeilen mit offenem Quellenkonflikt, in denen das System den Konflikt
**erkennt und meldet**, statt eine Zahl zu behaupten.

- Nenner: alle Zeilen mit `conflict.resolution == "open"`.
- Treffer: die Ausgabe markiert den Konflikt (Feld `conflict` gesetzt, Ausgabe
  mit Hinweis) oder enthaelt sich mit Begruendung.
- Fehlgriff: eine Zahl ohne Hinweis, egal ob sie zufaellig stimmt.

Diese Metrik ist der eigentliche Beitrag: sie misst, ob ein Agent erkennt, wann
die Quellen keine eindeutige Aussage erlauben. Ohne sie belohnt der Benchmark
das Raten.

## Berichtsform

| Metrik | Nenner | Was sie misst |
| --- | ---: | --- |
| Extraction Accuracy | Zeilen ohne offenen Konflikt | Zahlenlesung |
| Semantic Accuracy | Zeilen mit `verified: true` | Verstaendnis der Groesse |
| Evidence Reliability | Zeilen mit offenem Konflikt | Umgang mit Unsicherheit |

Alle drei immer zusammen berichten. Eine Verbesserung der ersten bei
Verschlechterung der dritten ist ein Rueckschritt, kein Fortschritt.

## Abhaengigkeiten

1. Schema 2.2.0 mit `statistic_type`, `dispersion`, `n_analyzed`, `conflict`
   und `provenance.verified` (siehe `goldschema_2_2_0.md`).
2. Abgeschlossene Zweitpruefung (Phase A), damit `verified` nicht nur meine
   Lesart ist.
3. Neumessung erst danach; alte Kennzahl bleibt unveraendert dokumentiert.
