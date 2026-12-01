# Phase 16: Präregistrierter, typisierter Scorer — Bericht

Präregistrierung: `praeregistrierung.md`, SHA-256
`f93deeff06e5ae3a1ba88e12ff7c1c11d6a096517c931dba19672669b51ee838`,
committet **vor** dem ersten Scoring-Lauf. Kein Modellaufruf, Referenz v3
unverändert.

## Scorer-Validierung: 10 von 10

Alle zehn präregistrierten synthetischen Fälle liefern die erwartete
Klassifikation — einschließlich der beiden verschränkten Fälle 9 und 10
(Effekt richtig bei falschem Rohwert, Rohwert richtig bei falschem Effekt).
Der Scorer trennt die Ebenen also tatsächlich.

## Ebene A: Rohdaten

| Feldtyp | TP | FP | FN | UNSCORABLE |
|---|---:|---:|---:|---:|
| mean | 6 | 0 | 0 | 2 |
| sd | 6 | 0 | 0 | 0 |
| n | 2 | 0 | 0 | 0 |
| md | 2 | **2** | 0 | 0 |
| or | 2 | 0 | 0 | 0 |
| f | 0 | 0 | 0 | 1 |
| df | 0 | 0 | 0 | 1 |

Gesamt: TP 18, FP 2, FN 0, UNSCORABLE 4 → Precision 0,90, Recall 1,00, F1 0,947.

Die beiden FP sind S002/R001 (Agent 0,001 gegen Gold 0,014) und S002/R002
(Agent 0,059 gegen Gold −0,059 — Vorzeichen). Beides sind **belegbare**
Abweichungen, also echte FP.

## Ebene B: Effektberechnung

| Feldtyp | TP | FP | FN |
|---|---:|---:|---:|
| g | 1 | 0 | 0 |

Nur S001/R001 hat eine extrahierte Effektstärke; sie trifft mit 0,00
Abweichung. Präzision und Recall sind hier **nicht** aussagekräftig (n = 1).

## Ebene C: Evidenz und Zuordnung

| Feldtyp | TP | FP | FN |
|---|---:|---:|---:|
| studie | 9 | 0 | 0 |
| arm | 1 | 0 | **6** |
| unit | 3 | 0 | **6** |

Gesamt: TP 13, FP 0, FN 12 → Precision 1,00, Recall 0,52, F1 0,684.

Das ist der eigentliche Befund dieser Phase: **Der Agent trifft keine falsche
Zuordnung (kein FP), liefert aber die Hälfte der Evidenzfelder gar nicht.**
Für sieben Effekte fehlt die Armzuordnung (nur S001 hat sie, über den
Arm-Resolver aus Phase 11), für sechs fehlt die Einheit. Das ist eine
**Vollständigkeitslücke des Zeilenschemas**, keine Fehlklassifikation.

## UNSCORABLE: 4 Felder

S005/R001 (`mean_t`), S006/R001 (`f`, `df`), S006/R002 (`mean_t`) — alle ohne
Primärtext. Sie zählen **weder** als TP noch als FN noch als FP.

## Abweichung vom Protokoll (offen ausgewiesen)

Beim ersten Lauf war Ebene C **leer**, weil ich im Skript keine C-Goldfelder
angelegt hatte. Das war ein Implementierungsfehler, keine Regeländerung: Die
Präregistrierung verlangt C ausdrücklich. Ich habe die C-Daten ergänzt und
den Lauf wiederholt. Die Regeln, Toleranzen und Zustandsdefinitionen sind
unverändert — der Präregistrierungs-Hash gilt für alle Läufe.

## Bekannte Einschränkungen

* **Zirkularität auf Ebene C:** Die Agent-Werte für `studie`, `arm` und
  `unit` stammen aus den in Phase 9/11 dokumentierten Zuordnungen, nicht aus
  einer neuen Extraktion. Ebene C misst deshalb vor allem, **ob** diese Felder
  überhaupt geliefert werden — nicht, wie gut sie neu gelesen werden.
* Ebene B bleibt bei n = 1; eine belastbare Aussage über die
  Effektberechnung braucht mehr extrahierte Effektstärken.
* Die 0,5-%-Toleranz wurde aus `phase5_rohwert_abgleich.py` übernommen und
  nicht neu justiert.
* Keine Gesamt-F1 über Ebenen oder Feldtypen — wie präregistriert.

## Was sich jetzt getrennt beantworten lässt

| Frage | Antwort | Ebene |
|---|---|---|
| Liest der Agent Tabellenwerte korrekt? | **ja**, Precision 0,90 (die 2 FP sind belegte Fehler) | A |
| Ordnet er Werte richtig zu? | **ja, wo vorhanden** — kein FP; aber 12 fehlende Evidenzfelder | C |
| Berechnet er die Effektstärke korrekt? | **ja, n = 1** — nicht verallgemeinerbar | B |
