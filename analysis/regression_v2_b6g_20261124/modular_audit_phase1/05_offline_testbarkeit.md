# Phase 1 – 05 Offline-Testbarkeit

## Was mit vorhandenen Predictions geht

1. Deterministische Validierung: ja. `validate_predictions.py` + `validator.py` lesen Predictions, schreiben nur Warnungen. Outcome-Regel aus Teil6 ist reine Feldregel (binaer vs stetig) und braucht kein Gold zur Anwendung, nur zur Messung.
2. Nachverarbeitung: ja, solange kein Ersatz aus neuem Modell noetig. Streichen regelwidriger Zellen wie Teil6-Simulation ist offline nachrechenbar (Neu-Matching nach Scorer).
3. Outcome-/Feldfilter: ja. Teil6 zeigt 0 TP-Verlust Dev (1086/248/385 F1 0,7743 auf Teil6-Basis) und disjunkt (941/260/361 F1 0,7519). 18/76 erfasst, 58 bleiben. Nicht implementiert, nur simuliert. Erneute Implementierung verboten in Phase 1.
4. Parsing/Normalisierung: bedingt. Nur falls Roh-`content` gespeichert (`--save-content` Standard). Teil8: 32 stop sind exakt `cells []`, toleranter Parser +0. Kein Nachholen ohne Content.
5. Armzuordnung: bedingt. Benoetigt Tabellenkopf/Zeile aus gespeichertem Text. `candidate_split.py`-Belege vorhanden, aber Regel ohne Gold riskant.
6. Zeitpunkt: bedingt. `annotate_timepoints` + `candidate_split`-Belege vorhanden, aber V2-Zellen tragen kein Zeitfeld. Auswertung ohne Modell moeglich (0/121), Korrektur braucht Lauf.

## Was zwingend neuen Modellauf braucht

- Promptaenderung (Zeitpunktzweig, Feldliste, Kontext, Limit 45000).
- Kontextaenderung (anderer Textausschnitt, Tabellenparser).
- Modell-/Temperaturwechsel (Teil9 T=0,3 war Lauf, kein Offline-Test).
- Jede Aenderung an `build_prompt`, `call`, `FIELDS`, `PROMPT_VERSION`.

## Teil6-Outcome-Filter im Detail

- Entfernt: Dev 20 Zellen (18 Scorer-FP + 2 goldlose), disjunkt 26 FP.
- Erhalten: alle 1086 Dev-TP und 941 disjunkt-TP.
- Falsch-Ergebnisse: keine TP-Kosten gemessen; 6 Gold-Verletzungen bleiben als bekannte Ausnahme (`yun2024:455-460`).
- Konsistenz: Dev F1 0,7688 auf 0,7743 (Teil6-Basis), disjunkt 0,7442 auf 0,7519. Auf Hauptteil-Basis Dev 0,7708 auf 0,7757. Richtung konsistent, Hoehe haengt von 7 goldlosen Zellen ab.
- Status: Simulation in `simulation_outcome_filter.csv`, kein Produktivcode. Darf in Champion-Challenger als erster Challenger mit gespeicherten Predictions getestet werden.

## Grenzen

- Ohne Roh-Content kein Parservergleich. Keine Inhalte erfinden, keine Modellantworten simulieren.
- Neue Schwellen nach Ergebnissen verboten. Outcome-Regel stammt aus Aufgabendefinition, nicht getunt.
