# V2.2-G: Strenger Explizit-Check für group_size-FN

Stand: 2026-11-26. Nur lesend, kein Modellaufruf. Skript `v22g_explizit.py`,
Rohdaten je Zelle `v22g_explizit.json`. Basis: 125 group_size-FN-Zellen
(`status = im_prompt_trotzdem_fn`) aus 68 Records, Goldwerte aus
`audit_truncation_zeilen.csv`, Texte aus `markdown_v2/<PMC>.md`.

## Regeln (wie umgesetzt)

- **A explizit_n:** Goldwert steht direkt nach `n =` / `N =` / `(n =` (Ziffernform).
- **B explizit_satz:** Goldwert (Ziffer oder englisches Zahlwort <= 100) im
  Abstand <= 40 Zeichen zu einem Teilnehmernomen oder zu
  randomized/randomised/enrolled/allocated/assigned/analysed/analyzed/included/
  recruited/studied.
- **C abgeleitet:** Goldwert nicht explizit, aber `v × k` ist eine im Text bei
  Teilnehmern genannte Gesamtzahl, **und** der Text nennt in der Nähe genau
  diese Gruppenzahl k (2–6). Ohne genannte Gruppenzahl keine C-Zuordnung.
- **D nur_zufallstreffer:** Goldwert kommt vor, aber ohne Teilnehmerbezug im
  40-Zeichen-Fenster und ohne C-Ableitung.
- **E nicht_gefunden:** Goldwert kommt im Text nicht vor.

Nomenliste (Basis): patients, participants, subjects, women, men, children,
infants, animals, goats, rats, mice, eyes, teeth.
**Erweiterungen (dokumentiert):** adults, volunteers, individuals, persons,
people, cases, dogs, rabbits, sheep, pigs, monkeys, piglets, lambs, foetuses,
fetuses, neonates. Verworfen wurden lesions, sites, implants, specimens, knees,
hips, units (zu unspezifisch, hätten Zahlen aus Messreihen als Teilnehmer
gezählt).

Zwei Prüfkorrekturen während der Umsetzung, beide dokumentiert:

1. Zahlwörter brauchen Buchstabengrenzen — sonst trifft `eight` in `weight`
   (erster Lauf: 208 als B klassifiziert, falsch).
2. C verlangt die im Text genannte Gruppenzahl — sonst entstehen Zufallsprodukte
   wie `8 × 8 = 64 patients` aus einer fremden MRI-Studie im Introduction oder
   `8 × 3 = 24 goats` aus „24 weeks".

## Ergebnis: Zellen je Klasse

| Klasse | gesamt | Anteil | Dev379 | disjunkt320 |
|---|---|---|---|---|
| A explizit_n | 49 | 39,2 % | 20 | 29 |
| B explizit_satz | 29 | 23,2 % | 24 | 5 |
| C abgeleitet | 37 | 29,6 % | 37 | 0 |
| D nur_zufallstreffer | 10 | 8,0 % | 7 | 3 |
| E nicht_gefunden | 0 | 0 % | 0 | 0 |
| Summe | 125 | 100 % | 88 | 37 |

Records je Klasse (Mehrfachzuordnung möglich, Summe > 68): A 30, B 18, C 21, D 10.
Dokumente je Klasse: A 14, B 10, C 2, D 5.

**A+B zusammen: 78 von 125 Zellen (62,4 %)** — der Goldwert steht also bei knapp
zwei Dritteln der group_size-FN explizit im Text (als `n =` oder im Satz bei
Teilnehmern). Weitere 37 Zellen (29,6 %) sind nur durch Teilen einer genannten
Gesamtzahl erreichbar; 10 Zellen (8,0 %) haben keinen Teilnehmerbezug.

## Dokumente je Klasse (Top 5)

| Klasse | Dokumente (Zellen) |
|---|---|
| A | PMC5498715 12, PMC5781260 8, PMC5086025 6, PMC3786549 4, PMC4493951 2 |
| B | PMC3136370 6, PMC4550271 6, PMC3309311 4, PMC5559992 3, PMC4357072 2 |
| C | PMC5459456 32, PMC3214395 5 |
| D | PMC3214395 5, PMC4987981 2, PMC4709985 1, PMC3580751 1, PMC4574984 1 |

C ist vollständig dokumentgetrieben: 32 der 37 Zellen stammen aus dem
Goat-Dokument PMC5459456 (16 Records × 2 Arme, je 8 = 32/4), 5 aus PMC3214395
(5 Records, je 30 = 90/3). Kein disjunkter Record ist C.

## Records je Dokument in Klasse A+B

46 Records in 22 Dokumenten. Top 5: PMC5086025 6, PMC5498715 6, PMC5781260 4,
PMC3136370 3, PMC4550271 3.

## Abschnitte je Klasse

| Klasse | Tabelle | Methoden | Abstract | Ergebnisse | Sonstige |
|---|---|---|---|---|---|
| A | 16 | 12 | 0 | 4 | 17 |
| B | 0 | 17 | 5 | 0 | 7 |
| C | 0 | 5 | 32 | 0 | 0 |
| D | 1 | 6 | 0 | 1 | 2 |

„Sonstige" sind Überschriften, die keiner der Kategorien zugeordnet wurden
(z. B. „Group characteristics", „DISCUSSION", „Acceptability").

## Beispiele je Klasse (Kontext gekürzt)

- **A** `yun2024:227` v=35, Abschnitt Methoden: „The intervention group (n=35)
  received four MI sessions …"; `yun2024:487` v=44, Tabelle: „| Estriol
  lactobacilli (n = 44) | Placebo (n = 44) | …"; `yun2024:63` v=19,
  Abschnitt DISCUSSION: „patients with disc protrusion in group A (n=19) …".
- **B** `yun2024:304` v=15: „subjects (20 females and 10 males, with 15 patients
  in each treatment …"; `yun2024:556` v=16: „… 12 in the soy group and 16 in the
  placebo group …"; `yun2024:525` v=15: „… pilot study on 15 people …".
- **C** `yun2024:208` v=8: „Thirty-two goats were randomly divided into four
  groups" (8 × 4 = 32, 4 Gruppen); `yun2024:268` v=30: „In a clinical trial,
  ninety patients … patients randomly were divided into three groups" (30 × 3 =
  90, 3 Gruppen).
- **D** `yun2024:137` v=89: „… and 89 % indicated …" (Prozentwert);
  `yun2024:268` v=60: „… target BIS (60 ± 2, 50 ± 2 and 40 ± 2) …" (BIS-Ziel);
  `yun2024:135` v=231: Tabellenzeile „Male (%) | 216 (66.3%) | 231 (70.9%)";
  `yun2024:662` v=37: Zitationsbereich „[35–37]".

## Kleine Goldwerte (Risikoabschätzung Phase 1b)

| Menge | Zellen | davon Goldwert <= 30 |
|---|---|---|
| alle 240 Im-Prompt-FN | 240 | **189 (78,8 %)** |
| davon group_size | 125 | 88 (70,4 %) |

## Nicht geprüft / Grenzen

- B ist eine Näherungsregel (40 Zeichen), keine semantische Prüfung: Treffer wie
  „Of 14 subjects; 5 (35.7%) obtained 32 mg" (`yun2024:325`) erfüllen die Regel,
  obwohl die 5 eine Untergruppe und nicht das Arm-n ist. Solche Fälle sind in
  `v22g_explizit.json` mit Kontext nachprüfbar.
- D markiert „kein Teilnehmerbezug im 40-Zeichen-Fenster"; bei 2 Zellen
  (`yun2024:83` v=1831, `yun2024:137` v=89) gibt es einen weiteren Satzbezug
  (Feld `satzbezug_weit`). Semantisch ist 1831 durchaus ein Satz-n, nur
  außerhalb des Fensters — das ist eine Grenze der Regel, keine Wertung.
- C erkennt nur Zahlwörter bis 999; eine ausgeschriebene Gesamtzahl wie „one
  thousand eight hundred thirty-one" würde nicht gefunden.
- C verlangt eine genannte Gruppenzahl 2–6; Ableitungen über andere Teiler
  (z. B. Halbierung zweier Perioden) werden nicht erkannt.
- Ob die Annotation bei C-Fällen (208: 8) bewusst die Teilung meint, ist nicht
  geprüft (Gold-Herkunft nicht gelesen).
- Abschnittszuordnung ist eine Heuristik über Markdown-Überschriften; nicht
  jeder Text hat saubere Überschriften („Sonstige").
- Nicht geprüft: ob die 10 D-Zellen im Gold überhaupt als Arm-n gemeint sind.
