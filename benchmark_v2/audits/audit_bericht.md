# Auditbericht

Stand: 2026-12-04, Version 2.1.0. Pruefgegenstand: `clean_gold/effects.jsonl`
und `challenge_set/effects.jsonl`; `values_only.jsonl` ist kein Gold und wird
nur strukturell geprueft.

## 1. Verfahren

1. **Automatische Validierung** (`scripts/05_validate.py`): 199.082
   Schema-Pruefungen, Re-Derivation jeder Goldzeile aus der Registry-Rohdatei,
   SHA-256-Abgleich, Pruefung der zitierten Tabellenzeile, der
   Publikationszellen und der Split-Abdeckung. Ergebnis: 0 Fehler, 0
   Warnungen.
2. **Unabhaengige 10-%-Stichprobe** (`scripts/08_audit.py`): 22 von 209
   Goldzeilen (10,5 %), geschichtet nach Datensatz, Seed 20261204. Zweiter
   Parser-Pfad (stdlib-ElementTree, eigener Zahlenausdruck, keine
   rowspan-Logik), damit ein Fehler im Produktionsparser auffaellt statt
   bestaetigt zu werden. Ergebnis: 0 Wertabweichungen (4 Clean, 18
   Challenge).
3. **Manuelle Sicht**: drei Clean-Zeilen und mehrere Challenge-Zeilen wurden
   gegen die gedruckte Tabellenzeile gelesen.

## 2. Befunde aus dem ersten Audit und ihre Behebung

Der erste Audit (Commit `61ded76`) fand konkrete Fehler. Sie wurden behoben,
nicht umgangen:

| Befund | Behebung | Pruefung |
| --- | --- | --- |
| Die Zeile aus NCT05399485 mit `timeFrame = "Month 6 through Month 12"` zitierte die 6-Monats-Zeile | Zeitpunkt wird jetzt aus Zeilenlabel/Header abgeleitet; abweichender Zeitpunkt -> `values_only` | Die Zeile ist nicht mehr im Gold |
| Zwei Zeilen aus NCT01635218 banden den Wert 7 an die Label-Spalte "7 or less" | Label-Zellen werden vom Zahlenmatching ausgeschlossen; Publikationszellen je Arm gespeichert | Keine Goldzelle liegt in einer Label-Spalte |
| 826 Challenge-Zeilen ohne vollstaendige Arm-/N-/Zeitpunktbindung (davon 616 ohne Arm oder N) | aus dem Gold entfernt, nach `values_only.jsonl` verschoben, `verification.status = unbound` | Challenge 106 statt 932 Zeilen |
| Abdeckungsmatrix zaehlte `parallel` doppelt (1.930 Zeilen bei 967) | Platzhalter entfernt, Interventionsmodell genau einmal gezaehlt | `parallel` 133, `crossover` 1, Summe 134 |
| Berichte nannten die falsche Reproduktionsreihenfolge | 04 -> 07 -> 06 -> 05 -> 08 -> 09 | README und Datenbericht korrigiert |
| Quellenbericht behauptete Einzelfallpruefung fuer Text-Mining | Formulierung korrigiert: Text-Mining verwendet, Unknown ausgeschlossen | Abschnitt 4 |
| SHA-256-Vergleich in der Validierung war ein No-op | echter Vergleich gegen das Manifest | 0 Fehler |
| Kein Datensatzmanifest | `scripts/09_manifest.py`, `dataset_manifest.json` mit SHA-256 je Datei | Version 2.0.0 |

Der zweite und der dritte Audit fanden denselben Fall in wechselnder
Nummerierung: In NCT00811395 wurde der Wert 3 aus der Label-Zelle
"ALT > 3 µL" gelesen. Die Bindung bestimmt jetzt Tabellen-Labelspalten
(Spalten, in denen mehr als 60 % der Zellen Buchstaben enthalten) und
ergaenzt eine zeilenbezogene Regel: Beginnt eine Zeile mit mehr als zwei
Zellen mit Text, ist Spalte 0 eine Labelspalte. Der Fall steht in
`values_only`; keine Goldzelle liegt in einer Label-Spalte.

Zusaetzlich wurde die Text-Evidenz aus dem Gold entfernt. Der Ausloeser war
NCT00771030: In einem Satz ueber Dosierungen und Kohorten wurden die
Kohortennummern 5 und 4 als TEAE-Ereigniszahlen 5 und 4 gelesen. Solche
Saetze sind kein Gold. Die Textzeilen stehen jetzt in `values_only`
(aktuell 986).

## 3. Manuelle Befunde

**Clean Gold, drei Beispiele:**

- CG-0001 (NCT00941798): kumulative Inzidenz einer schweren
  Asthma-Exazerbation, 2 vs. 6, N im Tabellenkopf, Zeile
  "Patients with serious asthma exacerbation". Stimmt.
- CG-0002 (NCT01027754): CO-verifizierte Abstinenz Woche 12, 6 vs. 0,
  N 57/55, Zeile "Primary outcome: CO-verified abstinence at 12 weeks".
  Stimmt.
- CG-0003 (NCT01027754): dieselbe Outcome Woche 24, 3 vs. 0, Zeile
  "Secondary outcome: CO-verified abstinence at 24 weeks". Stimmt.

**Challenge Set, gefundener Fehler und Korrektur:**

Die erste Stichprobe zeigte bei NCT00771030 TEAE-Werte (5 vs. 4), die einer
Baseline-Zeile "Females, n (%)" zugeordnet waren. Ursache: Der Outcome-Anker
wurde nur irgendwo in der Tabelle verlangt, nicht in der Zeile. Daraufhin
wurde die Regel verschaerft: Der Outcome-Anker muss in derselben Zeile
stehen. Nach dem Rebuild war die neue Stichprobe wertseitig fehlerfrei; der
Fall ist im Gold nicht mehr enthalten.

## 4. Diskordanzen

952 vollstaendige Registry-Outcomes hatten in der besten geladenen
Publikation keine Fundstelle. Sie stehen in `audits/diskordanzen.jsonl` und
sind nicht als Goldzeile verwendet. Das ist die wichtigste offene Luecke:
Ein Teil dieser Faelle ist vermutlich in Supplementen, Abbildungen oder einer
weiteren Publikation belegt. Der Linker hat die Zahl der gefundenen
Publikationen stark erhoeht, aber nicht jede Nichtfundstelle aufgeloest.

## 5. Grenzen des Audits

- Die 10-%-Stichprobe prueft, ob die gedruckten Werte in der zitierten Zeile
  stehen. Sie prueft nicht vollstaendig, ob die Zeile zum richtigen Outcome
  gehoert. Der Outcome-Anker, der Zeitpunktcheck und die manuelle Sicht
  reduzieren dieses Risiko, beseitigen es aber nicht.
- 986 Wertezeilen mit Fliesstext-Evidenz sind ausgeschlossen; sie sind
  nicht Teil des Goldes und werden nicht als solches gezaehlt.
- Die Stichprobe ist keine vollstaendige Doppelannotation. Fuer eine
  Veroeffentlichung waere eine unabhaengige zweite Annotation von mindestens
  10 % durch eine Person noetig.
- Die starke Clusterung (21 von 33 Clean-Zeilen aus einer Studie, 96 von 176
  Challenge-Zeilen aus drei Studien) ist kein Auditfehler, aber ein
  Validitaetsproblem fuer Modellvergleiche.

## 6. Review-Korrektur

Der erste Audit des Linker-Stands fand zwei Fehler, die vor dem Einfrieren
behoben wurden:

1. Fuenf `table_arm_rows`-Zeilen (CH-0146, CH-0148, CH-0150, CH-0151,
   CH-0153) verbanden Armzeilen aus Review-Tabellen mit der falschen Studie.
   Die Evidenzstufe wird nicht mehr als Gold verwendet; Arm-zu-Zeile-Identitaet
   ist ohne explizite Zeilenzuordnung nicht belegt.
2. Zwei Reviews (PMC6181111, PMC8140818) und weitere Review-Tabellen trugen
   Zeilen bei, obwohl sie keine Primaerpublikationen sind. Review-,
   Meta-Analyse- und Protokolltitel werden jetzt aus dem Gold ausgeschlossen.
3. Audit #2 fand 26 Zeilen aus PMC4236626, einer gepoolten Analyse mehrerer
   Studien. Die Rolle `sekundaeranalyse` wird jetzt vor der Goldbewertung
   ausgeschlossen, ebenso Protokolle und Reviews; Follow-up-Publikationen
   derselben Studie bleiben zulaessig, weil sie eigenstaendige Langzeitdaten
   berichten.

Historischer Zwischenstand: 258 Zeilen/33 Studien, nach der
Review-/Armzeilen-Korrektur 236 Zeilen/27 Studien, nach dem Ausschluss der
gepoolten Analyse 209 Zeilen/25 Studien (aktueller Stand). 0 Goldzeilen stammen aus
den identifizierten Reviews, Protokollen oder Sekundaeranalysen, 0 aus
`table_arm_rows`. Die Validierung und die Stichprobe liefen nach jedem
Rebuild erneut.

## 7. Linker-Audit

Der PMC-Linker hat 7.754 Publikationslinks zu 5.495 PMCIDs geprueft. Nach
Ausschluss von Review-, Protokoll- und Sekundaeranalysen sowie von Armzeilen
ohne belegte Arm-zu-Zeile-Identitaet bleiben 7 neue Gold-Studien und 75
Gold-Zeilen. Die Validierung lief nach dem Rebuild mit 199.082 Pruefungen und
0 Fehlern; die neue 10,5-%-Stichprobe umfasst 22 Zeilen und findet
0 Wertabweichungen. Die Stichprobe wurde nach der Korrektur der
Rundung (`ceil` statt `round`) auf mindestens 10 % je Datensatz gezogen.

Der Linker hat auch die Schwaeche sichtbar gemacht: 952 Diskordanzen und
1.441 Wertezeilen ohne vollstaendige Bindung. Die Rollen-Heuristik ist keine
Goldentscheidung; jede neue Publikation durchlaeuft dieselbe Bindung.

## 8. Audit #3

Der dritte Audit bestaetigte die Daten (199.082 Pruefungen, 0 Fehler; 22/209
Stichprobe, 0 Abweichungen; 0 Goldzeilen aus Review, Protokoll oder
Sekundaeranalyse; 0 `table_arm_rows`; 0 verlorene Baseline-Zeilen) und fand
zwei Berichtsfehler sowie zwei Auditierbarkeitsluecken:

1. Der Datenbericht behauptete, die Rollen-Heuristik beeinflusse die
   Goldauswahl nicht. Das war falsch: `04_build_gold.py` schliesst Reviews,
   Protokolle und Sekundaeranalysen vor der Bewertung aus. Die Aussage ist
   korrigiert.
2. Der Datenbericht nannte an einer Stelle 296 Quarantaenefaelle mit
   unklarer Arm-Bindung statt 288. Korrigiert.
3. Die Rollenklassifikation war in `03b_link_pmc.py` und `04_build_gold.py`
   doppelt implementiert, mit unterschiedlicher Prioritaet von Protokoll und
   Review. Sie liegt jetzt in `scripts/publication_roles.py`; beide Skripte
   importieren dieselbe Funktion.
4. Die Rolle der Publikation stand nicht in der Goldzeile. Jede Zeile traegt
   jetzt `identification.publication_role` (Schema und 199.082 Pruefungen
   decken das Feld ab); damit ist der Ausschluss direkt aus dem Gold
   pruefbar, ohne Join mit dem Linker.

Der Rebuild nach diesen Aenderungen ist die letzte Datenversion; Validierung
und Stichprobe laufen danach erneut.

## 9. Fazit

Der Golddatensatz ist formal konsistent, und die Clean-Gold-Zeilen sind in
der Sichtprobe korrekt. Die groesste inhaltliche Luecke bleibt die
**Abdeckung**: 25 Gold-Studien sind zu wenig fuer die Zielmarke 50, und der
Clean-Anteil ist mit 15,8 % weit vom 70-%-Ziel entfernt. Der naechste Schritt
ist die Supplement- und Abbildungsextraktion, nicht eine Lockerung der
Evidenzregel.
