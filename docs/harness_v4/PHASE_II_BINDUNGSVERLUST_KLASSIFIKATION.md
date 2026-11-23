# Phase II – 819 Bindungsverluste: technische Klassifikation

Stand: 23.11.2026 · HEAD `c443234` · Read-only auf DB-Kopie/Artefakten, keine Modellaufrufe, keine Gold-/Matching-/Metrikveraenderung.

## 1. Was als Bindungsverlust zaehlt

Definition aus `ERSTURSACHE_UND_SYSTEMVERGLEICH.md` §1, offline verifiziert auf `data/harness_v4/phaseB_erstursache_vergleich/erstursachen.jsonl` (1.471 Zeilen):

- Goldwert steht im Dokumenttext (`gold_in_text == true`), kein Quellenverlust.
- Mindestens ein Wertkandidat mit Goldwert (`value_candidates_total > 0`), kein Kandidatenverlust.
- Kein entschiedener Kandidat traegt Goldfeld und Goldwert (`key_candidates_total == 0`).

Nachrechnung in dieser Sitzung: 1.471 Zeilen, davon 819 mit dieser Filterung, Summenkontrolle 363+158+111+52+47+39+30+19 = 819. Drei weitere Zellen ohne entschiedenen Goldkandidaten haben keinen Textbeleg und gehoeren zum Quellenverlust (Differenz zu 958 ohne Schluessel: 100 Quelle + 39 Kandidat + 819 Bindung).

Jeder der 819 ist damit ein finaler False Negative der B6-Kette: keine Zelle, kein Treffer, direkter Recall-Verlust. Es gibt keine „harmlosen Zwischenzustaende“ in dieser Menge; die Unterscheidung liegt nur darin, ob die Ursache technisch loesbar und messbar ist.

## 2. Wo sie in der Pipeline entstehen

Referenz: `research_agent/harness_v4/semantics/binder.py`, `candidates/generators.py`, `evidence/`, `resolution/resolve.py`, `document/build.py`.

| Erstursache | Zellen | Pipeline-Ort | Verlorene Information |
|---|---|---|---|
| `semantik_ohne_hypothese` (363) | 44,3 % | Phase 4 `_arm`/`_statistic`: Kandidat ohne Hypothese, Rueckfall `arm_fehlt` + `statistik_fehlt` | Arm- und Statistikbezug des Wertes |
| `goldstatistik_nicht_erkannt` (158) | 19,3 % | Phase 4 `_statistic`: Satz/Kopf/Zeile nennt Statistikwort nicht (157/158 Prosa/gemischt) | Statistikart (v.a. Mean, Events, SD) |
| `goldarm_nicht_erkannt` (111) | 13,6 % | Phase 4 `_arm` + `_build_arm_aliases`/`_arms_in` + `_n_over_n_arm` | Arm (Intervention vs. Comparator steckt nicht in Zeile/Kopf) |
| `feld_anders_gebunden` (52) | 6,3 % | Phase 4 Bindungsentscheidung: gemeinsamer Kandidat auf falsches Feld gebunden | Feldzuordnung bei korrekter Arm-/Statistik-Erkennung |
| `bindung_mehrdeutig_statistik` (47) | 5,7 % | Phase 4 `_statistic`: `mehrere_arten_im_satz` (41 Prosa) | Eindeutigkeit der Statistikart |
| `bindung_mehrdeutig_arm` (39) | 4,8 % | Phase 4 `_arm`: `mehrere_arme_in_hypothesen` / Caption/Mehrfachnennung | Eindeutigkeit des Arms |
| `hypothese_ohne_goldbezug` (30) | 3,7 % | Phase 4 Hypothesenebene: Hypothesen vorhanden, keine traegt Goldarm/-statistik | Anschlussfaehige Hypothese |
| `arm_statistik_getrennt` (19) | 2,3 % | Phase 4 Zusammenfuehrung: Arm und Statistik auf verschiedenen Hypothesen | Gemeinsamer Traegerkandidat |

Erzeugungspfad (aus Bericht §1.1, hier nur Einordnung): ohne Hypothese verteilt auf Tabelle (135) und Prosa (182); fehlende Statistik fast nur Prosa/gemischt; fehlender Arm ueberwiegend Prosa/gemischt; reine Endpunktpfad-Kandidaten kommen in den 819 nicht vor. Das heisst: Es fehlt meist nicht an Zahlen (Pfade Prosa 1.525, Tabelle 1.213, Endpunkt 464 Wertkandidaten), sondern an der Feldzuordnung.

## 3. Verlustarten und Beispiele

- Typ S0 ohne Hypothese (363): z.B. `yun2024:116 comparator_mean 70.0`, `yun2024:117 comparator_mean 15.4` (keine Hypothese). Kandidat existiert als Zahl, aber weder Arm noch Statistik ableitbar.
- Typ S1 Statistik fehlt (158): z.B. `yun2024:114 comparator_sd 1.67`, `yun2024:138 intervention_events 32.0`. Satz liefert Zahl/Arm, aber kein Statistikwort.
- Typ A1 Arm fehlt (111): z.B. `yun2024:116 comparator_group_size 10.0`, `yun2024:122 comparator_group_size 93.0`. Statistik erkannt, Arm in keiner Hypothese.
- Typ B Bindung (138 = 52+47+39): Entscheidungsebene erreicht, aber falsch oder mehrdeutig gebunden, z.B. `yun2024:110 intervention_group_size 459.0` (anders gebunden), `yun2024:110/111 intervention_mean 2.5` (Arm mehrdeutig), `yun2024:358 group_size 287.0` / `yun2024:359 mean 4.1` (Statistik mehrdeutig).
- Typ H getrennt/ohne Bezug (49 = 30+19): Hypothesen vorhanden, aber unbrauchbar verteilt, z.B. `yun2024:150 mean 0.25`, `yun2024:263 events 79.0`.

## 4. Systematisch oder dokumentabhaengig

Offline-Zaehlung dieser Sitzung auf `erstursachen.jsonl`:

- 819 Zellen auf 64 von 67 Dokumenten (fast flaechendeckend, nicht 1–2 Ausreisser).
- Konzentration: Top-2 Dokumente tragen 182 Zellen (PMC3475525: 96, PMC5459456: 86), Top-11 tragen 413 von 819 (50,4 %).
- Breite je Ursache: `semantik_ohne_hypothese` 44 Dokumente, `goldarm_nicht_erkannt` 23, `goldstatistik_nicht_erkannt` 22, `feld_anders_gebunden` 14, `bindung_mehrdeutig_arm` 14, `bindung_mehrdeutig_statistik` 10, `hypothese_ohne_goldbezug` 10, `arm_statistik_getrennt` 9.
- Feldverteilung: Gruppengroessen 282 (153+129), Mittelwerte 232 (112+120), Streuungen 201 (93+108), Ereignisse 104 (54+50). Kein reines Feldproblem.

Deutung: systematische Schwaechen (Satz-Semantik, Arm aus Zeile/Kopf) plus dokumentseitige Verstaerkung durch Tabellenstile mit nackten Zahlen und Prosa ohne Statistikwort. Top-Dokumente sind Kandidaten fuer gezielte Regressionstests, nicht fuer Optimierung auf Einzel-Records.

## 5. Welche Verluste wirken auf Precision/Recall/F1

- Alle 819 sind FN der B6-Kette und druecken Recall und F1 direkt (B6 Zell-Recall 0,0999 auf Dev 379).
- Precision-Effekt ist indirekt: Werden sie falsch geschlossen, entstehen FP (B6 Precision 0,5385 darf nicht fallen). Deshalb gilt: jede Korrektur braucht Entscheidungs-Precision als Leitplanke (B-Regel: Key-Recall ≥ 0,3460, Zell-Precision ≥ 0,4613).
- Externe Evidenz aus dem 40er-Slice (`ERSTURSACHE_UND_SYSTEMVERGLEICH.md` §5.2): Auf 72 Bindungsverlusten treffen V2/V3 ueberproportional gerade dort, wo B6 keine Hypothese hat (`semantik_ohne_hypothese`: V2 18/29, V3 18/29). Das belegt: Diese Klasse ist prinzipiell loesbar (Modellpfad loest sie zu ~62 %), ohne dass die B6-Regelkette sie erreicht.
- Umgekehrt sind `arm_statistik_getrennt` (19) und `hypothese_ohne_goldbezug` (30) klein und hypothesenseitig fragmentiert; dort ist kein direkter F1-Hebel ohne neue Hypothesenquelle belegt.

## 6. Priorisierte Liste (technisch loesbar, F1-relevant)

Prioritaet nach: Groesse x Belegter Loesungsweg x Begrenztes Regressionsrisiko.

1. P1 Satz-Statistik (Teil von `goldstatistik_nicht_erkannt`, 158; Fokus Prosa/gemischt 157): Hypothese: `_statistic` liest Statistikwort nur aus Satz, wenn genau eine Art im Satz steht; Saetze mit impliziter Statistik („Group A: 12.4 (2.1)“) bleiben leer. Kleinste Aenderung: satzinterne Rollen-/Klammer-Heuristik nur fuer Prosa-Kandidaten, hinter bestehenden Kopf-/Zeilenregeln. Testbar offline auf vorhandenen Kandidaten.
2. P2 Tabellen-Zahl ohne Hypothese (Teil von `semantik_ohne_hypothese`, 135 Tabellen): Hypothese: nackte Tabellenzahl ohne deklarierte Statistik bekommt keine Hypothese, obwohl Kopfpfad/Zellrolle (N = …, Mean (SD), n/N) die Art traegt. Kleinste Aenderung: Kopfpfad-/Zellrollen-Fallback nur wenn Hypothese leer, keine Aenderung an Aufloesung. Betrifft v.a. Gruppengroessen (69+67 ohne Hypothese).
3. P3 Arm aus Caption/Kopfzeile verallgemeinern (Teil von `goldarm_nicht_erkannt`, 111; Tabellen nur 17): Hypothese: `_n_over_n_arm` greift nur fuer n/N-Tabellen; Prosa-/Mischfaelle mit Arm nur in Caption/Kopf bleiben arm-los. Kleinste Aenderung: Caption-/Kopf-Arm als schwache Hypothese nur wenn `_arm` sonst leer, Gleichstand bleibt offen.
4. Zurueckgestellt: `feld_anders_gebunden` (52) und Mehrdeutigkeiten (86) erst nach P1–P3, weil Aufloesungsaenderungen das kleinste Segment (138) betreffen und hohes FP-Risiko tragen. `arm_statistik_getrennt`/`hypothese_ohne_goldbezug` (49) erst mit neuer Hypothesenquelle.

Nicht angefasst: Quellenverlust (100, kein Textbeleg) und Kandidatenverlust (39, Pfadluecke) ausserhalb dieser 819; sie sind dokumentiert, aber nicht Teil des Bindungs-Hebels.

## 7. Reproduzierbarkeit dieser Klassifikation (ohne Netz)

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_erstursache_vergleich.py
# plus read-only Zaehlung in dieser Datei §4 auf data/harness_v4/phaseB_erstursache_vergleich/erstursachen.jsonl
pytest research_agent/tests/test_harness_v4_*.py research_agent/tests/test_harness_v3_*.py -q
python scripts/pruefe_report_patch.py
```

Quellen: `FEHLERKETTENANALYSE.md`, `ERSTURSACHE_UND_SYSTEMVERGLEICH.md`, `data/harness_v4/phaseB_erstursache_vergleich/{bericht.md,erstursachen.jsonl,zusammenfassung.json}`, `research_agent/harness_v4/semantics/binder.py`, `PROJEKTSTAND.md`.
