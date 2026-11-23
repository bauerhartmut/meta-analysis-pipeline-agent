# Phase A — Zeilenbindung diagnostizieren (v4)

Stand: 23.11.2026 · Dev-Split: 379 Records, 67 Dokumente, 1 471 Goldzellen
· 206 984 Kandidaten · Laufzeit 60 s · kein Modellaufruf, kein Netzzugang.

Auftrag §13: **nur Phase A**. Reproduktion der Dev-Ausgangswerte, Fehlermatrix
mit vollständigen Belegen, häufigste Ursachen für den Abstand zwischen
Kandidaten-Key-Recall 0,3460 und Zell-Recall 0,0931 und ein konkreter
Implementierungsplan für Phase B. **Keine Architekturänderung, keine
Umsetzung von Phase B.**

Bestätigt: Gold, Matching, Metrikdefinitionen und Splits wurden nicht
verändert; v3, Validation und Holdout blieben unangetastet. Gold wurde nur
lesend im Diagnoseskript verwendet.

## 1. Reproduktion der Ausgangswerte

| Größe | Wert | Soll |
|---|---:|---:|
| Key-Recall (entschieden) | 0,3460 (509/1 471) | 0,3460 |
| Key-Recall inkl. mehrdeutig | 0,5432 | 0,5432 |
| Kandidaten-Precision | 0,4854 (1 163/2 396) | 0,4854 |
| Zell-Recall | 0,0931 (137/1 471) | 0,0931 |
| Zell-Precision | 0,4613 (137/297) | 0,4613 |
| entschieden / offen / nicht gefunden | 297 / 1 290 / 1 445 | 297 / 1 290 / 1 445 |

Die Werte stimmen mit `PHASE6_KONFLIKTE.md` und dem Entwicklungsbericht
überein. Die Diagnose läuft auf demselben Dev-Split mit unveränderten
Definitionen.

## 2. Zerlegung der Lücke (1 471 Goldzellen)

| Anteil | Zellen |
|---|---:|
| korrekt ausgegeben | 137 |
| Goldkandidat entschieden, Feld blieb offen | 349 |
| Goldkandidat entschieden, anderer Wert ausgegeben | 23 |
| kein entschiedener Goldkandidat | 962 |

Die 23 falschen Werte sind FAST alle derselbe Fehlertyp: die Analysezahl
(z. B. 393) wird als Gruppengröße ausgegeben, Gold meint die randomisierte
Zahl (388). Die eigentliche Lücke ist also nicht „falscher Wert“, sondern
**Bindung und Entscheidung**: 349 offene Fälle mit vorhandenem Goldkandidaten
plus 962 Fälle ohne entschiedenen Goldkandidaten.

## 3. Fehlerklassen

| Klasse | Zellen | Bedeutung |
|---|---:|---|
| `unzureichende_bindung` | 533 | Wert vorhanden, aber kein Kandidat mit Goldfeld |
| `konflikt` | 349 | Goldkandidat vorhanden, Feld blieb offen |
| `falsche_statistik` | 184 | Statistikart verwechselt |
| `fehlender_kandidat` | 135 | Goldwert in keinem Kandidaten |
| `falscher_arm` | 110 | Wert dem falschen Arm zugeordnet |
| `falscher_zeitpunkt` | 18 | Wert dem falschen Zeitpunkt zugeordnet |
| `falscher_wert` | 5 | anderer Zahlenwert gewählt |

Beim fehlenden Kandidaten: **38** Goldwerte stehen im Dokumenttext und wurden
nicht extrahiert, **97** stehen gar nicht im Text (Gold-/Konvertierungsgrenze,
kein Kandidatenfehler). Die Kandidatengenerierung ist damit nicht der
Haupthebel.

Je Feld (Gold / korrekt / häufigste Klassen):

| Feld | Gold | korrekt | häufigste Klassen |
|---|---:|---:|---|
| comparator_group_size | 364 | 71 | konflikt 134, unzureichende_bindung 111, falscher_arm 30 |
| intervention_group_size | 364 | 53 | konflikt 158, unzureichende_bindung 95, falscher_arm 28 |
| comparator_mean | 164 | 3 | unzureichende_bindung 56, falsche_statistik 53, fehlender_kandidat 30 |
| intervention_mean | 163 | 4 | unzureichende_bindung 55, falsche_statistik 42, fehlender_kandidat 33 |
| comparator_standard_deviation | 137 | 3 | unzureichende_bindung 76, falscher_arm 17, fehlender_kandidat 16 |
| intervention_standard_deviation | 137 | 3 | unzureichende_bindung 80, fehlender_kandidat 23, konflikt 17 |
| comparator_events | 71 | 0 | unzureichende_bindung 31, falsche_statistik 26, fehlender_kandidat 9 |
| intervention_events | 71 | 0 | falsche_statistik 34, unzureichende_bindung 29, fehlender_kandidat 8 |

## 4. Zeilenbindung

- messbare Fälle: **160** (entschiedener Goldkandidat und entschiedene Zelle)
- richtige Tabelle **und** Zeile: **96**
- **Row-binding accuracy: 0,6000**

Definition: Anteil der Fälle mit entschiedenem Goldkandidaten, in denen die
ausgegebene Zelle dieselbe Tabelle und Zeile bindet. Das ist eine
konservative Untergrenze, weil nur Fälle mit entschiedener Zelle messbar sind;
die 349 offenen Fälle sind nicht enthalten. Die Kennzahl ist damit erstmals
separat ausgewiesen und baseline-fähig.

## 5. Häufigste Ursachen (belegt)

### 5.1 Arm-Aliase fehlen (mind. 110 + große Teile der 533)

Die Studienarme heißen im Text nicht „intervention“/„comparator“, sondern
`Basic`, `Plus`, `Control` oder mit Studienterminologie (`generic nutrition
information`). Der Binder kennt nur die generischen Wörter; `Control` wird zu
`comparator`, `Basic`/`Plus` bleiben ohne Arm. Folge: 110 Fälle mit erkanntem
Wert und erkanntem Feld, aber falschem/fehlendem Arm; 303 der 533
Bindungsfälle haben gar keine semantische Hypothese.

Beispiel `yun2024:116` (`comparator_group_size`, Gold 10): Der Goldwert steht
als Prosa-Kandidat vor, trägt aber keinen Arm; das Feld bleibt offen.

### 5.2 Konflikte durch mehrere gleich starke Prosa-Kandidaten (349)

349 Goldkandidaten sind entschieden, aber die Auflösung wählt keinen Wert:
292 davon sind Gruppengrößen, 260 der Goldkandidaten kommen aus Prosa. Ein
Satz nennt mehrere Gruppen (`basic n=456`, `plus n=459`, `control n=434`);
mehrere Sätze wiederholen dieselbe Zahl; die Belegschwelle und der Gleichstand
lassen das Feld offen. Das ist regelkonform, aber unentschieden.

Beispiel `yun2024:111` (`intervention_group_size`, Gold 456): derselbe Satz
liefert 456, 459 und 434; Alternativen im Konflikt sind 5,0 / 456,0 / 1400,0.

### 5.3 Statistikarten und Zeitpunkte (184 + 18)

Mean, SD, SE, CI, Mean Change und p-Wert werden in derselben Zeile gemischt
(`1.67 (0.08)`, `0.64 (0.49, 0.78)`). 184 Fälle binden den Wert an die falsche
Statistik, 18 an den falschen Zeitpunkt (Baseline vs. Follow-up vs. Change).

Beispiel `yun2024:114` (`comparator_standard_deviation`, Gold 1,67): 1,67 ist
der Baseline-Mittelwert der „Basic“-Gruppe; die SD-Hypothese fehlt, das Feld
bleibt offen.

### 5.4 Ereignisse sind kein Zählerformat (142 von 142 ohne Treffer)

0 von 142 Ereignisfeldern korrekt. 60 Fälle binden den Prozentwert an ein
falsches Feld, 60 bleiben ungebunden, 17 haben keinen Kandidaten. Beispiel:
`42/402 (10.5)` — der Zähler 42 ist vorhanden, wird aber nicht als
`n/N`-Ereignis typisiert; 10,5 wird nicht als Anzahl ausgegeben (richtig),
aber auch 42 nicht als Zähler.

### 5.5 Fehlende Kandidaten sind überwiegend keine Extraktionslücke (97/135)

97 Goldwerte stehen nicht im Markdown (Gold aus PDF/Supplement oder
Konvertierungsverlust). Nur 38 Werte stehen im Text und wurden nicht als
Kandidat erzeugt — überwiegend Mittelwerte/Streuungen in Fließtext oder
Tabellenzellen mit Sonderformat.

### 5.6 Erreichbares Recall-Dach

Von den 1 471 Goldzellen stehen **97 Goldwerte nicht im Dokumenttext**
(Gold-/Konvertierungsgrenze). Damit liegt das maximale Zell-Recall-Dach bei
**1 374/1 471 = 0,9341**. Die 38 Goldwerte, die im Text stehen und trotzdem
nicht als Kandidat erzeugt wurden, sind in diesem Dach enthalten.

Das Dach ist eine **Textpräsenz-Obergrenze**, keine Machbarkeitsaussage: Es
setzt voraus, dass jeder vorhandene Wert auch korrekt gebunden wird. Blieben
die 38 Extraktionslücken bestehen, läge der erreichbare Wert bei
1 336/1 471 = 0,9082. Für die Phase-B-Abnahme zählt deshalb zuerst die
Bindung, nicht die Kandidatengenerierung.

### 5.7 Falscher Wert (5)

Vier der fünf Fälle sind Analyse- vs. randomisierte Gruppengröße
(`393` statt `388`, `398` statt `394`, `389` statt `382`, `121` statt `122`);
ein Fall verwechselt SD 31 mit 84. Das ist keine Zeilen-, sondern eine
Populationsfrage.

## 6. Fallbeispiele

Die vollständige Matrix liegt als `data/harness_v4/phaseA_diagnose/fehlermatrix.jsonl`
vor (eine Zeile je Goldzelle, 1 471 Zeilen). Darin je Fall: Record, Feld,
Goldwert, Dokument-/Tabellen-/Segment-/Zeilen-/Zell-Source-ID, `header_path`,
Caption, Kopfzeilen, Zeilentext, Fußnoten, Fließtextausschnitt, alle Kandidaten
mit Rohwert/Wert/Einheit/Pfad/Source-ID, die gebundene Semantik mit Herkunft,
die gewählte Zelle und die Begründung.

**32 vollständig nachvollziehbare Fälle** stehen in
`data/harness_v4/phaseA_diagnose/fälle.jsonl` und als lesbarer Bericht in
`data/harness_v4/phaseA_diagnose/bericht.md` (je Fehlerklasse verteilt, mit
Vorzug für Fälle mit entschiedenem Goldkandidaten). Aggregat:
`zusammenfassung.json`.

## 7. Implementierungsplan Phase B (nicht umgesetzt)

Reihenfolge nach erwartetem Hebel, jeweils mit Regressionstest aus §10 des
Auftrags. Keine Änderung an Gold, Matching, Metriken oder Splits.

### B1 — Zeilenidentität und Segmentbezug

- `document/build.py`: `row_id` je Datenzeile (`{table_id}/row:{i:02d}`) auch
  im Modell führen; Segment-Source-IDs (`{table_id}/segment:{k:02d}`)
  registrieren; `CellModel` bekommt `row_id` und `segment_id`.
- `candidates/generators.py`: Zeilenkandidaten tragen `row_id`, `segment_id`,
  Caption und Kopfpfad im Kontext.
- Test: Fortsetzungstabelle und wiederholter Kopf erhalten Segmentgrenzen;
  Zeilen verschiedener Segmente werden nicht vermischt.

### B2 — Endpunktvergleich auf Zeilenebene

- `semantics/binder.py`: `outcome_overlap` primär aus `row_label` + Caption +
  Kopfpfad berechnen, nicht aus dem ganzen Abschnitt; lokale Zeilenbezeichnung
  hat Vorrang vor globaler Endpunktdefinition.
- Unterzeilen/eingerückte Labels und leere Fortsetzungszellen: Vererbung nur
  eine Ebene, dokumentiert und getestet.
- Test: ähnliche benachbarte Endpunkte tauschen ihre Werte nicht; Oberzeile
  wird nicht unzulässig auf Unterzeile übertragen.

### B3 — Arm-Aliase aus dem Record-Kontext

- `semantics/binder.py`: Armnamen aus `record.context` (intervention,
  comparator) plus Synonyme (`Basic`, `Plus`, `Control`, Studienterminologie)
  auf die Goldarme abbilden; `Control` bleibt `comparator`, `Basic`/`Plus`
  werden über den Kontext zugeordnet, nicht geraten.
- Konfliktfall: Nennt der Kopf beide Arme, bleibt die Zuordnung offen.
- Test: Caption überschreibt keinen expliziten lokalen Kopf-Arm; Alias-Test
  mit `Basic`/`Plus`/`Control`.

### B4 — Zeitpunkt als Konsistenzregel

- `evidence/repair.py` und `resolution/resolve.py`: Baseline, Follow-up und
  Change-from-baseline aus Zeilenlabel/Kopf/Caption trennen und am Kandidaten
  speichern; bei mehreren Zeitpunkten keine stille Auswahl, sondern offener
  Konflikt.
- Keine neue Goldannotation, keine erfundene Zeitpunktmetrik; nur
  Konsistenzprüfung und Regressionstests.

### B5 — Ereignisformate typisieren

- `candidates/generators.py`: `count`, `percentage`, `proportion`, `rate`,
  `n/N` unterscheiden; `42/402 (10.5)` als `n/N` plus Prozent lesen.
- Abgeleitete Anzahl nur als `derived candidate` mit Rohwert, Nenner und
  Rechenweg; ohne sicheren Nenner bleibt der Zähler offen.
- Test: Prozent wird nie als Zähler ausgegeben; `n/N` bleibt typisiert.

### Erwartete Wirkung und Risiken

- B1/B2 adressieren die 349 Konflikte und die 0,60 Row-binding accuracy; Ziel
  ist eine messbare Verbesserung der Row-binding accuracy und ein Zell-Recall
  über 0,0931, perspektivisch 0,20.
- B3 adressiert 110 Armfehler und Teile der 533 Bindungsfälle; Risiko:
  Alias-Übergeneralisierung, deshalb nur mit Kontext und Tests.
- B4/B5 verbessern Statistik-/Zeitpunkt- und Ereignisfälle, ohne die
  Cell-Precision zu senken; Risiko: abgeleitete Zähler bei fehlendem Nenner.
- **Leitplanke:** Key-Recall darf nicht unter 0,3460 fallen, Cell-Precision
  nicht unter 0,4613. Jede Phase wird auf demselben Dev-Split gemessen.

## 8. Reproduktion

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseA_fehlerdiagnose.py \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseA_diagnose
```

Der Befehl schreibt `fehlermatrix.jsonl`, `zusammenfassung.json`,
`fälle.jsonl` und `bericht.md`. Er ändert nichts außerhalb des Ausgabeverzeichnisses.
