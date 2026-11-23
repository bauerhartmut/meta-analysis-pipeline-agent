# Phase A — Bestandsaufnahme der Verarbeitungskette

Stand: 23.11.2026 · Aufgabe: Harness v4 Ursachenanalyse, Schritt Phase A.

Diese Datei ist die lesbare Ablage der Bestandsaufnahme. Es wurde nichts
implementiert, kein Modelllauf gestartet und kein Referenzartefakt
überschrieben. Alle Zahlen stammen aus vorhandenen Dateien.

## 1. Ergebnis vorab

- Die oft zitierten Werte Baseline 0,7410, v2 0,7746 und v3 0,5209 sind
  Holdout-125-Ergebnisse unter derselben strengen Zellbilanz.
- B6 liegt auf Dev 379 bei Key-Recall 0,3487, Zell-Recall 0,0999 und
  Zell-Precision 0,5385.
- Diese beiden Ebenen sind nicht direkt vergleichbar: andere Records, andere
  Grundgesamtheit, andere Metrikfamilie.
- Der wichtigste strukturelle Unterschied ist belegt: v2 schreibt fast immer
  eine Zelle, v3/v4/B6 lassen Felder bewusst offen.

## 2. Bewertungsbedingungen der Referenzsysteme

| System | Records | Goldzellen | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Baseline, Holdout | 125 | 464 | 309 | 61 | 155 | 0,8351 | 0,6659 | 0,7410 |
| v2, Holdout | 125 | 464 | 354 | 96 | 110 | 0,7867 | 0,7629 | 0,7746 |
| v3, Holdout | 125 | 464 | 199 | 101 | 265 | 0,6633 | 0,4289 | 0,5209 |
| B6, Dev | 379 | 1 471 | 147 Zellen korrekt | 126 falsche Zellen | 1 324 | 0,5385 | 0,0999 | nicht ausgewiesen |

Quellen: `docs/harness_v3/ANALYSE_V3_VS_V2.md`,
`data/harness_v4/phaseA_diagnose_b6g/zusammenfassung.json`,
`data/harness_v4/phaseB_b6g_dev379/resolution.json`.

Wichtig: v2/Baseline/v3 wurden dort als F1 über ausgegebene Zellen gegen Gold
gemessen. B6 wird zusätzlich über Kandidaten- und Entscheidungsebenen
gemessen. Ein Vergleich darf deshalb nicht aus zwei einzelnen F1- oder
Recall-Zahlen bestehen.

## 3. Datensatz und Splits

- Records: `public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`
- Umfang: 699 Records, 120 Dokumente, 2 773 numerische Goldzellen.
- Dokument-Splits: Dev 379, Validation 195, Holdout 125.
- B6 misst auf Dev 379 mit 1 471 Goldzellen.
- Holdout und Validation bleiben für v4-Entwicklung gesperrt.
- Gold ist lesend in Diagnose und Bewertung vorhanden, nie im Produktivpfad.

## 4. V2-Kette

1. Volltext-Markdown aus `public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2`.
2. Korpus enthält Tabellen aus `<floats-group>` und `<back>`.
3. Promptgrenze: 70 000 Zeichen, kein Dokument wird gekürzt.
4. Modell: `gwdg/glm-5.3`, Temperatur 0,0.
5. Promptfassung: `v2_timepoint_cb`.
6. Ein Modellaufruf je Record, ein JSON-Objekt mit Zellen.
7. Antwortbudget Hauptlauf: 32 000 Tokens, Nachzug 8 000 Tokens.
8. Zusammenführung: je Record die letzte Zeile mit Zellen, sonst die erste.
9. Bewertung: Schlüssel Feld plus Arm, Toleranz 1e-6, Greedy in Goldreihenfolge.

V2 trägt keine Zell-, Zeilen- oder Quellen-IDs. Eine Zelle zeigt nicht auf
eine konkrete Tabelle, Zeile oder Textstelle.

## 5. V3-Kette

1. Ingestion und Dokumentidentität.
2. Markdown- und JATS-Parsing in ein Schema.
3. Evidenzindex mit stabilen Beleg-IDs.
4. Goldfreies Retrieval nach Record-Kontext und Zeitpunkt.
5. Tabellenkandidaten plus Modellkandidaten.
6. Wörtlichkeitsprüfung gegen Belegzelle und Dokumentposition.
7. Arm-, Prozent-, Baseline- und Endpunktprüfungen.
8. Deterministische Regeln mit IDs und Schweregraden.
9. Konfliktauflösung mit Ursache.
10. Ausgabe nur bei belegter Zelle, sonst offen.

Die Vergleichsmessung auf Holdout ist der entscheidende Befund: 172 alte bzw.
167 reproduzierte verlorene Zellen verteilen sich auf Abstinenz, falsche Werte
und Evidenzverwerfung; nur ein kleiner Teil entfällt auf inhaltliche Prüfungen.

## 6. B6-Kette

1. Dokumentmodell mit stabilen Source-IDs, Kopfhierarchie, Segmenten und Fußnoten.
2. Multi-Channel-Retrieval ohne semantisches Urteil.
3. Vier Kandidatenpfade: Tabelle, Prosa, Endpunkt und Audit.
4. Semantische Bindung von Arm, Statistik, Zeitpunkt, Population, Einheit und Endpunkt.
5. Evidenzklassen E1, E2 und E3 mit Reparaturleiter.
6. Konfliktauflösung mit Rangfolge und Belegschwelle.
7. Eine Zelle je Feld oder ein offener Konflikt.

B6 entscheidet nicht durch Häufigkeit, sondern durch Belegklasse, Kopfangabe,
Endpunktzeile, Herkunft und Unterstützung.

## 7. Informationsverluste je Ebene

| Ebene | Verlust | Beleg |
|---|---|---|
| Korpus/Volltext | 97 B6-Goldwerte stehen nicht im Text | Phase-A-Diagnose B6g |
| Modellkontext | V2 beantwortet 648 von 699 Records, 51 bleiben ohne Zellen | v2-Gesamtbilanz |
| Kandidaten | 39 B6-Goldwerte stehen im Text, werden aber nicht erzeugt | Phase-A-Diagnose B6g |
| Bindung | 551 B6-Goldzellen haben einen Wert, aber keinen Kandidaten mit Goldfeld | Phase-A-Diagnose B6g |
| Entscheidung | 340 B6-Goldzellen haben einen Goldkandidaten, bleiben aber offen | Phase-A-Diagnose B6g |
| Ausgabe | 26 B6-Goldzellen erhalten einen anderen Wert | Phase-A-Diagnose B6g |
| Ereignisse | 140 von 142 Ereigniszellen bleiben falsch oder offen | B6-Auflösung |

## 8. Wo v2 und v3 sich tatsächlich unterscheiden

- V2 liest den gesamten Volltext in einem Modellaufruf und gibt fast immer
  eine Zelle aus.
- V3 zerlegt die Aufgabe in Beleg, Kandidat, Prüfung und Konflikt.
- V3 verwirft Zellen, deren Beleg nicht wörtlich passt.
- V3 erzeugt mehr Struktur, verliert aber Abdeckung.
- Auf Holdout 125 gibt v3 300 bewertbare Zellen aus, v2 450.
- Der Unterschied ist deshalb zuerst eine Ausgabeentscheidung, erst danach
  eine Qualitätsfrage.

## 9. Offene Bestandteile für Phase B

- Für jede Goldzelle muss der Weg durch B6 aus vorhandenen Diagnosefeldern
  rekonstruiert werden.
- V2 und B6 müssen auf denselben Records verglichen werden.
- Kandidaten-, Bindungs- und Entscheidungsverluste müssen als Kaskade getrennt werden.
- Ereignisse brauchen eine eigene vollständige Zählung.
- Dauer-Aliase bleiben bis zu einem isolierten Ablationstest ungenutzt.
