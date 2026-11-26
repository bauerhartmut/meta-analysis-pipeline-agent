# Zeitpunktherkun im Yun-Datensatz (read-only)

Kein Modellaufruf, kein Schemaeingriff, keine Mappingregel, keine Änderung am
Goldstandard. Nur Diagnoseartefakte.

## 1. Die drei Ebenen

| Ebene | Feld | Befund |
| --- | --- | --- |
| **Quelldokument** | Tabellenköpfe, Gruppenlabels, Caption | vorhanden (Baseline, 1-month, 4-month, pre/post) |
| **Extraktionsrecord** | `timepoint.target` | **0 von 20**; im ganzen Datensatz nur 47 von 450, ausschließlich im Dev-Split |
| **Goldstandard** | — | **kein Feld**; `gold` hat nur `cells`, `label`, `spans` |

Belege:

- `records/yun.jsonl`: 450 Records, Feld `timepoint` bei 47. Beispiel
  `yun2024:1`: `{"target": "30 days", "evidence": "event rates (%) at 30 days; …",
  "annotated": "2026-11-15"}` — eine **manuelle Annotation**, kein Feld der
  Originaldaten.
- `annotate_timepoints.py`: „Annotiert den Zielmesszeitpunkt je Dev-Record
  (manuell, mit Beleg). Die Gold-Werte bleiben unberuehrt." Geschrieben wird nur
  in `records/yun_dev.jsonl` und `records/yun.jsonl`, also in den Dev-Split.
- `annotated_rct_dataset.json` (Quelldaten, 699 Records): Felder sind `id`,
  `pmcid`, `outcome`, `intervention`, `comparator`, `outcome_type`, die sechs
  Zahlenfelder, `notes`, vier `is_*`-Flags, drei Token-Zahlen, `split`.
  **Kein Zeitfeld, 0 von 699.**
- `yun2024:110` (einer der 20 Anker): kein `timepoint`-Eintrag. `gold.cells`
  enthält sechs Zellen, keinen Zeitpunkt.

## 2. Die 20 Anker

| Record | Arm | Tabelle | Zielzeitpunkt im Record | Gold | Zeitpunkte in der Tabelle | eindeutig |
| --- | --- | --- | --- | --- | --- | --- |
| yun2024:110 | comparator | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:110 | intervention | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:111 | comparator | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:111 | intervention | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:112 | comparator | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:112 | intervention | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:113 | comparator | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:113 | intervention | table2 | – | – | Baseline, 1-month, 4-month | nein |
| yun2024:114 | intervention | table5 | – | – | T1 (1 month), T2 (4 months) | nein |
| yun2024:115 | comparator | table5 | – | – | T1 (1 month), T2 (4 months) | nein |
| yun2024:115 | intervention | table5 | – | – | T1 (1 month), T2 (4 months) | nein |
| yun2024:202 | comparator | t002 | – | – | pre, post | nein |
| yun2024:202 | intervention | t002 | – | – | pre, post | nein |
| yun2024:203 | comparator | t001 | – | – | Baseline | nein |
| yun2024:203 | intervention | t002 | – | – | pre, post | nein |
| yun2024:205 | comparator | t002 | – | – | pre, post | nein |
| yun2024:205 | intervention | t002 | – | – | pre, post | nein |
| yun2024:206 | comparator | t002 | – | – | pre, post | nein |
| yun2024:207 | comparator | t002 | – | – | pre, post | nein |
| yun2024:207 | intervention | t002 | – | – | pre, post | nein |

Aufschlüsselung nach Zahl der Zeitlabels:

| Zeitlabels in der Tabelle | Anker | Bedeutung |
| --- | --- | --- |
| drei (Baseline, 1-month, 4-month) | 8 | mehrere Follow-ups |
| zwei (T1 = 1 month, T2 = 4 months) | 3 | mehrere Follow-ups |
| zwei (pre, post) | 8 | je ein Vor-/Nachwert, Ziel unbestimmt |
| eines (nur Baseline) | 1 | **kein** Behandlungszeitpunkt, Tabelle untauglich |

**Mehrere Follow-up-Zeitpunkte: 11 von 20** (table2 und table5). Bei den acht
pre/post-Ankern ist der Zielzeitpunkt ebenfalls nicht bestimmt, aber aus einem
anderen Grund: Es gibt nur einen Nachwert, und ob er der Zielwert ist, sagt der
Record nicht. **Eindeutig zuordenbar: 0 von 20.**

## 3. Der Zirkelschluss im Prompt

`v2_timepoint` verwendet das Ende der Intervention als Zielzeitpunkt — eine
Regel, die den Zeitpunkt aus der Studienbeschreibung ableitet, nicht aus dem
Record. `v6_target_fallback` setzt zusätzlich: „If a field is not reported at the
target time point, use the closest reported time point instead … and name the
time point you used". Der Zielzeitpunkt kommt laut Kommentar „aus dem Record" —
`run_extended_extraction.py` liest ihn aus `record["timepoint"]["target"]`.

Da die 20 Anker dieses Feld nicht haben, ist `target` leer. Der Prompt fällt
damit auf die Standardregel zurück, und die **Wahl des Zeitpunkts trifft das
Modell anhand der Tabelle** — genau der Zirkelschluss: Der Zeitpunkt wird aus
dem Zahlenwert abgeleitet, der zu ihm passen soll. Ein Beleg dafür ist
yun2024:110: Der Ankerprüfwert 0.13 steht unter 1-month, 4-month **und**
Baseline; ohne Zielzeitpunkt ist nicht entscheidbar, welcher gemeint ist.

## 4. Antwort auf die Ausgangsfrage

**Die Zeitdimension fehlt im Datensatz, nicht im Verfahren.**

- Ebene 1 (Quelldokument) trägt die Zeitpunkte.
- Ebene 2 (Record) trägt sie für diese 20 nicht; die 47 vorhandenen sind eine
  nachträgliche Dev-Annotation vom 15.11.2026, kein Bestandteil der Quelle.
- Ebene 3 (Gold) trägt sie überhaupt nicht — das Schema kennt kein Feld.

Eine deterministische Regel kann den Zeitpunkt deshalb nicht festlegen, ohne ihn
aus der Tabelle zu nehmen. **Ebene 4 ist mit den vorhandenen Daten nicht
schließbar.** Die 47 Dev-Annotationen zeigen, dass eine manuelle Annotation mit
Belegstelle funktioniert — aber sie existiert nur für Dev, nicht für die 450
Records dieses Laufs und nicht für die 20 Anker.

## 5. Was daraus folgt

1. Ein Namens-Mapping bleibt verfrüht: Es würde 16 Fälle an eine Zeitdimension
   binden, die im Datensatz nicht existiert.
2. Die einzige nicht-zirkuläre Lösung ist eine Annotation des Zielzeitpunkts je
   Record mit Belegstelle — wie in `annotate_timepoints.py` für Dev. Ohne sie
   darf das System keinen Zeitpunkt wählen.
3. Die korrekte Ausgabe ohne Annotation ist „nicht zuordenbar", nicht der
   nächstliegende Zeitpunkt. Für ein wissenschaftliches Extraktionssystem ist
   das der wertvollere Zustand.

## Grenzen

1. Die Zeitlabels werden über Kopfketten, Gruppenlabels, Zeilenlabels und
   Caption erkannt (Regex auf Zeitwörter); ein Label außerhalb dieser Stellen
   (etwa im Fließtext) wird nicht erfasst. „pre"/„post" in t002 steht in der
   Kopfkette, nicht in der Caption.
2. Die Tabelle je Anker ist die Modelltabelle aus Pilot B, nicht zwingend die
   Tabelle, aus der der Goldwert stammt.
3. Zwei Dokumente, 20 Anker.
4. `timepoint`-Annotationen der 47 Dev-Records wurden nicht inhaltlich geprüft,
   nur ihre Herkunft und Verteilung.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_13_zeitpunkte.py
```

Artefakt: `v22p_13_zeitpunkte.json`.
