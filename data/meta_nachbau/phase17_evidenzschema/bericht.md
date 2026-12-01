# Phase 17: Typisiertes Evidenzschema — Bericht

Kein Modellaufruf. Referenz v3 und die Phase-16-Metriken unverändert.

## Pflichtfelder je Effektstruktur

| Struktur | Pflichtfelder | Anzahl | Effekte |
|---|---|---:|---|
| `mean_sd` | M_treatment, SD_treatment, M_control, SD_control, n_treatment, n_control | 6 | S001, S004/R001, S004/R002, S005, S006/R002 |
| `md_se` | M_diff, SE_diff | 2 | S002/R001, S002/R002, S007/R001, S007/R002 |
| `or` | odds_ratio, CI_lower_or, CI_upper_or | 3 | S003/R001, S003/R002 |
| `f` | F_value, df | 2 | S006/R001 |

Die Mengen sind **disjunkt**. Deshalb gibt es in den Echtdaten kein
`not_applicable` auf Feldebene: Jedes Feld ist für seine Struktur entweder
Pflicht oder gar nicht Teil des Schemas. `not_applicable` greift bei der
**Armzuordnung** — dort für die sieben Kontrasteffekte (`md_se`, `or`, `f`).

## Vollständigkeit je Effekt

| Effekt | Struktur | Arm | Felder | Fehler |
|---|---|---|---:|---|
| S001/R001 | mean_sd | intervention | 6 present | **Einheitenkonflikt** |
| S002/R001 | md_se | not_applicable | 2 present | – |
| S002/R002 | md_se | not_applicable | 2 present | – |
| S003/R001 | or | not_applicable | 3 present | – |
| S003/R002 | or | not_applicable | 3 present | – |
| S004/R001 | mean_sd | intervention | 6 present | – |
| S004/R002 | mean_sd | intervention | 6 present | – |
| S005/R001 | mean_sd | intervention | 6 unverified | – |
| S006/R001 | f | not_applicable | 1 unverified, 1 unresolved | – |
| S006/R002 | mean_sd | intervention | 6 unverified | – |
| S007/R001 | md_se | not_applicable | 2 present | – |
| S007/R002 | md_se | not_applicable | 2 present | – |

## Statuszählung (46 Felder)

| Status | Anzahl |
|---|---:|
| `present` | 32 |
| `unverified` | 13 |
| `unresolved` | 1 |
| `missing` | 0 |
| `not_applicable` | 0 |

`unresolved`: S006/R001 `df` — CSV sagt 820, der Goldwert ist nur mit 802
reproduzierbar. `unverified`: S005 (6) und S006/R002 (6) ohne Volltext, plus
S006/R001 `F_value`.

## Zwei Befunde aus dem Validator

**1. S001-Einheitenkonflikt wird automatisch erkannt.** Der Validator meldet
`widerspruechliche Einheiten in mean_sd: ['percent', 'proportion']` — genau
der Fehler, der in Phase 12/13 manuell gefunden wurde. Das Schema hätte ihn
also auch ohne Vorwissen aufgedeckt.

**2. Eigene Fehlklassifikation, korrigiert.** Mein erster Lauf leitete die
Struktur aus der Spaltenpriorität ab (`or` → `f` → `md_se` → `mean_sd`). Das
stufte S004 (ANOVA-Tabelle mit F-Werten **und** Gruppenmitteln) als `f` und
S005 (mit `M_diff`) als `md_se` ein — beides falsch. Die Struktur kommt jetzt
aus `calculation_method` der Referenz. Das ist die Repo-Regel „Faktoridentität
suchen statt annehmen", angewandt auf die Struktur selbst.

## Tests: 8 von 8

| # | Fall | erwartet | Ergebnis |
|---|---|---|---|
| 1 | vollständiger gruppenbasierter Effekt | gültig | OK |
| 2 | Kontrast ohne Armzuordnung | gültig | OK |
| 3 | fehlende Einheit | Fehler | OK |
| 4 | Pflichtfeld `not_applicable` | Fehler | OK |
| 5 | ungeklärte Armzuordnung | gültig | OK |
| 6 | fehlende Quelle | Fehler | OK |
| 7 | widersprechende Einheiten | Fehler | OK |
| 8 | falsche Effektstruktur | Fehler | OK |

Fall 5 ist bewusst **gültig**: `unresolved` ist eine dokumentierte Aussage,
kein Defekt. Fall 4 ist bewusst **ungültig**: Ein Pflichtfeld als „nicht
anwendbar" zu markieren, wäre genau die künstliche Entlastung, die das
Schema verhindern soll.

## Grenzen

* Das Schema prüft **Vorhandensein und Konsistenz**, nicht inhaltliche
  Wahrheit. Ein `present`-Feld kann falsch sein — dafür ist der Phase-16-Scorer
  zuständig.
* `unverified` ist keine Aussage über Korrektheit, nur über fehlende Belege.
* Die Armzuordnung der Kontraste bleibt `not_applicable`; sie wird nicht
  aus Kontrastnamen abgeleitet.
* Keine Einheit wurde aus einer Größenordnung geschlossen.
