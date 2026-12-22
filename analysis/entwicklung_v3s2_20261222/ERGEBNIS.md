# Ergebnis der Entwicklung: zweite Fassung von Version 3 mit Skill

Stand 2026-12-22, nach [PLAN.md](PLAN.md). Kein Modellaufruf. Version 3, Anweisung und Skilltext unverändert, alles bleibt ausgeschaltet.

**Alle Zahlen hier stammen von Studien, an denen entwickelt wurde. Sie zeigen, dass die Korrekturen wirken, nicht, wie gut die Fassung auf neuen Studien ist.**

## Gespeicherte Antworten, alt gegen neu (`nachspielen.py`, erste Antwort ohne Rückfrage)

| Antworten | alt richtig | neu richtig | neu falsch dazu | verloren |
|---|---|---|---|---|
| Testlauf, Version 3 mit Skill (100) | 84 | **95** | 0 | 0 |
| Entwicklungssatz, Version 3 mit Skill (43) | 39 | 39 | 0 | 0 |
| übrige gespeicherte Antworten | unverändert oder besser | | 0 | 0 |

Alle 11 Fälle sind gelöst. PMC8516302 wird weiter gestoppt. Offen bleiben im Testlauf fünf erste Antworten: dieser Fall, zwei nicht eindeutige Fragen und zwei Enthaltungen wegen der Anweisung „nur Gesamtwerte“.

## Neuer Weg über den Aufbau der Matrix (`breite_pruefung.py`, 6.000 Arbeiten)

- 559 Tabellen mit Beweis, 9.258 geprüfte Paare gelesen, 769 offen.
- Mit Version 3 in allen 8.364 gemeinsam gelesenen Zellen gleich; 894 Zellen liest nur der neue Weg.
- Der unabhängige Leser stimmt in 7.438 Zellen zu und weicht in 359 ab. Die acht Tabellen, in denen neue Werte abweichen, wurden einzeln angesehen: Dort liest der neue Weg richtig, der unabhängige Leser verrutscht um
  eine Spalte. Von den übrigen Abweichungen, bei denen Version 3 denselben Wert liest, wurden fünf Tabellen angesehen, mit demselben Befund.
- Folge für den Testsatz: Eine verrutschte Matrix kann die Rohdaten nicht bestätigen, die Referenzen bleiben gültig. Sie kostet nur Fälle.

## Matrizen, die Rohdaten bestätigt haben (`bestaetigte_pruefung.py`, alle Paare)

167 Tabellen, 112 mit Beweis. Der neue Weg liest 2.647 Paare und lässt 158 offen. 2.644 stimmen mit dem nachgerechneten Wert überein. Die drei übrigen stehen in einer Tabelle (PMC12721532) und sind am Original richtig gelesen:
Der unabhängige Leser hatte dort die erste Zeile übergangen und Griffkraft links und rechts vertauscht. **Kein falsch gelesener Wert.** Version 3 allein liest 3.371 Paare und lässt 955 offen.

Für den nächsten Satz folgt daraus: Bestätigte Zahlen belegen nicht automatisch die richtigen Namen. Der unabhängige Leser wird berichtigt, und die Namen aller Datenspalten werden vor dem Einfrieren verglichen.

## Schärfe der Zuordnungsprüfung (`falsche_griffe.py`)

942 absichtlich falsche Griffe: Beide Fassungen stoppen 886, davon 881 gemeinsam. Fünf stoppt nur die neue. Fünf liest nur die neue, weil ihre Tabelle vorher gar nicht lesbar war; zwei davon sind dieselbe Beschriftung mit
Nummer, also kein falscher Griff. **Die Prüfung ist nicht schwächer geworden, aber sie fängt nicht alles:** 51 falsche Griffe lesen beide Fassungen.

Ein erster Entwurf bestand das Nachspielen, ließ hier aber 24 falsche Griffe mehr durch und wurde deshalb verworfen. Dieser Test stand nicht im Plan und kam während der Entwicklung dazu.
