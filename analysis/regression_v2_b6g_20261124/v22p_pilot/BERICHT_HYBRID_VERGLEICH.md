# Selektiver Hybrid-V2-Vergleich auf der 1B-Pilotmenge (Experiment 3)

Read-only bis auf das JSON-Artefakt; keine Modellaufrufe, keine Änderung an
V2, Gold, Scorer, Schema oder Predictions. Bewertung mit
`metriken_20261121.bewerte` (Import), modus feld_arm, umfang end_to_end,
TOLERANZ 1e-6. Selbsttest mit 3 Fällen.

## Stände

| Stand | Quelle | Befund |
| --- | --- | --- |
| A (V2) | `predictions_nachzug_20261122.jsonl` („V2 v2_timepoint_cb Nachzug") | unverändert verwendet |
| B (Hybrid Pilot B) | — | **entfällt mit Begründung** |
| C (V2 + validierte Ergänzungen) | A plus 1B-exact_unique-Funde | 0 Ergänzungen, 0 Konflikte |

Stand B entfällt nicht stillschweigend, sondern aus drei geprüften Gründen:
Pilot B lieferte Adressen für zwei andere Dokumente (kein Zellenformat);
der v22d-Hybrid ist für diese neun Records zellidentisch mit V2
(korpusweit 686/699 identisch); ein B aus v22d wäre also kein eigener Stand.
Die Entscheidungsfrage („Netto-Gewinn gegenüber V2") beantwortet A gegen C.

## Ergebnis (9 Records, 52 Goldzellen)

| Kennzahl | A (V2) | C (Hybrid) | Delta |
| --- | --- | --- | --- |
| F1 | 0,9388 | 0,9388 | 0,0 |
| Precision | 1,0 | 1,0 | 0 |
| Recall | 0,8846 | 0,8846 | 0 |
| TP / FP / FN | 46 / 0 / 6 | 46 / 0 / 6 | 0 / 0 / 0 |
| neue TP / neue FP | — | 0 / 0 | — |
| Konflikte / Enthaltungen | — | 0 / 17 | — |

Entscheidungen je Zelle: 34-mal „bereits vorhanden", 16-mal wegen
`not_found` abgelehnt, je einmal wegen `multiple_timepoints` und wegen der
Gruppenregel. Kein einziger Konflikt, keine einzige neue falsche Zelle.

## Die vier Fragen

1. **Findet der Hybrid zusätzliche richtige Zellen, die V2 fehlen?**
   Nein — 0. Es gab keine V2-Lücke mit Hybrid-Evidenz.
2. **Wie viele zusätzliche falsche Zellen produziert er?** 0.
3. **Wie viele Konflikte entstehen?** 0.
4. **Wie viel Verbesserung entsteht durch validierte Ergänzungen?** Keine
   messbare (Delta F1 0,0).

## Warum das kein Null-Ergebnis ist

Die 6 FN sind ausschließlich Gruppengrößen (35 bei yun2024:236–238), die in
keiner Tabelle stehen (`not_found/kein_fund`). V2 hat sie bei 224/225/229
aus dem Fließtext richtig, bei 236–238 fehlen sie — und der Hybrid hat dafür
nirgends tabellarische Evidenz. Das bestätigt die Arbeitsteilung aus 1B:
Gruppengrößen sind keine Tabellenaufgabe.

Der Test zeigt damit dreierlei: Die Integrationsregeln halten (keine FP,
kein Überschreiben, korrekte Ablehnung bei Mehrdeutigkeit). V2 ist auf
dieser Menge bereits bei F1 0,94 — die 1B-Auswahl („eindeutig
rekonstruierbar") korreliert mit V2-Stärke, weil klare Tabellen beiden
Verfahren helfen. Und: Der Mehrwert-Nachweis steht aus, weil die
Machbarkeitsmenge keine einzige V2-Lücke mit Hybrid-Evidenz enthält.

Nach der Entscheidungstabelle des Auftrags („kaum zusätzliche TP") heißt
das: Der Hybrid bringt **auf dieser Menge** zu wenig Mehrwert — nicht, weil
er falsch liegt (0 FP), sondern weil nichts zu ergänzen war.

## Feasibility gegen Generalisierung

Beide Ergebnisse werden getrennt ausgewiesen, wie verlangt:

- **Feasibility (diese 9 Records):** Architektur validiert, Netto-Gewinn 0.
- **Generalisierung:** nicht gemessen. Die Menge ist goldabhängig ausgewählt;
  sie belegt keine Performance auf unbekannten Records.

## Entscheidungsvorlage

Der selektive Hybrid ist als Architektur tragfähig (Regeln halten unter
echten Bedingungen), aber sein Nutzen ist auf dieser Menge nicht nachweisbar.
Bevor weitere Entwicklungszeit fließt, muss die Schnittmenge gefunden werden,
für die das Verfahren gebaut wurde: **V2-Lücken mit tabellarischer Evidenz.**
Erst wenn es solche Fälle gibt, kann Experiment 3 einen Gewinn zeigen.

## Grenzen

1. Ergänzungswerte tragen per Konstruktion den Goldwert (sie stammen aus
   1B-Fundstellen); gemessen wurde der Netto-Effekt der Integrationsregeln,
   nicht die Findigkeit des Hybrid.
2. Stand B entfällt (Begründung oben); A gegen C ist der relevante Vergleich.
3. 9 Records, goldabhängig ausgewählt — kein Generalisierungsbeleg.
4. Feldtyp group_size wurde per Regel von Ergänzungen ausgeschlossen.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_16_hybrid_vergleich.py
```

Artefakt: `v22p_16_hybrid_vergleich.json`, SHA-256 in der Ausgabe.
