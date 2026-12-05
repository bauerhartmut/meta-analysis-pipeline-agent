# Snapshot eingefroren, Record-Buchhaltung vollstaendig

Stand: 2026-12-05. Lauf `bm_v2_20261205_glm`. Read-only gegenueber dem Lauf,
keine Modellaufrufe, keine neue Messung.

## Phase A — Snapshot `2026-12-05_2134`

`benchmark_v2/snapshots/2026-12-05_2134/`

| Datei | Inhalt |
| --- | --- |
| `predictions.jsonl` | die ersten 153 Zeilen der Laufdatei, byte-gleich |
| `metrics.json` | Originalstand 21:34, unveraendert |
| `records.jsonl` | Goldbasis des Laufs |
| `run_config.json` | Modell, Prompt, Auswahl, Git-Stand |
| `manifest.json` | Zeitstempel, Zaehler, Git-Commits, Matching-Regel, Rekonstruktionsbeleg |
| `reproduktion.json` | Nachzaehlung aus dem Snapshot gegen `metrics.json` |
| `checksums.sha256` | SHA-256 aller Dateien |

Der Stand war nicht als Datei gespeichert. `predictions.jsonl` wird nur
angehaengt, also entspricht der Stand einem Praefix. Von 199 moeglichen
Praefixen reproduziert **genau einer** (153 Zeilen) die gespeicherten Zaehler
exakt: 95 Records mit Vorhersage, 426 vorhergesagte Zellen, 341 Treffer,
56 Records ohne Zeile. Mehrdeutigkeit haette zum Abbruch gefuehrt.

Wiederherstellung: **PASS**, alle acht Felder mit identischen Zaehlern
(`reproduktion.json`).

Einschraenkung: belegt ist der Stand der **Zaehler**, nicht die Uhrzeit. Der
Zeitstempel stammt aus der Datei-Metainformation von `metrics.json`.

Verknuepfung: `runs/<run>/snapshot_ref.json` nennt `snapshot_id`,
`snapshot_dir` und den SHA-256 von `metrics.json`. `metrics.json` selbst bleibt
**byte-unveraendert** — ein Schreibzugriff darauf haette die EOL gewandelt und
die Beweiskette beruehrt. Der erste Snapshot-Commit (`32409a0`) enthielt noch
eine verfaelschte Kopie (CRLF, Zusatzfeld); er ist durch den Folge-Commit
korrigiert, die Historie bleibt unangetastet.

Byte-Exaktheit: `.gitattributes` setzt `benchmark_v2/snapshots/** -text` und
`benchmark_v2/runs/** -text`, sonst wuerde Git beim Auschecken LF nach CRLF
wandeln und `sha256sum -c` brechen. Geprueft: alle sieben Snapshot-Dateien sind
im Git-Blob byte-gleich zur Arbeitsdatei.

## Phase B — Record-Buchhaltung

Alle 209 Goldzeilen, genau ein Status je Zeile, disjunkt.

| Status | Snapshot 21:34 | aktueller Bestand |
| --- | ---: | ---: |
| `predicted` | 95 | 125 |
| `explicit_abstention` | 9 | 9 |
| `processing_error` | 49 | 30 |
| `not_started` | 56 | 45 |
| `filtered` | 0 | 0 |
| `unknown` | 0 | 0 |
| **Summe** | **209** | **209** |

Die 58 Zeilen, die zuvor als „ungeklaert" galten, sind damit aufgeloest: es sind
die 58 Records, die eine Zeile in `predictions.jsonl` haben, aber **keine
Zelle**. Sie zerfallen in 49 Verarbeitungsfehler (34 Gateway-Ausfall, 15 nicht
als JSON lesbar) und 9 ausdrueckliche Abstentionen (Antwort ohne Zellen). Die 56
uebrigen haben gar keine Zeile.

Unabhaengige Gegenprobe: `status.md` (Stand 22:00) nennt 95 verwertbar, 34
Gateway, 56 kein Aufruf, 9 ohne Zellen, 15 kein JSON — dieselbe Aufteilung,
andere Quelle.

Integritaet: **11/11 PASS** (Summe 209, ein Status je Record, IDs deckungsgleich
mit Gold, nur erlaubte Werte, `predicted` = `rows_with_prediction`,
`not_started` = `records_ohne_vorhersage`, Untergruppen 34/15, `filtered` = 0
belegt ueber `split=all`, `limit=null`, 209 von 209).

## Phase C — was daraus folgt

- Die Kennzahlen 341/85/469 (P 0.8005, R 0.4210, F1 0.5518) gelten fuer den
  Snapshot und sind aus ihm dauerhaft reproduzierbar.
- Der aktuelle Rohdatenbestand ist **kein** veroeffentlichter Stand: 125 statt
  95 Records mit Vorhersage. Nachgezaehlte Zaehler daraus bleiben gesperrt.
- Die 56 `not_started` sind Abwesenheit, kein Zustandsbeweis. Streng gelesen
  sind sie `unknown` mit dem Zusatz „keine Zeile“.
- Die Splits sind verzerrt (33 der 56 nie aufgerufenen Zeilen in `dev`), also
  sind Split-Kennzahlen des Snapshots nicht interpretierbar.

## Artefakte

`snapshots/2026-12-05_2134/` (7 Dateien), `runs/<run>/snapshot_ref.json`,
`record_buchhaltung.csv` (209 Zeilen), `.json`, `.md`,
`scripts/29_snapshot_einfrieren.py`, `scripts/30_record_buchhaltung.py`,
`.gitattributes` (`-text` fuer Snapshots und Laeufe).
