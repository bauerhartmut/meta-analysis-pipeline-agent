# V2.2-C2/C3: Erreichbarkeit und Pilot (14 Length-Records)

Stand: 2026-11-26. Nur lesend ausser den beiden Pilot-Laeufen; keine Aenderung an
Code, Gold, Records, V2-Predictions.

## 1. Erreichbarkeit (ohne Modellaufruf)

| Stufe | Ergebnis |
|---|---|
| DNS `tudagpt2.hrz.tu-darmstadt.de` | `130.83.47.1` |
| TCP 443 | ok, 35 ms |
| TLS | TLSv1.3 |
| Proxy-Variablen | keine gesetzt |
| `TUDAGPT_API_KEY` in `.env` | vorhanden (nur Praesenz geprueft, Wert nicht gelesen) |
| `TUDAGPT_API_KEY` in Prozess-Umgebung | nicht gesetzt |

Vorher (V2.2-C, 26.11. frueh) war TCP 443 mit `WinError 10061` verweigert; die
Strecke ist jetzt offen. Kein VPN-/Tunnel-Bedarf mehr feststellbar.

**Startkontext-Falle:** `research_agent/config.py` (`_load_env_file`) liest `.env`
relativ zum Arbeitsverzeichnis. Ein Start aus `public_benchmark/extended_benchmark`
endet mit `FEHLER: kein API-Schluessel in der Konfiguration`; der Lauf muss aus der
Repo-Wurzel gestartet werden (belegt in
`public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/volltext_lauf_v2_20261121.json`, Zeile 30).

## 2. Canary (`runs/v22c_canary2/`, gitignored)

`yun2024:130`, `--reasoning-effort low --max-tokens 32000 --cache-buster`,
`--workers 1 --wiederaufnahme-versuche 0`.

- `http_status 200`, `finish_reason stop`, `content_chars 197`
- 2 Zellen, `completion_tokens 144`, `reasoning_tokens 78`
- `gateway_params {"max_tokens": 32000, "temperature": 0.0, "reasoning_effort": "low"}`

Damit ist die Wirkung des Flags im V2-Prompt erstmals belegt: der Record, der in V2
mit `finish_reason length` und 0 Zeichen abbrach, liefert jetzt regulaeres JSON.

## 3. Pilot (`runs/v22c_pilot/`, gitignored)

13 uebrige Length-Records, gleiche Flags, `--workers 2`.

- 12 ok, 1 leer: `yun2024:582` -> `keine_verwertbaren_zellen`, 13 Zeichen
  (`finish_reason stop`, 113 Reasoning-Tokens; kein Length-Abbruch)
- 1x HTTP 429 mit Wartezeit 23.8 s, anschliessend erfolgreich; kein Abbruch noetig
- keine Wiederaufnahmen, 0 Retry-Zeilen mit `retried=true`

Der fruehere Fehlversuch liegt weiter in `runs/v22c_canary/` (1 Zeile,
`http_status 0`, WinError 10061). Er wird in keiner Auswertung verwendet; die
Bewertung liest nur `v22c_canary2/` und `v22c_pilot/`.

## 4. Auswertung der 14 Records (`eval_pilot14.json`)

Scorer `harness_v3/evaluation.py`, TOL 1e-6, Feld + Arm; Basis
`predictions_nachzug_20261122.jsonl`.

| | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| V2-Basis | 0 | 0 | 66 | - | 0.0 | - (keine Zelle) |
| Pilot `low` | 38 | 12 | 28 | 0.7600 | 0.5758 | 0.6552 |

Pro Record (V2 -> low, TP/FP/FN): 63 0/0/4 -> 4/0/0; 65 0/0/4 -> 2/0/2;
66 0/0/4 -> 2/0/2; 130 0/0/4 -> 2/0/2; 209 0/0/6 -> 6/0/0; 213 0/0/6 -> 2/4/4;
304 0/0/4 -> 2/2/2; 525 0/0/6 -> 6/0/0; 556 0/0/6 -> 2/0/4; 557 0/0/6 -> 4/0/2;
558 0/0/6 -> 2/2/4; 159 0/0/6 -> 4/0/2; 582 0/0/2 -> 0/0/2; 624 0/0/2 -> 0/4/2.

## 5. Was-waere-wenn auf den Splits (`eval_pilot14_gesamt.json`)

Nur Substitution der 14 Zeilen in die V2-Basis, restliche Records unveraendert,
ohne V2.1-Minimalfilter.

| Split | V2-Basis | mit Pilot | Delta TP | Delta FP | Delta F1 |
|---|---|---|---|---|---|
| Dev379 | 1086/261/385, F1 0.770759 | 1120/269/351, F1 0.783217 | +34 | +8 | +0.012458 |
| disjunkt320 | 941/250/361, F1 0.754914 | 945/254/357, F1 0.755698 | +4 | +4 | +0.000784 |

## 6. Grenzen

- Kein Volllauf: die 14 Records sind 2.9 % von Dev379; die Deltas sind ein
  Substitutions-Szenario, kein gemessener Gesamtlauf.
- Nicht geprueft: Kombination mit V2.1-Minimalfilter, Verhalten der uebrigen 685
  Records unter `reasoning_effort low`, Kostenwirkung im Gesamtlauf.
- `yun2024:582` und `yun2024:624` liefern unter `low` weiter 0 TP (582: 0 Zellen,
  624: 4 FP) - der Flag ist kein Allheilmittel fuer alle Length-Faelle.
- 57er-Sperrliste: beruehrt wurden ausschliesslich die 14 Length-IDs. Eine
  explizite 57er-Recordliste existiert im Repo nicht (belegt in
  `analysis/regression_v2_b6g_20261124/teil10/00_DATENINTEGRITAET.md`, Abschnitt
  "Gesperrte 57 Records": die Zahl steht fuer `keiner`-Zellen auf dem 40er-Slice,
  nicht fuer eine Recordliste). Ein Abgleich mit einer Liste ist daher nicht moeglich.
- Keine Entscheidung getroffen: Rollout auf Dev379/disjunkt320 offen.
