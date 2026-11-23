# Stufe 6 — Konfliktauflösung und abgesicherte Unterschrift (v4)

Stand: 23.11.2026 · Auftrag §4.6/§5.3 und §11 Phase 5 · Abnahme:
Konflikte belegt und aufgelöst, Unterschrift nur ohne Arm im Kopf,
Key-Recall und Precision erneut auf Dev gemessen.

Dev-Split: 379 Records, 1 471 Goldzellen, 3 032 Record-Felder. Kein
Modellaufruf, kein Netzzugang; Holdout und Validation unberührt. Laufzeit:
**57,1 s**.

## 1. Was gebaut wurde

`harness_v4/resolution/` wählt **eine Zelle je Record und Feld** — oder
ausdrücklich keine:

| Regel | Wirkung |
|---|---|
| Evidenzklasse | E1 (Zellstruktur) vor E2 (Satz) vor E3 (Definition aus anderer Stelle) |
| Endpunktzeile | Zeile, die den Endpunkt wörtlich nennt, schlägt Zeilen ohne Bezug |
| Endpunktbezug | Treffer im Kontext schlägt keinen Treffer |
| Tabellenherkunft | Tabellenzelle vor Prosa bei sonst gleichem Rang |
| Unterstützung | mehrere Quellen mit demselben Wert schlagen eine einzelne |
| Plausibilität | Gruppengröße/Ereignisse ganzzahlig und nicht negativ, Streuung nicht negativ |
| Belegschwelle | ohne Endpunktzeile (mindestens die Hälfte der Endpunktbegriffe) wird nicht entschieden |
| Gleichstand | zwei gleich starke Werte → `conflicting`, keine Auswahl |

Jeder Konflikt ist ein `Conflict` mit Ursache, konkurrierenden Kandidaten,
Evidence-Klasse, Source-IDs und Entscheidungsgrund. Es gibt keine stille
Dict-Überschreibung.

**Unterschrift abgesichert:** Eine Armdefinition aus der Tabellenunterschrift
greift nur, wenn Kopf und Zeile keinen eigenen Arm nennen. Nennt der Kopf
„Intervention vs Control“, wird die Unterschrift nicht angewendet; der
Reparaturversuch steht als `RepairAction` mit `found=false`,
`reason=kopf_nennt_eigenen_arm` im Protokoll.

**p-Werte ausgeschlossen:** `Adjusted P value` wurde vorher als Mittelwert
typisiert; p-Werte sind jetzt `unresolved` mit
`p_wert_ist_keine_zielgroesse`. Das entfernt 36 falsche Mittelwert-Kandidaten
aus der Wertung.

## 2. Kandidatenebene (Phase-5-Metrik, erneut gemessen)

| Größe | Phase 5 | nach Unterschrift-Absicherung und p-Wert-Fix |
|---|---:|---:|
| Key-Recall (entschieden) | 0,3046 (448) | 0,3046 (448) |
| Precision (entschieden, werttreffend) | 0,4037 (838/2 076) | **0,4108** (838/2 040) |
| Key-Recall inkl. mehrdeutig | 0,4949 | 0,4949 |
| E1 / E2 / E3 | 25 608 / 1 122 / 41 249 | 25 211 / 1 122 / 38 774 |

Die Absicherung kostet 2 475 E3-Zuordnungen (Unterschrift greift seltener) und
hebt die Precision um 0,7 Punkte. Der Key-Recall bleibt gleich: Die
abgesicherten Fälle waren mehrheitlich nicht goldrelevant.

## 3. Zellebene (Stufe 6)

| Größe | Wert |
|---|---:|
| Goldzellen | 1 471 |
| **Recall (eine Zelle je Feld)** | **0,0102** (15) |
| **Precision (Zelle)** | **0,0829** (15/181) |
| entschieden | 181 von 3 032 Record-Feldern |
| offen (`conflicting`) | 1 406 |
| nicht gefunden | 1 445 |
| Konflikte aufgelöst | 181 |
| Konflikte offen | 1 406 |

Je Feld (Gold / Recall / entschieden / korrekt):

| Feld | Gold | Recall | entschieden | korrekt |
|---|---:|---:|---:|---:|
| intervention_group_size | 364 | 0 | 15 | 0 |
| comparator_group_size | 364 | 2 | 24 | 2 |
| intervention_mean | 163 | 4 | 13 | 4 |
| comparator_mean | 164 | 3 | 12 | 3 |
| intervention_standard_deviation | 137 | 3 | 11 | 3 |
| comparator_standard_deviation | 137 | 3 | 8 | 3 |
| intervention_events | 71 | 0 | 6 | 0 |
| comparator_events | 71 | 0 | 2 | 0 |

## 4. Was die Zahlen bedeuten

1. **Die Auflösung ist konservativ, nicht falsch eingestellt.** Sie entscheidet
   nur 181 von 3 032 Feldern; 1 406 bleiben offen. Die Precision von 0,083 ist
   niedrig, weil fast alle entschiedenen Gruppengrößen falsch sind: 15 bzw. 24
   Zellen entschieden, 0 bzw. 2 korrekt. Mittelwerte und Streuungen treffen
   besser, aber nicht gut: 4 von 13, 3 von 12, 3 von 11 und 3 von 8.
2. **Der Fehler sitzt in der Kandidatengenerierung, nicht in der
   Konfliktauflösung.** Die Gold-Gruppengröße steht im Tabellenkopf
   (`Intervention (N = 40)`), nicht in einer Datenzelle. Phase 3 erzeugt dafür
   keinen Kandidaten; die Auflösung wählt dann eine Zahl aus einer anderen
   Zeile. Das ist die offene Lücke seit Phase 3.
3. **Die Belegschwelle wirkt, aber sie rettet die Gruppengrößen nicht.**
   Auf dev40 hob sie die Precision von 0,06 auf 0,44 (9 entschieden, 4
   korrekt); auf dev379 bleibt sie bei 0,083. Der Unterschied zeigt, wie stark
   die Trefferquote von der Zeilenbenennung abhängt.
4. **Die Unterschrift-Absicherung kostet wenig und schützt die Struktur.**
   Sie entfernt 2 475 Zuordnungen, die sonst Zellen mit eigenem Arm
   überschrieben hätten; die Precision steigt leicht.
5. **Ein Recall von 0,01 ist kein Fortschritt gegenüber Phase 5** — er ist die
   ehrliche Zellzahl. Phase 5 maß Kandidaten (0,305), Stufe 6 misst
   Entscheidungen. Die Lücke zwischen beiden ist genau der fehlende
   Kopfzeilen-Kandidat und die fehlende Zeilenausrichtung.

## 5. Grenzen

- **Kopfzeilen-Gruppengrößen fehlen.** `N = 40` im Kopf ist kein Kandidat;
  ohne ihn kann keine Regel die richtige Gruppengröße wählen.
- **Zeilen sind nicht normalisiert.** „Completed treatment‡“ trifft den
  Endpunkt, andere Zeilen treffen nur ein Wort; die Schwelle von der Hälfte
  der Begriffe ist eine Heuristik.
- **Zeitpunkt wird nicht zur Auswahl genutzt**, weil yun699 keinen Zielwert
  annotiert (nur die Regel „primärer oder letzter Zeitpunkt“).
- **Ein Feld, eine Zelle.** Mehrere Populationen oder Zeitpunkte pro Feld
  werden nicht getrennt ausgegeben.
- **Nur Dev.** Holdout und Validation bleiben unangetastet.

## 6. Abnahmekriterien Stufe 6

| Kriterium | Beleg | Status |
|---|---|---|
| Konflikte belegt und aufgelöst | `Conflict` mit Ursache, Kandidaten, Grund | erfüllt |
| Gleichstand bleibt offen | `test_gleichstand_wird_nicht_aufgeloest` | erfüllt |
| Evidenz vor Häufigkeit | `test_hoehere_evidenzklasse_gewinnt` | erfüllt |
| Unterschrift nur ohne Arm im Kopf | `test_unterschrift_gilt_nur_ohne_eigenen_arm_im_kopf` | erfüllt |
| p-Wert keine Zielgröße | `test_p_wert_ist_keine_zielgroesse` | erfüllt |
| Key-Recall und Precision erneut gemessen | §2 und §3 | erfüllt |
| Tests | 184 grün (6 neu in Stufe 6) | erfüllt |

## 7. Empfehlung

Vor jeder weiteren Auflösungsregel die **Kandidatenlücke schließen**:
Gruppengrößen aus dem Tabellenkopf (`N = 40`, `n (%)`) als eigene Kandidaten
mit Source-ID der Kopfzelle erzeugen und Tabellenzeilen über den Zeilenindex
ausrichten. Das ist ein kleiner Eingriff in Phase 3, kein Modellaufruf, und er
adressiert 728 der 1 471 Goldzellen (beide Gruppengrößen).

Danach die Auflösung erneut messen. Erst wenn der Zell-Recall über dem
Kandidaten-Key-Recall von 0,305 liegt, lohnt Phase 6 im engeren Sinn (Oracle,
neuer Korpus, Ablationen). Ein neuer Korpus vorher würde dieselbe Lücke nur
teurer reproduzieren.
