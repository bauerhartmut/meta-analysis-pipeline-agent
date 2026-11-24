# Phase 1 – 04 Potenzialanalyse (Dev379-Basis 1086/261/385 F1 0,770759)

Keine Doppelzaehlung: FN 385 und FP 261 getrennt, Muster ueberschneiden sich (z.B. keine Ausgabe + Zeitpunkt nicht addieren). Teil6/Teil8-Basis 268 FP enthaelt 7 goldlose Zellen, daher dort F1 0,7688. Unten Hauptteil-Basis 261, Abweichung genannt.

## Ebene 1 theoretisch / Ebene 2 nachweisbar / Ebene 3 realistisch

### A. Outcome-Filter (validate_predictions.py, analytisch)

- E1: alle 76 Feld-nicht-gefragt im Einflussbereich.
- E2: 18/76 erfasst (0 group_size), 0 TP-Verlust Dev und disjunkt. Quelle Teil6.
- E3: +0 TP, -18 FP Dev (neu 1086/243/385 F1 0,7757), -26 FP disjunkt (941/260/361 F1 0,7519). Implementierung offen (Simulation, kein Produktivcode). Risiko: 6 Gold-Verletzungen `yun2024:455-460` comparator_events 20,0 stetig, 58/76 FP bleiben. Aufwand niedrig, offline testbar, kein Modellauf.

### B. Stilles Weglassen / keine Ausgabe 206 FN

- E1: 206.
- E2: iii 112 in 59 Records (Feld fehlt bei vorhandener Zeile), ii 94 in 28 Records (Zeile ohne Zellen). Roh: 56 length, 28 stop, 10 Timeout. Quelle Teil6/Teil7.
- E3: unbekannt ohne Modellauf. Parser (Teil8) +0 auf 32 stop (`cells []`). Retry T=0,3 (Teil9) +0 auf 19 Records. Einziger Hebel waere Prompt/Kontext/Modell (neuer Lauf, hohes Risiko, kein Beleg).

### C. Zeitpunkt 81 FN + 121 ohne Zeitfeld + 10 in V2/V6-Schnittmenge

- E1: 81.
- E2: 0/121 mit Zeitfeld in V2, V6 trifft 0/10. v2-Zweig kennt kein Zeitfeld pro Zelle, v6 schon. Quelle Teil6/Teil7/Teil8.
- E3: unbekannt, zwingend neuer Modellauf (v6-Prompt oder Zielzeitpunkt). V6-Schnittmenge zeigt +3 TP bei +83 FP (F1 -0,075). Kein GO ohne isolierten Test.

### D. Other-FP 173 (Gold mit anderem Wert)

- E1: 173.
- E2: groesste FP-Klasse, Mean 106 darunter. Beispiele `yun2024:110/111`.
- E3: unbekannt. Ursachenmix Textlimit/Kontext/Modell/Matching. Kein deterministischer Filter ohne Gold moeglich. Neuer Lauf noetig, Risiko hoch.

### E. Arm vertauscht 12 FP + 11 FN

- E1: 23 Zellen.
- E2: klein, aber diagnosefaehig.
- E3: klein positiv moeglich, falls Beleg vorhanden (Tabellenkopf). Offline pruefbar gegen gespeicherte Texte, aber Regel ohne Gold riskant. Eher CONDITIONAL.

### F. Aenderungswert 40 FN / andere N 6 / sonst 41

- E1: 87.
- E2: belegbar in Beispielen.
- E3: unbekannt, Prompt-sensitiv (post-test-Regel). Neuer Lauf noetig.

## Kosten/Risiko-Tabelle

| Ansatz | TP | FP | FN | Risiko korrekte zu verlieren | Aufwand | Modellauf | Reproduzierbar |
|---|---|---|---|---|---|---|---|
| Outcome-Filter | 0 | -18 Dev | 0 | niedrig (6 Ausnahmen) | niedrig | nein | ja |
| Parser-Reparatur | 0 gemessen | 0 | 0 | niedrig | niedrig | nein | ja |
| Arm-Regel | klein unbekannt | unbekannt | unbekannt | mittel | mittel | nein/teils | teils |
| Zeitpunkt-Prompt | unbekannt (V6 +3/-83) | hoch | unbekannt | hoch | mittel | ja | ja mit Run-ID |
| Kontextlimit erhoehen | unbekannt | unbekannt | unbekannt | mittel | mittel | ja | ja |
| Temperatur-Retry | 0 gemessen | 0 | 0 | niedrig | Kosten 15k Tokens | ja | ja |

Fazit: Nur Outcome-Filter hat E3 mit 0 TP-Verlust beidseitig. Alles andere ist E2 ohne belastbare E3.
