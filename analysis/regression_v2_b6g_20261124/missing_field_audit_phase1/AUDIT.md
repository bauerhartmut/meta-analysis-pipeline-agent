# Phase 1: Missing-Field- & Truncation-Audit (offline, keine Codeaenderung)

Skript: `audit_truncation.py`. Rohdaten: `audit_truncation.json`, `audit_truncation_zeilen.csv`
(389 Zeilen, je fehlendem Feld: Volltext-Status, Gold-Fundstelle, Prompt-Status).

## 1. Mengenabgleich (exakte Ueberlappung, konkrete IDs in JSON/CSV)

- Teil 5 Dev-FN 385 Zellen in 149 Records; davon Muster „keine V2-Ausgabe im Feld": 206 FN in 87 Records.
- Teil 6 Dev: (ii) Zeile ohne Zellen 94 FN in 28 Records + (iii) Feld fehlt 112 FN in 59 Records = 206 FN in 87 Records. Union ii+iii = exakt die 87 Teil-5-keine-Ausgabe-Records.
- Teil 7: 389 still fehlende Felder (Dev 206 + disjunkt 183, 0 explizit) in 168 Records.
- Leere Zeilen: 51 Records (Dev 29: 15 stop/keine_verwertbar + 11 length/kein_json + 3 Timeout; disjunkt 22: 17 + 3 + 2). Davon stop/keine_verwertbaren = 32 (15 Dev + 17 disjunkt) = die 32 leeren `{"cells": []}`-Records aus Teil 8.
- Schnitt Teil-5-keine ∩ Teil-6-ii: alle 28 ii-Records (Liste in JSON).
- Disjunkt: 361 FN, davon 183 fehlend (ii 22 + iii 161).

## 2. Volltext- und Truncation-Befund (je Feld, Wortgrenzen-Suche)

Alle 389 Volltexte vorhanden und nicht leer. Limit-Logik verifiziert:
`build_prompt()` nutzt `text[:45000]` (Head-Truncation, keine Priorisierung);
`run_extended_extraction.work()` liest die ganze Datei und kuenstigt dann im Prompt.

| Split | n | Gold im Volltext | trunkationsbedingt (Fundstelle >= 45000) | im Prompt, trotzdem FN | Gold nirgends |
|---|---|---|---|---|---|
| Dev379 | 206 | 139 | 1 | 138 | 67 |
| Disjunkt320 | 183 | 112 | 10 | 102 | 71 |
| Summe | 389 | 251 | 11 | 240 | 138 |

- 64 von 699 Records haben Volltexte laenger als 45000 Zeichen (Prompt-Zeichen gesamt ca. 20,1 Mio., Schnitt 28.762).
- Die 11 trunkationsbedingten Faelle nach Feld/Arm: events/intervention 1, mean/comparator 5, standard_deviation/comparator 5.
- 240 von 389 fehlenden Feldern stehen im Prompt-Bereich, wurden aber still weggelassen (Modell-/Prompt-Anteil, kein Eingabe-Defizit). 138 stehen in keinem lokalen Volltext (kein Kontext-Trick erreichbar).

## 3. Upper Bound (belastbar, deterministisch)

- Sicher durch Kontextaufbereitung erreichbar: **11 FN** (1 Dev + 10 disjunkt), naemlich Gold steht im Volltext, aber jenseits des 45000-Limits.
- Theoretisch maximal (alle Gold-im-Text-FN): 251 FN, davon sind 240 bereits im Prompt — dafuer braucht es Prompt-/Modellaenderungen, keine Kontext-Umstellung.
- Anteil am Dev-F1: 1 FN von 385 entspricht ca. +0,0007 Recall-Punkten; selbst alle 11 FN wuerden Dev-F1 nur von 0,7708 auf ca. 0,7721 heben (Schaetzung, kein Lauf).
- Die 206 „keine Ausgabe"-FN sind damit zu ca. 67 % (139/206 Dev) kein Eingabeproblem.

## 4. Technischer Vorschlag V2.2 (nur bei GO)

Deterministische, opt-in Kontextaufbereitung im 45000-Budget (Default 100 % unveraendert):
Results-/Tabellen-Priorisierung (Tabellen inkl. Captions/Fussnoten + Abstract vor Einleitung/Diskussion/Referenzen), z. B. als `build_prompt_v22(record, text, limit, aktiv=False)` in `run_extended_extraction.py` oder Hilfsmodul unter `yun_full/`, hinter Flag analog `wende_outcome_filter_an`.
Erwartung gemaess Upper Bound: ca. +1 Dev-FN und +10 disjunkt-FN im besten Fall, 0 Regressions-Risiko ausserhalb der 11 Faelle (Fail-closed ohne Flag).

## 5. STOP-Punkt: Freigabe erforderlich

- Audit-Zahlen + Upper Bound: siehe oben (11 sicher, 251 theoretisch).
- Diff: noch keiner (Phase 2 startet erst nach Freigabe).
- Kostenschaetzung Challenger-Run (699 Records, v2_timepoint, unveraendertes Budget): ca. 20,1 Mio. Prompt-Zeichen (~5,0 Mio. Input-Tokens bei ~4 Zeichen/Token), Output klein (JSON-Zellen, max_tokens 32000 wie Nachzug). Euromodell ueber Gateway wie bisher; kein Preis bekannt, daher nur Token-Schaetzung.
- **Kein Modelllauf ohne ausdrueckliche Freigabe.**
