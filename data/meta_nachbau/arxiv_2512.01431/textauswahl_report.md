# Phase 2B: Ergebnispriorisierte Textauswahl (nur S001)

Auftrag: die Textauswahl der Effekt-Extraktion so reparieren, dass
relevante Ergebniswerte zuverlaessig im Modellprompt stehen. NUR die
Auswahl wurde geaendert - Extraktionsschema, Prompt-Wortlaut, Modell,
Konversionslogik und Goldstandard sind unveraendert. Kein Sieben-
Studien-Lauf.

## 1. Ursache: zwei getrennte Defekte, beide gemessen

Die Kette ist `pdftotext -layout` -> Normalisierung -> `split_sections`
-> `augment_document_text` -> `EffectExtractor._messages` -> `select_text`.
Die Diagnose (`daten/textauswahl_diagnose.json`, Nachbau der Auswahl
identisch mit `select_text`: True) zeigt:

**a) Der Abschnitt `results` existiert im Abschnittsmodell nicht.** Der
Volltext hat 135120 Zeichen; die Abschnittserkennung findet 13 Abschnitte,
aber keinen mit dem Schluessel `results`. Bei diesem Zweispalten-PDF
klebt der Titel mitten in einer Zeile ("3. Results 3.1. Preregistered
Main Analyses"), und die Erkennung verlangt eine eigene Titelzeile. Der
Ergebnistext wird deshalb mit der Prioritaet des Blocks bewertet, der ihn
verschluckt hat:

| Abschnitt | Bereich | Laenge | Prioritaet |
|---|---|---:|---:|
| `front_matter` | 0..3779 | 3779 | 0.5 |
| `abstract` | 3779..20313 | 16534 | 3.0 |
| `(sd)` | 20313..47768 | 27455 | 0.5 |
| `m m m` | 47768..49717 | 1949 | 0.5 |
| `discussion` | 49717..58823 | 9106 | 2.0 |
| `conclusion` | 58823..66237 | 7414 | 1.8 |
| `conclusion` | 66237..67181 | 944 | 1.8 |
| `acknowledgements` | 67181..68989 | 1808 | 0.1 |
| `acknowledgements` | 68989..69081 | 92 | 0.1 |
| `references` | 69081..118078 | 48997 | 0.0 |
| `(rq2)` | 118078..118298 | 220 | 0.5 |
| `(rq4)` | 118298..118372 | 74 | 0.5 |
| `(rq5)` | 118372..135120 | 16748 | 0.5 |

**b) Der Score zaehlt Stoppwoerter, nicht Ergebnisse.** Der Absatz mit der
Fundstelle liegt bei 18547..20210 (1663 Zeichen, Abschnitt `abstract`). Er nennt die
Zahlen (`67.52`, `SD = 20.21`, `t(695) = 5.06`). Er kommt auf **39.00 Punkte**
bei 18 Treffern und wurde **nicht gewaehlt**. Der bestbewertete gewaehlte Absatz kommt
auf **101.00** bei **49** Treffern.

Die Treffer sind dabei fast alle Stoppwoerter: der Themenstring enthaelt
"the", "of", "with" und "human", und `_terms` filtert nur auf
Mindestlaenge. Ein Absatz, der "the ... of the ... with the" wiederholt,
sammelt Treffer, ohne ein einziges Ergebnis zu nennen.

Das Budget war nach 23986 Zeichen (99.9 %) erschoepft, bevor die Fundstelle
an die Reihe kam. Das Fenster war also nicht zu klein - es war falsch
gefuellt:

| Rang | Absatz ab | Laenge | Punkte | Treffer | gewaehlt |
|---:|---:|---:|---:|---:|---|
| 1 | 3780 | 3521 | 101.00 | 49 | ja |
| 2 | 9416 | 3863 | 101.00 | 49 | ja |
| 3 | 42941 | 4117 | 98.50 | 49 | ja |
| 4 | 53108 | 3587 | 98.00 | 48 | ja |
| 5 | 118372 | 2973 | 80.50 | 40 | ja |
| 6 | 38486 | 4328 | 76.50 | 38 | ja |
| 7 | 49718 | 3263 | 76.00 | 37 | ja |
| 8 | 34645 | 3714 | 64.50 | 32 | nein |

Der Zielabsatz taucht in dieser Rangliste nicht auf: er liegt mit
39.00 Punkten unter dem schwaechsten noch gewaehlten Kandidaten (Rang 7).

**c) Die Tabellenbloecke waren unerreichbar.** `augment_document_text`
haengt 5 erkannte Tabellenbloecke (4693 Zeichen) HINTER den Volltext an.
Die Abschnittskarte endet bei Zeichen 135120, also liegt der angehaengte Teil
ausserhalb jedes Abschnitts und wurde nie bewertet. Im alten Prompt:
**kein** Tabellenblock. Damit war der gesamte Tabellenpfad wirkungslos.

Fundstellen im Volltext und ihre Anwesenheit im Prompt:

| Wert | Vorkommen | erste Stelle | alter Prompt | neuer Prompt |
|---|---:|---:|---|---|
| `67.52` | 5 | 19429 | **nein** | **ja** |
| `59.91` | 5 | 19508 | **nein** | **ja** |
| `7.61` | 4 | 19534 | **nein** | **ja** |
| `695` | 2 | 19583 | **nein** | **ja** |

## 2. Codeaenderung

`research_agent/research/fulltext.py`: neue Funktion
`select_text_for_effects()` (plus Helfer `_prompt_windows`,
`_RESULT_MARKER_RE`, `_SELECT_STOPWORDS`). Sie unterscheidet sich in vier
Punkten von `select_text`:

1. Themen-Treffer ignorieren Stoppwoerter - ein langer Prosa-Absatz
   ueberholt einen kurzen numerischen nicht mehr.
2. Ein Absatz mit berichteter Schaetzung (KI, p, t/F, M/SD, OR/HR,
   Effektgroesse) wird als Ergebnis behandelt, unabhaengig davon, wie sein
   Abschnitt heisst - die Abschnittskarte liefert bei Zweispaltern kein
   `results`.
3. Text hinter dem Ende der Abschnittskarte (die angehaengten
   Tabellenbloecke) wird als Ergebnis bewertet statt verworfen.
4. Ein Block, der nicht mehr passt, beendet die Fuellung nicht mehr;
   uebergrosse Absaetze werden an Satzgrenzen in Fenster von
   1800 Zeichen geteilt, damit kein Wert am Budgetrand zerschnitten wird.

`research_agent/meta/extraction.py`: `EffectExtractor._messages` ruft
`select_text_for_effects` statt `select_text`. Budget (24000), Prompt-Wortlaut
und Feldschema sind unveraendert. `select_text` selbst bleibt
unangetastet - die Fakten-Extraktion arbeitet weiter damit. Die Datei ist
gitignored (IP-Schutz); die Aenderung ist als Patch-Eintrag
`research_agent/patches/extraction_textauswahl_20261129.md` dokumentiert
und ueber `scripts/pruefe_report_patch.py` pruefbar.

Vier neue Tests in `research_agent/tests/test_fulltext.py`
(`TestSelectTextForEffects`): numerischer Absatz ohne Themenwoerter,
erreichbare angehaengte Tabellenbloecke, Budgetgrenze, Kurztext.

## 3. Vorher/Nachher (A/B, gleicher Prompt und Modell)

Ein Modellaufruf je Arm, Temperatur 0.2, `max_tokens` 4096, Modell
`gwdg/qwen3.5-397b-a17b`, Budget 24000 Zeichen.

| Kennzahl | alt (`select_text`) | neu (`select_text_for_effects`) |
|---|---:|---:|
| Prompt-Zeichen | 23998 | 23449 |
| Goldwerte im Prompt | 0/8 | 8/8 |
| extrahierte Zeilen | 0 | 15 |
| Zitate im uebergebenen Prompt belegt | 0 | 15 |
| Zeilen plausibel (Gate) | 0 | 15 |
| in g konvertierbar | 0 | 4 |

Der alte Arm reproduziert damit den Produktionsbefund (0 Zeilen bei
24.000 Zeichen). Der neue Arm liest `7.61` mit KI `[4.66; 10.56]` und
`t(695) = 5.06` - genau Tabelle 1 der Primaerstudie - und belegt jedes
Zitat im tatsaechlich uebergebenen Text.

## 4. Extrahierte Rohwerte (neuer Arm)

| Outcome | Typ | Effekt | SE | KI | n | g | Zitat im Prompt |
|---|---|---:|---:|---|---:|---:|---|
| Compliance rate | mean_diff | 7.61 | 1.5051 | [4.66; 10.56] | 697 | 0.3826 | ja |
| Compliance rate | mean_diff | 10.31 | 2.2679 | [5.87; 14.76] | 696 | 0.3443 | ja |
| Compliance rate | mean_diff | 3.48 | 1.3572 | [0.82; 6.14] | 692 | 0.1947 | ja |
| Accuracy | mean_diff | 12.2 | - | - | 886 | - | ja |
| Accuracy | mean_diff | 7.8 | - | - | 886 | - | ja |
| Accuracy | mean_diff | -15.1 | - | - | 886 | - | ja |
| Accuracy | mean_diff | -7.8 | 2.6000 | - | 886 | -0.2014 | ja |
| Compliance rate | mean_diff | 3.21 | - | - | 704 | - | ja |
| Compliance rate | mean_diff | 2.14 | - | - | 689 | - | ja |
| Compliance rate | mean_diff | 6.5 | - | - | 691 | - | ja |
| Accuracy | mean_diff | 8.3 | - | - | 906 | - | ja |
| Accuracy | mean_diff | -17.5 | - | - | 908 | - | ja |
| Indirect effect on complianc | other | 1.53 | 0.5100 | [0.77; 2.77] | 697 | - | ja |
| Indirect effect on complianc | other | 1.41 | 0.5000 | [0.72; 2.69] | 697 | - | ja |
| Indirect effect on complianc | other | 0.96 | 0.4400 | - | - | - | ja |

## 5. Was das fuer S001 bedeutet

Der Goldwert des Datensatzes fuer S001 ist g = **0.0055** - das ist der
dokumentierte Einheitenfehler (`SD_control` 19.44 statt 0.1944). Der
korrigierte Wert aus dem Audit ist g = **0.3834**.
Die Pipeline liest aus dem Paper g = **0.3826** (Weg `MD/SE->t->d`), also 0.0008
neben dem korrigierten Wert (0.21 %).

Ein Abgleich gegen den Datensatz-Goldwert kann fuer S001 also nur
bestehen, wenn die Pipeline den Einheitenfehler mitschreibt. Dass sie
es nicht tut, ist das richtige Verhalten - und eine unabhaengige
Bestaetigung des Audit-Befunds. Der Goldwert bleibt unveraendert.

## 6. Verbleibende Fehler

1. **Armgroessen fehlen im Schema.** Die 7.61-Zeile nennt die
   Gesamtstichprobe n = 697 (konsistent zu `t(695)`, also df + 2); die
   Konversion setzt `n1 = n2 = n/2`. Die Primaerstudie berichtet
   354/354, also andere Armgroessen als die Gesamtsumme nahelegt. Das
   bleibt der naechste Schema-Fix (Phase 2) und wurde hier NICHT
   vorweggenommen.
2. **KI-Rundung.** Mit den berichteten Armgroessen 354/354 ergibt derselbe
   Weg (MD/KI -> t -> d, J-Korrektur) rechnerisch g = **0.3796**, also
   0.98 % unter dem M/SD-Wert **0.3834**. Ursache ist die auf zwei
   Nachkommastellen gerundete KI - kein Pipeline-Fehler, aber die
   1-%-Toleranz ist fuer diesen Weg knapp.
3. **8 von 15 Zeilen ohne Praezision** (kein SE, kein KI) und damit nicht
   poolbar - ueberwiegend Genauigkeitswerte ("Accuracy"), die der Text
   ohne Streuungsmass berichtet.
4. **Nur 4 von 15 Zeilen konvertierbar.** Die uebrigen sind berichtete
   Mittelwertdifferenzen ohne Praezision; sie bleiben als Zeile stehen
   und werden nicht geschaetzt.
5. **Kein Sieben-Studien-Lauf.** Auftragsgemaess wurde nur S001
   validiert; die Wirkung auf S002-S007 ist offen.

## 7. Reproduktion

```
.venv/bin/python.exe scripts/phase2b_2512_textauswahl_diagnose.py
.venv/bin/python.exe scripts/phase2b_2512_textauswahl_s001.py
.venv/bin/python.exe scripts/phase2b_2512_textauswahl_bericht.py
.venv/bin/python.exe -m pytest research_agent/tests/test_fulltext.py -q
```

Rohdaten: `daten/textauswahl_diagnose.json` (Auswahlspur, Abschnitte,
Fundstellen), `daten/pipeline_s001_textauswahl.json` (beide Arme mit
allen Zeilen und Zitatpruefung).

## 8. Commit

Codeaenderung und Messung: `72b83d4`

