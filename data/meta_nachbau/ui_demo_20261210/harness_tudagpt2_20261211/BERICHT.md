# Harness v3 mit TUDaGPT2 ueber die UI-Demo (Dexmedetomidin vs Placebo, POD)

Stand 2026-12-11. Ein Netzlauf, freigegeben im Chat ("lass den Harness mit
tudagpt2 drueber schauen").

- Skript: `scripts/harness_ui_demo_tudagpt2.py` (bauen / lauf / auswerten)
- Modell `gwdg/glm-5.3`, reasoning_effort low, Temperatur 0, ein Aufruf je Studie
- 40 Studien (5 mit Zeile im Review, 35 Abstinenzen), 40/40 Status ok
- 92 169 Prompt-Tokens, 4 054 Antwort-Tokens, 316 s (Endpunkt 0,5-3 s je Aufruf)
- Rohdaten: `records.jsonl`, `answers.jsonl`, `run.log`, `run_meta.json`, `auswertung.json`

Verglichen wird mit dem gedruckten Wert, den die Abstinenz-Diagnose und der
Plausibilitaetsbericht von Hand belegt haben (9 Studien). Diese Werte standen
nicht im Prompt. "Modell roh" ist die Antwort des Modells, "verifiziert" sind
nur Zellen, die die v3-Pipeline mit `VERIFIED` durchlaesst.

## 1. Studien mit belegtem gedrucktem Wert (9)

| Studie | gedruckt (e_i/n_i vs e_k/n_k) | Modell roh | Urteil roh | verifiziert |
|---|---|---|---|---|
| PMC12691621 | 32/174 vs 57/174 | 32/174 vs 57/174 | richtig | nur e |
| PMC12922267 | 9/92 vs 19/91 | 9/92 vs 19/91 | richtig | nichts |
| PMC13723177 | 5/35 vs 13/35 | 5/35 vs 13/35 | richtig | nur e_k |
| PMC11080087 (3 Arme) | 3/36 vs 2/36 | 3/36 vs 2/36 | richtig | nur e |
| PMC13641108 | 7/47 vs 17/49 | 7/47 vs 17/49 | richtig | nur e |
| PMC12574253 | 10/72 vs 20/73 | 10/72 vs 20/73 | richtig | nichts |
| PMC13450604 | 17/422 vs 32/412 | **32/422** vs - | **falsch** (Arme vertauscht) | 32 als e_i |
| PMC13496124 | 12/116 vs 24/116 (ITT, primaer) | 12/116 vs **26/116** | anderer Zeitpunkt | alle vier |
| PMC10902989 | 20 vs 20 | nur n aus Table 1 | verpasst | nichts |

- **6 von 9 roh vollstaendig richtig**, darunter 4 der 5 Studien, die der
  Regelleser verpasst hat, und die dreiarmige Studie.
- **PMC13450604**: dieselbe Falle wie bei der Prozent-Rueckrechnung. Die Zeile
  `| Delirium |  | 32(7.8%) | 17(4.0%) |` hat eine leere Zusatzzelle; 32 rutscht
  unter den Dex-Kopf. Die Verifikation laesst die 32 durch (sie steht woertlich
  im Text) - die Zuordnung zum Arm prueft sie nicht.
- **PMC13496124**: 26/116 ist gedruckt ("POD within postoperative 7 days"),
  aber nicht die primaere ITT-Zeile (24/116). Kein erfundener Wert, falsche
  Zeilenwahl.
- **PMC10902989**: Die Belegsuche des Harness bringt die "PoD"-Zeile nicht in
  den Prompt (0 Delirium-Belege, offline vor dem Lauf gemessen).
- Die Verifikation verwirft fast alle Fallzahlen: das Modell belegt n mit der
  Kopfzeile (`Dexmedetomidine (n=174)`), die v3-Verifikation erkennt das nicht
  als Beleg. Verifiziert vollstaendig ist darum nur PMC13496124 - die falsche.

## 2. Studien ohne Sollwert (31)

| Ursache laut UI | Studien | Modell still | Modell mit Zahlen |
|---|---:|---:|---|
| Keine Primaerstudie | 22 | 15 | 7: u. a. PMC13747511 (gepoolte Metaanalyse-Summen 289/2686 vs 426/2750, **vollstaendig verifiziert**), PMC11552596 (Fallzahlplanung n=183 im Protokoll), PMC13777149 (7/60 vs 9/61 aus einer zitierten Studie) |
| Andere Fragestellung | 4 | 1 | 3: PMC11846162 (Buendel 9/62 vs 27/61), PMC13033707 (WD-Arm als Dex 7/50 vs 26/53), PMC13585183 (nur n) |
| Nur Fliesstext | 3 | 1 | 2: PMC13374933 (Group A/B 14 vs 25), PMC12636140 (nur n) |
| Nichts gefunden | 1 | 0 | 1: PMC13160344 (nur n) |
| Mit Zeile, falsche Frage | 1 | 0 | 1: PMC13439613 (OFA vs OA 1/98 vs 1/97) |

Das Modell beurteilt nicht, ob die Studie zur Frage passt. Es extrahiert, was
nach Delirium aussieht - auch Metaanalyse-Summen und fremde Vergleiche.

## Folgerung

- **Als Leser ist das Modell deutlich besser als der Regelleser** fuer genau
  die Faelle, an denen dieser scheitert (Klammer-Legende, n nur in Table 1,
  drei Arme, viele Kandidatenzeilen): 6 von 9 roh richtig.
- **Allein ist es nicht freigabefaehig**: 1 Armvertauschung, 1 falsche
  Zeitpunktzeile, und 13 von 31 nicht passenden Studien liefern Zahlen, eine
  Metaanalyse-Summe davon vollstaendig "verifiziert".
- Die v3-Verifikation prueft "steht im Text", nicht "steht im richtigen Arm"
  und nicht "ist das die richtige Studie". Beides leisten in der UI bereits
  die Kopfpruefung (`review_pruefung`) und die Ursachen-Einordnung
  (`review_ursache`); ob die Kopfpruefung die Vertauschung bei PMC13450604
  faengt, ist hier **nicht** gemessen.

## Nachtrag: Modellantworten als gepruefte Vorschlaege in der Review-UI

`research_agent/meta/review_modell.py` liest `answers.jsonl` (kein Netz). Ein
Vorschlag entsteht nur mit allen vier Zahlen und genau einer Tabellenzeile,
in der beide Ereigniszellen woertlich stehen; bei "Keine Primaerstudie" und
"Andere Fragestellung" wird er unterdrueckt. Danach laeuft die Kopfpruefung.

| Studie | Modell-Vorschlag | Kopfpruefung |
|---|---|---|
| PMC12691621 | 32/174 vs 57/174 | keine Befunde |
| PMC12922267 | 9/92 vs 19/91 | keine Befunde |
| PMC13723177 | 5/35 vs 13/35 | keine Befunde (nach Fix, s. u.) |
| PMC13641108 | 7/47 vs 17/49 | keine Befunde |
| PMC11080087 (3 Arme) | 3/36 vs 2/36 | Warnung kopf_ohne_arme |
| PMC13496124 | 12/116 vs 26/116 (7-Tage-Zeile) | Warnung spalten_offen - **Zeitpunkt wird nicht erkannt** |
| PMC12574253 | 10/72 vs 20/73 | Fehler komparator (Midazolam) |
| PMC13439613 | 1/98 vs 1/97 | Fehler komparator (OFA vs OA) |
| PMC11846162 | 9/62 vs 27/61 | Fehler intervention (Buendel) |
| PMC13033707 | 7/50 vs 26/53 | unterdrueckt (Andere Fragestellung) |
| PMC13747511, PMC13777149 | Metaanalyse-/Fremdzahlen | kein Vorschlag (nicht als Tabellenzeile) bzw. unterdrueckt |
| PMC13450604 | nur 32/422 | kein Vorschlag (unvollstaendig) |

Fix in der Kopfpruefung (`_rolle_lose`): zusammengeschriebene und
abgekuerzte Armnamen (`PlaceboGroup`, `DEX Group`) ergaben falsche Fehler
`komparator`/`intervention`. Lose Rollen fuellen nur leere Rollen und nur,
wenn danach genau ein Interventions- und ein Kontrollarm stehen.

Vertauschungstest PMC13450604 (vollstaendige vertauschte Variante 32/422 vs
17/412): kein Befund `arme_vertauscht` - der Propofol-Arm hat keine
PICO-Rolle. Auffaellig wird die Zeile ueber zwei Prozent-Warnungen und ist
durch den Komparator-Fehler gesperrt.
