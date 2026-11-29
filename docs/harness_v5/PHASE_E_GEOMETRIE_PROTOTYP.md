# Phase D2: geometrischer Visitor-Prototyp (deaktiviert)

Stand 2026-11-29. Kein Goldzugriff, kein Netz, kein Modellaufruf. Der
produktive Pfad (`msd_zellen`, `msd_zellen_aus_pdf`) ist **unverändert**; der
Prototyp ist eine zusätzliche, nur explizit aufrufbare Funktion.

## 1. Architekturänderungen

`research_agent/research/table_msd.py`:

- `geo_zeilen(seite)` — Textstücke über den pypdf-Visitor, gruppiert über y
  (Toleranz 2,0 pt, gemessene Streuung in S004: 0,0).
- `geo_bloecke(zeilen)` — Study-Blöcke, **nur** bei einer Zeile, deren
  gesamter Text `Study <n>` ist.
- `_geo_slots(kopfzeilen, zeilen)` — Messslots aus der Kopfzeile mit den
  meisten `M (SD)`-Stücken; Armlabels über x-Nähe (Toleranz 12,0 pt).
  Bewusst ohne Breitenschätzung: der Visitor liefert keine Textbreite.
- `_geo_paare(stuecke)` — Paar auch dann, wenn `M` und `(SD)` in zwei
  Stücken stehen (S004: `2.44` + `(0.82)`).
- `msd_zellen_geometrisch(pdf, text)` — Zellen mit `study`, `study_y`,
  `paar_x`, `slot_x`, `abstention`.
- `GeoZelle` erbt von `MsdZelle`; `MsdZelle` selbst bleibt unangetastet.

Zwei Regeln sind bewusst eng:

- **Trenner nur einstellig.** `Study 12` wird *nicht* als Block akzeptiert,
  weil es aus dem Text allein nicht von `Study 1` + Fußnote `2` zu
  unterscheiden ist. Ein Test hält das fest.
- **Kein Block aus der Reihenfolge.** Ohne Trennerzeile gibt es keinen Block
  — auch nicht „den ersten".

## 2. Tatsächliche geometrische Koordinaten (S. 7, Table 2)

| y | Inhalt |
|---:|---|
| 512,6 | `Message Source Message Label` (**ein** Textstück @112) |
| 506,9 / 518,4 | `Message Label` @620 / `Message Source ×` @614 |
| 498,4 | `2` @373, `2` @588, `2` @691 (Fußnoten zu η²) |
| 494,9 | `Human`@182 `AI`@247 `F`@303 `Partial`@339 `η`@368 `Human`@397 `AI`@462 … |
| 482,9 | `Study 1` @362,6 |
| 474,4 | `2` @372,8 (Fußnote, 8,5 pt tiefer als `Study 1`) |
| 470,9 | Messzeile `M (SD)` @182 / @237,5 / @396,6 / @452 |
| 458,9 | `Transportation` + `3.49 (0.62)`@175 `3.47 (0.66)`@230 `3.54 (0.63)`@389 `3.41 (0.65)`@445 |

Die Datenpaare stehen rund 7 pt links vom `M (SD)`-Slot — der Slot-Abstand
ist strukturell, nicht zufällig.

## 3. Erkannte Study-Blöcke

| Seite | Tabelle | Blöcke | Labels | y |
|---:|---|---:|---|---|
| 7 | Table 2 | 3 | Study 1, Study 2, Study 3 | 482,9 / 377,9 / 203,9 |
| 11 | Table 3 | 3 | Study 1, Study 2, Study 3 | 478,3 / 373,3 / 199,3 |

**6 von 6 Blöcken richtig, 0 falsche.** Die Grenzen sind der Validierungstest
aus dem Auftrag und werden vollständig erfüllt.

## 4. Armzuordnungen mit Evidenz

**Keine neue eindeutige Armzuordnung.** Belegt ist nur die Spaltenebene:

- `Human`@182 → Slot 182 (Abstand 0)
- `AI`@247 → Slot 237,5 (Abstand 9,5)
- `Human`@397 → Slot 396,6 (Abstand 0,4)
- `AI`@462 → Slot 452 (Abstand 10)

Mehr ist nicht belegbar: `Human` und `AI` kommen je **sechsmal** pro
Study-Block vor, weil die Faktorebene (Message Source vs. Message Label)
darüber liegt. Und genau diese Ebene ist im Visitor **verschmolzen**:
`Message Source Message Label` steht als ein Textstück @112. Eine Zuordnung
über x-Nähe würde hier raten.

Ergebnis: `Study 1 / Human` bleibt mehrdeutig, weil Human in diesem Block
sechsmal vorkommt. Der Prototyp ordnet deshalb **nichts** zu.

## 5. Abstentions mit Gründen

| Studie | Zellen | belegt | eindeutig | offen mit Grund | offen ohne Grund |
|---|---:|---:|---:|---:|---:|
| S004 (Table 2+3) | 120 | 120 | 0 | **120** | 0 |
| S001 | 0 | 0 | 0 | 0 | 0 |

Grundverteilung S004: `arm 120` — jeder Grund nennt Block und Häufigkeit,
z. B. `arm Human kommt in Study 1 6x vor`. Keine Zelle ohne dokumentierten
Grund.

## 6. Vergleich zur Baseline

| | Baseline (Layouttext) | Prototyp (Geometrie) |
|---|---:|---:|
| Zellen S004 | 179 | 120 |
| belegt | 179 | 120 |
| eindeutige Arme | 3 | 0 |
| offen mit Grund | 162 | 120 |
| offen ohne Grund | 14 | 0 |
| Abdeckung Table 1 | ja | **nein** |
| Abdeckung Table 2/3 | ja | ja |

Der Prototyp deckt Table 1 **nicht** ab: dort steht `Study 1 [65-72]`, keine
exakte Trennerzeile. Das ist der Grund, warum er den bestehenden Pfad nicht
ersetzen kann — er ist eine Ergänzung, keine Ablösung. Die 14 Zellen ohne
Grund in der Baseline tragen im Prototyp einen Grund, weil das Armlabel dort
über die Spaltengeometrie gefunden wird.

Präzision: in beiden Pfaden **0 falsche Zuordnungen** — aber beim Prototyp,
weil er nichts zuordnet, nicht weil er geprüft hätte.

## 7. Risiken und offene Probleme

1. **Die Faktorenebene bleibt ungelöst.** Solange `Message Source` und
   `Message Label` als ein Textstück kommen, ist Human/AI nicht eindeutig.
   Nächster möglicher Weg: Content-Stream lesen (TJ-Arrays einzeln), dort
   sind die Labels getrennt. Teurer, aber ohne Raten.
2. **Nur einstellige Study-Nummern.** Eine Studie 10+ wird nicht erkannt;
   bewusst, um `Study 12` nicht als zwölf zu lesen.
3. **y-Toleranz 2,0 pt** ist an einer Quelle gemessen. Bei anderem Satzspiegel
   kann sie zu klein (Zeilen zerfallen) oder zu groß (Zeilen verschmelzen)
   sein. Beides führt zu offenen Zellen, nicht zu falschen.
4. **Keine Goldprüfung.** Präzision ist strukturell begründet, nicht gegen den
   Goldstandard gemessen.
5. **S001 unberührt**: 20 Zellen, 0 Arme — keine Regression, aber auch kein
   Fortschritt.

## Entscheidung

Prototyp bleibt **deaktiviert**. Aktivierung erst nach separater Prüfung und
ausdrücklicher Freigabe; sinnvoll erst, wenn die Faktorenebene belastbar
aufgelöst ist, sonst fügt er nur Study-Labels ohne Armnutzen hinzu.
