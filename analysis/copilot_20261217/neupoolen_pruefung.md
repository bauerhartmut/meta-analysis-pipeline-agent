# Neu-Pooling fertiger Laeufe (neupoolen.py): Pruefung an Kopien

Stand 17.12.2026, Lauf `achtsamkeit-und-stress/20261217_104623`, nur auf
Kopien (DB per Backup). Kein Modellaufruf, `orchestrator.py` unveraendert.

## 1. Reproduktion ohne Aenderung
- k = 9, r = -0,4800, I2 = 96,80 %, max. R-Abweichung 7,5e-07.
- `pool_reml` und `pool_r` identisch zum Original. `analyse.json`,
  Manuskript, `audit_tabelle.md` und `05_validierung.md` sind byteidentisch.
- `lauf.json`: die rekonstruierten Eingaben liefern dieselben Inhalte; einzig
  `verzeichnis` (Kopierpfad) und `dateien` in `lauf_ergebnis.json` weichen ab,
  das ist der Pfad der Kopie. Es geht nichts aus `stats` verloren.
  Plan B (Original-`lauf.json` behalten) bleibt als Absicherung: nur
  `freigaben` darf sich aendern, jede andere Abweichung stellt das Original
  wieder her und schreibt den Bericht neu.

## 2. Mit Handproben-Aenderung (PMC13506468: -0,39 -> -0,44, n 253 -> 252)
- Karte uebernommen: Pool `dirty`, Downloads 409.
- Ohne erneute Freigabe ist die Zeile `offen` und fehlt im Pool: k = 8,
  r = -0,4906 (`offene_studien` meldet sie).
- Nach Freigabe: k = 9, r = -0,4850, I2 = 96,76 %, Abweichung 1,2e-06,
  `sauber`, Downloads 200.
- HTTP-Weg (`POST /api/copilot/neupoolen`, Thread, Status in
  `/api/copilot/status`) auf der Kopie bestaetigt.

## Befund am Rande
`uebernehmen` schreibt bei einem Update die Zuruecksetzung auf `offen` nur in
`review.json`, nicht in die DB-Tabelle der Entscheidungen (nur der Ausschluss
tut das). Das Neu-Pooling liest deshalb die Freigaben aus `review.json`; die
DB-Tabelle und `review.json` koennen nach einem Update auseinanderlaufen.
