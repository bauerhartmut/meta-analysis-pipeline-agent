# Diagnose: Studienblöcke in S004 Table 2/3

Stand 2026-11-29. Ausschließlich Diagnose, keine Änderung am Parser.
Quellen: `scripts/phase3_s004_bloecke.py`, `daten/phase3_s004_bloecke.json`.

## Phase 1 — Strukturelle Untersuchung

### Seite 7 (Table 2), Layoutzeilen mit Funktion

| Zeile | Text (gekürzt) | Funktion |
|---:|---|---|
| 2 | `Table 2` | Caption |
| 3 | `Results of the two-way ANOVA ...` | Prosa (Titel) |
| 4 | `Message Source ... Message Label ... Message Source ×` | Kopf, oberste Ebene |
| 5 | `2 ... 2 ... Message Label ... 2` | Kopf, Fußnotenreste |
| 6 | `Human AI F Partial η Human AI F Partial η F Partial η` | Kopf, Gruppen |
| 7 | `Study 12 ... 2` | **Blocktrenner + Fußnote** |
| 8 | `M (SD) M (SD) F (1,290) Partial η M (SD) M (SD)` | Kopf, Messspalten |
| 9–15 | Datenzeilen | Daten (Study 1) |
| 16 | `Study 22 ... 2` | **Blocktrenner + Fußnote** |
| 17 | `M (SD) ... F (1,343) ...` | Kopf, Messspalten |
| 18–29 | Datenzeilen | Daten (Study 2) |
| 31 | `Study 32 ... 2` | **Blocktrenner + Fußnote** |
| 32 | `M (SD) ... F (1,381) ...` | Kopf, Messspalten |
| 33–40 | Datenzeilen | Daten (Study 3) |
| 42 | `Note. * p < .05 ...` | Fußnote |

Seite 11 (Table 3) ist identisch aufgebaut (Zeilen 3–43, Leerzeile bei 2).

### Visitor-Sicht: die Study-Zeilen sind echte Zeilen

| Seite | Text | y | x | Größe |
|---|---|---:|---:|---:|
| 7 | `Study 1` | 482,9 | 362,6 | 1,00 |
| 7 | `2` | 474,4 | 372,8 | 1,00 |
| 7 | `Study 2` | 377,9 | — | 1,00 |
| 7 | `Study 3` | 203,9 | — | 1,00 |
| 11 | `Study 1` | 478,3 | — | 1,00 |
| 11 | `Study 2` | 373,3 | — | 1,00 |
| 11 | `Study 3` | 199,3 | — | 1,00 |

Wichtig: Die `2` steht **8,5 Punkte unter** `Study 1`, in eigener Zeile, zentriert
unter der Tabellenmitte — das ist die Fußnote zu η², kein Superscript. Die
Verschmelzung zu `Study 12` im Layouttext entsteht allein dadurch, dass pypdf
Textstücke ähnlicher y-Position in eine Zeile packt.

## Phase 2 — Evidenzprüfung je Blockgrenze

| Grenze | Textbeleg | Geometrie | Eindeutig? | Kategorie |
|---|---|---|---|---|
| vor Zeile 9 (Study 1) | `Study 1` als eigene Zeile | y = 482,9, über der Messspaltenzeile (470,9) | ja | **explizit** |
| vor Zeile 18 (Study 2) | `Study 2` | y = 377,9 | ja | **explizit** |
| vor Zeile 33 (Study 3) | `Study 3` | y = 203,9 | ja | **explizit** |

Gegenprobe: Die drei Blöcke sind je rund 105 Punkte hoch (482,9 → 377,9 →
203,9, letzterer mit größerem Abstand wegen der Attribution-Unterzeilen), die
F-Werte unterscheiden sich passend zur Stichprobe (`F (1,290)`, `F (1,343)`,
`F (1,381)`), und jede Study wiederholt denselben Messspaltenkopf. Die
Zuordnung ist damit nicht aus der Reihenfolge geraten, sondern dreifach
belegt: Text, y-Position, eigener Messspaltenkopf.

Keine der Grenzen ist eine bloße Vermutung. Es gibt keine horizontalen
Trennlinien und keine Leerzeilen als Trenner (Leerzeilen: Seite 7 keine,
Seite 11 nur Zeile 2) — die Struktur trägt allein über Text und y.

## Phase 3 — Implementierungsentscheidung

**Evidenz ausreichend: ja.** Implementiert wird die Study-Ebene als oberste
Hierarchie, `Human`/`AI` darunter, Messspalten darunter.

**Aber nicht über den Layouttext.** Dort ist `Study 1` mit der Fußnote zu
`Study 12` verschmolzen; eine Trennung über „erste Ziffer" würde bei einer
echten zwölften Studie falsch liegen. Der belastbare Weg ist die
**Visitor-Sicht**: Textstücke mit y-Koordinate, Zeilen über y gruppieren —
dieselbe Technik, die oben die Evidenz geliefert hat. Das ist ein neuer
Lesepfad in `table_msd.py` (`msd_zellen_aus_pdf` bekommt eine
Visitor-Variante), keine Schwellenänderung.

Damit ist die Regel für die Zukunft eindeutig:

- Blocktrenner = Zeile, deren gesamter Text `Study <n>` ist (nach
  y-Gruppierung, ohne Fußnotenzeile).
- Alle Datenzeilen bis zum nächsten Trenner erben die Study.
- Arm = `Study <n> / <Spaltenarm>`, nur wenn beide Teile eindeutig sind.
- Ohne Trenner in der Nähe: keine Study-Zuordnung, Zelle bleibt offen.

## Phase 4 — Evaluation (Plan, noch nicht gemessen)

Getrennt auszuweisen: 179 Paare (unverändert), 3 eindeutige Zuordnungen
(Table 1), neu eindeutig (erwartet: die 162 Human/AI-Zellen aus Table 2/3),
weiterhin mehrdeutig (erwartet: 14 ohne Label), falsch (Ziel: 0).
Präzision vor Quote: lieber 14 offen als eine falsche Zuordnung.

## Phase 5 — Generalisierung

S001 wird separat geprüft: Dort sind die Armlabels Kombi-Zellen
(`Human M (SD)`), die Study-Ebene fehlt. Die hierarchische Logik ist
dieselbe, aber S001 darf keine eigene Sonderregel bekommen; wenn die
Kombi-Trennung nicht allgemein greift, bleibt S001 offen.

## Abstention Quality

Neu zu führen, sobald die Study-Ebene steht: Anteil der Zellen ohne
Zuordnung, bei denen der Grund dokumentiert ist (`kein gruppenlabel`,
`mehrdeutig: Human 2x`, `fußnote`), und Anteil falscher Zuordnungen. Eine
hohe Quote mit falschen Zuordnungen ist schlechter als eine niedrige mit
dokumentierten Gründen.
