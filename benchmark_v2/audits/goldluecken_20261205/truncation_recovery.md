# Truncation-Recovery — Offline-Test

Snapshot `2026-12-05_2134`, 49 nicht parsebare Antworten.
Prototyp getrennt vom Scorer; produktiver Parser unveraendert.

- Antworten mit Inhalt: 1 von 49
- zusaetzlich gewonnene Zellen: 6
- davon Goldtreffer: 6
- davon ohne Goldtreffer: 0

## Fälle mit rettbaren Objekten

| record_id | Klasse | Zeichen | Zellen original | Zellen recovery | Treffer original | Treffer recovery |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `bmv2:819faceceddbbd4a` | json_fehler: Expecting ',' d | 1353 | 0 | 6 | 0 | 6 |

## Auswirkung, falls uebernommen (nicht angewendet)

Nur zur Einordnung. Ein Uebernehmen waere eine Scorer-Aenderung und braucht
einen neuen Snapshot; die Zahlen hier sind eine Offline-Probe.

## Grenzen

- Nur geschlossene Objekte werden uebernommen; ein Objekt, das im String endet,
  faellt weg. Damit ist die Rettung bewusst konservativ.
- Ob eine gerettete Zelle semantisch richtig verortet ist, prueft der
  Goldabgleich — nicht die Herkunft.
- Antworten mit leerem `content` sind nicht reparierbar; das ist harte
  Truncation vor dem ersten Token.

