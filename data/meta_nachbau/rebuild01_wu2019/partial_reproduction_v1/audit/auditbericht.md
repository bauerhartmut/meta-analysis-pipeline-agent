# Auditbericht: partial_reproduction_v1

**Gegenstand:** Der Harness-Lauf `partial_reproduction_v1` (Wu et al. 2019,
SGLT2-Hemmer + Insulin, 8 von 10 Studien).
**Auditdatum:** 2026-11-28.
**Auditweg:** Unabhängige Neuimplementierung in `scripts/audit_partial_reproduction_v1.py`
— kein Import des geprüften Codes, andere Rechenwege (gewichtete Regression per
`numpy.linalg.lstsq`, Q über die algebraisch äquivalente Form
Σwy² − (Σwy)²/Σw, I² über 1 − df/Q, KI über `scipy.stats.norm.ppf(0.975)` statt
hart 1,96), eigene Abschrift der Quellzahlen und eigene Matriximplementierung.
**Regel:** Der Harness wurde nicht verändert; alle Auditausgaben liegen in
diesem Verzeichnis.

## 1 Ergebnis in einem Satz

Die **Rechnung ist korrekt** und vollständig reproduzierbar; die **methodischen
Eingaben sind es nicht**. Einstufung: **PARTIAL PASS**.

## 2 Geprüfte und bestätigte Punkte

| Nr. | Prüfung | Ergebnis |
|---|---|---|
| B1 | Alle sieben Endpunkte unabhängig nachgerechnet | 7/7 identisch; größte Abweichung 4,7 · 10⁻⁵ (nur Rundung der CSV auf 4 Dezimalen) |
| B2 | DL-Implementierung, Q, τ², I² | identisch; τ² und Q stimmen auf 6 Dezimalen, I² auf 0,01 Prozentpunkte |
| B3 | Wald-Konfidenzintervalle | identisch; 1,96 statt 1,959964 ändert nichts in der 4. Dezimale |
| B4 | Herleitung der SE aus berichteten KI | 39/39 Zeilen stimmen mit der unabhängigen Abschrift; Abweichungen nur Rundung |
| B5 | Jede abgeleitete Effektgröße gegen die Quelle | 39/39 Zahlen des Zitats im Quelltext auffindbar (nur der eigene Umrechnungsfaktor 18,0182 fehlt dort erwartungsgemäß) |
| B6 | rowspan/colspan-Logik | 21 Tabellen aus 6 XMLs; zweite, unabhängig geschriebene Matriximplementierung ist **zellgleich**; keine verschachtelten Tabellen |
| B7 | KI-Überlappung HbA1c | bestätigt: [−0,710; −0,567] — die Intervalle überlappen, der Punktwert −0,79 liegt außerhalb des publizierten KI |

Die p-Werte der Heterogenität (neu gerechnet): HbA1c < 0,000001 (Q = 61,95, df = 7),
FPG 0,000113, Insulin < 0,000001, Gewicht 0,000295, PPG 0,774, SBP 0,816, DBP 0,643.

## 3 Gefundene Befunde

**Keine Rechenfehler.** Fünf Befunde betreffen die Eingaben und sind
unterschiedlich schwer:

| Nr. | Befund | Größe | Bewertung |
|---|---|---|---|
| F1 | Bei 5 Zeilen weicht der berichtete Punktwert von der KI-Mitte ab (JPW 2009 HbA1c 0,020; JPW 2009 FPG 0,050; JPW 2009 Insulin 0,050; JPW 2014 FPG 0,005; NI 2016 DBP 0,005) | Szenario „Punktwert = KI-Mitte": HbA1c −0,7926 statt −0,7899 | unerheblich, dokumentiert |
| F2 | SE aus KI ist nicht immer der armweise SE: YT 2017 armweise SD-SE 0,1097 vs. KI-SE 0,0900 (−17,9 %); HI 2016 0,0863 vs. 0,0842 (−2,5 %); NI 2016 0,1131 vs. 0,1173 (+3,7 %) | HbA1c mit armweisem SD-SE: −0,7886 (+0,0013) | Überpräzision bei YT möglich, für den Pool unerheblich |
| F3 | JR 2015 FPG: der Wert −1,6 steht in **beiden** Dosisarmspalten, nur der SE unterscheidet sie (0,2 vs. 0,3) | — | Armzuordnung am Punktwert nicht prüfbar; Extraktion nutzt korrekt den 25-mg-Arm (SE 0,3) |
| F4 | Drei Tabellen haben über der Differenzspalte keine eigene Kopfzeile (JPW 2009: colspan-Kopf; HI 2016: unbenannte Unterzeile „AMD"; KS 2016: nur Armköpfe) | — | Armzuordnung stützt sich dort auf die Zeilensemantik („Difference in change vs. placebo"), nicht auf den Spaltenkopf |
| F5 | Gemischte Adjustierung: NI 2016, HI 2016, YT 2017, KS 2016, JR 2015, JR 2014, JPW 2014 liefern **LS-Mean-Differenzen**, JPW 2009 rohe Mittelwertsdifferenzen | — | gleiche Skala (WMD), aber nicht derselbe Schätzer; methodische Unsicherheit, die der Harness nicht beheben kann |

## 4 Die HbA1c-Lücke von 0,30 Prozentpunkten

Reihenfolge nach Erklärungskraft (alle Szenarien in `audit_scenarios.csv`):

| Szenario | WMD | Verschiebung |
|---|---|---|
| Hauptanalyse (höchster Arm) | −0,7899 | — |
| niedrigster Dosisarm statt höchstem | −0,7382 | +0,0516 |
| alternative Zeitpunkte (48/52/78 Wochen) | −0,7952 | −0,0053 |
| Punktwert = KI-Mitte | −0,7926 | −0,0027 |
| armweiser SD-SE statt KI-SE | −0,7886 | +0,0013 |

**Fehlende Studien erklären die Lücke nicht.** Damit der Pool −0,49 erreicht,
müssten BN 2015 und EA 2016 gemeinsam einen WMD von **+0,55 bis +0,67** zeigen
(je nach SE: 0,06 → +0,55; 0,12 → +0,67) — also eine *Verschlechterung* des
HbA1c unter SGLT2-Hemmer plus Insulin. Das widerspricht allem, was diese
Wirkstoffklasse in dieser Indikation zeigt, und ist damit ausgeschlossen.

Auch keine Einzelstudie trägt den Pool: die Gewichte liegen zwischen 7,9 %
(KS 2016) und 14,3 % (JR 2014), Leave-one-out verschiebt höchstens um 0,07.

**Damit bleibt nur eine Erklärung:** Der HbA1c-Pool des Originals ist nicht
derselbe Pool. Entweder stecken dort andere Studien (die Forest-Plots nennen das
k je Endpunkt, der Text nicht), oder die Autoren haben einen anderen
Extraktionsweg benutzt (z. B. armweise Änderungen mit SD statt berichteter
adjustierter Differenzen, was die Effekte systematisch dämpft). Diese Frage ist
**ohne die Forest-Plots nicht entscheidbar** — sie ist keine Frage der Rechnung.

## 5 Bewertung je Endpunkt

| Endpunkt | k | rekonstruiert | publiziert | im KI | Einstufung |
|---|---:|---|---|---|---|
| HbA1c | 8 | −0,790 [−1,013; −0,567] | −0,49 [−0,71; −0,28] | nein | **nicht reproduziert** (Rechnung korrekt, Eingaben nicht) |
| FPG | 8 | −1,643 [−2,104; −1,182] | −1,10 [−1,69; −0,51] | ja | teilweise reproduziert |
| PPG | 2 | −3,718 [−4,524; −2,913] | −3,63 [−4,36; −2,89] | ja | nicht bewertbar (k = 2) |
| Insulin | 6 | −7,708 [−12,801; −2,616] | −5,42 [−8,12; −2,72] | ja | nur Sichtung (k = 6, I² = 90 %) |
| Gewicht | 8 | −1,815 [−2,296; −1,334] | −2,13 [−2,66; −1,60] | ja | teilweise reproduziert |
| SBP | 3 | −2,926 [−5,331; −0,520] | −3,17 [−4,53; −1,80] | ja | nicht bewertbar (k = 3) |
| DBP | 4 | −2,005 [−3,140; −0,870] | −1,60 [−2,52; −0,69] | ja | nicht bewertbar (k = 4) |

„Im KI" ist ein schwaches Kriterium: bei einem publizierten Intervall von
1,4 Prozentpunkten Breite (FPG) landet vieles darin. Es ist **kein** Beleg für
Reproduktion, sondern nur ein Ausschluss grober Abweichung.

## 6 Einstufung

**PARTIAL PASS.**

- **Berechnung: PASS.** Rechenkern, SE-Herleitung, Zitatbelege und die
  rowspan/colspan-Logik sind unabhängig bestätigt; es wurde kein Rechenfehler
  gefunden.
- **Methodische Eingaben: kein PASS.** Drei Eingaben sind unbelegt (Dosisarm,
  Zeitpunkt je Studie, k je Endpunkt im Original), eine ist gemischt
  (Adjustierung), und der HbA1c-Wert des Originals ist mit dem verfügbaren
  Material nicht erreichbar. Damit ist die *Übereinstimmung* nicht validiert,
  auch wenn die *Rechnung* es ist.

Für ein PASS fehlen: (1) die Forest-Plots aus Wu 2019 (k je Endpunkt und die
tatsächlich gepoolten Studien), (2) das Wu-Supplement „Data S2/S3/S5"
(Sicherheitsendpunkte, Sensitivitätsanalysen), (3) idealerweise eine
Gegenrechnung in RevMan 5.3 oder R `meta` mit denselben Eingaben.

## 7 Was ausdrücklich nicht getan wurde

- Kein Eingriff in `partial_reproduction_v1` oder in die Goldwerte.
- Keine Anpassung der Methodik, um die Übereinstimmung zu verbessern; die
  Szenarien stehen nebeneinander, das Hauptszenario bleibt unverändert.
- Keine Netzabrufe, keine Modellaufrufe, keine Imputation.

## 8 Dateien dieses Audits

`audit_recompute.csv` (Neuberechnung je Endpunkt), `audit_se_checks.csv`
(39 Zeilen gegen die Quellzahlen), `audit_quote_checks.csv` (Zitatbelege),
`audit_span_matrix.csv` (21 Tabellen, zwei Implementierungen),
`audit_header_checks.csv` (Spaltenkopf je Lesestelle),
`audit_table_structure.csv` (Verschachtelung, leere Zellen),
`audit_se_alternative.csv` (armweiser SD-SE vs. KI-SE),
`audit_hba1c_weights.csv` (Gewichte), `audit_scenarios.csv` (Szenarien).
