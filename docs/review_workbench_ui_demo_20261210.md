# Review-Workbench: Live-Demo Dexmedetomidin gegen Placebo (POD)

Datum: 2026-12-10 · Lauf-Verzeichnis `data/meta_nachbau/ui_demo_20261210/`
Lokale Oberflaeche: `http://127.0.0.1:8765/`

## Frage und Suche

**Forschungsfrage:** Wirksamkeit von Dexmedetomidin gegen Placebo zur Praevention von postoperativem Delirium (POD) bei aelteren chirurgischen Patientinnen und Patienten - randomisierte kontrollierte Studien

PICO: Population *Older adults undergoing surgery* · Intervention *Dexmedetomidine* · Vergleich *Placebo* · Outcome *Postoperative delirium (POD) after surgery*

Zweistufige Suche bei Europe PMC (Relevanzsortierung):

1. `TITLE_ABS:(dexmedetomidine OR precedex) AND TITLE_ABS:("postoperative delirium" OR "delirium after surgery" OR "post-operative delirium")` - 50 Treffer
2. `TITLE_ABS:(dexmedetomidine OR precedex) AND TITLE_ABS:("postoperative delirium" OR "delirium after surgery" OR "post-operative delirium") AND (TITLE_ABS:placebo OR TITLE_ABS:"controlled trial" OR TITLE_ABS:randomised OR TITLE_ABS:randomized) AND OPEN_ACCESS:Y AND HAS_FT:Y` - 50 Treffer, Schnittmenge 18

## Ergebnis des Laufs

`modus = hybrid`, `status = awaiting_human_review`, 5 Zeilen freigegeben,
3 Vorschlaege offen, 40 Abstinenzen.

Gepoolter Effekt (k = 5): g = -0,023 (95 %-KI -0,673 bis 0,627; HKSJ),
ln(OR) = -0,0425 (95 %-KI -1,2266 bis 1,1416), OR = 0,958,
I² = 78,9 %, tau² = 0,2268, Q = 18,915 (df = 4).
Die Vorschau liegt unter `/api/preview` (auch `/api/preview.md` und
`/api/preview.html`).

## Freigegebene Zeilen (mit gedrucktem Beleg)

| Studie | Titel | E1/n1 | E2/n2 | Beleg (Anfang) | Status |
|---|---|---|---|---|---|
| PMC13641108 | PMC13641108 | 7/47 | 17/49 | `There was less delirium during the initial 5 postoperative days in patients assigned to de` | freigegeben (human_edited) |
| PMC13450604 | PMC13450604 | 32/410 | 17/425 | `\| Delirium \|  \| 32(7.8%) \| 17(4.0%) \| 0.021 \|` | freigegeben (human_edited) |
| PMC13496124 | PMC13496124 | 12/116 | 24/116 | `According to the ITT analysis, the dexmedetomidine group had a lower incidence of POD than` | freigegeben (human_edited) |
| PMC13439613 | PMC13439613 | 1/100 | 1/100 | `\| Postoperative delirium (n, %) \| 1 (1.0%) \| 1 (1.0%) \| RR 1.00 \| 1.000 \|` | freigegeben (human_edited) |
| PMC12574253 | PMC12574253 | 20/74 | 10/77 | `\| Incidence of POD [n (%)] \| 20 (27%) \| 10 (13%) \| 0.045* \|` | freigegeben (human_edited) |

## Offene Vorschlaege (Pruefung noetig)

| Studie | E1/n1 | E2/n2 | Herleitung |
|---|---|---|---|
| PMC12922267 | 83/92 | 72/91 | n = round(E / p%): 83 / 90.20% = 92 (Rueckprobe 90.22%), 72 / 79.10% = 91 (Rueckprobe 79.12%); Spalte 1 als In |
| PMC12495960 | 19/92 | 46/92 | n = round(E / p%): 19 / 20.70% = 92 (Rueckprobe 20.65%), 46 / 50.00% = 92 (Rueckprobe 50.00%); Spalte 1 als In |
| PMC13777149 | 7/60 | 9/61 | n = round(E / p%): 7 / 11.70% = 60 (Rueckprobe 11.67%), 9 / 14.80% = 61 (Rueckprobe 14.75%); Spalte 1 als Inte |

## Was der Lauf nicht getan hat

Die Doppellektuere mit Modell wurde nicht gefahren: `pass2` ist leer und in
der Karte so beschriftet. Alles andere ist die deterministische Stufe des
Hybrid-Laufs: Tabellenzeile, Armnamen, Prozentprobe, Span-Pruefung,
Prozent-Rueckrechnung, Vorschau.

## Reproduktion

```
.venv/bin/python scripts/baue_ui_demo_20261210.py          # Suche, Volltexte, Lesung
.venv/bin/python -m research_agent.meta.review_ui data/meta_nachbau/ui_demo_20261210 --port 8765
.venv/bin/python scripts/demo_vorschlaege_annehmen.py      # fuenf Vorschlaege annehmen
```
