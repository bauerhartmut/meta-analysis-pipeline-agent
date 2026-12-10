# Gutachterbericht: automatischer Metaanalyse-Audit

**Manuskript:** `data/meta_nachbau/autonom_e2e_20261210/berichte/metaanalyse_volltext.md`

**Quelle der Behauptungen:** Modellaufruf

## Zusammenfassung

- Geprüfte Primärstudien: **3**
- davon vollständig verifiziert: **3**
- Kritische Befunde: **0**
- Hinweise: **7**
- Nicht prüfbar: **0**
- Behaupteter Pool: g = -1.1630; nachgerechnet: g = -1.1630 (k = 3)
- R-Gegenrechnung: größte Abweichung 3.68e-06

## 1. Kritische Befunde (Major)

Keine Befunde.

## 2. Hinweise und Abweichungen (Minor / Needs Review)

| Pruefung | Studie | Befund |
|---|---|---|
| Einzeleffekt | S07 | Rundungsdifferenz: -1.4560 gegen -1.4563. |
| Einzeleffekt | S04 | Rundungsdifferenz: -1.0680 gegen -1.0683. |
| Doppellektuere | S01 | 25 gelesene Zeile(n) ohne verifizierten Span. |
| Einzeleffekt | S01 | Rundungsdifferenz: -1.0080 gegen -1.0078. |
| Pool g gegen Nachrechnung | - | Rundungsdifferenz: g = -1.1630 im Manuskript, -1.1630 nachgerechnet. |
| Risk of Bias | - | Das Manuskript nennt keine Risk-of-Bias-Bewertung. |
| Egger-Test | - | Egger-Test bei k = 3: unterpowert, Aussagekraft gering. |

## 3. Verifizierte Befunde

| Studie | PMCID | E1/n1 | E2/n2 | g (Manuskript) | g (nachgerechnet) | Span | Vergleich | Status |
|---|---|---|---|---|---|---|---|---|
| S07 | PMC4429329 | 2/25 | 14/25 | -1.4560 | -1.4563 | ok | ok | verifiziert |
| S04 | PMC9540995 | 8/18 | 23/27 | -1.0680 | -1.0683 | ok | ok | verifiziert |
| S01 | PMC11186684 | 2/40 | 10/40 | -1.0080 | -1.0078 | ok | ok | verifiziert |

Ein Befund gilt als verifiziert, wenn die Rohzahlen zeichengleich im Volltext stehen, das Vergleichs-Gate sie durchlässt und die Nachrechnung den genannten Wert bestätigt.

### Bestätigte Kennzahlen

- **Studie verifiziert:** Rohzahlen, Vergleich und Nachrechnung stimmen.
- **Studie verifiziert:** Rohzahlen, Vergleich und Nachrechnung stimmen.
- **Studie verifiziert:** Rohzahlen, Vergleich und Nachrechnung stimmen.
- **PRISMA-Arithmetik:** gescreent - ausgeschlossen - kein Volltext = Volltexte stimmt (8).
- **Gewichtssumme:** Gewichte summieren sich zu 100.00 %.
- **Zahl im Text:** -1,163 steht an 3 Stellen (Abstract und Ergebnisse).

## 5. Methode

Der Audit liest die behaupteten Zahlen aus dem Manuskript, sucht jede Rohzahl im Volltext und verlangt einen zeichengenauen Span (`fulltext[start:end] == quote`). Die Doppellektüre läuft über denselben Extraktor wie die Manuskripterstellung. Gerechnet wird ausschließlich aus verifizierten Rohzahlen: ln(OR) mit Haldane-Anscombe bei Nullzellen, Hedges' g über `meta/convert.py`, Pooling mit REML und Hartung-Knapp-Sidak. Nichts wird geschätzt; fehlt ein Wert, steht das als nicht prüfbar im Bericht.

