# Kandidaten (Phase 3)

Records: 379 · Dokumente: 67 · Kandidaten: 205638 · Laufzeit: 11.19 s

## Candidate Recall

| Umfang | Wert-Recall | Arten-Recall | Key-Recall |
|---|---:|---:|---:|
| Vereinigung | 0,8926 (1313/1471) | 0,4487 | 0,3712 (546/1471) |
| table allein | 0,6605 | 0,2035 | 0,1043 |
| prose allein | 0,6608 | 0,3379 | 0,2767 |
| endpoint allein | 0,4039 | 0,1589 | 0,1539 |

Nur von genau einem Pfad gedeckt: 477 · von keinem Pfad gedeckt: 158

## Abdeckung und Vereinigung

| Groesse | Wert |
|---|---:|
| numerische Zellen | 44355 |
| davon mit Kandidat | 44355 (1,0000) |
| numerische Prosaabschnitte | 5702 |
| davon mit Kandidat | 5659 (0,9925) |
| Feld-Slots mit Hypothese | 1976 von 3032 |
| exakte Dubletten zusammengefuehrt | 39543 |
| Stellen mit mehreren Kandidaten | 49916 |

## Pfade

- `table`: jede numerische Zelle strukturell, mit Kopfpfad, Zeilenschild, Fussnoten.
- `prose`: Zahlen aus Prosa (Tabellenblock maskiert), satzweise typisiert.
- `endpoint`: je Zielfeld passende Spalten vollstaendig, kein Top-k.
- `audit`: keine Kandidaten; zaehlt numerische Stellen ohne Abdeckung.

Wert-Recall: Kandidat mit dem Goldwert. Arten-Recall: zusaetzlich passt die
Groessenart. Key-Recall: zusaetzlich Feld und Arm - das ist die Bindungsarbeit
der Phase 4, nicht der Phase 3.
