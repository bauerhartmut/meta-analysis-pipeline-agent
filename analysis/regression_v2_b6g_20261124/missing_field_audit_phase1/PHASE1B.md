# Phase 1b: Offline-Checks auf den 240 Im-Prompt-FN-Faellen

Skript: `phase1b.py`. Rohdaten: `phase1b.json` (Vollabzug), Basis `audit_truncation_zeilen.csv`.
Keine Pipeline-Aenderung, kein Modelllauf. Entscheidung Kontext-Priorisierung: verworfen.

## Check A: length-Abrueche (14 Records, 66 Goldzellen)

- Dev: 11 Records (`yun2024:63/65/66/130/209/213/304/525/556/557/558`) mit 56 Goldzellen, alle FN (kein_json, keine einzige Prediction).
- Disjunkt: 3 Records (`yun2024:159/582/624`) mit 10 Goldzellen, alle FN.
- Einordnung: Die 56 Dev-FN sind 27 % der 206 fehlenden Dev-Felder und der groesste einzelne deterministische Hebel im Audit (Teil 6: length/kein_json 56 von 94 ii-FN). Der v2-Prompt enthaelt bereits „Do not add commentary", das Modell sprengt das Output-Limit trotzdem.
- Hebel: Praegnanz-Instruktion verstaerken („nur JSON, keine Zwischenschritte") und/oder Reasoning-Limits am Gateway pruefen. Risiko minimal (reine Output-Format-Bedingung, keine Inhaltsaenderung).

## Check B: Feld- und Strukturverteilung der 240 Faelle

- Nach Feld (gesamt 240): group_size 125 (52 %), standard_deviation 40, events 39, mean 36. Dev: gs 88, mean 23, events 18, SD 9. Disjunkt: gs 37, SD 31, events 21, mean 13.
- Nach Arm: comparator 130, intervention 110 — kein Arm-Muster.
- Nach Fundstelle: Prosa 171 (71 %), Tabelle 62, Abstract 7. Dev: Prosa 111, Tabelle 20.
- Befund: group_size in Prosa ist das dominante Muster (N steht im Fliesstext, z. B. „n=…", wird aber nicht als Zelle uebernommen). SD-FN konzentrieren sich auf disjunkt (31 von 40).

## Check C: Teil-Auslassung in den 59 Dev-iii-Records (112 FN)

- Von den 112 iii-FN: 61 im Prompt, 50 Gold-nicht-im-Volltext, 1 abgeschnitten.
- 17 Records: group_size fehlt, waehrend mean/SD/events desselben Records extrahiert wurden (Top-Muster `fn=[group_size]|pred=[mean, standard_deviation]` 16-mal, `fn=[mean]|pred=[group_size]` 9-mal).
- SD-gegen-Mean-Asymmetrie gibt es praktisch nicht (SD fehlt bei extrahiertem mean: 1 Record; umgekehrt: 0).
- Antwort auf die Leitfrage: Ja fuer group_size (17 Records lassen N weg, Rest steht), nein fuer SD (kein systematisches Weglassen bei vorhandenem mean).

## Abgeleiteter Prompt-Vorschlag V2.2 (minimalinvasiv, opt-in, noch nicht implementiert)

Zwei getrennte, einzeln gate-bare Zusaetze zum v2_timepoint-Prompt, Default unveraendert:

1. `PRAEGNANZ`: „Gib ausschliesslich das JSON-Objekt aus, ohne Zwischenschritte oder Begruendung." Ziel: length-Abrueche (66 Goldzellen im Spiel). Erwartung: unbekannt, aber risikofrei messbar (kein TP kann dadurch verloren gehen, nur leere Zeilen werden befuellt oder bleiben leer).
2. `N_EXPLIZIT`: „Wenn die Gruppengroesse im Text steht (auch in Prosa, z. B. n=/N=), uebernimm sie; erfinde keine." Ziel: 125 group_size-FN. Risiko: moegliche FP (falsche N) — daher nur mit TP-Stopp-Tor wie beim Outcome-Filter.

Beide hinter je einem Flag (`praegnant=True/False`, `n_explizit=True/False`), getrennt evaluierbar gegen V2.0/V2.1 auf Dev379 + disjunkt320. Kein Modelllauf ohne Freigabe.
