# Phase 24 — Tabellenzeilen als atomare Einheit (Prototyp)

**Status:** rein lokal, **0 Modellaufrufe, 0 Netzzugriff**. Die Phase-23-
Ergebnisdatei wird nur gelesen; ihre Klassifikation (0/2, A/B Klasse 4)
bleibt unverändert. Der Prototyp prüft die Architektur, nicht die
Leistungsfähigkeit eines Modells.

## 1. Ergebnis in einem Satz

Der Prototyp kann die S001-Mittelwerte/SDs korrekt einer Zeile und einem Arm
zuordnen, muss aber wegen des nicht belegten n abstinieren. Bei S004/B
erkennt er, dass die Kandidaten **nicht** eine vollständige Policy-Support-
Zeile bilden: Das eine Paar ist die Human-Zelle von Policy Support, das
andere die AI-Zelle von Attribution – Social Solution. Deshalb wird kein
Effekt konstruiert.

## 2. Arbeitspakete A–E

| Paket | Umsetzung | Ergebnis |
|---|---|---|
| **A** Tabellenzeilen atomar | `zellen()` liefert je (Tabelle, Zeile, Arm) genau ein M/SD-Paar mit Beleg. Kein Feld wird einzeln weitergegeben. | 6 Zellen für S001, 18 für S004 (Study-2-Zielausschnitt, 9 Zeilen × 2 Arme) |
| **B** Zeilen- und Spaltenidentität | `ordne_paar()` sucht die Zelle, deren **M und SD gemeinsam** passen; danach werden Zeile und Arm getrennt geprüft. | S001: 2/2 Paare ok. S004/B: 1 Paar ok, aber im falschen Treatment-Slot; 1 Zeilen-und-Arm-Konflikt |
| **C** n aus anderer Quelle | `n_quellen.json` ist die einzige n-Quelle; `wert` ist leer, `zustand` ist `widerspruch`. Kein n im Code, kein Gold-n als Ziel. | beide n offen; **6** n-Kandidaten verworfen |
| **D** S001/S004-Regression | `phase24_tests.py` prüft atomare Zellen, Armordnung, Duplikate, n-Ablehnung und die unveränderte Phase 23. | **11/11 bestanden** |
| **E** alte Phase-19-Kandidaten | `phase19_zuordnung()` ordnet die vorhandenen Kandidaten nach M/SD-Paar zu, nicht nach ihren Labels. | S001: 2 Paare ok, n fehlt. S004/B: 0 vollständige Zielzeilen |

## 3. Die Quellenkorrektur: S004 ist nicht „Individual Solution“

Die gerenderte Seite 7 (`seiten/S004_p7.png`) und der Textlayer ergeben
zusammen eine wichtigere Präzisierung als der bisherige Pilotbericht:

- `3.98 (1.07)` steht in **Study 2** in der Zeile
  **Attribution – Social Solution**, nicht in „Individual Solution“.
- Die Spaltenreihenfolge ist **Human, AI**. Die Policy-Support-Zeile ist
  damit **Human 4.21 (0.51)** und **AI 4.17 (0.62)**.
- `Attribution – Individual Solution` ist Human 3.02 (0.87) / AI 2.97 (0.88).
- `F(1,343)` im Study-2-Block ist ein Freiheitsgrad, kein Arm-n; `174` ist
  in der Tabelle nicht gedruckt.

Die im Nutzerbeispiel genannte Zuordnung „AI 4.21/0.51, Human 4.17/0.62“
ist damit invertiert; die Korrektur steht im separaten
`nachtrag_s004_quelle.md`, der archivierte Pilotbericht bleibt unverändert.
Das Gold bestätigt die visuelle Reihenfolge:
`M_treatment = 4.17` (AI), `M_control = 4.21` (Human).
Die Phase-23-Ergebnisdatei bleibt unverändert; die Korrektur steht als
separater `nachtrag_s004_quelle.md` neben dem archivierten Pilotbericht.
Die Klassifikation 0/2 und Klasse 4 steht weiterhin.

### Was B tatsächlich liefert

| B-Kandidat | Wert | Tatsächliche Zelle | Problem |
|---|---|---|---|
| `M_treatment` / `SD_treatment` | 4.21 / 0.51 | Policy Support **Human** | gehört in den Kontrollarm, nicht in `treatment` |
| `M_control` / `SD_control` | 3.98 / 1.07 | Attribution – Social Solution **AI** | falsche Zeile und falscher Arm; als Human deklariert |
| `n_treatment` / `n_control` | 381 / 381 | `F(1,381)`, Study 3 | Freiheitsgrad, kein Arm-n |

B hat damit **keine vollständige Policy-Support-Zeile**: Der Human-Wert
steckt im Treatment-Slot, der Control-Wert stammt aus einer anderen Zeile
und dem anderen Arm. Der Zeilenverbund verhindert die Konstruktion, obwohl
die einzelnen Zahlen plausibel aussehen.

## 4. S001: richtige Zeile, offenes n

S001/A und S001/B liefern beide zwei vollständige M/SD-Paare:

| Arm | M | SD | Zelle |
|---|---:|---:|---|
| Claude | 67.52 | 20.21 | Overall, Claude |
| Human | 59.91 | 19.44 | Overall, Human |

`zeilen_status = ok`, `spalten_status = ok`. Trotzdem wird abgelehnt:
`t(695)` ist ein Freiheitsgrad, kein Arm-n. Bei gleichen Varianzen impliziert
er 697 Beobachtungen; die Gold-n sind damit nicht vereinbar. Table 1 druckt
keine Arm-n-Spalte. Der Prototyp setzt deshalb **kein n** ein.

Das ist die saubere Trennung, die Phase 23 noch nicht hatte:

- **Extraktionsproblem:** Die Zahlen werden gefunden.
- **Provenienzproblem:** Die Gruppengröße ist aus der Tabelle nicht belegt.

## 5. n-Provenienz (Arbeitspaket C)

`n_quellen.json` enthält für S001 und S004 nur:

```json
{
  "zustand": "widerspruch",
  "wert": null,
  "beleg": "...",
  "detail": "..."
}
```

Ein späteres `belegt` braucht zusätzlich eine Provenienzart
(`protokoll`, `supplement`, `autorentext`, `register`) und eine nichtleere
Belegstelle; der Code prüft beides. `test` ist nur über den expliziten
Test-Override erlaubt, nicht über `n_quellen.json`. Es gibt **keine 354 und
keine 174 im Code**; der Test T10 prüft das. Wenn
eine spätere Phase ein n aus einem Studienprotokoll, einem Supplement oder
einer anderen Stelle belegt, wird es dort mit Zitat und Fundstelle
eingetragen. Die bloße Existenz im Gold ist kein Nachweis.

**Konsequenz für eine neue Phase:** Wenn n aus der Tabelle nicht belegbar
ist, wäre eine Ablehnung unter einer rein quellenbasierten Regel eher eine
**korrekte Enthaltung (Klasse 2)** als eine unnötige Ablehnung (Klasse 4).
Phase 23 wird nicht umklassifiziert; das ist ein Befund für Phase 24.

## 6. Phase-19-Kandidaten (Arbeitspaket E)

| Effekt/Bedingung | M/SD-Paare | Status | n verworfen | Rekonstruktion |
|---|---:|---|---:|---|
| S001/A | 2 | 2 ok | 2 | abgelehnt: n widerspruch |
| S001/B | 2 | 2 ok | 2 | abgelehnt: n widerspruch |
| S004/A | 0 | keine M/SD-Paare (nur F/df) | 0 | abgelehnt: unvollständig |
| S004/B | 2 | 1 ok, 1 zeile_und_arm_konflikt | 2 | abgelehnt: treatment falscher Arm, control Zeile/Arm, n offen |

Die alten Kandidaten können S001 teilweise (Mittelwerte/SDs), aber nicht
vollständig (n) zugeordnet werden. Für S004/B reicht die bloße
Neuzuordnung nicht: Es fehlt die korrekte AI-Behandlung (4.17/0.62), und
das vorhandene Human-Paar sitzt im falschen Slot. Die Tabelle muss
vollständig rekonstruiert werden, nicht nur die vorhandenen Felder neu
sortiert.

## 7. Tests

`phase24_tests.py`: **11/11 bestanden**.

| Test | Prüfung |
|---|---|
| T1 | 6 bzw. 18 atomare Zellen; jede Zelle trägt Zeile, Arm, M, SD, Beleg |
| T2 | S004/B: Rollen- und Zielarmkonflikt; treatment-Paar ist Human, control-Paar Social-Solution-AI |
| T3 | S004/B wird abgelehnt, inklusive n |
| T4 | S001: Zeile/Arm ok, n widerspruch, keine Freigabe |
| T5 | synthetisch korrekte S004-Zielzeile besteht Zeile/Arm, scheitert nur am fehlenden n |
| T6 | ein synthetisch belegtes n mit Belegstelle konstruiert den Effekt |
| T7 | `belegt` ohne Belegstelle/Provenienzart wird abgelehnt |
| T8 | zwei M-Kandidaten für denselben Arm werden mehrdeutig, nicht gewählt |
| T9 | Policy Support: Human 4.21/0.51, AI 4.17/0.62 |
| T10 | kein 354/174 im Code; n-Quelle ist Daten |
| T11 | Phase 23 unverändert: 8 Versuche, A/B je Klasse 4 |

## 8. Grenzen

- **Kuratierte Inventare, kein fertiger Parser.** Die Zeilen für S001 und
  S004 sind aus Textlayer und gerenderter Seite 7 manuell kuratiert. Der
  nächste Schritt ist die automatische Rekonstruktion aus Layout/Geometrie.
- **Nur Study 2 von S004.** Study 1 und Study 3 sind nicht inventarisiert;
  sie sind für die Policy-Support-Zeile nicht nötig, aber die Tabelle ist
  insgesamt noch nicht vollständig erfasst.
- **n bleibt offen.** Es gibt keinen externen n-Nachweis; 354/174 werden
  bewusst nicht eingesetzt.
- **Ein Modell, keine neue Messung.** Der Prototyp liest die alten
  Phase-19/23-Kandidaten; er ersetzt keinen neuen Modellaufruf.
- **Keine Produktionsfreigabe.** Der Prototyp zeigt die Architektur, nicht
  die Zuverlässigkeit auf neuen Studien.

## 9. Nächster Schritt

**Phase 24A: automatische Zeilenrekonstruktion aus dem PDF-Layout.** Die
nächste Ausbaustufe sollte jede Tabellenzeile mit Zeilen-ID, Spalten-ID,
M/SD-Paar und Geometrie erzeugen; S001/S004 bleiben die Regressionstests.
Kein Netz, keine Modellaufrufe.

**Phase 24B: n-Provenienz aus einer unabhängigen Quelle.** Studienprotokoll,
Supplement oder Autorentext mit Zitat und Fundstelle; kein Gold-n. Wenn
nicht belegbar: Enthaltung.

**Erst danach** ein neuer, präregistrierter Modelllauf mit mehr Studien.
Phase 23 bleibt als 0/2-Pilot unverändert archiviert.
