# STUFE 1 – Qualitative Fehlerdiagnose auf der bereinigten 25er-Menge

Stand: 23.11.2026 · Ausgangscommit Auftrag: `db69784` · geprüfter HEAD: `c87bab3` (Stufe 0)
Modellaufrufe: keine. Nur vorhandene V2/V3/B6-Artefakte, lokale Volltexte und offline Auswertung.

## 0. Ergebnis und Go/No-Go

**No-Go für strukturelle Architekturarbeit (Stufe 3).**

- Untersuchbar auf der bereinigten Menge (identischer Ausschluss für alle Systeme): 6 V2-exklusive, 7 V2&B6 (davon 5 triple), 2 V3-exklusive = 15 Fälle. Die Auftragsquote 20/10/2 (32 Fälle) ist auf der 25er-Menge nicht erfüllbar; 14 V2-exklusive und 3 V2&B6-Fälle liegen in den ausgeschlossenen 15 `yun_test186`-Records und wurden nicht verwendet.
- Von den 6 V2-exklusiven ist keine primär strukturell (A). Alle 6 liegen in einem einzigen Dokument (PMC4486927) und erfordern Endpunkt- (ETVR vs. SVR/EVR) und Populationsunterscheidung (BMI > 30). Kategorien: 6-mal primär B/C.
- Schwelle (mindestens 6 strukturelle von 20, in mindestens 3 Dokumenten, wiederholbares Muster, eine gemeinsame Komponente ohne Sonderregeln) ist damit klar verfehlt: 0/6 strukturell, 1 Dokument statt 3.
- Konsequenz: Architekturarbeit stoppen. Stattdessen Entscheidungsvorlage für einen kontrollierten Modellversuch erstellen (Provider, Version, Prompt-Hash, Parameter, Seed, Schema, Cache, Rohantworten, Cache-Key). Keine neuen Regex-/Alias-Heuristiken.

## 1. Untersuchungsmenge und Kennzahlen (bereinigt, identisch für alle Systeme)

- Bereinigte Menge: 25 Records (Stufe-0-Config `stufe0-v1`), alle mit V2-Vorhersage und V3-Antwort. Goldzellen: 76.
- V2 (Nachzug): TP 55, FP 15, FN 21, Precision 0,7857, Recall 0,7237, F1 0,7534.
- V3 (dev40b-Antworten, alle Prüfungen an, offline Replay): TP 49, FP 2, FN 27, Precision 0,9608, Recall 0,6447, F1 0,7717.
- B6 (v4, Konfliktauflösung): TP 7, FP 5 (entschiedene falsche Zellen 5, davon 2-mal Wert 0,0), FN 64.
- Kreuztabelle je Goldzelle: (T,T,T) 5, (T,F,T) 2, (T,T,F) 42, (T,F,F) 6, (F,T,F) 2, (F,F,F) 19.
- V2-exklusiv (T,F,F): 6. V2&B6 (T,*,T): 7 (5 triple + 2 mit V3 falsch). V3-exklusiv (F,T,F): 2.

Reproduktion (read-only, kein Modellaufruf): `scripts/v4_phaseB_erstursache_vergleich.py` für die 40er-Bilanz; bereinigte 25er-Bilanz aus `predictions_nachzug_20261122.jsonl`, `model_run_dev40b_20261122/answers.jsonl`, `data/harness_v4/phaseB_b6g_dev379/resolution.json` mit Zellregel Feld inklusive Arm plus Wert, Toleranz 1e-6 (siehe JSON-Artefakt).

## 2. Methode je Zelle

Je Fall: Record/Dokument, Goldfeld/Wert, Quellstelle, Dokumentelement/Kontext, V2-Kandidat/Entscheidung, V3-Antwort/Prüfungen, B6-Kandidat/Entscheidung, Statistik/Arm, Zeitpunkt/Endpunkt, erste Fehlerursache, Kategorie A–D.

Kategorien: A strukturell (Info explizit vorhanden, Beziehung geht verloren), B prosa-semantisch (Fließtext, semantisches Zuordnen nötig), C Modellwissen (fachliche Schlussfolgerung, nicht lokal belegbar), D Quelle fehlt. Strukturell zählt nur, wenn Kopf/Zeile/Caption/Fußnote die Beziehung explizit trägt und kein Prosa-/Abkürzungswissen nötig ist.

## 3. V2-exklusive Fälle (6, alle PMC4486927)

Gemeinsamer Kontext: Peg-IFN plus RBV 48 vs. 24 Wochen, Arme unterscheiden sich nur in der Dauer (SD48W/SD24W). Dokumentbelege aus `PMC4486927.md` (Tabellen 2 und 3, Abstract n = 94/93).

### 3.1 yun2024:123 intervention_events = 83,0 (ETVR, 48-Wochen-Arm)

- Gold: `intervention_events`, 83,0. Dokument: PMC4486927. Kontext: end-of-treatment virologic response, binär.
- Quelle: Tabelle 2, Zeile ETVR: 83/94 (88,3 %). Abstract sichert N: 48 Wochen n = 94, 24 Wochen n = 93.
- Element: Tabellenzeile mit Zahl plus Prozent, Kopf SD48W/SD24W, Caption Tabelle 2.
- V2: Zelle (intervention_events, 83) vorhanden; Entscheidung korrekt. V2 gibt zusätzlich 94/93/75 korrekt aus.
- V3-Antwort: nur Gruppengrößen 94/93 aus `PMC4486927_table_02_row_07`, keine Events. V3-Prüfungen entfernen keine Events hier, sie fehlen bereits in der Antwort. Folge: keine Zelle.
- B6: `intervention_events` resolved mit falschem Wert 0,0 aus `table:04/row:02/col:01` (Reason: Zeitpunkt unbekannt, Endpunkt-Anteil). `comparator_events` ohne Entscheidung (`feld_anders_gebunden`). B6 bindet an Tabelle 4 statt Tabelle 2.
- Statistik/Arm: events, intervention (48 Wochen). Zeitpunkt: Behandlungsende. Endpunkt: ETVR.
- Erste Ursache (v4-Kette): für diese Zelle kein Bindungsverlust mit Ursache (B6 hat entschieden, aber falsch); Nachbarzelle `comparator_events` trägt `feld_anders_gebunden`.
- Kategorie: primär C (ETVR-Abkürzung auf Outcome mappen, ETVR vs. EVR/SVR unterscheiden), sekundär A (Zeile/Kopf vorhanden). Kein reiner Strukturfehler.

### 3.2 yun2024:123 comparator_events = 75,0

- Wie 3.1, 24-Wochen-Arm. Quelle: Tabelle 2 ETVR 75/93 (80,6 %).
- V2 korrekt (75). V3 keine Events-Zelle. B6: keine Entscheidung, `feld_anders_gebunden` (gemeinsame Kandidaten auf `intervention_group_size` gebunden, Reason Zeitpunkt/Population unbekannt).
- Kategorie: primär C, sekundär A. Begründung wie 3.1.

### 3.3 yun2024:124 intervention_group_size = 19,0 (BMI > 30, 48 Wochen)

- Gold: 19,0. Kontext: SVR bei BMI > 30. Quelle: Tabelle 3, Zeile BMI > 30,0: 10/19 (52,6 %) vs. 6/12 (50,0 %); Nenner 19 ist Gold.
- V2 korrekt (19). V3-Antwort leer (`cells: []`), daher keine Zelle. B6: `intervention_group_size` conflicting, kein Wert (gleichstand gleicher Evidenz, Refs `table:04/header`).
- Arm: intervention (SD48W). Endpunkt: SVR in Subgruppe. Population: BMI > 30 aus Record-Kontext plus Tabellenzeile.
- Erste Ursache: kein Bindungsverlust-Eintrag mit Ursache (konfliktbedingt offen); Muster: Subgruppen-Nenner.
- Kategorie: primär B (Population „BMI > 30“ aus Kontext auf Tabellenzeile „>30.0“ mappen), sekundär C. Nicht strukturell.

### 3.4 yun2024:124 intervention_events = 10,0

- Quelle: Tabelle 3 BMI > 30 Zähler 10/19. V2 korrekt (10). V3 leer. B6: `bindung_mehrdeutig_arm` (mehrere Arme in Hypothesen, Endpoint-Pfad).
- Kategorie: primär B, sekundär C. Wie 3.3, zusätzlich Arm-Mehrdeutigkeit SD48W/SD24W.

### 3.5 yun2024:124 comparator_group_size = 12,0

- Quelle: Tabelle 3 BMI > 30 Nenner 12. V2 korrekt (12). V3 leer. B6: `bindung_mehrdeutig_arm`.
- Kategorie: primär B, sekundär C.

### 3.6 yun2024:124 comparator_events = 6,0

- Quelle: Tabelle 3 BMI > 30 Zähler 6/12. V2 korrekt (6, zusätzlich von V2 ausgegeben). V3 leer. B6: keine Entscheidung (mehrdeutig, gleiche Kette wie 3.4/3.5).
- Kategorie: primär B, sekundär C.

Muster V2-exklusiv: 6/6 im selben Dokument, 6/6 erfordern Endpunkt- oder Populationssemantik (ETVR vs. SVR; Gesamt vs. BMI > 30). 0/6 primär strukturell. Kein Fall lässt sich durch Kopf/Zeile/Caption-Verknüpfung allein lösen, weil die Unterscheidung (welche Zeile ist der gefragte Endpunkt, welche Population) aus Kontext und Abkürzungswissen kommt.

## 4. Gemeinsame V2&B6-Fälle (7, zwei Dokumente)

### 4.1–4.6 yun2024:100 (PMC4183415, Textnachrichten/Adhärenz)

Gold: intervention_group_size 40, intervention_mean 68,3, intervention_sd 23,4, comparator_group_size 37, comparator_mean 69,8, comparator_sd 20,9.

- Quelle: Tabelle 06 (Mittel/SD: 68,3/23,4 vs. 69,8/20,9) und Tabelle 04/Kopf (N 40/37). Abstract stützt Prozente (68,3 % vs. 69,8 %).
- V2: alle 6 korrekt. V3-Antwort: alle 6 mit Belegen (`table_06_cell_00_02/01`, Statistik arithmetic_mean/standard_deviation/count); nach Prüfungen bleiben Mittel/SD korrekt, Gruppengrößen werden verworfen (daher 4 triple + 2 V2&B6-mit-V3-falsch).
- B6: alle 6 resolved mit korrektem Wert, Refs `table:06/row:00/col:02|01` und `table:04/header`. Belegklasse E1.
- Statistik/Arm: count/mean/sd sauber getrennt, Arme aus Spalten. Zeitpunkt: keiner. Endpunkt: Completed treatment.
- Erste Ursache: keine (B6 korrekt).
- Kategorie: primär A (Spaltenkopf plus Zelle, saubere Tabelle). Beleg für funktionierende Strukturbindung bei eindeutigen Tabellen.

### 4.7 yun2024:112 comparator_group_size = 434,0 (PMC4319071)

- Kontext: Gemüseverzehr, Control. Quelle: Methods plus Tabelle 01 Kopf (SD24W/N = 93-Analogie hier: 459 vs. 434). V2 korrekt (434), V3 korrekt (Beleg `section_methods_008`), B6 resolved (Ref `table:01/header:r01c03`, Zeitpunkt baseline).
- Kategorie: primär A.

Muster: 7/7 strukturell lösbar, 2 Dokumente. Das zeigt: Wo Tabellen sauber sind, bindet B6 bereits korrekt. Der Engpass liegt nicht in dieser Bindung.

## 5. V3-exklusive Fälle (2, PMC4493951)

### 5.1 yun2024:130 intervention_group_size = 49,0 (H1)

### 5.2 yun2024:130 comparator_group_size = 50,0 (H2)

- Kontext: Haloperidol H1 (1 mg) vs. H2 (2 mg), PONV-Inzidenz. Dokument: dreiarmig H0 = 50, H1 = 49, H2 = 50 (eine Konversion, daher 149 statt 150).
- Quelle: Fließtext Results („50, 49, and 50 patients in groups H0, H1, and H2“) plus Tabelle 1 Kopf (n = 50/49/50).
- V2: keine Vorhersagezellen (leere Ausgabe). V3-Antwort: beide Gruppengrößen mit Beleg `section_results_027`, Statistik count. Prüfungen lassen sie durch.
- B6: beide conflicting (gleichstand gleicher Evidenz, Ref `section:methods/009`). Erstursache 49: `goldarm_nicht_erkannt` (nur comparator-Hypothese); 50: B6-Key vorhanden aber unentschieden.
- Statistik/Arm: count, H1/H2-Alias aus Methods. Zeitpunkt: keiner. Endpunkt: PONV.
- Kategorie: primär B (Arm-Alias H1/H2 aus Prosa auflösen, drei gleiche Zahlen 50/49/50 disambiguieren), sekundär A.

## 6. Wiederkehrende Muster

- V2-Stärke: Endpunkt- und Populationsauflösung aus Abkürzungen und Kontext (ETVR, BMI > 30, H1/H2). Genau dort verliert B6 (falsche Tabelle, Mehrdeutigkeit, Gleichstand).
- B6-Stärke: saubere Tabellenbindung (PMC4183415, PMC4319071-Teil). Kein Beleg für einen fehlenden generischen Struktur-Link, der 6+ Fälle in 3+ Dokumenten heilen würde.
- V3-Stärke: Precision durch Prüfungen (FP nur 2 auf 25), aber Recall-Verlust bei Events (leere Antwort bei 124, fehlende Events bei 123).
- Kein Muster erfüllt die Go-Bedingung (eine Komponente, mehrere Dokumente, ohne Sonderregeln).

## 7. Artefakte, Commits, Reproduktion

- Ausgang: `db69784`. Stufe 0: `c87bab3`. Dieser Stand: neuer Commit (siehe Log).
- Betroffene Dateien (neu): diese Datei, `docs/harness_v4/stufe1_diagnose_25.json`.
- Datenartefakte (nur lesend verwendet): `yun699_volltext_v2.jsonl`, `yun_test186.jsonl`, `predictions_nachzug_20261122.jsonl`, `model_run_dev40b_20261122/answers.jsonl`, `data/harness_v4/phaseB_b6g_dev379/resolution.json` und `evidence.json`, `phaseB_erstursache_vergleich/erstursachen.jsonl`, Volltexte `PMC4486927.md`, `PMC4493951.md`, `PMC4183415.md`, `PMC4319071.md`.
- Record-/Dokument-IDs: bereinigte 25 (Stufe 0), Dokumente u. a. PMC4486927, PMC4493951, PMC4183415, PMC4319071.
- Reproduktion: `PYTHONIOENCODING=utf-8 python scripts/v4_phaseB_erstursache_vergleich.py` (40er-Bilanz); 25er-Bilanz und Falllisten aus dem JSON-Artefakt mit identischer Zellregel (Toleranz 1e-6).
- Einschränkungen: nur 15 statt 32 Fälle untersuchbar; 25er-Set selbst enthält 24 Test-Records (Stufe-0-Befund); keine Doc-Hashes/DOI für Identitätsprüfung; Ursachenlabels der v4-Kette sagen wo, nicht warum.

## 8. Entscheidung

No-Go. Keine Stufe-3-Komponente ableitbar. Nächster Schritt ist die Entscheidungsvorlage für einen kontrollierten Modellversuch (Provider, exakter Modellname/Version, unveränderter Prompt mit Hash, Temperatur/Parameter, Seed, JSON-Schema, Request-/Response-Cache, Rohantworten, Cache-Key aus Modellversion plus Prompt-Hash plus Parametern plus Eingabe-Hash). Bis zur Freigabe keine neuen Modellaufrufe, keine neuen Heuristiken.
