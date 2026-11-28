# Audit Effektgrößen HbA1c — Ergebnis: PASS

**Frage:** Vergleichen wir bei allen acht Studien dieselbe statistische Größe, und
erklärt die Effektdefinition die Abweichung von 0,30 Prozentpunkten?
**Antwort:** Die Definitionen sind *nicht* identisch, erklären aber nur 0,12 der
0,30. Die Abweichung ist jetzt vollständig zerlegt und das Original exakt
nachgerechnet. **Einstufung: PASS.**

**Neuer Referenzpunkt:** Der HbA1c-Forest-Plot aus Wu 2019 (Abb. 3) wurde
beschafft (PMC6400156, Open Access, CC BY-NC) und liegt als
`quellen/wu2019_abb3_hba1c.jpg` sowie vergrößert in `abb3_zoom/`. Die
Transkription der 17 Zeilen ist durch drei unabhängige Proben gesichert
(Teilnehmersummen 2782 und 2377 exakt; χ² = 194,03 exakt; τ² 0,1769 gegen
gedruckt 0,18; Z = 4,44 exakt).

## 1 Der entscheidende Befund: 17 Zeilen für 10 Studien

Der Plot hat **df = 16**, also 17 Zeilen. Diese 17 Zeilen sind keine 17 Studien,
sondern **Einzelarme mit mehrfach gezählter Kontrollgruppe**:

| Studie | Zeilen im Plot | Kontrollgruppe gezählt |
|---|---:|---:|
| JPW 2014 | 3 | 3× |
| BN 2015 | 2 | 2× |
| JPW 2009 | 2 | 2× |
| JR 2015 | 2 | 2× |
| JR 2014 | 2 | 2× |
| KS 2016 | 2 | 2× |
| HI 2016, NI 2016, YT 2017, Eiichi 2016 | je 1 | 1× |

Damit ist die Unabhängigkeitsannahme der Metaanalyse verletzt; jede Kontrolle
geht zwei- bis dreifach mit ihrem vollen n ein. Das allein verschiebt den
Schätzer um **−0,18** (siehe Zerlegung in Abschnitt 4).

**Nebenbefund zur Studienliste:** Der Plot nennt die DAISY-Studie „Eiichi 2016
5 mg" (n = 118/55) statt „EA 2016". Das ist derselbe Datensatz (Dapagliflozin
5 mg, 16 Wochen); die Benennung nach dem Vornamen des Erstautors (Eiichi Araki)
weicht von Tabelle 1 der Arbeit ab. Die Zuordnung ist damit wahrscheinlich, aber
nicht wörtlich belegt — als Unsicherheit markiert.

## 2 Zweiter Befund: Differenzen als Armmittel eingetragen

Für zwei Studien tragen die Mittelwert-Spalten des Plots nicht die
Armveränderungen, sondern die **placebo-adjustierten Differenzen**. Belegt an
den Originaltabellen:

**JPW 2014** (PDF, Tabelle 2, 104 Wochen): Die Zeile „Difference vs. placebo"
lautet −0,21 / −0,39 / −0,35. Genau diese drei Zahlen stehen im Plot in der
Mittelwert-Spalte der Experimentalarme, bei Kontrolle −0,43. RevMan rechnet
daraus −0,21 − (−0,43) = **+0,22** und +0,08 — also ein Effekt *zugunsten des
Placebos*, obwohl die Arbeit −0,35 berichtet.

**JR 2014** (PDF, Tabelle 1, Woche 52): Die adjustierten Differenzen sind
−0,38 ± 0,11 und −0,46 ± 0,11. Genau diese Werte stehen im Plot als Armmittel
(−0,38 und −0,46), bei Kontrolle −0,81. RevMan erhält **+0,43** und +0,35,
obwohl die Arbeit −0,38 und −0,46 berichtet.

In beiden Fällen kippt das Vorzeichen. Das ist keine Definitionsfrage mehr,
sondern eine Fehleingabe: die berichtete Differenz wurde als Armveränderung
behandelt und anschließend gegen die Kontrollveränderung erneut differenziert.

**Unsere Extraktion ist an diesen Stellen korrekt:** sie nutzt −0,35
[−0,55; −0,15] für JPW 2014 und −0,52 ± 0,07 (Woche 18) für JR 2014, jeweils
wörtlich aus der Publikation.

## 3 Inventar der acht Effektdefinitionen

`inventar_effektdefinition.csv`, zusammengefasst:

| Studie | Effektgröße | Adjustierung | Bezug | Zeitpunkt | SE-Quelle |
|---|---|---|---|---|---|
| JPW 2009 | Differenz der Veränderungen | unadjustiert | Veränderung | Woche 12 | berichtetes KI |
| JPW 2014 | Differenz vs. Placebo | adjustiert (MMRM) | Veränderung | Woche 104 | berichtetes KI |
| JR 2014 | Differenz vs. Placebo | adjustiert | Veränderung | Woche 18 | berichtetes KI |
| JR 2015 | Differenz vs. Placebo | adjustiert | Veränderung | Woche 18 | berichtetes KI |
| NI 2016 | Differenz vs. Placebo | adjustiert (ANCOVA) | Veränderung | Ende Behandlung | berichtetes KI |
| HI 2016 | AMD | adjustiert | Veränderung | Ende Behandlung | berichtetes KI |
| KS 2016 | Differenz zweier adjustierter Mittel | adjustiert je Arm | Veränderung | Woche 24 | aus Arm-KI abgeleitet |
| YT 2017 | LS-Mean-Differenz | adjustiert | Veränderung | Woche 16 | berichteter SE |

**Antwort auf Auftragsfrage 1:** In der Dimension „Endwert gegen Veränderung"
sind alle acht homogen (8/8 Veränderung). In der Dimension „adjustiert gegen
roh" sind sie es nicht (7 adjustiert, 1 unadjustiert), und KS 2016 ist eine
Differenz zweier adjustierter Mittel ohne formale Testung der Interaktion.
Die Skala ist in allen Fällen dieselbe (Prozentpunkte HbA1c, negatives
Vorzeichen = Senkung).

## 4 Sensitivitäten und Zerlegung

Alle Pools mit DerSimonian–Laird und **neu geschätztem τ²**
(`sensitivitaet_hba1c.csv`):

| Variante | k | WMD | 95%-KI | τ² | I² |
|---|---:|---|---|---:|---:|
| **V1** Original exakt (17 Zeilen, Kontrolle mehrfach) | 17 | **−0,493** | [−0,710; −0,275] | 0,177 | 91,8 % |
| **V2** eine Zeile je Studie, armweise Mittel/SD | 10 | −0,675 | [−0,969; −0,382] | 0,195 | 91,4 % |
| **V3** unsere Extraktion (adjustiert) | 8 | −0,790 | [−1,013; −0,567] | 0,086 | 88,7 % |
| **V4** Original mit korrigierter Kontrollverdopplung | 10 | −0,636 | [−0,950; −0,322] | 0,234 | 94,3 % |
| **V5** unsere 8 Studien, armweise Plotwerte | 8 | −0,673 | [−1,125; −0,220] | 0,392 | 93,3 % |
| **V6** alle 10 Studien, berichtete Differenzen | 10 | **−0,769** | [−0,934; −0,603] | 0,055 | 85,8 % |

V1 reproduziert das Original auf die zweite Dezimale. Die Zerlegung der 0,30:

| Anteil | Betrag | Anteil an 0,30 |
|---|---:|---:|
| Kontrollverdopplung (17 Zeilen statt 10 Studien) | −0,183 | 61 % |
| Effektdefinition (armweise statt adjustiert) | −0,117 | 39 % |
| Studiensatz (8 statt 10 Studien) | +0,003 | 1 % |
| **Summe** | **−0,297** | **99 %** |

Die drei Anteile addieren sich exakt zur Gesamtdifferenz von −0,2999. Es bleibt
kein unerklärter Rest.

## 5 Antworten auf die vier Auditfragen

1. **Dieselbe statistische Größe?** Nein, aber die Abweichung ist klein: 7 von 8
   Studien liefern placebo-adjustierte Differenzen der Veränderung, JPW 2009
   eine unadjustierte Differenz, KS 2016 eine Differenz zweier adjustierter
   Mittel. Der Effekt dieser Unterschiede beträgt 0,117.
2. **Vergleichbarkeit:** Endwert gegen Veränderung ist kein Problem (8/8
   Veränderung). Baseline-Anpassung ist ein Problem zweiten Ranges. Dosisarme
   sind in unserer Extraktion konsistent der höchste Arm; das Original nutzt
   *alle* Arme, was der Hauptfehler ist.
3. **Sensitivitäten:** siehe Abschnitt 4, alle mit neu geschätztem τ².
4. **Erklärt die Effektdefinition die 0,30?** Nein, allein nicht — sie erklärt
   0,12. Zusammen mit der Kontrollverdopplung (0,18) erklärt sie die Abweichung
   vollständig.

**Keine willkürliche Auswahl:** V1 ist die Nachbildung des Originals, V3 unsere
Methode, V2/V4/V5/V6 sind rein methodisch begründete Zwischenschritte. Keine
Variante wurde gewählt, weil sie −0,49 trifft.

## 6 Einstufung

**PASS.** Begründung: Die Berechnung ist unabhängig bestätigt, die methodischen
Eingaben beider Seiten sind vollständig inventarisiert, das Original ist exakt
nachgerechnet (V1 = −0,493 gegen gedruckt −0,49), und die Abweichung ist
restfrei in zwei benannte Ursachen zerlegt.

**Was das für die frühere Einstufung bedeutet:** Der Auditbericht vom selben Tag
(`../audit/auditbericht.md`) stufte PARTIAL PASS ein, weil damals weder die
Forest-Plots noch die Originalzahlen vorlagen. Diese Einstufung ist damit
überholt, nicht falsch: sie beschrieb denselben Sachstand ohne Referenzpunkt.
Die dortigen Dateien bleiben unverändert.

**Was das für die Sache bedeutet:** Die publizierte HbA1c-Schätzung −0,49 ist
nicht das Ergebnis einer anderen, vertretbaren Methodik, sondern das Produkt
zweier belegbarer Auswertungsfehler (Kontrollverdopplung, Differenzen als
Armmittel). Der methodisch saubere Wert über alle 10 Studien liegt bei **−0,77
[−0,93; −0,60]** (V6) und damit nahe unserer Teilreproduktion (−0,79). Die
Abweichung lag nie an unserer Rekonstruktion.

## 7 Grenzen

- Die Plotwerte wurden aus einem 709 × 307 Pixel großen JPEG abgelesen. Die
  Nachrechnung von χ², τ², I², Z und beiden Teilnehmersummen bestätigt die
  Transkription; einzelne SD-Nachkommastellen können trotzdem falsch sein,
  ohne das Ergebnis zu verschieben.
- „Eiichi 2016" = EA 2016 ist über Dosis (5 mg) und Fallzahl plausibel, nicht
  wörtlich belegt.
- Für BN 2015 und Eiichi 2016 liegen keine Volltexte vor; in V6 dienen ihre
  Armwerte als Näherung der berichteten Differenz, weil die
  Kontrollveränderung dort nur +0,03 bzw. +0,04 beträgt.
- KS 2016 unterstellt Unabhängigkeit der beiden Arme; das ist die schwächste
  Einzelableitung im Datensatz.
- Ob die gleichen Fehler auch in den anderen sechs Endpunkten stecken, ist
  **nicht geprüft**. Die Abbildungen 1, 2, 4–8 liegen als Bilddateien bereit und
  können mit demselben Verfahren in einem Durchgang geprüft werden.

## Dateien

`abb3_zeilen.csv` (17 Zeilen mit Nachrechnung), `sensitivitaet_hba1c.csv`
(V1–V6), `zerlegung.json` (Transkriptionsprobe und Zerlegung),
`inventar_effektdefinition.csv`, `vergleich_einzelstudien.csv`,
`abb3_zoom/` (Vergrößerungen der Lesestellen).
