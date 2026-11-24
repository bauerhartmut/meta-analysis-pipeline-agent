# Teil 10 – 06 Entscheidung (Abschlussbericht)

## Entscheidungstabelle (erste Seite)

| Frage | Antwort |
|---|---|
| V2 vs B6 auf identischen Records (Dev379) | V2 F1 0,770759 (1086/261/385) vs B6 F1 0,168578 (147/126/1324). Diff -0,602181. |
| Max. zusaetzliche korrekte B6-Zellen | 3 (Ergaenzung) + 6 (Konflikt) = 9 kombiniert. |
| Zusaetzliche Fehler dabei | A1 deterministisch +48 FP bei +3 TP. B1 +51 FP, -51 TP. Oracle A2 0 FP, Oracle B2 -6 FP. |
| Oracle-Obergrenze bester Hybrid | F1 0,77632 (Diff +0,005561), TP 1095 (+9), FP 255 (-6), FN 376 (-9). |
| Praktisch implementierbare deterministische Regel mit Gewinn | Keine. A1 F1 -0,011609, B1 F1 -0,036195. |
| Profitierende Felder | Ausschliesslich group_size (9/9 Oracle-TP). mean/SD/events ohne Gewinn. |
| Stabilitaet ueber Records | 9 TP auf 6 Records (1,6 %), Schaden auf 35 Records (B1). Nicht stabil. |
| Implementierung gerechtfertigt | Nein. |
| Ungeprueft | Uebertragung ausserhalb Dev379, Konfidenzintervalle, Zeitpunkt-Feinschliff, V6-Temperatur. |

## Entscheidung: Ergebnis A – Hybrid nicht sinnvoll

- Deterministische Strategien verschlechtern V2.
- Oracle-Obergrenze zu niedrig (+0,0056 F1, +9 TP), um Entwicklungs- und Regelkomplexitaet zu rechtfertigen.
- Konsequenz: V2 bleibt alleinige Extraktionsbasis. B6g bleibt Diagnosewerkzeug.
- Keine Implementierung, keine neue Architektur, kein weiterer Lauf.

## Begruendung nach Kriterien

- Absolute TP: +9 maximal, +3 / -51 deterministisch.
- FP: A1 +48, B1 +51. Precision faellt (A1 0,77897 vs 0,806236).
- Recall: Oracle +0,006, deterministisch negativ bzw. minimal.
- Stabilitaet: hoch konzentriert, nicht robust.
- Komplexitaet: Selektor muesste perfektes Wissen haben (welche der 5 C und 73 D richtig sind). Ohne Gold nicht formulierbar.
- Gold-Abhaengigkeit: Oracle nutzt Gold zur Auswahl, daher nicht implementierbar.
- Implementierbarkeit: keine vorab definierbare Regel (Feld/Arm/Kategorie) trennt die 9 richtigen von den 59 falschen B6-Kandidaten ohne Gold.

## Antworten auf die 9 Abschlussfragen (kurz)

1. V2 F1 0,770759 vs B6 0,168578 auf 379 identischen Records (siehe 00).
2. Maximal 9 korrekte Zellen (3+6).
3. Deterministisch 48–51 neue FP; Oracle 0 bis -6 FP.
4. Oracle 0,77632 (+0,005561).
5. Nein, keine deterministische Regel mit Gewinn gefunden.
6. Nur group_size.
7. Instabil (6/379 Records tragen alles).
8. Nein.
9. Ausserhalb Dev379, CIs, Zeitpunkt, Temperatur, disjunkte Saetze (siehe 05/07).

## Evidenzluecken

- Keine B6-Predictions ausserhalb Dev379, daher keine Aussage zu anderen Saetzen.
- 57er-Sperrliste nicht auffindbar, daher konservativ ohne Tuning gearbeitet.
- Bestehende 20/20 Tests unberuehrt (keine Aenderung ausserhalb teil10).
