# Folgeauftrag: hierarchische Gruppenspalten (S004)

Stand 2026-11-29. Kein Modellaufruf, kein Goldwert in der Zuordnungslogik.

## Phase 1 — Diagnose der realen Koordinaten

Quelle: `scripts/phase3_s004_spalten_diagnose.py`, Ausgabe
`daten/phase3_s004_spalten.json`. x-Positionen in Zeichen des Layouttexts.

**Table 1 (Seite 5)** — klare Hierarchie:

| Ebene | Zellen (x-Intervall) |
|---|---|
| Gruppe | `Study 1 [65-72]`, `Study 2 [88-95]`, `Study 3 [111-118]` |
| Messung | `M (SD) or n (%) [60-75]`, `[84-99]`, `[107-122]` |
| Daten | `Age  38.43 (12.95) [62-75]`, `[85-98]`, `[109-121]` |

Deckung: Gruppe liegt vollständig innerhalb der Messspalte. Eindeutig.

**Table 2 (Seite 7) und Table 3 (Seite 11)** — Hierarchie unvollständig:

| Ebene | Zellen (x-Intervall) |
|---|---|
| 1 | `Message Source [71-85]`, `Message Label [149-162]`, `Message Source x [187-203]` |
| 2 | `2 [107-108]`, `2 [179-180]`, `Message Label [190-203]`, `2 [213-214]` |
| 3 | `Human [43-48]`, `AI [64-66]`, `F [83-84]`, `Partial eta [95-104]`, dann erneut `Human [115-120]`, `AI [136-138]`, ... |
| 4–6 | `Study 12 [103-111]`, `Study 22 [103-111]`, `Study 32 [103-111]` (Superscript-Reste) |
| Daten | Paare bei `[40-51]`, `[59-70]`, `[112-123]`, `[131-142]` |

Befund: `Human` und `AI` erscheinen **zweimal** (zwei Studienbloecke), die
eigentliche Messspaltenzeile (`M (SD) ... F (1,290) ...`) faellt durch das
Ziffernkriterium, und die Zeilen `Study 12/22/32` sind keine Study-Ebene,
sondern Superscript-Reste. Die Study-Zuordnung steht im Layouttext nicht in
einer Zeile ueber den Spalten.

## Phase 2 — Modell

`hierarchie()` in `research_agent/research/table_msd.py`:

1. **Messebene geometrisch waehlen**: die Kopfzeile, deren Zellen die
   Intervalle der gefundenen M(SD)-Paare am besten abdecken — nicht die
   letzte Kopfzeile (die war bei S004 ein Superscript-Fragment).
2. **Gruppenlabels** aus allen uebrigen Kopfzeilen uebernehmen, wenn das
   Label **innerhalb** der Messspalte liegt oder sie zur Haelfte deckt.
3. **Eindeutigkeit**: kommt ein Gruppenlabel in derselben Tabelle mehrfach
   vor, bleibt `arm` leer; `gruppe_raw` haelt das erkannte Label fest.
4. **Superscript-Schutz**: `[A-Za-z]\d` im Label disqualifiziert es
   (`Study 12`), `Study 1` mit Leerzeichen bleibt gueltig.

Jede Zelle traegt: `gruppe_raw`, `gruppe_spanne`, `spalte_spanne`, `regel`
(„label liegt innerhalb der messspalte" / „ueberlappung N % der messspalte"),
`eindeutig`, dazu den Zitatbeleg des Zahlenpaars.

## Phase 4 — Evaluation

| Kennzahl | vorher | nachher |
|---|---:|---:|
| M(SD)-Paare S004 | 179 | 179 |
| davon mit Quellenbeleg | 179 | 179 |
| korrekt zugeordnete Gruppe | 0 | **3** (Study 1/2/3, Table 1) |
| nicht zuordenbar | 179 | 176 |
| falsch zugeordnet | 0 | **0** |
| Laufzeit (6 PDFs) | ~2 s | ~2 s |

Die 176 offenen Zellen sind nicht beliebig: 162 tragen ein erkanntes, aber
mehrdeutiges Label (`Human` 88, `AI` 74), 14 gar keins. Zwischenstaende mit
17 „Armen" aus Fragmenten (`Study 22 / Study 32`) wurden verworfen, nicht
behalten.

## Grenze (Abbruchkriterium, teilweise erreicht)

Fuer Table 2/3 erlauben die Koordinaten **keine** eindeutige Gruppenzuordnung:
Die Study-Ebene steht nicht ueber den Spalten, und `Human`/`AI` sind ohne sie
mehrdeutig. Nach der Regel „falsche Zuordnung wiegt schwerer als keine" bleibt
der Arm dort leer. Die diagnostischen Daten liegen in
`daten/phase3_s004_spalten.json`.

S001 bleibt 0 Arme: dort ist die Messebene nicht die Zeile mit den
Armnamen, und die Kombi-Labels (`Human M (SD)`) werden von der
Trennregel noch nicht durchgehend erfasst. Offen, nicht geloest.
