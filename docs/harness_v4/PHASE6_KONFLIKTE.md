# Stufe 6 — Konfliktauflösung, Unterschrift-Absicherung, Kopfzeilen-Gruppengrößen (v4)

Stand: 23.11.2026 · Auftrag §4.6/§5.3 und §11 · Abnahme: Konflikte belegt
und aufgelöst, Unterschrift nur ohne Arm im Kopf, Kandidatenlücke bei
Gruppengrößen geschlossen, Zell-Recall und Precision erneut auf Dev gemessen.

Dev-Split: 379 Records, 1 471 Goldzellen, 3 032 Record-Felder. Kein
Modellaufruf, kein Netzzugang; Holdout und Validation unberührt. Laufzeit:
**57 s** je Lauf.

## 1. Was gebaut wurde

**Konfliktauflösung** (`harness_v4/resolution/`) wählt eine Zelle je Record
und Feld — oder ausdrücklich keine:

| Regel | Wirkung |
|---|---|
| Evidenzklasse | E1 (Zellstruktur) vor E2 (Satz) vor E3 (Definition aus anderer Stelle) |
| Kopfangabe | im Tabellenkopf ausgewiesene Gruppengröße (`N = 40`) schlägt Datenzellen |
| Endpunktzeile | Zeile, die den Endpunkt wörtlich nennt, schlägt Zeilen ohne Bezug |
| Endpunktbezug, Tabellenherkunft, Unterstützung | weitere Rangfolge |
| Plausibilität | Gruppengröße/Ereignisse ganzzahlig und nicht negativ, Streuung nicht negativ |
| Belegschwelle | ohne Endpunktzeile (mind. die Hälfte der Endpunktbegriffe) keine Entscheidung — außer bei Kopfangabe mit E1 |
| Gleichstand | `conflicting`, keine stille Auswahl |

**Unterschrift abgesichert:** Eine Armdefinition aus der Tabellenunterschrift
greift nur, wenn Kopf und Zeile keinen eigenen Arm nennen. Sonst bleibt die
Reparatur als `RepairAction` mit `found=false`,
`reason=kopf_nennt_eigenen_arm` protokolliert.

**p-Werte ausgeschlossen:** `Adjusted P value` war vorher ein „Mittelwert“;
p-Werte sind jetzt `unresolved` (`p_wert_ist_keine_zielgroesse`).

**Kandidatenlücke geschlossen:** Der Dokumentparser registriert jede Kopfzelle
mit eigener Source-ID (`#table:01/header:r01c02`), und der Tabellenpfad
erzeugt aus `N = 40` / `n = 37` eigene Kandidaten mit `declared=group_size`.
Der Binder übernimmt die Kopfangabe als Statistik, die Auflösung bevorzugt sie
gegenüber Datenzellen. Der Dokumentbericht wurde neu erzeugt; die
Strukturzahlen bleiben unverändert (120 Dokumente, 243 Tabellen,
20 611 Zellen).

## 2. Kandidatenebene

| Größe | vor Kopfzeilen-Kandidaten | nachher |
|---|---:|---:|
| Key-Recall (entschieden) | 0,3046 (448) | **0,3460** (509) |
| Precision (entschieden, werttreffend) | 0,4108 (838/2 040) | **0,4854** (1 163/2 396) |
| Key-Recall inkl. mehrdeutig | 0,4949 | **0,5432** |
| entschieden / mehrdeutig / ungelöst | 67 979 / 38 473 / 99 186 | 65 707 / 34 553 / 106 724 |
| E1 / E2 / E3 | 25 211 / 1 122 / 38 774 | 25 802 / 1 122 / 38 783 |

Die Kopfzeilen-Kandidaten erhöhen den Key-Recall um 0,041 und die Precision um
0,075. Die Gesamtzahl entschiedener Zuordnungen sinkt leicht
(67 979 → 65 707); für die Metriken ausschlaggebend sind die zusätzlichen
richtigen Gruppengrößen, nicht die Gesamtzahl.

## 3. Zellebene (Stufe 6)

| Größe | vorher | nachher |
|---|---:|---:|
| **Recall (eine Zelle je Feld)** | 0,0102 (15) | **0,0931** (137) |
| **Precision (Zelle)** | 0,0829 (15/181) | **0,4613** (137/297) |
| entschieden | 181 | 297 |
| offen (`conflicting`) | 1 406 | 1 290 |
| nicht gefunden | 1 445 | 1 445 |

Je Feld (Gold / Recall / entschieden / korrekt):

| Feld | Gold | Recall | entschieden | korrekt |
|---|---:|---:|---:|---:|
| intervention_group_size | 364 | 53 | 67 | 53 |
| comparator_group_size | 364 | 71 | 85 | 71 |
| intervention_mean | 163 | 4 | 13 | 4 |
| comparator_mean | 164 | 3 | 12 | 3 |
| intervention_standard_deviation | 137 | 3 | 11 | 3 |
| comparator_standard_deviation | 137 | 3 | 8 | 3 |
| intervention_events | 71 | 0 | 6 | 0 |
| comparator_events | 71 | 0 | 2 | 0 |

## 4. Was die Zahlen bedeuten

1. **Die Lücke war die Ursache, nicht die Auflösung.** Gruppengrößen sprangen
   von 0 auf 53 bzw. 2 auf 71 Treffer, die Zell-Precision von 0,083 auf 0,461.
   Der Recall verneunfacht sich (0,010 → 0,093), weil die richtige Zahl jetzt
   überhaupt als Kandidat existiert.
2. **Der Rest ist unverändert schwach.** Mittelwerte und Streuungen treffen
   weiter 4/13, 3/12, 3/11, 3/8; Ereignisse 0. Dort fehlt nicht die Zahl,
   sondern die Zeilen-/Zeitpunktbindung.
3. **Die Belegschwelle bleibt richtig.** Sie verhindert, dass eine Kopfangabe
   ohne Endpunktzeile oder eine zufällige Datenzelle als Ergebnis ausgegeben
   wird; 1 290 Felder bleiben offen statt falsch.
4. **Precision 0,46 heißt: fast jede zweite entschiedene Zelle ist falsch.**
   Das ist noch kein ausgabefähiges System, aber der Fehler ist jetzt
   lokalisierbar: falsche Zeile bei mehreren Zeitpunkten/Populationen.
5. **Kandidaten- und Zellebene bleiben getrennt.** 0,346 Key-Recall heißt
   „irgendein Kandidat mit richtigem Feld und Wert“; 0,093 heißt „die eine
   ausgegebene Zelle ist richtig“. Die Lücke zwischen beiden ist die
   Entscheidungsarbeit.

## 5. Grenzen

- **Nur `N =`/`n =` im Kopf.** Andere Formen (`n (%)`, „20 patients per group“)
  erzeugen keine Kopfzeilen-Kandidaten.
- **Eine Kopfangabe gilt für eine Kopfzelle.** Bei zusammengefassten Zellen
  kann dieselbe Gruppe mehrfach erscheinen; dedupliziert wird über Text und
  Wert, nicht über die Spaltenbreite.
- **Zeitpunkt wird nicht zur Auswahl genutzt** (yun699 annotiert keinen
  Zielwert).
- **Ein Feld, eine Zelle.** Mehrere Populationen/Zeitpunkte je Feld werden
  nicht getrennt ausgegeben.
- **Nur Dev.** Holdout und Validation bleiben unangetastet.

## 6. Abnahmekriterien

| Kriterium | Beleg | Status |
|---|---|---|
| Konflikte belegt und aufgelöst | `Conflict` mit Ursache, Kandidaten, Grund | erfüllt |
| Gleichstand bleibt offen | `test_gleichstand_wird_nicht_aufgeloest` | erfüllt |
| Evidenz vor Häufigkeit | `test_hoehere_evidenzklasse_gewinnt` | erfüllt |
| Unterschrift nur ohne Arm im Kopf | `test_unterschrift_gilt_nur_ohne_eigenen_arm_im_kopf` | erfüllt |
| p-Wert keine Zielgröße | `test_p_wert_ist_keine_zielgroesse` | erfüllt |
| Kopfangabe als Kandidat mit Kopf-Source-ID | `test_kopfangabe_wird_eigener_kandidat_mit_kopf_source_id` | erfüllt |
| Kopfangabe schlägt Datenzelle | `test_kopfangabe_schlaegt_datenzelle` | erfüllt |
| Key-Recall und Precision erneut gemessen | §2, §3 | erfüllt |
| Tests | 187 grün (3 neu) | erfüllt |

## 7. Empfehlung

Weiter mit der **Zeilenbindung**, nicht mit neuen Kopfzeilen-Formen:

1. Tabellenzeilen über den Zeilenindex ausrichten und den Endpunktvergleich
   auf Zeile plus Tabellenunterschrift beschränken (heute konkurrieren alle
   Zeilen einer Spalte).
2. Zeitpunkt aus der Zeile in die Auswahl aufnehmen (Baseline vs. Follow-up),
   auch ohne Goldannotation als Konsistenzregel.
3. Ereignisse prüfen: 0 von 71 — dort stehen Prozentwerte statt Zähler; das
   ist ein eigenes Kandidatenformat, kein Auflösungsproblem.

Das kostet keinen Netzlauf und keinen Modellaufruf. Ein neuer Korpus und die
Oracle-Experimente bleiben der letzte Schritt, wenn Zell-Recall und Precision
stabil über dem Kandidaten-Key-Recall (0,346) liegen.
