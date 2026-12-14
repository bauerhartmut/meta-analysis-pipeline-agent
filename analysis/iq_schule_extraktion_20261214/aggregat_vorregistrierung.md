# Vorregistrierung: Regel gegen aggregierte Daten (14.12.2026)

Festgelegt, **bevor** die Regel geschrieben und das Prüfset annotiert wird.

## Anlass

PMC10850557 („differences across German states“) steht in der Relevanzauswahl
auf Rang 1. Das ist eine Korrelation über 16 Bundesländer. Sie sagt nichts
über den Zusammenhang bei einzelnen Kindern (ökologischer Fehlschluss) und
belegt einen der 20 Plätze. PMC4274497 („school districts“) ist ähnlich.

## Wirkung der Regel

Im Beobachtungspfad wird eine Studie, deren Titel oder Abstract eine
aggregierte Analyseeinheit **ausdrücklich** nennt, nicht ausgewählt. Der Grund
steht in `03_gatekeeper.md`. Der RCT-Pfad bleibt unverändert.

„Ausdrücklich“ bedeutet: Es reicht nicht, dass mehrere Länder vorkommen.
„Daten aus 77 Ländern“ kann Individualdaten meinen (PISA). Unsicher heißt:
**nicht** ausschließen. Eine falsch ausgeschlossene Individualstudie wiegt
hier schwerer als eine durchgerutschte Aggregatstudie, denn das Zieltor fängt
Aggregatzeilen oft noch ab (Exposition fehlt in der Zeile).

## Korpora

- **Entwicklungsset:** die 64 Volltexte von Lauf 20261214_151250. Sie dürfen
  gelesen werden.
- **Prüfset:** die 53 übrigen PMC-Volltexte des Projekts
  (`detektor_stichprobe.json` → `pruef_grundgesamtheit`), vollständig, ohne
  Stichprobe.
- **Annotation (`aggregat_annotation.json`):** Für jeden Prüftext wird
  festgelegt, ob die Analyseeinheit für den berichteten Hauptzusammenhang
  aggregiert ist (Land, Bundesland, Bezirk, Schule als Einheit = **A**) oder
  individuell (**I**). Unsicher wird **U**. Gelesen werden Titel und
  Volltextanfang (4000 Zeichen). Die Annotation wird committet, bevor die
  Regel existiert.
- **Bekannte Schwäche:** Im Prüfset gibt es vermutlich kaum A-Fälle. Der
  Recall lässt sich dann nicht messen. Messbar ist vor allem, dass die Regel
  keine Individualstudie ausschließt.

## Abnahme

1. **Prüfset:** höchstens 1 I-Text wird ausgeschlossen (FP ≤ 1 von ~53).
2. **Prüfset:** Jeder A-Text wird ausgeschlossen. Gibt es keinen A-Text,
   gilt das Kriterium als „nicht prüfbar“ und wird so berichtet.
3. **Entwicklungsset (deskriptiv):** Ausgeschlossene Texte mit Grund, die
   Ränge danach und die Zahl der T-Titel in den Top 20 (Labels aus
   `relevanz_labels.json`).
