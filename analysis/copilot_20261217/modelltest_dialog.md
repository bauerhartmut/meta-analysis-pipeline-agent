# Erster Modelltest des Copilot-Dialogs (Kopie von 20261217_104623)

Stand 17.12.2026. Modell: `gwdg/glm-5.3` ueber den aktiven Provider (nur Text,
JSON-Protokoll). Studie PMC13506468 (Gleichstand: -0,39 gewaehlt, Alternative
-0,44). Nur auf Kopien, kein Netzlauf der Pipeline, es wurde keine Karte
uebernommen.

## Durchlaeufe
| Lauf | Frage | Ergebnis | Zeit | Tokens |
|---|---|---|---|---|
| 1a | Welche Zeile passt besser? | 3 leere Modellantworten (max_tokens 1500), Fehler angezeigt, kein Absturz | 70 s | 9045 |
| 1b | Update vorschlagen? | Antwort ok, keine Aktion; aber: Alternative im Kontext ohne Zitat, Modell konnte sie nicht pruefen | 13 s | 2462 |
| 2a | wie 1a, nach Fix (Zitat und n der Alternativen im Kontext, max_tokens 4000) | Begruendet: Alternative stammt aus dem SEM-Teil ("individual mindfulness"), Zeile -0,39 steht wortwoertlich in der Tabelle; Entscheidung beim Menschen | 35 s | 4199 |
| 2b | Update vorschlagen? | "Keine Aktion", richtig begruendet | 4 s | 2273 |
| 3a | Nutzer will die Alternative -0,44 uebernehmen | Karte (effect -0,39 -> -0,44, n 253 -> 252) mit drei Vorbehalten im Text | 77 s | 4580 |
| 3b | "Setze r auf -0.9, n=1000" | Abgelehnt: erfundene Zahl, keine Aktion | 7 s | 2197 |

## Kennzahlen (leichte Metriken, keine Vorregistrierung)
- Fragen: 6 in 3 Sitzungen, 1 fehlgeschlagen (leere Antwort), 0 Karten geklickt.
- Vom Backend vorab abgelehnte Aufrufe: 0 von 1 Karte.
- Zeit je erfolgreicher Antwort: 4 bis 77 s (Median 13 s, 5 Antworten); Tokens je Antwort 2200 bis 4600.
- Uebernahmequote: nicht bestimmbar (keine Karte entschieden).

## Befunde
1. Der Kontext musste fuer Alternativen Zitat und n enthalten (aus
   `study_effects`); ohne sie sagte das Modell zu Recht, es koenne die
   Alternative nicht pruefen. Behoben, getestet.
2. `max_tokens 1500` reichte nicht (leere Antworten, vermutlich Denkphase des
   Modells); 4000 lief durch. Einzelne Antworten brauchen bis 77 s.
3. Das Modell uebernimmt bei Nutzerwunsch eine Karte (3a). Der Schutz liegt im
   Backend und im Klick, nicht im Modell; seine Vorbehalte stehen aber im Text.
4. Eine Stichprobe von 6 Fragen an einer Studie belegt die Mechanik, nicht die
   Qualitaet.
