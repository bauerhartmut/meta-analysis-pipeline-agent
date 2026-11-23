# Phase 4 — Semantische Rekonstruktion (v4)

Stand: 23.11.2026 · Auftrag §4.4 und §11 Phase 4 · Abnahme: Tests für
Kopfhierarchie, Arm, Zeitpunkt, Statistik, Population; Semantic Accuracy.

Gemessen auf dem **Dev-Split** (379 Records, 1 471 Goldzellen). Kein
Modellaufruf, kein Netzzugang; Holdout und Validation unberührt. Laufzeit:
**51,2 s**.

## 1. Was gebaut wurde

`harness_v4/semantics/` bindet jeden Kandidaten an den Dokument- und
Record-Kontext und **entscheidet mit Begründung**:

| Merkmal | Quelle (in dieser Reihenfolge) | Regel |
|---|---|---|
| Arm | Kopf, Zeile, Satz, Abschnitt, Bildunterschrift | genau ein Arm → entschieden; beide → `ambiguous`; keiner → `unresolved` |
| Statistik | Zellrolle (`1/2`, `2/2`), Zeile, Kopf, Satz, Hypothese | Prozent ist keine Zielgröße |
| Zeitpunkt | Hypothese, Kopf/Zeile/Satz | `baseline` und `week 12` getrennt |
| Population | Satz/Kopf | nur wörtlich genannt |
| Einheit | Kopf, Wert, Satz | nur wörtlich genannt |
| Endpunkt | Begriffe des Record-Kontexts | Treffer wird ausgewiesen, nicht erzwungen |

Feld = Arm + Statistik. Zwei Arme oder zwei Statistiken ergeben **kein** Feld,
sondern `alternatives`; es wird nichts stillschweigend ausgewählt.

Zwei Fehler der ersten Fassung wurden belegt und behoben:

- **Substring-Arme:** „standard deviation“ enthält „standard“, „controlled“
  enthält „control“. Das Armlexikon arbeitet jetzt mit Wortgrenzen und ohne
  `active`/`usual`/`standard`.
- **Gruppenangabe im Kopf:** `Intervention (N = 40)` typisierte die Zelle als
  Gruppengröße. `N = <zahl>` im Kopf ist jetzt eine Gruppenangabe, keine
  Zellbedeutung; `% (SD)` heißt Mittelwert in Prozent.

## 2. Ergebnis (Dev 379)

| Größe | Wert |
|---|---:|
| Goldzellen | 1 471 |
| **Key-Recall (entschieden)** | **0,1387** (204) |
| Key-Recall inkl. mehrdeutig | 0,4997 (735) |
| Precision (entschieden, werttreffend) | 0,3083 (488/1 583) |
| entschieden | 62 651 von 205 638 (30,5 %) |
| mehrdeutig | 43 466 (21,1 %) |
| ungelöst | 99 521 (48,4 %) |
| Endpunkt im Kontext (entschieden) | 0,2707 |
| Zeitpunkt bekannt (entschieden) | 0,2744 |
| Population bekannt (entschieden) | 0,3592 |

Je Feld (Gold / entschieden / mehrdeutig):

| Feld | Gold | entschieden | mehrdeutig |
|---|---:|---:|---:|
| intervention_group_size | 364 | 82 | 207 |
| comparator_group_size | 364 | 72 | 208 |
| intervention_mean | 163 | 7 | 35 |
| comparator_mean | 164 | 11 | 22 |
| intervention_standard_deviation | 137 | 12 | 23 |
| comparator_standard_deviation | 137 | 16 | 23 |
| intervention_events | 71 | 0 | 5 |
| comparator_events | 71 | 4 | 8 |

## 3. Was die Zahlen bedeuten

1. **Entscheiden ist nicht dasselbe wie Erreichen.** Phase 3 zählte jede
   Hypothese mit richtigem Feld (0,371). Phase 4 entscheidet: 0,139 sind
   entschieden richtig, 0,500 sind erreichbar (entschieden oder mehrdeutig mit
   richtigem Feld in `alternatives`). Der Zugewinn liegt in der Erreichbarkeit,
   nicht in der Entscheidung.
2. **Der Engpass ist der Arm, nicht die Zahl.** Die häufigsten Gründe für
   Mehrdeutigkeit sind `mehrere_arme_im_satz` und
   `mehrere_arme_im_bildunterschrift`: Der Satz bzw. die Unterschrift nennt
   beide Gruppen, die Zuordnung der Zahl zu einer Gruppe fehlt. Genau das ist
   die Paarungsarbeit der Phase 5/6.
3. **Mittelwerte sind am schlechtesten gebunden** (7 + 11 von 327). Ein Teil
   der Zellen hat gar keinen Kandidaten (63), ein Teil keine Statistik (53),
   der Rest ist arm-mehrdeutig. Gruppengrößen binden besser, weil „N“ häufig
   direkt neben dem Arm steht.
4. **Precision 0,308 ist eine untere Schranke.** Der Nenner enthält alle
   entschiedenen Zuordnungen, deren Zahl auch als Goldwert vorkommt — also auch
   Zahlenkoinzidenzen an anderer Stelle. Die Quote misst daher nicht nur
   Bindungsgüte; der Hinweis steht im Artefakt.
5. **Zeitpunkt, Population, Einheit und Endpunkt sind in yun699 nicht
   messbar.** Sie werden als Abdeckung ausgewiesen, nicht als Genauigkeit
   geschätzt.

## 4. Grenzen

- **Regelbasiert, kein Modell.** Die Bindung nutzt Kopf, Zeile, Satz,
  Abschnitt, Unterschrift und den Record-Kontext — keine Semantik über
  Wortlisten hinaus.
- **Satz mit zwei Armen bleibt mehrdeutig.** Die Paarung „Wert → Arm“ innerhalb
  eines Satzes ist bewusst nicht geraten.
- **Kopfangaben können Zellen überstimmen.** `N = 40` wird abgefangen, andere
  Gruppenangaben im Kopf nicht.
- **Nur Dev.** Holdout und Validation bleiben unangetastet.
- **Keine Goldenannotation für Zeitpunkt/Population.** Semantic Accuracy ist
  dort „nicht messbar“, nicht null.

## 5. Abnahmekriterien Phase 4

| Kriterium | Beleg | Status |
|---|---|---|
| Mehrstufiger Kopf → Arm/Zeitpunkt | `test_kopfhierarchie_arm_und_mittelwert_ergeben_feld` | erfüllt |
| Zwei plausible Arme → mehrdeutig | `test_zwei_arme_im_kopf_bleiben_ambig` | erfüllt |
| Baseline vs. Follow-up getrennt | `test_baseline_und_follow_up_werden_getrennt` | erfüllt |
| Change from baseline negativ | `test_negative_aenderung_bleibt_kandidat` | erfüllt |
| Prozent vs. Mittelwert | `test_prozent_ist_keine_zielgroesse` | erfüllt |
| Semantic Accuracy gemessen | §2, `semantics.json` → `metrics` | erfüllt |
| Tests | 168 grün (10 neu) | erfüllt |

## 6. Empfehlung

Phase 5 (Evidenzprüfung und Reparaturleiter) beginnen — mit einem klaren
Schwerpunkt: **Arm-Evidenz reparieren**, nicht neue Kandidaten sammeln.

1. Armdefinitionen aus Methoden, Fußnoten und Tabellenunterschrift als
   E3-Beleg binden (beide Source-IDs erhalten).
2. Sätze mit zwei Armen satzintern paaren (Wert neben Armname), mit
   `RepairAction`-Protokoll.
3. Erst danach Status setzen; die 0,500 erreichbaren Goldzellen sind das
   Ziel, nicht die 0,139.

Das ist der größte Hebel: Ohne Armreparatur bleibt die Entscheidung bei 0,14,
obwohl die Hälfte der Zellen bereits erreichbar ist. Kein neuer Korpus vor
Phase 6.
