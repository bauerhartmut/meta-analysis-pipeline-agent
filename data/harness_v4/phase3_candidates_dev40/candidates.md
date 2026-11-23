# Kandidaten (Phase 3)

Records: 40 · Dokumente: 11 · Kandidaten: 21784 · Laufzeit: 1.03 s

## Candidate Recall

| Umfang | Wert-Recall | Arten-Recall | Key-Recall |
|---|---:|---:|---:|
| Vereinigung | 0,8788 (116/132) | 0,5606 | 0,4470 (59/132) |
| table allein | 0,5857 | 0,4000 | 0,1286 |
| prose allein | 0,7197 | 0,3712 | 0,2500 |
| endpoint allein | 0,5000 | 0,3714 | 0,3714 |

Nur von genau einem Pfad gedeckt: 50 · von keinem Pfad gedeckt: 16

## Abdeckung und Vereinigung

| Groesse | Wert |
|---|---:|
| numerische Zellen | 4328 |
| davon mit Kandidat | 4328 (1,0000) |
| numerische Prosaabschnitte | 536 |
| davon mit Kandidat | 534 (0,9963) |
| Feld-Slots mit Hypothese | 158 von 320 |
| exakte Dubletten zusammengefuehrt | 4245 |
| Stellen mit mehreren Kandidaten | 5668 |

## Pfade

- `table`: jede numerische Zelle strukturell, mit Kopfpfad, Zeilenschild, Fussnoten.
- `prose`: Zahlen aus Prosa (Tabellenblock maskiert), satzweise typisiert.
- `endpoint`: je Zielfeld passende Spalten vollstaendig, kein Top-k.
- `audit`: keine Kandidaten; zaehlt numerische Stellen ohne Abdeckung.

Wert-Recall: Kandidat mit dem Goldwert. Arten-Recall: zusaetzlich passt die
Groessenart. Key-Recall: zusaetzlich Feld und Arm - das ist die Bindungsarbeit
der Phase 4, nicht der Phase 3.
