# Abnahme der Regeln A, B, C und D1 auf Lauf 20261216_120450

**Datengrundlage**

- Kopie von Lauf `20261216_120450` (Modell `gwdg/qwen3.5-397b-a17b`),
  per SQLite-Backup gezogen, während der Lauf in der Review wartete.
- Quellentext wie im Lauf: Titel plus Abstract aus Europe PMC.
- Begriffe aus `berichte/begriffe.json` des Laufs.
- Skript: `abnahme.py`. Rohdaten: `abnahme.json`.

**Bestand des Laufs**

- 20 Studien wurden extrahiert, davon lieferten nur **6** überhaupt Zeilen.
- Die 49 Zeilen sind 31 β und 18 r.
- 3 Zeilen gingen in die Review.

## Was die Regeln ändern

| Variante | Zieltor | Review | entfernt | neu | geändert |
|---|---|---|---|---|---|
| basis (Lauf) | 3 | 3 | – | – | – |
| A | 3 | 3 | 2 | 2 | 0 |
| C | 3 | 3 | 0 | 0 | 0 |
| A+D1 | 3 | 3 | 1 | 1 | 1 |
| A+C+D1 | 3 | 3 | 1 | 1 | 1 |

„Neu“ bei Regel A sind keine neuen Werte. Das Zieltor nimmt je Studie eine
Zeile. Fällt die gewählte Zeile weg, rückt eine andere Zeile **derselben
Studie** nach, die das Modell ebenfalls extrahiert hatte.

## Handprüfung gegen den Volltext

| Studie | Zeile | Regel | Paar | Urteil |
|---|---|---|---|---|
| PMC12235964 | r = 0,35 (Burnout) | A entfernt | Schlafqualität ↔ akademischer Burnout | falsches Paar ✓ |
| PMC13463745 | r = −0,353 (Matrix) | A entfernt | schlechter Schlaf ↔ Achtsamkeit | falsches Paar ✓ |
| PMC12235964 | r = 0,40 | A rückt nach | Gesamtscore Schlafqualität ↔ wahrgenommener Stress, n = 476 Studierende | richtig |
| PMC13463745 | r = 0,475 | A rückt nach | PSS ↔ PSQI (poor sleep quality), n = 623 | Paar richtig; die Population sind Intensivpflegekräfte, das ist ein Review-Ausschluss, kein Regelfehler |
| PMC12235964 | r = 0,35 → 0,40 | D1 paart neu | total sleep quality score ↔ perceived stress | richtig; Entwicklungsfall, zählt nicht |

## Entscheidung nach der Vorregistrierung

**Regel A: bestanden.**

- Muss erfüllt: Keine Zeile mit richtigem Paar wurde entfernt.
- Soll erfüllt: Beide entfernten Zeilen haben ein falsches Paar.
- Die Regel wurde am IQ-Projekt entworfen. Diese beiden Studien sind ein
  unabhängiger Test.
- Mit Freigabe des Nutzers wird der Schalter mit eigenem Commit
  eingeschaltet.

**Regel C: in diesem Lauf nicht prüfbar.**

- Keine Zeile bekam ihr n aus dem Abstract. Alle n hat das Modell in der
  Zeile selbst gelesen.
- Der Schalter bleibt aus.

**Regel D1: Muss erfüllt, aber nicht prüfbar.**

- Es gab 0 falsche Paare, aber nur eine Neupaarung, und das ist der
  ausgeschlossene Entwicklungsfall PMC12235964. Ohne ihn sind es 0 von 3
  geforderten Paaren.
- Der Schalter bleibt aus.
- Bei aktiver Regel A bringt D1 hier nichts zusätzlich, weil die richtige
  Zeile ohnehin vorhanden war.

**Regel B: nicht prüfbar.**

- Stress ist kein Bildungs-Outcome.
- Der Schalter bleibt aus.

## Befunde außerhalb der Regeln

1. **Die Zeilenauswahl je Studie war die eigentliche Fehlerquelle**, nicht
   die Extraktion. Das Modell hatte in beiden Fällen auch das richtige Paar
   gelesen.
2. **Die Konstrukte sind Einzelwörter.** `begriffe.json` enthält „sleep“,
   „quality“, „perceived“ und „stress“ als ODER-Muster. Deshalb gelten etwa
   „quality of life“ als Exposition und „perceived social support“ als
   Outcome. Das betrifft Zieltor und Regeln gleichermaßen und ist ein
   eigener Fund für eine spätere Vorregistrierung. Ursache: Die PICO war
   schon englisch und wurde in Wörter zerlegt statt als Phrasen übernommen.
3. **Hauptverlust bei der Extraktion:** 14 von 20 Studien lieferten keine
   einzige Zeile. Das ist bei einer Frage, deren Studien fast immer eine
   Korrelation berichten, der größte Hebel. Die Analyse steht noch aus.
