# Vorregistrierung: Fallzahl aus der Tabelle vor dem Abstract (15.12.2026)

Festgelegt **vor** der Umsetzung. Gilt für den Beobachtungspfad mit r-Zeilen.

## Anlass

In der Review von Lauf 20261214_223217 (27B) trug PMC9036222 das
Abstract-N 1964. Die Korrelationstabelle druckt für die Zeile mit r = 0,39 aber ein
eigenes n:

```
| |N|1|2|...
|1: Cognitive ability (T1)|1940| | ...
|9: Secondary GPA (T3)|421|0.39 **|0.41 **|...
```

Das paarweise n ist höchstens min(421, 1940) = 421. Die Studie bekam also rund
das 4,7-Fache ihres Gewichts. Dieser Fall ist der **Entwicklungsfall**. Er
ist der einzige Volltext, den ich für diese Regel angesehen habe.

## Regel

Sie greift nur für eine r-Zeile **ohne** n. Ein vom Modell gelesenes n wird
nie überschrieben. Die Stufen werden in dieser Reihenfolge geprüft; die
erste, die eindeutig greift, gilt.

1. **Tabellenpaar (`n_quelle = tabelle_paar`).**
   - Das Zitat der Zeile liegt in einer Pipe-Tabellenzeile des Volltexts.
     Die Fundstelle ist die Zeile, in der `quote_start` liegt.
   - Der Tabellenblock ist die zusammenhängende Folge von Zeilen, die mit
     `|` beginnen. Seine erste Zeile ist der Kopf.
   - Der Kopf hat **genau eine** Spalte, deren Zelle nur aus `N` oder `n`
     besteht. Die Zellen dürfen Leerraum enthalten, sonst nichts:
     `n (%)`, `N total` oder `Mean` zählen nicht.
   - In der Fundzeile steht in dieser Spalte eine ganze Zahl ≥ 4. Das ist
     das Zeilen-N; Tausendertrenner sind erlaubt.
   - Der Betrag des r-Werts der Zeile kommt in der Fundzeile in **genau
     einer** Zelle vor. Verglichen wird als Text, auf die gedruckten
     Nachkommastellen gerundet; Sternchen werden entfernt.
   - Der Kopf dieser Zelle ist eine Variablennummer j. Im selben Block gibt
     es **genau eine** Zeile, deren Label mit `j:` oder `j.` beginnt, und sie
     trägt ein N in der N-Spalte. Das ist das Spalten-N.
   - Dann gilt n = min(Zeilen-N, Spalten-N).
2. **Tabellenzeile (`n_quelle = tabelle_zeile`).** Wie Stufe 1, aber der
   Partner ist nicht eindeutig bestimmbar. Dann gilt n = Zeilen-N. Das ist
   eine **Obergrenze** des paarweisen n und wird im Bericht getrennt
   ausgewiesen.
3. **Abstract (`n_quelle = abstract`).** Die bisherige Regel aus Zieltor v2
   bleibt unverändert.
4. **Sonst Abstinenz.** Die Zeile bleibt ohne n und wird nicht gepoolt.

Unsicher heißt eine Stufe tiefer, nie raten. Mehrere N-Spalten, ein
mehrdeutiger r-Wert oder ein fehlendes Label sind Gründe, keine Fehler.

## Abnahme

**In-Sample (deskriptiv, Kopie von Lauf 20261214_223217).** Das ist keine
Validierung, weil der Entwicklungsfall darin liegt.

- **Muss:** PMC9036222 erhält n = 421 mit `tabelle_paar`.
- **Muss:** PMC5175510 behält sein n = 407. Es stammt aus der Zeile selbst.
- Für die übrigen drei Studien wird berichtet, welche Stufe greift. Jedes
  n einer Tabellenstufe wird von Hand gegen den Volltext geprüft.

**Out-of-Sample (397B-Lauf, Freigabe liegt vor).**

- **Vollerhebung statt Stichprobe:** Für **jede** gepoolte r-Zeile wird das
  n von Hand gegen den Volltext geprüft. Das geschieht, bevor das gepoolte
  Ergebnis gelesen wird. Richtig ist das paarweise n, wenn es gedruckt ist,
  sonst das kleinste gedruckte n der beiden Variablen.
- Berichtet werden die Treffer je Stufe: `zeile`, `tabelle_paar`,
  `tabelle_zeile`, `abstract`, `hand`.
- **Kriterium:** Keine Zeile aus `tabelle_paar` hat ein falsches n.
  `tabelle_zeile` und `abstract` dürfen zu groß sein; ihr Anteil und ihre
  Gewichtsverzerrung werden berichtet.
- Liefert das 397B-Modell n schon selbst aus der Tabelle (Stufe `zeile`),
  zählt das als eigener Befund. Dann greift die Regel dort nicht.

## Grenzen

- Nur Pipe-Tabellen, wie sie die Volltextaufbereitung erzeugt. Tabellen aus
  PDF-Layout ohne `|` sind nicht abgedeckt.
- Das min der beiden Variablen-N ist eine Obergrenze des paarweisen n. Bei
  FIML-Analysen ist es eine Näherung der Information.
