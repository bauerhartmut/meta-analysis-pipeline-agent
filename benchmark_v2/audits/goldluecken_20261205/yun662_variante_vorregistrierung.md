# Vorregistrierung: zellschonende 14k-Variante fuer Yun-662

Stand: 2026-12-07, vor dem Netzlauf. Kein Modellaufruf.

## Befund

Die Diagnose (`76_yun662_luecken.py`) findet 328 Goldzellen, die im Input
fehlen. Davon stehen **204 in keinem Material** (Deckel) und **124 im
Material**. Die 124 verteilen sich auf 59 Records; Mehrfachzuordnung moeglich:

- 76 Zellen nur ueber Absaetze, die am 16er-Limit oder am Restbudget scheitern,
- 28 Zellen zusaetzlich in einer nicht gewaehlten Tabelle,
- 15 Zellen in Absaetzen ohne Zielbegriff und in einer nicht gewaehlten Tabelle,
- 5 weitere in Mischformen.

Die fuenf Records mit `gold_input == 0` sind `yun2024:134`, `456`, `459`,
`619`, `620`. Bei `456`, `459`, `619`, `620` liegen die Goldwerte in
Ergebnisabsaetzen, die nur wegen des 16er-Limits nicht gewaehlt wurden.

## Variante (keine Goldwerte in der Auswahl)

`jats_eingabe_variante.py` ruft die eingefrorene `baue_eingabe` auf und
uebernimmt deren Tabellen- und Absatzauswahl. Dann:

1. **Tabellen kompakt:** Trennzeile `---` weg; Koerperzeilen ohne Ziffer weg.
   Eine Goldzelle ist eine Zahl, eine Zeile ohne Ziffer kann sie nicht tragen.
   Label, Caption, Spaltenpfade, alle numerischen Zeilen und Fussnoten bleiben.
2. **Fliesstext als Zahlensaetze:** Saetze mit Ziffer aus den Basisabsaetzen
   bleiben, Prosa ohne Ziffer faellt weg. Zusaetzlich Zahlensaetze aus den
   uebrigen Absaetzen, zuerst Basis, dann Zielbegriffe/Arme/Zahlen.
3. Hartes Limit 14.000 Zeichen; `HART = 14000`, Abschnittstrenner eingerechnet.

Die Variante ist **zellschonend**: Jede Zelle der alten Eingabe muss erhalten
bleiben. Die Auswahlregel war vor der Messung: Variante akzeptieren nur bei
`verloren == 0`; sonst verwerfen. Keine Auswahl nach Goldwerten.

## Erwartete Messung

- 662 Records, 654 JATS + 8 Markdown.
- Input **2.471/2.759 (89,6 %)**, Material 2.555 (92,6 %), **+40** gegen 2.431.
- `verloren == 0`, maximale Eingabe <= 14.000.
- `74 --set yun662_volltext_set_v2.json --variante --pruefen`: 662/662 in
  Zielfeldern, Feldern, Belegblock, Tabellenquelle, Budget und Promptlimit.

## Was nicht passiert

- Kein Netzlauf, keine Modellaufrufe.
- Keine Aenderung an `jats_eingabe.py`, Gold, Scorer, Split oder am 88er-Kern.
- Keine Behauptung, die Variante sei textgetreu: Prosa ohne Ziffer fehlt.
- `yun2024:134` bleibt voraussichtlich bei 0/3: Tabellen plus Zahlensaetze
  fuellen 14k; eine Tabellenkuerzung wuerde Zellen kosten.
