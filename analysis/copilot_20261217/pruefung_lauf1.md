# Copilot-Oberfläche am echten Lauf: Handprobe

Stand: 17.12.2026. Probe der Zweiteilung `/copilot` (ohne Modell) an einer
**Kopie** des Laufs `achtsamkeit-und-stress/20261217_104623` (DB per Backup,
`berichte/` und `fulltext/` kopiert). Der Originallauf wurde nicht angefasst.
Server auf Port 8791 aus dem Review-Server der Kopie, danach beendet.

## Was angezeigt wurde

Studienliste (9 Studien) mit Regel-V-Signalen aus dem Zieltor:

| Studie | Gleichstand | latent | Anmerkung |
|---|---|---|---|
| PMC8516329 | 3 | nein | FFMQ-Facetten AWA, NJ, NR |
| PMC13645706 | 1 | nein | PS_SE −0,70 |
| PMC13506468 | 1 | nein | −0,44 ist die CFA-Korrelation; Variablentext sagt das nicht |
| PMC13856045 | 1 | ja | −0,411 (latent variables) |
| übrige 5 | 0 | nein | |

Das entspricht der Abnahme von Regel V. Die Berechnung beim ersten Aufruf
dauerte unter einer Sekunde (50 Studien, danach aus dem Gedächtnis).

## Ablauf Aktionskarte (Kopie)

1. Karte für PMC13506468 (r −0,39 → −0,44, n 253 → 252) per API erzeugt. Die
   vorhandene Korrekturfunktion akzeptierte Zitat, r und n am echten Volltext.
   `review.json` blieb dabei unverändert.
2. Karte in der Oberfläche mit Diff (effect, n, quote, entscheidung,
   notiz, messung_notiz) angezeigt.
3. [Übernehmen] geklickt: Audit-Eintrag 1 mit Hash, `review.json` geändert
   (`r_quelle`/`n_quelle` = hand, Entscheidung `offen`, `outcome` und
   `comparison` unverändert), Pool-Status `dirty`.
4. Danach lieferten `/abschluss/analyse.json` und `/api/vorschau.md` den
   Status 409 (Export gesperrt).

## Befund: Neu-Pooling für Korrelationsläufe hat keinen UI-Weg

- Der Standard-Abschluss der Review-Seite (`_standard_abschluss`, ohne
  Callback) und `_live_pool` kennen nur 2×2-/OR-Zeilen. Auf der Kopie des
  Korrelationslaufs zeigt `/api/pool` k = 0, und ein Abschluss liefert zu
  wenig poolbare Zeilen.
- Gepoolt wird ein Korrelationslauf im Orchestrator (`_nach_freigabe`, über
  den Rückruf `bei_freigabe`) während des laufenden Laufs.
- Folge: Das Entsperren (`dirty` → `sauber`) funktioniert nur, wenn die
  Freigabe über den Orchestrator-Rückruf läuft. Nachträgliche Änderungen an
  einem fertigen Korrelationslauf lassen den Pool `dirty`; die Downloads
  bleiben gesperrt, bis es eine Neu-Pooling-Funktion für fertige Läufe gibt.
- Das ist keine Wirkung der Copilot-Schicht, die Sperre ist hier gewollt,
  denn sie verhindert einen Export mit veralteten Zahlen.
