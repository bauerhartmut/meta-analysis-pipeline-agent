# Phase E4: Arm-Level-Validierung (visuelle Referenz)

Read-only: keine Parser-, Gold- oder Scoring-Aenderung. Referenz sind
die am gerenderten Tabellenbild abgelesenen Originalwerte
(`daten/phase4_originalwerte.json`), nicht die Extraktion.

## 1. Kennzahlen

| Kennzahl | Wert | 95 %-Intervall (Wilson) |
|---|---:|---|
| Faktor-Precision | 20 / 20 (100.0 %) | 83.9-100.0 % |
| Outcome-Precision | 20 / 20 (100.0 %) | 83.9-100.0 % |
| Arm-Precision | 20 / 20 (100.0 %) | 83.9-100.0 % |
| Zahlen-Precision | 20 / 20 (100.0 %) | 83.9-100.0 % |

Vollstaendig richtig (Arm und Zahlen): **20 / 20**.
Verwechslungen (Wert an einem anderen Arm derselben Zeile): 0.
Nicht gefundene Zellen: 0.

## 2. Nach Layouttyp

| Layout | Arme | vollstaendig richtig | Abweichungen |
|---|---:|---:|---:|
| inline | 14 | 14 | 0 |
| zweiszeilig | 6 | 6 | 0 |

## 3. Einzelpruefung

| ID | Study | Zeile (gedruckt) | Faktor / Stufe | Original M (SD) | Extraktion M (SD) | Study | Faktor | Stufe | Outcome | Arm | Zahlen |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E4-01 | Study 1 | Attitudes towards character (Nimuk) | Message Source / Human | 4.38 (0.65) | 4.38 (0.65) | ja | ja | ja | ja | ja | ja |
| E4-02 | Study 1 | Attitudes towards character (Noni) | Message Label / AI | 4.03 (0.76) | 4.03 (0.76) | ja | ja | ja | ja | ja | ja |
| E4-03 | Study 1 | Story- Consistent Beliefs | Message Source / Human | 3.51 (0.66) | 3.51 (0.66) | ja | ja | ja | ja | ja | ja |
| E4-04 | Study 1 | Story- Consistent Beliefs | Message Label / Human | 3.59 (0.68) | 3.59 (0.68) | ja | ja | ja | ja | ja | ja |
| E4-05 | Study 1 | Counterarguing | Message Source / AI | 2.17 (0.79) | 2.17 (0.79) | ja | ja | ja | ja | ja | ja |
| E4-06 | Study 1 | Transportation | Message Label / AI | 3.41 (0.65) | 3.41 (0.65) | ja | ja | ja | ja | ja | ja |
| E4-07 | Study 2 | Policy Support | Message Source / AI | 4.17 (0.62) | 4.17 (0.62) | ja | ja | ja | ja | ja | ja |
| E4-08 | Study 2 | Attribution - Individual Solution | Message Source / Human | 3.02 (0.87) | 3.02 (0.87) | ja | ja | ja | ja | ja | ja |
| E4-09 | Study 2 | Attribution - Social Solution | Message Label / AI | 4.09 (0.95) | 4.09 (0.95) | ja | ja | ja | ja | ja | ja |
| E4-10 | Study 2 | Attribution - Individual Cause | Message Source / AI | 3.12 (0.99) | 3.12 (0.99) | ja | ja | ja | ja | ja | ja |
| E4-11 | Study 2 | Attribution - Social Cause | Message Label / Human | 4.04 (0.72) | 4.04 (0.72) | ja | ja | ja | ja | ja | ja |
| E4-12 | Study 2 | Self-Referencing | Message Source / Human | 3.61 (1.03) | 3.61 (1.03) | ja | ja | ja | ja | ja | ja |
| E4-13 | Study 2 | Self-Referencing | Message Label / Human | 3.52 (1.08) | 3.52 (1.08) | ja | ja | ja | ja | ja | ja |
| E4-14 | Study 2 | Psychological Reactance | Message Label / AI | 1.63 (0.73) | 1.63 (0.73) | ja | ja | ja | ja | ja | ja |
| E4-15 | Study 3 | Behavioral Intention | Message Label / AI | 3.79 (0.82) | 3.79 (0.82) | ja | ja | ja | ja | ja | ja |
| E4-16 | Study 3 | Perceived Severity | Message Label / AI | 4.28 (0.76) | 4.28 (0.76) | ja | ja | ja | ja | ja | ja |
| E4-17 | Study 3 | Perceived Susceptibility | Message Source / AI | 3.48 (0.78) | 3.48 (0.78) | ja | ja | ja | ja | ja | ja |
| E4-18 | Study 3 | Perceived Susceptibility | Message Label / Human | 3.51 (0.83) | 3.51 (0.83) | ja | ja | ja | ja | ja | ja |
| E4-19 | Study 3 | Transportation | Message Source / Human | 3.36 (0.79) | 3.36 (0.79) | ja | ja | ja | ja | ja | ja |
| E4-20 | Study 3 | Transportation | Message Label / Human | 3.48 (0.7) | 3.48 (0.7) | ja | ja | ja | ja | ja | ja |

## 4. Abweichungen

Keine. Alle 20 gepruefte Arme stimmen in Study, Faktor, Stufe,
Outcome, Arm und beiden Zahlen mit dem Bild ueberein.

## 5. Abstinierte Faelle (ausserhalb der Stichprobe)

- **Table 1 / Age**: Kopfzeile ist 'M (SD) or n (%)' je Study; es gibt keine F- und keine Partial-eta-Spalte. Die drei Zellen sind korrekt abgestiniert.
- **Table 1 / Study 1 als Abschnittsueberschrift**: Die Zeile 'Study 1' auf Seite 5 ist eine Abschnittsueberschrift im Fliesstext (Method/Sample), kein Tabellenblock-Trenner.

## 6. Grenzen

- 20 von 88 Armen (23 %). Die Stichprobe ist geschichtet, aber klein;
  das Wilson-Intervall ist bei 20/20 rund 83-100 %.
- Referenz ist eine visuelle Lesung durch den Agenten, keine zweite
  Person. Ein unabhaengiger Zweitleser waere die naechste Stufe.
- Geprueft wurde Table 2; Table 3 ist eine wertegleiche Dublette und
  zaehlt nicht als unabhaengige Beobachtung.
- Die Behandlung/Kontrolle-Semantik (AI = Behandlung) stammt aus der
  Goldtabelle, nicht aus dem Bild; geprueft ist die Spaltenidentitaet.
