# Ergebnis: Messung des Lesefensters

Vorregistrierung: `lesefenster_vorregistrierung.md`.
Skript: `lesefenster_messung.py`. Rohdaten: `lesefenster_messung.json`.

## Grundgesamtheit

- 61 Studien, die der Gatekeeper mit „eingeschlossen“ oder „Korrelationen
  gedruckt“ führt.
- Alle 61 haben einen Volltext.
- 47 Studien enthalten mindestens eine Zielstelle (Satz oder Tabellenzeile
  mit Schlafqualität und wahrgenommenem Stress).

## Ergebnis je Variante

| Variante | Abdeckung (von 47) | Rauschen (r in Einleitung oder Diskussion) | Länge Mittel/Max |
|---|---|---|---|
| V0 heute (22.000 Zeichen) | 29 | 2 | 16.221 / 22.000 |
| V1 (Ergebnisfenster bis 32.000 Zeichen) | 38 | 2 | 19.255 / 32.000 |
| **V2 (dreistufig)** | **42** | 7 | 12.576 / 31.357 |

- In V2 bräuchte keine Studie einen zweiten Abschnitt.
- 29 Studien gingen in V2 in Stufe 2.

## Ursachen der Lücken in V0

Bei 18 Studien hat V0 keine Zielstelle im Fenster:

- **10 abgeschnitten:** Die Zielstelle liegt im Ergebnisfenster, aber hinter
  22.000 Zeichen.
  - Fall PMC13810644: Ein strukturiertes Abstract mit der Überschrift
    „Results“ setzt den Beginn des Fensters auf das Abstract. Dadurch
    rutschen Einleitung und Methoden ins Fenster.
- **8 außerhalb:** Die Zielstelle liegt nicht im Ergebnisfenster.

## Entscheidung nach der Vorregistrierung

**V2 gewinnt.**

- V2 deckt 42 Studien ab, V1 38. Der Abstand von 4 liegt über der Grenze
  von 2, deshalb entscheidet die Abdeckung und nicht das Rauschen.
- Das Rauschen in V2 kommt fast ganz aus einer Studie: PMC13355655 mit 6
  Werten.
- Die mittlere Fensterlänge von V2 ist **kürzer** als heute.
- V2 wird hinter einem Schalter eingebaut, der aus bleibt. Den Ertrag, also
  mehr richtige Zeilen, zeigt erst ein Lauf mit Modell.

## Grenzen

- **Tabellen ohne Marker:** V2 verfehlt 5 Studien. Ihre Zielstelle steht
  nur in einer Tabelle, deren Absatz keinen Korrelationsmarker trägt. Das
  gehört zu D2 (Matrizen).
- **Extraktionsverlust unabhängig vom Fenster:** Bei 4 der 14 leer
  gebliebenen gelesenen Studien lag die Zielstelle schon in V0 im Fenster,
  und trotzdem entstand keine Zeile:
  - PMC12255079 (7 Zielstellen)
  - PMC12430172 (5)
  - PMC12927809 (2)
  - PMC13866237 (1)

  Diesen Verlust behebt das Fenster nicht. Ursache sind Doppellektüre,
  Zitatprüfung oder die Antwort des Modells. Rohantworten speichert der Lauf
  nicht.
- **Heuristik:** Die Zielstelle misst Anwesenheit, keine richtige
  Zuordnung.
