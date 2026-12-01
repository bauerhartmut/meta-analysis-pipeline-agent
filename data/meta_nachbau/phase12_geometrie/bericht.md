# Phase 12A: Kopfzeilen-Geometrie aus dem Content-Stream

Kein Modellaufruf. Ziel: S002 vollständig rekonstruieren, ohne Wortliste.

## Warum der Textlayer nicht reicht

`page.extract_text()` liefert die ganze Kopfzeile als **ein** Stück
(`x=167.8`, „Category Chatbot vs. Human Coefficient SE p-value"). Daraus ist
keine Spanne ableitbar.

## Wo der Text wirklich liegt

Die Seite hat 16 Operationen im Seitenstrom — nur `Do` auf `/Im14`, keine
Fonts. `/Im14` ist Subtype **`/Form`**, kein Bild. Der Text liegt im
Formular-XObject (269 Operationen, 53 `TJ`, 15 `Tf`).

Wichtig: Die Kopfzeile ist ein **einziges `TJ`-Array**. Die Zahlen darin sind
Kerning-Verschiebungen in Tausendstel Em:

```
'Category' -2317 'Chatb' -27 'ot' -334 'vs.' -333 'Human' -333
'Co' -28 'e˚cien' 28 't' -1200 'SE' -2241 'p-v' 55 'alue'
```

## Zerlegung an den Kerning-Grenzen

Grosse Sprünge (≥ 1000) trennen Spalten, kleine (27–334) sind Textfluss
innerhalb eines Kopfes:

| Block | Text | Grenzkern danach |
|---|---|---|
| 0 | `Category` | −2317 |
| 1 | `Chatbot vs. Human Coefficient` | −1200 |
| 2 | `SE` | −2241 |
| 3 | `p-value` | – |

## Der Befund: mein Soll war falsch

Zwischen „Human" und „Coefficient" liegt **kein** Spaltensprung. Tabelle A.11
hat **keine zweistufige Kopfzeile**: „Chatbot vs. Human" ist Teil des ersten
Spaltenkopfs (der Kontrastname), nicht ein Oberschlüssel über drei Spalten.

Damit war das Soll aus Phase 11
(`["Chatbot vs. Human","SE"]`, `["Chatbot vs. Human","p-value"]`) sachlich
falsch. Kriterium 4 konnte nie erfüllt werden — nicht wegen des Modells,
sondern wegen meiner Annahme.

**Korrigiertes Soll** (aus der Geometrie belegt):

| c | Pfad |
|---|---|
| 0 | `Chatbot vs. Human Coefficient` |
| 1 | `SE` |
| 2 | `p-value` |

Mit diesem Soll trifft der Modelloutput aus Phase 10 (`["Chatbot vs. Human
Coefficient"]`, `["SE"]`, `["p-value"]`) **3 von 3** — ohne Wortliste, ohne
Heuristik.

## Grenzen

* Die Zerlegung nutzt die Kerning-Schwelle 1000. Sie ist an dieser Kopfzeile
  belegt (Textfluss 27–334, Sprünge 1200–2317), für andere Layouts aber nicht
  kalibriert.
* Nur eine Tabelle geprüft.
* Die x-Positionen selbst wurden nicht rekonstruiert (Breiten aus `/Widths`
  fehlen); die Blockgrenzen stützen sich auf die Kerne, nicht auf Pixel.
* Kein Produktionspfad verändert.
