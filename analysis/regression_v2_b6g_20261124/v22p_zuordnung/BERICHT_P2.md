# Bericht P2 — gold-unabhängige Evidenz- und Zeilenzuordnung

Datum: 26.11.2026 · Auftrag: `AUFTRAG.md` (P2) · Status: **abgeschlossen, Ergebnis
negativ für die Zielgröße "Record-Bindung"**

Kurzfassung: Der strukturelle Teil der Zuordnung funktioniert und ist messbar. Der
Engpass ist nicht mehr die Tabelle, sondern die **Namensauflösung**: Arme und
Outcomes heißen in Tabelle und Register unterschiedlich. Von 57.250 geprüften
Zahl-hypothesen bleiben nach allen Regeln **29 gebundene** (24 verschiedene Zellen,
11 von 148 Records) und **0 der 20 SE-Anker**. Kein Anker wird falsch gebunden —
aber auch keiner richtig.

## 1. Architektur (wie freigegeben)

```
xmlkandidaten/parser.py        Raster, Header-Ketten, Gruppenzeilen, Kopfabdeckung
zuordnung/orientation.py       Typ A (Arme in Spalten) / Typ B (Arme in Zeilen)
zuordnung/evidence_graph.py    Belege je Zelle, Zellrollen, Gruppenzeilen-Vererbung
zuordnung/arm_binding.py       Arm aus Kopf (A) oder Zeilenlabel (B)
zuordnung/outcome_binding.py   Outcome aus Label, Gruppenzeile, Kopf, Caption, Fußnote
zuordnung/timepoint_binding.py Zeitpunkt aus Label, Gruppenzeile, Kopf, Caption, Abschnitt
zuordnung/validator.py         Statuslogik + Entdopplung konkurrierender Evidenz
evaluation/gold_independent.py Kennzahlen ohne Referenzwerte
evaluation/scoring.py          Referenzabgleich (nur hier)
```

Statuswerte verbindlich: `bound`, `ambiguous`, `unbound`, `invalid`.

## 2. Regeln, die den Status bestimmen

1. **Keine Nachbarschaft.** Eine Zahl wird nur gebunden, wenn der Armname in *ihrem*
   Spaltenkopf (Typ A) oder in *ihrem* Zeilenlabel (Typ B) steht. „Steht neben dem
   Arm" zählt nicht.
2. **Zeilenidentität.** Bei Typ A muss die Zeile selbst etwas unterscheiden —
   Outcome oder Zeitpunkt im Label oder in einer Gruppenzeile. Steht das Outcome
   nur in Caption/Abschnitt, sind alle Zeilen gleich plausibel → `ambiguous`
   („Zeile nicht identifiziert").
3. **Kreuztabelle.** Nennen Kopf *und* Label Armnamen, gilt der Kopf; nennt die
   Zeile einen *anderen* Arm als die Spalte, ist die Zahl nicht eindeutig → `ambiguous`.
4. **Gruppenzeilen.** Eine Zeile mit nur einem Text (auch über colspans) ist eine
   Gruppenzeile; sie gilt für alle folgenden Datenzeilen bis zur nächsten
   Gruppenzeile. Fußnoten sind Einzelzellzeilen *nach* der letzten Datenzeile.
5. **Kennzahl** kommt aus Schreibweise (`12±6`, `12 (6)`, `12 (0,4; 1,2)`) **und**
   aus Kopf **oder Zeilenlabel** (`Mean`, `SD`, `SE`, `n`).
6. **Entdopplung.** Zwei Prüfungen nach der Bindung: (a) gleiche Signatur
   (Dokument, Tabelle, Arm, Outcome, Zeitpunkt, Kennzahl) mit mehreren Zahlen →
   `ambiguous`; (b) eine Zelle auf mehrere Outcomes oder Arme gebunden → `ambiguous`.
7. **Widerspruch.** `mean±SD` in einer Spalte, die ausdrücklich `n` ist → `invalid`.

## 3. Lauf

Eingabe: 148 Records aus 28 Dokumenten (Kontext aus O), 699 Records gesamt.
Ausgabe: `runs/v22p_02_zuordnung.jsonl` (57.250 Zeilen, gitignoriert).

| Größe | Wert |
| --- | --- |
| Dokumente mit maschinenlesbaren Zahlen | **21 von 28** |
| Zahl-hypothesen (Zahl × Record) | 57.250 |
| `bound` | **29** (0,05 %) |
| `ambiguous` | 511 (0,89 %) |
| `invalid` | 0 (vor der Korrektur: 1.782) |
| `unbound` | 56.710 (99,05 %) |
| verschiedene gebundene Zellen | 24 |
| Records mit mindestens einer Bindung | 11 von 148 |
| Tabellen mit mindestens einer Bindung | 7 |

Sieben der 28 Dokumente liefern keine Zahlen: ihre Tabellen sind reine Abbildungen
oder Prosa (u. a. PMC3214395, PMC1574360, PMC2363753). Das ist derselbe Befund wie
der 59-Abbildungstabellen-Block aus P1, jetzt auf Dokumentebene.

## 4. Kennzahlen in der geforderten Reihenfolge

**1. Fehlgriffquote.** Von den 29 gebundenen Hypothesen ist **keine** nachweislich
falsch, aber **keine** trifft einen der 20 SE-Anker (0/20). Die Ankerwerte sind
vollständig als Kandidaten vorhanden (20/20, wie in P1), sie werden nur nicht
gebunden. Strukturell falsche Bindungen werden durch die Entdopplung abgefangen:
0 Zellen mit mehreren Outcomes, 0 Signaturen mit konkurrierenden Werten. Der
einzige gemessene Zuordnungsfehler sitzt in den **Zellrollen**: von 120 Zellen mit
mehreren Zahlen tragen **74** zwei gleiche Rollen (z. B. beide `unbekannt`), nur 46
sind korrekt getrennt.

**2. Abdeckung.** 24 von 28.977 Kandidaten sind gebunden (0,08 % der Zahlen),
11 von 148 Records (7,4 %), 7 von 325 Tabellen (2,2 %).

**3. Mehrdeutigkeitsanteil.** 511 von 57.250 (0,89 %); von den *gewerteten*
Hypothesen (bound + ambiguous) sind 94,6 % mehrdeutig. Das ist kein Regelfehler,
sondern die ehrliche Antwort: wo die Struktur zwei plausible Lesarten zulässt,
wird nichts entschieden.

**4. F1.** Nicht berechenbar. Mit 0 Ankertreffern ist Precision 0 und Recall 0;
jede F1-Angabe wäre eine Division durch null.

## 5. Die vier Befunde

**B1 — Die Kennzahl war der erste Blocker, nicht das Outcome.** Im ersten Lauf
scheiterten 32.373 Hypothesen (59 %) an „Kennzahl nicht bestimmbar", weil die
Kennzahl nur aus dem Spaltenkopf gelesen wurde. Tabellen mit Zeilen `Mean` / `SD`
(Typ A aus der Aufgabenstellung) waren damit unlesbar. Nach Einbezug des
Zeilenlabels sank der Block auf 0; die verbleibenden Fälle sind echte Textreihen
wie `1.00 (0.99, 1.00)` ohne Kopfhinweis.

**B2 — Armnamen sind der eigentliche Engpass.** 49.667 von 57.250 Hypothesen
(86,8 %) haben keinen Arm; in 35.673 Fällen (62,3 %) steht in der ganzen Tabelle
kein Armname. Bei PMC4319071 heißt der Vergleichsarm im Register „Control" und in
der Tabelle „Control" (trifft), der Interventionsarm im Register „Individual
cognition and self-regulation processes intervention" und in der Tabelle „Plus"
(trifft nicht). Folge: 6.223 `comparator`- gegen 1.360 `intervention`-Bindungen —
eine Schieflage, die allein aus Namensgleichheit entsteht. Kein Regelwerk der Welt
löst das ohne Namensauflösung.

**B3 — Gruppenzeilen fehlten im Modell.** Tabellen wie PMC4319071 T2 gliedern in
`Baseline` / `1-month follow-up` / `4-month follow-up`; die Zeitsprünge stehen in
Zeilen, die über die ganze Breite gespannt sind. Ohne Vererbung kollabierten 10
verschiedene SE-Werte auf eine Signatur. Nach der Vererbung sind die Blöcke
getrennt (`follow_up` statt `offen`), dieselbe Zelle wird nicht mehr mehrfach
vergeben.

**B4 — Kreuztabellen Arm × Arm.** In PMC4319071 T2 stehen Arme im Kopf *und* in
der Zeile. Die frühere Regel „beides ⇒ unklar" blockierte die halbe Tabelle. Jetzt
gilt der Kopf; nur echte Kreuzungen (Zeile nennt anderen Arm als Spalte) werden
`ambiguous`.

## 6. Was nicht getan wurde

Kein Gold in `zuordnung/` oder `evaluation/gold_independent.py` (per Test
abgesichert), keine Modellaufrufe, keine Netzverbindung, keine neuen Formeln, keine
Änderung an V2.0 oder am Scorer, keine Bearbeitung der 59 Abbildungstabellen.
`v22o_b_berechenbarkeit.json` wurde nur in `v22p_02_scoring.py` gelesen.

## 7. Empfehlung für den nächsten Schritt (P3)

**Namensauflösung als eigenes, goldfreies Modul — vor jeder weiteren Regelarbeit.**

Begründung: Die Struktur ist gelöst (97,1 % Header-Ketten, 0 Parsing-Ausfälle,
Gruppenzeilen und Kreuztabellen jetzt modelliert). Was fehlt, ist die Abbildung
„Registerarm ↔ Tabellenarm" und „Registeroutcome ↔ Tabellenoutcome". Ohne sie
bleibt die Abdeckung bei 0,05 %, unabhängig davon, wie viele Strukturregeln wir
noch ergänzen — B2 zeigt, dass 86,8 % der Hypothesen daran scheitern, nicht an der
Geometrie.

Konkret für P3, weiterhin ohne Gold:

1. **Armkandidaten aus der Tabelle** sammeln (Kopfzellen Typ A, Labels Typ B,
   Gruppenzeilen), Häufigkeit je Dokument zählen.
2. **Registerarm normalisieren** (Generika entfernen: „intervention", „group",
   „condition"), dann Ähnlichkeit über Token-Überlappung *und* Positionsrolle
   (erster/letzter Arm) prüfen — Positionsrolle nur als Bestätigung, nie als
   alleinigen Beleg.
3. **Outcome-Synonyme** aus Tabellenkopf und Registertitel gegeneinander prüfen
   (Stammformen, Abkürzungen aus Fußnoten).
4. Messgröße für P3: **Anteil der Records, für die alle Arme einen Anker in der
   Tabelle haben** (heute: 11 von 148 Records haben überhaupt eine Bindung). Diese
   Zahl ist goldfrei messbar und direkt der Hebel für die Abdeckung.

Erst danach lohnt ein erneuter Ankerlauf; die 15 XML-Treffer bleiben bis dahin
unangetastet als Prüfmenge.
