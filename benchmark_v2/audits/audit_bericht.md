# Auditbericht

Stand: 2026-12-04. Pruefgegenstand: der eingefrorene Datensatz aus
`clean_gold/effects.jsonl` und `challenge_set/effects.jsonl`.

## 1. Verfahren

1. **Automatische Validierung** (`scripts/05_validate.py`): 105.731
   Schema-Pruefungen, Re-Derivation jeder Zeile aus der Registry-Rohdatei,
   SHA-256-Abgleich, Pruefung der zitierten Tabellenzeile, Split-Abdeckung.
   Ergebnis: 0 Fehler, 0 Warnungen.
2. **Unabhaengige 10-%-Stichprobe** (`scripts/08_audit.py`): 97 von 967
   Zeilen, geschichtet nach Datensatz, Seed 20261204. Zweiter Parser-Pfad
   (stdlib-ElementTree, eigener Zahlenausdruck, keine rowspan-Logik), damit
   ein Fehler im Produktionsparser auffaellt statt bestaetigt zu werden.
   Ergebnis: 0 Wertabweichungen in 97 Zeilen (4 Clean, 93 Challenge).
3. **Manuelle Sicht**: drei Clean-Zeilen und mehrere Challenge-Zeilen wurden
   gegen die gedruckte Tabellenzeile gelesen.

## 2. Manuelle Befunde

**Clean Gold, drei Beispiele:**

- CG-0001 (NCT00941798): schwere Asthma-Exazerbation, 2 vs. 6 Ereignisse,
  N 749/759 im Tabellenkopf, Zeile "Patients with serious asthma
  exacerbation". Stimmt.
- CG-0002 (NCT01027754): CO-verifizierte Abstinenz Woche 12, 6 vs. 0,
  N 57/55, Zeile "Primary outcome: CO-verified abstinence at 12 weeks".
  Stimmt.
- CG-0003 (NCT01027754): dieselbe Outcome Woche 24, 3 vs. 0. Stimmt.

**Challenge Set, gefundener Fehler und Korrektur:**

Die erste Stichprobe zeigte bei NCT00771030 TEAE-Werte (5 vs. 4), die einer
Baseline-Zeile "Females, n (%)" zugeordnet waren. Ursache: Der Outcome-Anker
wurde nur irgendwo in der Tabelle verlangt, nicht in der Zeile. Daraufhin
wurde die Regel verschaerft: Der Outcome-Anker muss in derselben Zeile
stehen; bei Tabellen mit Zeitpunkt-Zeilen ist der Tabellenanker plus
Zeitpunkt-Qualifier erlaubt. Nach dem Rebuild war die neue Stichprobe
wertseitig fehlerfrei. Der Fall ist im Datensatz nicht mehr enthalten.

## 3. Diskordanzen

626 vollstaendige Registry-Outcomes hatten in der besten geladenen
Publikation keine Fundstelle. Sie stehen in `audits/diskordanzen.jsonl` und
sind nicht als Goldzeile verwendet. Das ist die wichtigste offene Luecke:
Ein Teil dieser Faelle ist vermutlich in der Primaerpublikation belegt, die
nicht unter den DERIVED-Referenzen der Registry stand.

## 4. Grenzen des Audits

- Die 10-%-Stichprobe prueft, ob die gedruckten Werte in der zitierten Zeile
  stehen. Sie prueft nicht vollstaendig, ob die Zeile zum richtigen Outcome
  gehoert. Der Outcome-Anker und die manuelle Sicht reduzieren dieses Risiko,
  beseitigen es aber nicht.
- 590 der 932 Challenge-Zeilen sind Fliesstext-Evidenz. Dort ist die Bindung
  schwaecher als bei einer Tabellenzeile.
- Die Stichprobe ist keine vollstaendige Doppelannotation. Fuer eine
  Veroeffentlichung waere eine unabhaengige zweite Annotation von mindestens
  10 % durch eine Person noetig.

## 5. Fazit

Der Datensatz ist formal konsistent und die Clean-Gold-Zeilen sind in der
Sichtprobe korrekt. Die groesste inhaltliche Luecke ist nicht die
Wertgenauigkeit, sondern die **Abdeckung**: 9 Clean-Gold-Studien sind zu
wenig fuer eine Primaerbenchmark. Der naechste Schritt ist der PMC-Linker
ueber die NCT-ID, nicht eine Lockerung der Evidenzregel.
