# Missing-Study-Sensitivität: HbA1c (BN 2015, EA 2016)

**Frage:** Welche HbA1c-Effekte müssten die beiden nicht beschaffbaren Studien
zeigen, damit der gepoolte Wert den publizierten −0,49 % erreicht?
**Rechnung:** `scripts/missing_study_sensitivity.py`, Ausgaben in diesem Ordner.
**Datum:** 2026-11-28. Kein Eingriff in den Harness, keine Netzabrufe.

## 1 Methode — und warum der Punktwert allein nicht reicht

Jede hinzugefügte Studie verändert zwei Dinge gleichzeitig:

1. ihr eigenes Gewicht über ihre Varianz,
2. **τ² und damit alle Gewichte**, weil DerSimonian–Laird τ² aus Q schätzt.

Deshalb wird für jedes Szenario τ² **neu geschätzt** und die gesuchte
Effektgröße numerisch gelöst (Gitter 0,001 mit Vorzeichenwechsel und linearer
Interpolation; das Ergebnis wird anschließend erneut gepoolt und geprüft).
Basis: die 8 Studien aus `extraction_results.csv`, gepoolt −0,7899
[−1,0126; −0,5672], τ² = 0,0855, I² = 88,7 %.
Als SE der fehlenden Studien werden 0,06 bis 0,15 durchgespielt, weil ihre
Fallzahl ohne Volltext nicht bekannt ist.

## 2 Ergebnisse

| Szenario | Annahme | nötiger Effekt für −0,49 |
|---|---|---|
| **A** BN 2015 allein | SE 0,06–0,15 | **+1,86 bis +1,90** |
| **B** EA 2016 allein | SE 0,06–0,15 | **+1,86 bis +1,90** |
| **C** beide, gleicher Effekt | SE 0,06–0,15 | **+0,67 bis +0,71** |
| **C2** Ziel = nur obere KI-Grenze −0,28 | beide, SE 0,10 | **+1,73** |
| **C2** Ziel = untere KI-Grenze −0,71 | beide, SE 0,10 | −0,41 |

A und B liefern dieselben Zahlen, weil die Rechnung symmetrisch ist: bei
gleichem SE und gleicher gesuchter Effektgröße ist es gleichgültig, welche der
beiden Studien den Wert liefert. Das ist kein Fehler, sondern zeigt, dass die
Antwort nicht von der Identität der Studie abhängt, sondern nur von der Zahl
der hinzugefügten Studien.

**Ein einzelner fehlender Datensatz kann −0,49 gar nicht erzeugen**, außer mit
einem Effekt von +1,86 — also einer HbA1c-*Verschlechterung* um fast zwei
Prozentpunkte unter einem SGLT2-Hemmer.

## 3 Kurve: Abhängigkeit zwischen den beiden Studien

`missing_study_kurve.csv`, BN festgehalten, EA gesucht (beide SE 0,10):

| BN-Effekt | nötiger EA-Effekt |
|---:|---:|
| −1,1 | +2,47 |
| −0,7 | +2,07 |
| −0,5 | +1,86 |
| −0,3 | +1,66 |
| ±0,0 | +1,35 |
| +0,4 | +0,95 |

Die Kurve fällt monoton mit Steigung ≈ −1: **jeder realistische BN-Wert
verlangt einen EA-Wert von über +1,6.** Es gibt keine Kombination im negativen
Bereich, die das Ziel trifft.

## 4 Plausibles Gitter: was passiert, wenn die fehlenden Studien „normal" sind

`missing_study_gitter.csv`, BN und EA je −0,3 bis −1,0 bei SE 0,10:

- gepoolter Wert: **−0,686 bis −0,825** — keine Zelle erreicht −0,49;
- I² fällt auf 86–91 %, τ² auf 0,063–0,105.

Der letzte Punkt ist ein eigener Befund: **die publizierte Heterogenität ist
92 %, unsere 88,7 %.** Studien aus derselben Verteilung *senken* I². Der Pool
des Originals war also **heterogener** als unserer, nicht weniger heterogen —
das passt zu einer anderen Studienzusammensetzung, nicht zu zwei zusätzlichen
Studien, die wie die vorhandenen aussehen.

## 5 Präzisionsprobe: wie viele Studien hatte der HbA1c-Pool?

Breite des publizierten KI: 0,43 → SE = 0,1097. Unsere 8 Studien: SE = 0,1136.

| k | RE-SE | KI-Breite | vs. publiziert |
|---:|---:|---:|---:|
| 8 | 0,1136 | 0,4453 | +3,6 % |
| 9 | 0,1066 | 0,4180 | −2,8 % |
| 10 | 0,1008 | 0,3951 | −8,1 % |

Bei vergleichbarer Präzision der Studien passt die publizierte KI-Breite zu
**k ≈ 8–9**, nicht zu k = 10: mit zehn Studien wäre das Intervall rund 8 %
schmaler als berichtet. Das deckt sich mit dem Methodenteil von Wu 2019, wo es
für die glykämischen Endpunkte heißt, Studien mit unvollständigen Daten seien
ausgeschlossen worden („when incomplete data was excluded"). Der HbA1c-Pool des
Originals enthielt also wahrscheinlich **nicht alle zehn** Studien.

## 6 Was das für die Abweichung von 0,30 bedeutet

1. **Fehlende Studien scheiden als Erklärung aus.** Sie müssten je +0,67
   (beide) bzw. +1,86 (einzeln) zeigen. Und nach der Präzisionsprobe waren sie
   im HbA1c-Pool vermutlich gar nicht enthalten.
2. **Die Studienzahl ist es auch nicht.** Unsere 8 Studien treffen die
   publizierte Präzision fast genau — der Unterschied liegt im Effekt, nicht in
   der Anzahl.
3. **Übrig bleiben drei Erklärungen**, alle auf der Ebene der Studienauswahl
   und Effektableitung: (a) andere Zusammensetzung des Pools (welche 8–9 der 10
   Studien), (b) anderer Dosisarm oder Zeitpunkt je Studie, (c) andere
   Herleitung der Effekte (adjustierte LS-Mean-Differenzen statt armweiser
   Rohdifferenzen).

Zur Einordnung: Das Audit hatte +0,55 bis +0,67 genannt — dort war τ²
**konstant** gehalten. Mit neu geschätztem τ² (methodisch korrekt, weil die
hinzugefügten Studien Q verändern) sind es +0,67 bis +0,71. Die
Auditdatei `audit_scenarios.csv` bleibt unverändert; dieses Ergebnis ersetzt
die Zahl, nicht die Schlussfolgerung.

## 7 Grenzen

- Die SE der fehlenden Studien sind Annahmen (0,06–0,15). Die Antwort ist
  darauf aber praktisch unempfindlich (A: 1,86 → 1,90; C: 0,67 → 0,71).
- Dass BN 2015 und EA 2016 überhaupt im HbA1c-Pool waren, ist **nicht
  verifiziert** — der Forest-Plot fehlt.
- Die Präzisionsprobe unterstellt vergleichbare Studienpräzision; bei deutlich
  unpräziseren fehlenden Studien wäre der Effekt auf die KI-Breite kleiner.
- Keine Aussage über FPG, Insulin oder Gewicht: dort ist die Datenlage dünner
  (k = 6–8) und die publizierten KI breiter; die Analyse ist auf HbA1c
  beschränkt, weil nur dort eine Abweichung außerhalb des KI vorliegt.

## 8 Was die Frage entscheiden würde

Die Forest-Plots aus Wu 2019 (Abb. 1). Sie nennen k und die gepoolten Studien
für HbA1c. Zeigt Abb. 1 neun Studien ohne BN 2015 oder EA 2016, ist die Frage
beantwortet: falscher Studienbesatz, nicht fehlende Daten. Zeigt sie zehn
Studien, ist die Effektdifferenz je Studie zu prüfen — dann bleibt als
Erklärung nur die abweichende Effektableitung, und dafür genügt der Vergleich
einer einzigen Zeile (z. B. JR 2015 HbA1c: adjustierte Differenz vs. armweise
Änderung).

## Dateien

`missing_study_scenarios.csv` (A/B/C/C2), `missing_study_kurve.csv` (D),
`missing_study_gitter.csv` (E), `missing_study_praezision.csv` (F).
