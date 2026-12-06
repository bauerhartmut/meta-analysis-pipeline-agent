# Problemlage — wo der Agent aktuell scheitert

Stand: 2026-12-06. Kanonischer Snapshot `2026-12-05_2134` (209 Records,
810 Goldzellen) plus abgeschlossener 190er-Lauf (`run_190`, 95 Records,
beide Arme). Alle Zahlen aus `kennzahlen_verbindlich.md`, `fehlerdiagnose.md`,
`drei_leistungswerte.md`, `v8_auswertung.md`, `v8_paarvergleich.md`,
`xml_verfuegbarkeit.md`.

## Kurzfazit

1. **Der groesste Verlust ist keine Extraktionsqualitaet, sondern Abdeckung.**
   Auf den 79 Dokumenten, die beide Arme beantwortet haben, liegt F1 bei 0.887
   (v7); ueber den ganzen Snapshot bei 0.552. Die Differenz ist fast
   vollstaendig fehlende Verarbeitung, nicht falsches Lesen.
2. **v8 (Quellenzeile + Cell-Timepoint) bringt keinen Gewinn.** Im paarweisen
   Kern 0 gewonnene und 2 verlorene Zellen; Vorzeichenfehler unveraendert 15,
   Zeilenfehler unveraendert 8. Die Hypothese „Verortung" ist damit fuer diese
   Promptvariante widerlegt — jedenfalls bei diesem Modell und Temperatur 0.
3. **Die 17 Vorzeichen- und 11 Zeilenfehler sind nicht das Hauptproblem, aber
   das hartnaeckigste.** Zusammen 28 von 85 FP (33 %), konzentriert auf wenige
   Studien (9 der 11 Zeilenfaelle in NCT00811395).
4. **`mean`/`standard_deviation` ist das schwaechste Feld**: Precision 0.48
   bzw. 0.61 bei Recall 1.00 im paarweisen Kern. Der Agent liefert die richtige
   Zahl, aber zu viele zusaetzliche — ein Ueberproduktionsproblem.
5. **Die Technik kostet mehr als das Modell.** 20 von 190 Auftraegen (10.5 %)
   gingen endgueltig verloren; im Snapshot fehlen 114 von 209 Records ohne
   verwertbares Ergebnis.

## Die Fehlerquellen nach Hebel

| Rang | Ursache | Groesse | Wo belegt |
| ---: | --- | ---: | --- |
| 1 | Records nie aufgerufen | 56 von 209 = 228 FN-Zellen | `drei_leistungswerte.md`, `fehlerdiagnose.md` |
| 2 | Gateway-Fehler (0/429/503) | 34 von 209 | `drei_leistungswerte.md` |
| 3 | Antwort nicht parsebar | 15 von 209 | `drei_leistungswerte.md` |
| 4 | Wert im Text, falsches Feld/Arm/Zeitpunkt | 57 von 85 FP | `fehlerdiagnose.md` |
| 5 | Betrag richtig, Vorzeichen falsch | 17 von 85 FP | `fehlerdiagnose.md` |
| 6 | Goldwert aus falscher Tabellenzeile | 11 von 85 FP | `zeilenverwechslung.md` |
| 7 | ausdrueckliche Abstention | 9 von 209 | `drei_leistungswerte.md` |
| 8 | Zahl in Rohantwort, nicht als Zelle uebernommen | 1 FN-Zelle | `fehlerdiagnose.md` |

Die Raenge 1-3 sind Abdeckung, 4-6 sind Verortung, 7-8 sind Randfaelle.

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

`v8_paarvergleich.md`, 79 Records mit Antwort in beiden Armen, 310 Goldzellen:

| Arm | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v7 | 290 | 54 | 20 | 0.843 | 0.9355 | 0.8869 |
| v8 | 288 | 54 | 22 | 0.8421 | 0.929 | 0.8834 |

Der Unterschied zu 0.552 im Snapshot ist fast vollstaendig Selektionseffekt
der Ausfaelle, nicht Modellqualitaet. **Grenze:** der paarweise Kern ist keine
Zufallsstichprobe; ausgefallen sind lange oder langsame Dokumente, die
vermutlich schwerer sind.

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

FP-Klassen im paarweisen Kern, in **beiden** Armen identisch:

| Klasse | v7 | v8 |
| --- | ---: | ---: |
| `wert_im_text` (falsches Feld, Arm oder Zeitpunkt) | 31 | 31 |
| `vorzeichen_abweichend` | 15 | 15 |
| `falsche_zeile` | 8 | 8 |

- Die Zahl steht in 31 von 54 Faellen im Dokument — es wird nicht halluziniert,
  sondern falsch zugeordnet.
- Die Vorzeichenfehler sind Betragstreffer: der Betrag steht im Text, das
  Vorzeichen nicht. 15 Zellen, unveraendert durch v8.
- Die Zeilenverwechslungen liegen fast vollstaendig in einer Studie
  (9 von 11 im Snapshot, NCT00811395): mehrere Tabellen tragen denselben Wert
  in verschiedenen Zeilen, und der Zeitpunkt trennt sie nicht
  (`zeilenverwechslung.md`).

## Befund 5 — das v8-Experiment: Hypothese widerlegt

Der 190er-Lauf hat je Record beide Arme mit identischem Dokument, Temperatur 0,
alternierender Reihenfolge und Retry-Journal gefahren; Unterschied ist nur ein
740-Zeichen-Block (Quellenzeile + Cell-Timepoint).

| Rechnung | Records | v7 F1 | v8 F1 | Delta | Gewinn / Regression |
| --- | ---: | ---: | ---: | ---: | --- |
| alle Records (`v8_auswertung.md`) | 95 | 0.8495 | 0.8209 | -0.0286 | 10 / 28 |
| paarweise (`v8_paarvergleich.md`) | 79 | 0.8869 | 0.8834 | -0.0035 | 0 / 2 |

Die 28 „Regressionen" der ersten Zeile sind **26 verlorene Auftraege plus 2
echte**. Der scheinbare Gewinn von 10 Zellen stammt aus Records, in denen v7
ausgefallen ist. McNemar im paarweisen Kern: p = 0.5 bei 2 diskordanten
Paaren; Bootstrap-Intervall `[-0.0139, +0.0056]` schliesst die Null ein.

Fazit: **v8 ist nicht schlechter, aber wirkungslos.** Die beiden
hypothesennahen Fehlerarten (Vorzeichen, Zeile) bleiben exakt gleich. Wer den
Effekt trotzdem pruefen will, braucht mehr Power oder ein anderes Modell — nicht
eine dritte Variante desselben Prompts.

## Befund 6 — Technik und Ausfaelle

| Beobachtung | Wert |
| --- | ---: |
| Auftraege im 190er-Lauf | 190 |
| ok | 170 |
| endgueltig verloren | 20 (8 v7, 12 v8) |
| Records ohne Antwort in mindestens einem Arm | 16 von 95 |
| Records ohne Antwort in beiden Armen | 4 |

Fehlerbild in `journal.jsonl`, nachgezaehlt in `auftragsstatus.md`: **20 von 20
Ausfaellen endeten mit HTTP 200 ohne Inhalt**, 17 davon ohne jeden Timeout, und
der letzte Versuch kam in 0,11-0,16 s zurueck. Das ist keine abgebrochene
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
ueberlappen die der Kontrollpaare (26 116-45 344 gegen 31 460-38 030 Zeichen).

Fuer die Bewertung bleibt es bei derselben Buchung: ein verlorener Auftrag ist
`keine_zellen`, und eine Antwort mit Inhalt ohne lesbares JSON ist neu ein
eigener Zustand (`inhalt_unlesbar`), kein Erfolg.

## Befund 7 — Daten: strukturierte Tabellen fehlen fuer 7 Studien

`xml_verfuegbarkeit.md`: 18 von 25 Studien haben JATS-XML **mit** Tabellen,
7 nur PDF. Im v8-Arm sind 73 der 95 Records mit XML abgedeckt; ohne XML bleiben
PMC10752368, PMC12622771, PMC3543828, PMC3606881, PMC4300953, PMC8186294
(22 Records). Der NCBI-OA-Endpunkt antwortete von diesem Rechner fuer alle 25
IDs mit 404 — die Spalte ist uninformativ, kein Beleg gegen OA-Pakete.

Ob die JATS-Integration ueberhaupt greift, ist ungemessen: es ist noch nicht
gezaehlt, wie viele der 310 Goldzellen im paarweisen Kern tatsaechlich in
`<table-wrap>`-Tabellen stehen.

## Befund 8 — das Gold selbst ist nicht gegengeprueft

Die unabhaengige Zweitpruefung (38 Auditfaelle, 20 Kontrollfaelle) fehlt. Bis
sie vorliegt, ist jede Praezisionszahl eine Aussage gegen ein ungeprueftes
Gold; die 2 der 11 Zeilenfaelle, in denen das Ziel-Record das Feld gar nicht
im Gold hat, sind ein Hinweis darauf, dass ein Teil der FP Goldfragen sind.

## Reihenfolge fuer den naechsten Schritt

1. **Reliability zuerst** (Hebel 0.57 -> 0.80 = +0.18 End-to-End, ohne
   Modellaenderung): die 56 nie aufgerufenen Records verarbeiten und die
   Gateway-Ausfaelle wiederholen. Kostet Modellaufrufe, braucht Freigabe.
2. **Ausfaelle als Messgroesse fuehren**, nicht wegdefinieren: jeder Vergleich
   muss die paarweise Basis mitliefern, sonst misst er Datenverlust.
3. **`mean`/`SD`-Ueberproduktion** angehen (Precision 0.48 bei Recall 1.00) —
   das ist die einzige Stelle, an der der Agent nachweislich zu viel liefert.
4. **Gold-Adjudikation** abschliessen, bevor Verortungsregeln gebaut werden.
5. **JATS** erst zaehlen (Goldzellen in `<table-wrap>`), dann entscheiden.

Nicht empfohlen: eine weitere Promptvariante gegen die Vorzeichen- und
Zeilenfehler. Zwei Arme mit 95 Records und 310 Zellen haben einen Effekt dieser
Groesse nicht sichtbar gemacht; ein dritter Arm derselben Bauart wird es auch
nicht.
