# Copilot als Agent: Entwurf (18.12.)

Wahl des Nutzers: **Dein Auftrag genuegt.** Ausdruecklich Verlangtes wird sofort
ausgefuehrt, eigene Vorschlaege des Modells werden erfragt. Kein Rueckgaengig-Knopf.

## Was sich bewusst aendert
- `audit.ERLAUBT_VON` bekommt `human_instruction`; der Eintrag traegt die Worte des
  Nutzers (`auftrag`).
- Freigeben war ausdruecklich kein Modellwerkzeug und wird eines.

## Wer entscheidet, was ein Auftrag ist
Jede schreibende Aktion traegt `auftrag`: ein woertlicher Teil der **getippten**
Nachricht. Markierung, Bild, Volltext und Protokoll zaehlen nicht. Fehlt er:
update/exclude/include werden Karte, freigeben/neu_poolen werden abgelehnt.
Grenze: Die Pruefung belegt, dass die Worte vom Nutzer stammen, nicht, dass sie
ein Auftrag waren.

## Werkzeuge
update_study_row (auch bei mehreren Zeilen, mit row_id), exclude_study,
include_study, freigeben, neu_poolen, list_studies, open_study, frage_nutzer
(Frage mit 2-4 Antworten, Fenster im Chat), propose_code_patch.

## Schleife
Ergebnis oder Ablehnung geht an das Modell zurueck; hoechstens 10 Modellaufrufe
je Nachricht; Ende bei Frage, Karte oder ohne Aktion.

## Pruefungen
Belegpflicht fuer r und n bleibt. Neu als **Warnung** (keine Sperre): weder Zitat
noch measure_y nennen das Outcome der Forschungsfrage (begriffe.json). Eine harte
Sperre waere eine neue Regel und braucht eine eigene Freigabe.
