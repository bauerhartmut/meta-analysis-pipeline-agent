# Armplatzpruefung auf dem Holdout: warum 7 Goldtreffer fielen

Offline, ohne Netzlauf: dieselben 125 Holdout-Antworten
(`data/harness_v3/model_run_holdout125_20261122/answers.jsonl`) durch die
Pipeline, einmal vor und einmal nach der Reparatur. Rohdaten:
`analyse.json` (12 verbleibende Verwerfungen, 7 wiederhergestellte Faelle).

## Messung

| Stand | Arm-Verwerfungen | davon Gold | TP | FP | F1 |
|---|---:|---:|---:|---:|---:|
| vorher (`model_eval_holdout125_20261122`) | 19 | 7 | 191 | 99 | 0,5066 |
| nachher (`model_eval_holdout125b_20261122`) | 12 | 0 | 198 | 99 | 0,5204 |

Ohne Armplatzpruefung (nur Endpunkt): TP 197 / FP 107. Die Pruefung kostet
jetzt **0 TP und spart 8 FP** (statt −7 TP / −8 FP). Dev bleibt unveraendert:
TP 55 / FP 3 / F1 0,5789 (`model_eval_dev40g_20261122`).

## Ursache 1: ein Kuerzel band den falschen Arm (6 Faelle)

`PMC5056957` (`yun2024:158`-`163`, Werte 459 und 425) hat im Dokument genau
**eine** Bindung, und die ist ein Methodenfragment:

```
"... intervention strategies were delivered as planned. The majority of
 intervention group PE teachers ... (n=35 schools)"
```

`resolve_label` band den Vergleichsarm *"Usual PE and sport programmes"* ueber
das zweistellige Wort **"PE"** an dieses Fragment. Damit galt der eigene Arm als
gebunden (35), 459/425 passten nicht → `widerspruch` → REJECTED. Die
Gruppengroessen stehen in dem Paper in einer Tabelle ohne "n="-Kopf; es gibt
also gar keine echte Bindung, und die Pruefung haette `stumm` sein muessen.

**Reparatur:** Wortueberlappung zaehlt nur noch ab `MIN_LABEL_TOKEN = 4`
Zeichen (`arm_swap._strong_tokens`). Der exakte Kurzschild-Vergleich
("Control" → `control`) bleibt unberuehrt, damit "H1", "GDM1" usw. weiter
binden. Diese sechs Zellen sind jetzt `stumm / eigener_arm_nicht_gebunden`.

## Ursache 2: beide Arme loesten auf dasselbe Schild auf (1 Fall)

`PMC5976949` (`yun2024:366`, Wert 25): Der Vergleichsarm heisst *"control
group- normal glucose tolerance"*. Ueber das Wort **"glucose"** traf er die
Prosa-Bindung von **GDM1** - derselbe Arm wie die Intervention. Die Pruefung
verglich also den Vergleichsarm mit der Interventionsgruppe (20) und sah 25
als "dritter Arm" (`Control (N = 25)`) → REJECTED. 25 ist Gold.

**Reparatur:** Loesen beide Arme auf dasselbe Schild auf, urteilt die Pruefung
nicht mehr (`stumm / arme_im_dokument_nicht_unterscheidbar`). Ein Urteil waere
dort geraten.

## Was bleibt

Alle 12 verbleibenden Verwerfungen sind FP, alle aus `PMC3648394`
(`yun2024:550`, `553`, `554`): Modellzellen mit den Werten 6, 5, 2 und 0 aus
einer Baseline-Tabelle, die als `comparator_group_size` ausgegeben werden. Sie
fallen weiter ueber `widerspruch` (Basistabelle nennt 19) und `dritter_arm`
(Prosa "hypertension" = 5). Diese Verwerfungen beruhen auf echten Bindungen und
bleiben.

## Grenze der Aussage

Die Reparatur wurde **nach** der Holdout-Messung aus der Dokumentstruktur
abgeleitet (Bindungen), nicht aus Goldwerten; die Goldwerte dienten nur der
Diagnose, welche Verwerfungen falsch sind. Trotzdem ist der Holdout fuer diese
Regel jetzt verbraucht: 0,5204 ist keine unabhaengige Schaetzung mehr, sondern
eine Nachmessung auf demselben Material. Fuer eine belastbare Endzahl braucht
es neue Dokumente oder einen frischen Split.
