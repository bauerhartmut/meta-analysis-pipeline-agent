# Phase 19: Struktur vor Werten — Bericht

Präregistrierung: `0a46dda4f5d2516804b5b2159a59381d0fc2016128f7449f99c4c87fdd9afff4`,
eigener Commit vor dem ersten Aufruf.

## Vorprüfung — bestanden

| Prüfung | Ergebnis |
|---|---|
| richtige Seite je Effekt (Caption im PDF-Textlayer) | 5/5 |
| Goldzahl im Prompt | keine |
| `calculation_method`, `hedges_g`, `gold` im Prompt | nicht enthalten |
| Stufe A nennt alle vier Strukturen | ja |
| Stufe B nennt nur die gewählte Struktur | ja |

Kein Gold im Kontext, auch nicht in Stufe B: Dort steht nur die eigene
Antwort aus Stufe A.

## Ergebnis je Effekt

| Effekt | Struktur | Gold | Tabelle | Zeile/Spalte | Werttreue |
|---|---|---|---|---:|---:|
| S001/R001 | `mean_sd` | `mean_sd` | Table 1, Overall | korrekt | 4/4 |
| S002/R001 | `md_se` | `md_se` | **A.10** statt A.11 | falsche Tabelle, falsche Spalte | 0/2 |
| S002/R002 | `md_se` | `md_se` | **A.10** statt A.11 | falsche Tabelle, falsche Spalte | 0/2 |
| S004/R001 | `f` | `mean_sd` | Table 2 | falsche Zeile | UNSCORABLE |
| S004/R002 | `f` | `mean_sd` | Table 2 | falsche Zeile | UNSCORABLE |

## Kennzahlen

| Diagnose | Wert |
|---|---|
| Strukturidentifikation | **3/5** (Phase 18: 2/5) |
| Quellenlokalisierung (Tabelle **und** Zeile **und** Spalte vorhanden) | **13/13** — Formatkonformität |
| Tabelle tatsächlich richtig | 9/13 |
| Zeile richtig | **6/13** |
| Werttreue (nur `berichtet`, prüfbar; **Spalte aus der Feldbedeutung, Einheit geprüft**) | **4/8 = 50 %** (3 UNSCORABLE) |
| Gründe der Wertfehler | 4 × falsche Tabelle |
| Herkunft | `berichtet` 11, `abgeleitet` 2 |
| Phase-16-Scorer, Ebene A | TP 1 / FP 9 / UNSCORABLE 1 |
| Stufe-B-Prompt nachträglich verifiziert | ja (Hash reproduziert, keine Goldzahl) |
| Tokens | 26.421 |

**Die 13/13 sind kein Lokalisierungserfolg.** Gezählt wurde, ob die drei
Felder *vorhanden* sind — der Prompt verlangt sie. Die tatsächliche Trefferquote
liegt bei 9/13 für die Tabelle und 6/13 für die Zeile. Kriterium 3 ist damit
formal erfüllt, aber aussagelos; das ist im Urteil so vermerkt.

## Urteil: Phase 19 nicht bestanden

| # | Kriterium | Ergebnis |
|---|---|---|
| 1 | Strukturidentifikation ≥ 4/5 | **verletzt** — 3/5 |
| 2 | kein `abgeleitet` als Extraktion | eingehalten — beide abgeleiteten Werte sind als solche deklariert |
| 3 | Lokalisierung ≥ 80 % | **erfüllt, aber aussagelos** — 13/13 Präsenz, 9/13 Tabellen korrekt |
| 4 | Werttreue ≥ 80 % | **verletzt** — 4/8 = 50 % |
| 5 | Validator ohne Fehler außer S001-Einheit | **verletzt** — vier Effekte mit fehlender Einheit |

Drei von fünf Kriterien verletzt, eines nur formal erfüllt.

## Was die zwei Stufen geleistet haben

**1. S001 ist gelöst.** Genau der Effekt, an dem der Textlauf scheiterte: Das
Modell nennt `mean_sd`, die Tabelle, die Zeile `Overall` und als Beleg
„Claude M (SD), Human M (SD)". Alle vier Werte exakt, Einheit `%`, Spalte
korrekt. Die Trennung von Struktur und Werten hat hier gegriffen.

**2. S004 bleibt strukturell falsch.** Table 2 heißt „two-way ANOVA models";
das Modell liest die F-Spalte (13,42; df 1,343) und erklärt `f`. Die Tabelle
enthält aber auch Gruppenmittel und SD je Arm — daraus rechnet die Referenz
`mean_sd`. Die ANOVA-Überschrift schlägt den Tabelleninhalt.

**3. S002 wählt die falsche Tabelle und den falschen Kontrast.** A.10 statt
A.11, Spalte „Chatbot vs. Placebo" statt des Human-Kontrasts, Zeile
`outcome_var` statt `Scale DVs`. Die Lokalisierungsangaben sind präzise —
und präzise falsch: Tabelle 9/13, Zeile 6/13. Genau deshalb ist die
13/13-Präsenz kein Erfolg; sie misst nur, dass der Prompt eingehalten wurde.

**3a. S004 ordnet zusätzlich die falsche Zeile zu.** Das Modell meldet
`F = 13,42` für die Zeile `Transportation`. Im Zell-Snapshot hat
`Transportation` aber F = 0,08 (`soll_zellen.json`, S004_T2). Der Textlayer
führt 13,42 in der Zeile `Counterarguing` (`S004.txt:357`), wo der Snapshot
wiederum 15,57 nennt — die Spalten des Textlayers sind dort verschoben. Der
Wert lässt sich also keiner der beiden Zeilen sicher zuordnen; feststeht
nur, dass er nicht zur genannten Zeile gehört.

**4. Beide Reports liefern identische Werte.** R001 und R002 bekommen
dieselben Zahlen (0,125 / 0,016) und dieselbe Tabelle. Das Modell trennt die
beiden Report-Einheiten nicht — derselbe Befund wie in Phase 18.

**5. Die Herkunftsdeklaration funktioniert.** Die zwei `n`-Felder sind als
`abgeleitet` markiert, mit Wert 695 — das ist die **df**, nicht die
Fallzahl. Das Modell rechnet und sagt es. Damit ist der Wert nicht als
Extraktion gewertet, und der Fehler ist sichtbar statt still.

## Zwei Messgrenzen, die ich offenlegen muss

**S004 ist nicht bewertbar statt falsch.** Der Zell-Snapshot von Table 2
(`soll_zellen.json`, Phase 9) enthält fünf Zeilen — die Goldzeile
**Policy Support** mit `4.17 (0.62)` / `4.21 (0.51)` ist nicht darunter. Die
drei S004-Werte sind deshalb `UNSCORABLE`, nicht Fehler. Die Zeile selbst ist
allerdings nachweislich falsch (`Transportation` statt `Policy Support`).

**Der Phase-16-Scorer ist einheitenblind.** Er zählt die vier korrekten
S001-Werte als FP, weil das Gold `M_treatment = 0,6752` als Anteil führt, das
Paper aber 67,52 % druckt. Das ist der Gold-Einheitenfehler aus Phase 12/13.
Die Ebene-A-Zahlen (TP 1, FP 9) sind deshalb **keine** Lesegenauigkeit,
sondern der alte Einheitenkonflikt.

**Stufe A lieferte für S004 neun Zeilen** — eine je Tabellenzeile, alle mit
`struktur: f`. Das Harness nimmt die erste; die Wahl ist hier kein Artefakt,
weil alle neun dieselbe Struktur nennen.

## Einschränkung der Aussage

Fünf Effekte, ein Durchgang, ein Modell. Der Anstieg 2/5 → 3/5 ist eine
diagnostische Beobachtung, kein Nachweis einer allgemeinen Verbesserung.
Werttreue ist zusätzlich dadurch gedrückt, dass zwei Effekte die falsche
Tabelle lasen — die Metrik misst also Tabellenauswahl und Lesegenauigkeit
zusammen.

## Grenzen

* Kein Streuungsmaß (Temperatur 0, ein Durchgang).
* S006 ohne Dokument, S003/S005/S007 nicht Teil dieser Stichprobe.
* Die Werttreue-Prüfung vergleicht gegen den Textlayer von Phase 9; weicht
  das PDF-Bild davon ab, wäre das ein unentdeckter Confounder.
* Phase-16-Scorer und Phase-17-Validator sind unverändert übernommen.

## Konsequenz

Die Strukturfrage ist mit Vision **teilweise** lösbar: eindeutige Tabellen
werden richtig gelesen, Tabellen mit konkurrierenden Statistikspalten nicht.
Der nächste Schritt ist keine neue Struktur und keine Toleranzänderung,
sondern eine präregistrierte Regel für die Tabellenauswahl: erst den
Kontrast und die Zielgröße festlegen, dann die Tabelle wählen — und bei
vorhandenen Gruppenmitteln plus SD je Arm `mean_sd` Vorrang geben vor
F-Spalten derselben Tabelle.
