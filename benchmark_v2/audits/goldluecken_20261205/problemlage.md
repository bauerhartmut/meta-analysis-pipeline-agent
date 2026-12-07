# Problemlage — wo der Agent aktuell scheitert

Stand: 2026-12-06. Kanonischer Snapshot `2026-12-05_2134` (209 Records,
810 Goldzellen) plus abgeschlossener 190er-Lauf (`run_190`, 95 Records,
beide Arme). Alle Zahlen aus `kennzahlen_verbindlich.md`, `fehlerdiagnose.md`,
`drei_leistungswerte.md`, `v8_auswertung.md`, `v8_paarvergleich.md`,
`vorzeichen_faelle.md`, `fehlerursachen_detail.md`, `goldzellen_in_tabellen.md`,
`schema_filter.md`, `xml_verfuegbarkeit.md`.

## Kurzfazit

1. **Der groesste Verlust ist keine Extraktionsqualitaet, sondern Abdeckung.**
   Auf den 79 Kern-Records liegt F1 bei 0.887 (v7); ueber den ganzen Snapshot
   bei 0.552. Die Differenz ist fast
   vollstaendig fehlende Verarbeitung, nicht falsches Lesen.
2. **v8 (Quellenzeile + Cell-Timepoint) bringt keinen Gewinn.** Auf den 79
   Kern-Records 0 gewonnene und 2 verlorene Zellen; Vorzeichenfehler unveraendert 15,
   Zeilenfehler unveraendert 8. Die Hypothese „Verortung" ist damit fuer diese
   Promptvariante widerlegt — jedenfalls bei diesem Modell und Temperatur 0.
   Die 15 „Vorzeichenfehler" sind nach Schritt 45 ueberhaupt keine
   Modellfehler, sondern ein Artefakt des Zahlindex (Befund 4a).
3. **Von den 28 Verortungs-FP bleiben die 11 Zeilenfehler uebrig.** Die 17
   Vorzeichenfehler des Snapshots entfallen als Kategorie; sie waren
   Betragstreffer an einem Textindex, der das Unicode-Minus nicht liest. Die
   Zeilenfehler konzentrieren sich auf wenige Studien (9 der 11 in
   NCT00811395).
4. **`mean`/`standard_deviation` ist das schwaechste Feld**: Precision 0.48
   bzw. 0.61 bei Recall 1.00 auf den 79 Kern-Records. Der Agent liefert die richtige
   Zahl, aber zu viele zusaetzliche — ein Ueberproduktionsproblem. Ein
   Typfilter je Outcome behebt es nicht (Befund 9), die Zeilenbindung schon
   eher (Befund 4).
5. **Die Technik kostet mehr als das Modell.** 20 von 190 Auftraegen (10.5 %)
   gingen zunaechst verloren und wurden spaeter vollstaendig nachgeholt; im
   Snapshot fehlen 114 von 209 Records ohne verwertbares Ergebnis.

## Die Fehlerquellen nach Hebel

| Rang | Ursache | Groesse | Wo belegt |
| ---: | --- | ---: | --- |
| 1 | Records nie aufgerufen | 56 von 209 = 228 FN-Zellen | `drei_leistungswerte.md`, `fehlerdiagnose.md` |
| 2 | Gateway-Fehler (0/429/503) | 34 von 209 | `drei_leistungswerte.md` |
| 3 | Antwort nicht parsebar | 15 von 209 | `drei_leistungswerte.md` |
| 4 | Wert im Text, falsches Feld/Arm/Zeitpunkt | 57 von 85 FP | `fehlerdiagnose.md` |
| 5 | Betrag richtig, Vorzeichen falsch | 17 von 85 FP, davon nach Schritt 45 voraussichtlich 0 echte | `vorzeichen_faelle.md` |
| 6 | Goldwert aus falscher Tabellenzeile | 11 von 85 FP; 18 von 18 Zellen mit gleichem Ziel-Zeitpunkt, 0 mit rowspan/colspan | `zeilenverwechslung.md`, `fehlerursachen_detail.md` |
| 7 | ausdrueckliche Abstention | 9 von 209 | `drei_leistungswerte.md` |
| 8 | Zahl in Rohantwort, nicht als Zelle uebernommen | 1 FN-Zelle | `fehlerdiagnose.md` |

Die Raenge 1-3 sind Abdeckung, 4-6 sind Verortung, 7-8 sind Randfaelle. Rang 5
ist im 190er-Lauf vollstaendig als Artefakt aufgeloest (Befund 4a); die
Snapshot-Zahl 17 ist nicht neu gerechnet, weil der Scorer unveraendert bleibt.

## Befund 1 — Abdeckung ist der dominante Hebel

| Wert | Ergebnis |
| --- | ---: |
| System Reliability (Record mit technischer Antwort) | 0.5694 (119/209) |
| Model Quality (verwertbar / verarbeitet) | 0.7983 (95/119) |
| End-to-End (verwertbar / alle) | 0.4545 (95/209) |
| Cell Prediction Coverage | 0.5259 (426/810) |

Zerlegung `0.5694 * 0.7983 = 0.4545`. Von 469 FN-Zellen liegen **228 in
Records, die nie aufgerufen wurden** — fast die Haelfte des Recall-Verlusts
entsteht, bevor das Modell das Dokument sieht. Eine Verbesserung der
Reliability von 0.57 auf 0.80 hebt End-to-End rechnerisch auf 0.639, ohne
eine einzige Extraktionsregel zu aendern (Szenario, keine Prognose:
`drei_leistungswerte.md`).

Was das ueber die 0.552 sagt: sie ist **kein Mass fuer die Lesefaehigkeit des
Agenten**, sondern fuer seinen Durchsatz.

## Befund 2 — auf beantworteten Dokumenten liest der Agent gut

79 Kern-Records (57 XML + 22 PDF), 310 Goldzellen — dieselben Zahlen in
`phase2_diagnose.md` und `gatekeeper.md`:

| Arm | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v7 | 290 | 54 | 20 | 0.843 | 0.9355 | 0.8869 |
| v8 | 288 | 54 | 22 | 0.8421 | 0.929 | 0.8834 |

Der Unterschied zu 0.552 im Snapshot ist fast vollstaendig Selektionseffekt,
nicht Modellqualitaet. **Grenze:** die 79 sind der Kern (57 XML + 22 PDF), keine
Zufallsstichprobe des Snapshots; die uebrigen 130 Records wurden im 190er-Lauf
nicht gefahren. Mit dem Wiederaufnahme-Lauf sind alle 95 Records des 190er-Laufs
in beiden Armen verfuegbar (`v8_paarvergleich.md`), die Kernzahl bleibt davon
unberuehrt.

## Befund 3 — `mean`/`standard_deviation` wird ueberproduziert

Paarweiser Kern, je Feld:

| Feld | Gold | Precision v7 | Recall v7 |
| --- | ---: | ---: | ---: |
| `comparator_mean` | 12 | 0.48 | 1.00 |
| `comparator_standard_deviation` | 11 | 0.61 | 1.00 |
| `intervention_mean` | 12 | 0.48 | 1.00 |
| `intervention_standard_deviation` | 11 | 0.61 | 1.00 |
| `comparator_events` | 53 | 0.98 | 0.96 |
| `comparator_group_size` | 79 | 0.96 | 0.94 |
| `intervention_events` | 53 | 0.94 | 0.92 |
| `intervention_group_size` | 79 | 0.91 | 0.89 |

Bei `mean`/`SD` ist jede Goldzelle getroffen, aber etwa jede zweite
ausgegebene Zelle ist ueberzaehlig. Die Zellen- und Zeilenzahlen sind bewusst
getrennt ausgewiesen: 12 Goldzellen sind wenige Zeilen mit je vier Armen, die
Beobachtungen sind also nicht unabhaengig.

## Befund 4 — Verortung: drei Klassen, ein Muster

FP-Klassen auf den 79 Kern-Records, in **beiden** Armen identisch:

| Klasse | v7 | v8 |
| --- | ---: | ---: |
| `wert_im_text` (falsches Feld, Arm oder Zeitpunkt) | 31 | 31 |
| `vorzeichen_abweichend` | 15 | 15 |
| `falsche_zeile` | 8 | 8 |

- Die Zahl steht in 31 von 54 Faellen im Dokument — es wird nicht halluziniert,
  sondern falsch zugeordnet.
- Die Vorzeichenfehler sind **kein Modellfehler**, sondern ein Artefakt des
  Zahlindex; 15 Zellen, unveraendert durch v8, weil beide Arme dasselbe
  Dokument und denselben Index haben. Siehe Befund 4a.
- Die Zeilenverwechslungen liegen fast vollstaendig in einer Studie
  (9 von 11 im Snapshot, NCT00811395): mehrere Tabellen tragen denselben Wert
  in verschiedenen Zeilen, und der Zeitpunkt trennt sie nicht
  (`zeilenverwechslung.md`).

### Befund 4a — die 15 „Vorzeichenfehler" sind ein Artefakt des Zahlindex

`vorzeichen_faelle.md` (Schritt 45, ohne Netz) prueft die 30 Zellen, die im
190er-Lauf als `vorzeichen_abweichend` klassifiziert sind — 15 je Arm,
dieselben Records und Felder:

| Beobachtung | Wert |
| --- | ---: |
| Zellen | 30 |
| Betrag an mindestens einer Fundstelle mit Unicode-Minus davor (U+2212, U+2013) | 28 |
| Betrag ohne jede Minus-Fundstelle | 2 |
| Zellen ohne Goldzelle im selben Feld und Arm | 30 |

Die Ursache steht im Zahlindex: `ZAHL` in Schritt 40 kennt nur den
ASCII-Bindestrich, die Quelltabellen schreiben „−0.063" mit U+2212. Der Index
liest daraus +0.063, findet die Vorhersage −0.063 also nicht im Text und nennt
sie einen Vorzeichenfehler, obwohl das Vorzeichen stimmt. Gegenprobe mit einem
Index, der U+2212/U+2013 als Minus liest (nur Diagnose, der Scorer bleibt
unveraendert), ueber alle Records mit Antwort im Lauf 41:

| Arm | FP-Klassen vorher | FP-Klassen nachher |
| --- | --- | --- |
| v7 | 39 `wert_im_text`, 10 `falsche_zeile`, 15 `vorzeichen_abweichend` | 54 `wert_im_text`, 10 `falsche_zeile` |
| v8 | 41 `wert_im_text`, 8 `falsche_zeile`, 15 `vorzeichen_abweichend` | 56 `wert_im_text`, 8 `falsche_zeile` |

Alle 15 Zellen je Arm wechseln zu `wert_im_text`, keine FN-Klasse aendert
sich, F1 bleibt unberuehrt. **Die Kategorie „Vorzeichenfehler" verschwindet
vollstaendig** — sie hat den Textindex gemessen, nicht das Modell. Fuer die
Entwicklung heisst das: keine Promptarbeit am Vorzeichen, und die Rangfolge in
der Uebersicht aendert sich (Rang 5 entfaellt, Rang 4 waechst).

Alle 30 Zellen treffen zugleich ein Feld, fuer das das Gold dieses Records
**keine** Zelle fuehrt. Der Fehler ist also Ueberproduktion beziehungsweise ein
falscher Zeitpunkt gegen ein Gold, das je Feld nur die Zielzelle fuehrt —
dieselbe Beobachtung wie Befund 3, kein Vorzeichenproblem. Ob das Gold an
diesen Stellen zu eng ist, entscheidet die Zweitpruefung (Befund 8).

## Befund 5 — das v8-Experiment: Hypothese widerlegt

Der 190er-Lauf hat je Record beide Arme mit identischem Dokument, Temperatur 0,
alternierender Reihenfolge und Retry-Journal gefahren; Unterschied ist nur ein
740-Zeichen-Block (Quellenzeile + Cell-Timepoint).

| Rechnung | Records | v7 F1 | v8 F1 | Delta | Gewinn / Regression |
| --- | ---: | ---: | ---: | ---: | --- |
| alle Records (`v8_auswertung.md`) | 95 | 0.8535 | 0.8542 | +0.0007 | 4 / 2 |
| paarweise (`v8_paarvergleich.md`) | 95 | 0.8535 | 0.8542 | +0.0007 | 4 / 2 |

**Korrektur nach dem Wiederaufnahme-Lauf (2026-12-06):** Der zuerst notierte
Stand — 0.8495 gegen 0.8209, 10 Gewinn gegen 28 Regressionen, McNemar
p = 0.0051 und paarweise noch 79 Records — entstand, als 20 Auftraege fehlten.
26 der 28 „Regressionen" waren **verlorene Auftraege**, kein Modellfehler (im Stand
`39c7b67` als `richtig_zu_keine_zellen_aus_verlust: 26`); der
scheinbare Gewinn von 10 Zellen stammt aus Records, in denen v7 ausgefallen
war. Auf dem vollstaendigen Lauf antworten beide Arme fuer alle 95 Records:
+0.0007 F1, McNemar 4 gegen 2 (p = 0.6875), Bootstrap-Intervall
`[-0.0139, +0.0182]` — die Null liegt im Intervall.

Der vom Resume **unberuehrte** Vergleich auf den 79 Kern-Records bleibt wie in
`gatekeeper.md`: 290/54/20 (0.8869) gegen 288/54/22 (0.8834), also 0 Zellen
gewonnen und 2 verloren. Beide Rechnungen stuetzen dieselbe Entscheidung: v8
ist nicht schlechter, aber wirkungslos.

Fazit: **v8 ist nicht schlechter, aber wirkungslos.** Die beiden
hypothesennahen Fehlerarten (Vorzeichen, Zeile) bleiben exakt gleich — wobei die
Vorzeichenklasse nach Befund 4a gar keinen Modellfehler misst. Wer den Effekt
trotzdem pruefen will, braucht mehr Power oder ein anderes Modell — nicht eine
dritte Variante desselben Prompts.

## Befund 6 — Technik und Ausfaelle (Stand vor der Wiederaufnahme)

| Beobachtung | Wert |
| --- | ---: |
| Auftraege im 190er-Lauf | 190 |
| ok | 170 |
| verloren (vor der Wiederaufnahme) | 20 (8 v7, 12 v8) |
| Records ohne Antwort in mindestens einem Arm (vorher) | 16 von 95 |
| Records ohne Antwort in beiden Armen (vorher) | 4 |
| Records ohne Antwort nach der Wiederaufnahme | 0 |

Fehlerbild in `journal.jsonl`, nachgezaehlt in `auftragsstatus.md`: **20 von 20
Ausfaellen endeten mit HTTP 200 ohne Inhalt**, 17 davon ohne jeden Timeout, und
der letzte Versuch kam in 0,11-0,16 s zurueck. Der Wiederaufnahme-Lauf hat alle
20 Auftraege beantwortet (`run_190/lauf_bericht.json`: 20 ok, 1285 s), deshalb
rechnen die Tabellen in Befund 5 auf 95 Records. Das ist keine abgebrochene
Inferenz, sondern eine sofortige leere Antwort — vier identische Versuche
lieferten viermal dasselbe Nichts. Ein Timeout bei 300 s trat nur bei 3 der 20
Auftraege auf, und zwar in frueheren Versuchen.

Die Zeitmessung schliesst die naechstliegende Erklaerung aus: in 0,11-0,16 s
hat kein Modell gerechnet, also war kein Reasoning-Budget erschoepft und
`finish_reason=length` kann diese 20 Faelle nicht erklaeren. Offen sind vier
Ursachen — Gateway-Cache, Ablehnung als leeres 200 (Eingabegrenze oder Filter),
ein Antwortfeld, das der Parser nicht liest, oder ein Transportproblem des
Gateways. Der Rohkoerper dieser Antworten ist nicht gespeichert; Schritt 44
sichert ihn nach und entscheidet mit vier Varianten je Paar (Regel und
Trockenlauf in `auftragsstatus.md`). Der Trockenlauf schwaecht die
Laengenhypothese bereits: die Promptlaengen der betroffenen Paare
ueberlappen die der Kontrollpaare (25 376-38 743 gegen 31 471-38 770 Zeichen,
arme-ausgeglichene Auswahl 4 v7 + 4 v8 gegen 2 + 2).

Fuer die Bewertung bleibt es bei derselben Buchung: ein verlorener Auftrag ist
`keine_zellen`, und eine Antwort mit Inhalt ohne lesbares JSON ist neu ein
eigener Zustand (`inhalt_unlesbar`), kein Erfolg.

## Befund 7 — Daten: strukturierte Tabellen fehlen fuer 7 Studien

`xml_verfuegbarkeit.md`: 18 von 25 Studien haben JATS-XML **mit** Tabellen,
7 nur PDF. Im v8-Arm sind 73 der 95 Records mit XML abgedeckt; ohne XML bleiben
PMC10752368, PMC12622771, PMC3543828, PMC3606881, PMC4300953, PMC8186294
(22 Records). Der NCBI-OA-Endpunkt antwortete von diesem Rechner fuer alle 25
IDs mit 404 — die Spalte ist uninformativ, kein Beleg gegen OA-Pakete.

**Gemessen** (`goldzellen_in_tabellen.md`, Schritt 47; XML-Cache aus Schritt 46):
Von den Goldzellen der Studien mit XML stehen **226 von 270 (83.7 %)** in einer
`<table-wrap>`-Zelle, 44 nur im Fliesstext, 0 nirgends. Bei den Zellen, die der
Agent verfehlt, ist der Anteil noch hoeher: v7 15 von 16 FN, v8 17 von 20.
Damit ist die Go/No-Go-Frage beantwortet — der Inhalt ist in den Tabellen
vorhanden. „In Tabelle" heisst dabei: derselbe Zahlenwert steht in irgendeiner
Zelle des Dokuments, nicht zwingend in der richtigen Zeile.

## Befund 8 — das Gold selbst ist nicht gegengeprueft

Die unabhaengige Zweitpruefung (38 Auditfaelle, 20 Kontrollfaelle) fehlt. Bis
sie vorliegt, ist jede Praezisionszahl eine Aussage gegen ein ungeprueftes
Gold; die 2 der 11 Zeilenfaelle, in denen das Ziel-Record das Feld gar nicht
im Gold hat, sind ein Hinweis darauf, dass ein Teil der FP Goldfragen sind.

## Befund 9 — der Schema-Filter je Outcome-Typ ist fast wirkungslos

`schema_filter.md` (Schritt 48) filtert die Zellen deterministisch nach
`context.outcome_type`: `binary` behaelt `group_size`/`events`, `continuous`
behaelt `group_size`/`mean`/`standard_deviation`. Trockenlauf auf den 79
Kern-Records:

| Arm | Precision | Recall | F1 | FP | verworfene Zellen |
| --- | --- | --- | --- | ---: | ---: |
| v7 vorher | 0.8430 | 0.9355 | 0.8869 | 54 | — |
| v7 nachher | 0.8480 | 0.9355 | 0.8896 | 52 | 2 |
| v8 vorher | 0.8421 | 0.9290 | 0.8834 | 54 | — |
| v8 nachher | 0.8471 | 0.9290 | 0.8862 | 52 | 2 |

Verworfen werden nur 4 Zellen (2 je Arm: `*_events` in Records mit stetigem
Outcome), kein TP geht verloren. **Der Typfehler ist also nicht die Ursache der
`mean`/`SD`-Ueberproduktion** — die zusaetzlichen Zellen sind Werte des
erlaubten Typs aus der falschen Zeile oder dem falschen Zeitpunkt. Der Filter
bleibt sinnvoll (er ist gratis und schadet nicht), aber er ist kein Hebel.

## Befund 10 — Phase 2: der Ausfall ist der Reasoning-Aufwand, nicht das Gateway

Zwanzig Ausfall-Paare (16 Records), ein Aufruf je Paar, `--workers 1`,
`--leer-retry-effort low --effort-ab 1`: **20 von 20 mit Inhalt**, davon 19 mit
Extraktionszellen und 1 mit gueltigem JSON und `cells: []`. Keine leere
HTTP-200-Antwort, kein unlesbares JSON. Laufzeit je Aufruf 63,4 s im Median
(max 124 s), `completion_tokens` 256,5, `reasoning_tokens` 81 im Median
(`phase2_diagnose.md`).

Der 190er-Lauf hatte genau diese Paare mit 0,11-0,16 s und leerem Rumpf
beendet. **Das ist kein Gateway-Problem, sondern eine Folge des Aufwands:** mit
voller Denkstufe bricht die Antwort ab, mit `low` kommt Inhalt. Der Preis ist
messbar: die 16 Records fuellen den Lauf auf 95 Records, und dort liegt F1 bei
0,8535 (v7) bzw. 0,8542 (v8) — 42 bzw. 46 TP, aber 28 bzw. 30 FP. Die Ausfaelle
waren also keine Zufallsstichprobe: es sind die duennen, FP-anfaelligen
Records. Der feste 79er-Kern (`paarweise_kern.json`) bleibt die
Vergleichsbasis, weil die neuen Antworten mit gesenktem Aufwand entstanden und
damit nicht armgleich sind.

## Reihenfolge fuer den naechsten Schritt

1. **Stufe 1 messen — JATS-Eingabe als einziger Faktor.** 57 Kern-Records mit
   XML, v8-Prompt, neuer Eingabetext (`jats_eingabe.py`, 8 431-12 078 Zeichen,
   268 von 270 Goldzellen enthalten), paarweise gegen die vorhandene
   v8-Antwort je Record, McNemar. Kostet 57 Modellaufrufe, braucht Freigabe.
2. **Stufe 3 getrennt danach:** Belegpflicht im Schema plus Gatekeeper
   (`50_gatekeeper.py`) auf derselben Basis, wieder ein Faktor. Der
   wertbasierte Baseline-Blocker ist gemessen und **verworfen**: er entfernt 13
   FP und kostet 13 TP (F1 -0,0047 im v7-Arm) — er raet die Herkunft aus dem
   Zahlenwert.
3. **Stufe 2 (Dekomposition)** erst, wenn Stufe 1 steht: sie aendert die
   Aufrufzahl und damit die Kosten jedes weiteren Vergleichs.
4. **Gold-Adjudikation** abschliessen, bevor Werte ueber 0,92 als Ergebnis
   gelten: bei 0,89 F1 ist ein fehlerhaftes Gold-Label ein kuenstlicher Deckel.

Nicht empfohlen: weitere Promptvarianten gegen Vorzeichen- und Zeilenfehler,
und Filter, die die Herkunft einer Zelle aus ihrem Zahlenwert raten.
