# Harness v4 — Entwicklungsbericht

Stand: 23.11.2026 · Dev-Split: 379 Records, 1 471 Goldzellen, 3 032 Record-Felder
· kein Modellaufruf, kein Netzzugang, Gold/Matching/Splits unverändert.

Dieser Bericht fasst zusammen, **was v4 erreicht hat**, **wie es umgesetzt
wurde** und **welche Fehler dabei passiert sind** — auch die eigenen. Die
Detailbelege stehen in `PHASE0_AUDIT.md` bis `PHASE6_KONFLIKTE.md`; hier steht
die durchgehende Linie.

## 1. Ausgangslage

v3 erreichte auf dem eingefrorenen Holdout 199 TP / 101 FP / 265 FN,
Precision 0,6633, Recall 0,4289, F1 0,5209. Diese Zahl wurde in Phase 0 aus
den gespeicherten Antworten exakt reproduziert — sonst wäre jede Diagnose auf
einem anderen Stand gewesen.

Die Diagnose fand **167 verlorene Goldzellen** (nicht 172, siehe §5). Die
größten Posten: Armzuordnung ohne Kopfhierarchie (17 Fälle), fehlende
Prosa-Kandidaten, Zeilen ohne Endpunktbezug und Gruppengrößen, die nur im
Tabellenkopf stehen.

Leitplanken für den ganzen Umbau: v4 ist ein eigenes Paket
(`research_agent/harness_v4/`), v3 bleibt unangetastet, Gold, Matchingregeln,
Splits und Metrikdefinitionen werden nicht geändert, Holdout und Validation
werden nicht zur Entwicklung benutzt. Jeder Schritt endet mit Artefakt,
Messung und Commit.

## 2. Umsetzung Stufe für Stufe

| Stufe | Commit | Artefakt | Kern | Ergebnis auf Dev 379 |
|---|---|---|---|---|
| 0 Audit | `314fdb5` | `data/harness_v4/phase0/` | Verluste einzeln belegen, Holdout-Zahl reproduzieren | 167 Verluste, Holdout F1 0,5209 bestätigt |
| 1 Dokumentmodell | `d04593d` | `phase1/dokumentmodell.json` | Kopfhierarchie, Fortsetzungssegmente, Source-ID je Zelle/Kopfzeile/Zeile/Fußnote | 120/120 Dokumente geprüft, 243 Tabellen, 20 611 Zellen, 117 mehrstufige Köpfe |
| 2 Retrieval | `ea34b94` | `phase2/retrieval.json` | fünf Kanäle, Query-Expansion, Recall-Audit | Wert-Recall 0,8715, Kontext-Recall 0,5024 |
| 3 Kandidaten | `eb0e3f3` | `phase3_candidates_dev379/` | vier Pfade (Tabelle, Prosa, Endpunkt, Audit), Vereinigung, Ablation | Wert 0,8926, Arten 0,4487, Key 0,3712, 205 638 Kandidaten |
| 4 Semantik | `ab27a98` | `phase4_semantics_dev379/` | Arm, Statistik, Zeitpunkt, Population, Einheit, Endpunkt binden; entscheiden statt raten | Key 0,1387, erreichbar 0,4997, Precision 0,3083 |
| 5 Evidenz | `e055935` | `phase5_evidence_dev379/` | E1/E2/E3-Belege, ArmIndex, satzinterne Paarung, Reparaturen | Key 0,3046, Precision 0,4037, 5 328 Reparaturen |
| 6 Konflikte | `bca2fa4` | `phase6_resolution_dev379/` | eine Zelle je Feld, belegte Rangfolge, offener Gleichstand, Unterschrift-Guard | Zell-Recall 0,0102, Zell-Precision 0,0829 |
| 6b Kopfzeile | `504797d` | `phase6_resolution_dev379/` (neu) | Kopfzellen als Source-IDs, `N = 40` als Kandidat, Kopfangabe schlägt Zelle | **Zell-Recall 0,0931, Zell-Precision 0,4613** |

### 2.1 Dokumentmodell

Der v3-Parser hielt eine zusammengefasste Kopfzeile („Intervention“ über
mehreren Spalten) für eine Datenzeile, weil `_is_header_row` eine belegte Zelle
je Wertspalte verlangt. v4 befördert höchstens zwei führende Textzeilen zur
Kopfzeile (mindestens zwei belegte Zellen, eine Lücke, keine Zahl) und vererbt
jede belegte Kopfzelle nach rechts. Jede Zelle bekommt dadurch einen
`header_path` wie `["Intervention", "Mean"]`.

Zusätzlich: Fortsetzungssegmente aus `(continued)` und wiederholter Kopfzeile,
und **eine auflösbare Source-ID je Einheit** — Tabelle, Kopfzeile, Kopfzelle,
Datenzeile, Zelle, Fußnote. Der Beleg einer Zahl ist damit immer bis zur
Textstelle zurückführbar.

### 2.2 Kandidaten und Bindung

Die Kandidatengenerierung ist recall-first: vier Pfade erzeugen mögliche
Zahlen, die Vereinigung ist die Obergrenze. Phase 3 zeigte, dass die Union
deutlich stärker ist als jeder Pfad allein (Wert 0,893 gegen 0,661 Prosa).

Phase 4 entscheidet dann semantisch: Arm, Statistik, Zeitpunkt, Population,
Einheit und Endpunkt werden aus Kopf, Zeile, Satz und Tabellenunterschrift
gebunden. Kandidaten entscheiden nie selbst.

### 2.3 Evidenz und Konflikte

Jede Zuordnung erhält eine Evidenzklasse: **E1** Zellstruktur, **E2** Satz,
**E3** Zusammensetzung aus einer Definition an anderer Stelle. Die Auflösung
wählt danach — nicht nach Häufigkeit. Eine Zahl, die oft im Dokument steht, ist
nicht deshalb richtig.

Bei Gleichstand wird **nicht** geraten: das Feld bleibt `conflicting` mit
beiden Werten und Quellen. Eine Belegschwelle verlangt, dass die Zeile den
Endpunkt wenigstens zur Hälfte nennt; sonst bleibt das Feld offen.

### 2.4 Kopfzeilen-Gruppengrößen (die entscheidende Korrektur)

Die Zellmetriken von Stufe 6 waren zunächst katastrophal (Recall 0,0102). Die
Ursache war nicht die Auflösung, sondern die Kandidaten: **728 von 1 471
Goldzellen sind Gruppengrößen, die nur im Tabellenkopf stehen**
(`Intervention (N = 40)`) und in keiner Datenzelle existieren. Der Parser
registriert deshalb jede Kopfzelle mit eigener Source-ID
(`#table:01/header:r01c02`), der Tabellenpfad liest `N =`/`n =` als Kandidat
mit `declared=group_size`, der Binder übernimmt die Kopfangabe als Statistik,
und die Auflösung bevorzugt sie gegenüber Datenzellen.

Ergebnis: Zell-Recall 0,0102 → **0,0931**, Zell-Precision 0,0829 → **0,4613**,
Kandidaten-Key-Recall 0,3046 → **0,3460**. Gruppengrößen allein: 0 → 53
(Intervention) und 2 → 71 (Comparator) Treffer.

## 3. Ergebnisse im Überblick

| Messgröße | v3 (Holdout) | v4 Dev 379 |
|---|---:|---:|
| Precision | 0,6633 | 0,4613 (Zelle) |
| Recall | 0,4289 | 0,0931 (Zelle) |
| F1 | 0,5209 | nicht aussagekräftig (eine Zelle je Feld) |
| Kandidaten-Key-Recall | — | 0,3460 |
| Kandidaten-Precision | — | 0,4854 |
| entschieden / offen / nicht gefunden | — | 297 / 1 290 / 1 445 |

Die Zahlen sind **nicht direkt vergleichbar**: v3 liefert Antworten, v4 liefert
eine belegte Zelle je Record und Feld. Der Vergleich zeigt den Fortschritt der
Bindung, nicht die Endgüte.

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

## 4. Was gut funktioniert hat

1. **Evidenz statt Häufigkeit.** Die Rangfolge E1 > E2 > E3 mit Endpunktzeile,
   Endpunktbezug und Tabellenherkunft ist nachvollziehbar und in jedem Konflikt
   begründet.
2. **Offene Konflikte statt stiller Auswahl.** 1 290 Felder bleiben sichtbar
   offen; nichts wird überschrieben.
3. **Provenienz bis zur Textstelle.** Jede Entscheidung nennt Source-IDs;
   Kopfzellen sind seit Stufe 6b eigene, auflösbare Quellen.
4. **Diagnose vor Umbau.** Die Phase-0-Matrix zeigte, welche Verluste wirklich
   existieren; die spätere Kopfzeilen-Lücke war darin angelegt.
5. **Messung nach jedem Schritt.** Jede Stufe hat eine Zahl und ein Artefakt;
   keine Stufe wurde „gefühlt“ abgenommen.

## 5. Fehler, Irrwege und Korrekturen

### 5.1 Falsche Verlustzahl (Phase 0)

Die erste Zählung ergab 172 Verluste. Die Einzelfallmatrix zeigte 167; fünf
Fälle waren Doppelzählungen über mehrere Prüfungen. **Korrektur:** die Matrix
ist die Wahrheit, nicht die Summe der Prüfungen.

### 5.2 Kopfzeile als Datenzeile (v3, Phase 1)

`_is_header_row` verlangte eine belegte Zelle je Wertspalte. Bei
zusammengefassten Köpfen („Intervention“ über zwei Spalten) war die Lücke leer,
die Zeile wurde Datenzeile, die oberste Armebene ging verloren (17 Fälle).
**Korrektur:** Kopfzeilen-Erkennung mit Lücken und Vererbung nach rechts,
`header_path` je Zelle.

### 5.3 Fortsetzungstabellen ohne Grenze (Phase 1)

v3 führte `Table 2 (continued)` zusammen und verlor die Segmentgrenze; Zeilen
wurden falsch zugeordnet. **Korrektur:** Segmente aus Caption und wiederholter
Kopfzeile rekonstruieren.

### 5.4 Substring-Arme (Phase 4)

Die Armerkennung suchte Teilstrings; „Intervention“ traf auch
„Intervention*“-Varianten und Wörter, die nur ähnlich beginnen.
**Korrektur:** Wortgrenzen und normalisierte Armterme.

### 5.5 Häufigkeit als Tiebreaker (Phase 6, verworfen)

Bei gleichem Rang sollte Unterstützung entscheiden. Der Test wählte damit
**0,5** (ein oft genanntes p-Wert-Fragment) statt **68,3** (der Mittelwert).
**Korrektur:** Häufigkeit ist kein Beleg; Unterstützung bleibt nur ein
nachgeordnetes Kriterium, nie das ausschlaggebende.

### 5.6 E2 zu hoch bewertet (Phase 6)

Satzgepaarte Gruppengrößen (E2, Wert 5,0) verdrängten korrekte Tabellenzellen
(E1, Wert 40). **Korrektur:** E2 unter E1; die Evidenzklasse entscheidet vor
allen Feinheiten.

### 5.7 p-Wert als Zielgröße (Phase 6)

`Adjusted P value` wurde als Mittelwert gelesen. p-Werte sind keine
Zielgrößen. **Korrektur:** `p_wert_ist_keine_zielgroesse`; 36 Kandidaten
weniger, Nenner 2 076 → 2 040.

### 5.8 Unterschrift-Arm zu breit (Phase 6)

Die Armdefinition aus der Tabellenunterschrift galt auch für Zellen, die im
Kopf bereits einen eigenen Arm nennen, und überschrieb ihn. **Korrektur:**
Guard `kopf_nennt_eigenen_arm`; die Unterschrift gilt nur für Zellen ohne
eigenen Arm, sonst wird die Reparatur mit `found=false` protokolliert.

### 5.9 Erwartung an Fußnoten-Reparaturen (Phase 5)

Angenommen war, Armdefinitionen stünden vor allem in Fußnoten. Der Korpus hat
**keine** armdefinierenden Fußnoten: Stufe-3-Reparaturen 0, Stufe 5: 1 414,
Stufe 7: 3 914. **Korrektur:** Die Erwartung wurde fallen gelassen, nicht die
Regel; die Reparatur bleibt für andere Korpora verfügbar.

### 5.10 Eigener IndentationError (Stufe 6b)

Beim Einfügen des Kopfzeilen-Blocks in `candidates/generators.py` rutschte eine
Zeile um vier Ebenen zu weit ein; pytest brach bei der Collection ab. Der
Fehler war rein mechanisch, die Tests deckten ihn sofort auf.
**Korrektur:** Einrückung korrigiert, drei neue Tests ergänzt (Kopfangabe als
Kandidat, Kopfangabe schlägt Zelle, Kopfangabe ohne Endpunktzeile), 187 Tests
grün.

### 5.11 Fehlende Kopfzellen-Identität (Stufe 6b)

Vorher gab es nur eine Source-ID für den ganzen Kopfblock. Eine Zahl wie
`N = 40` war damit nicht bis zur Kopfzelle zurückführbar. **Korrektur:**
`#table:01/header:r01c02` je belegter Kopfzelle, registriert in
`document.sources`, Dokumentbericht neu erzeugt (Strukturzahlen unverändert).

## 6. Grenzen

- **Nur Dev.** Holdout und Validation wurden nicht zur Entwicklung benutzt.
- **Keine Supplemente**, JATS ungetestet.
- **Zeitpunkt, Population und Statistik** sind in yun699 nicht annotiert und
  deshalb nicht direkt messbar.
- **Ein Feld, eine Zelle.** Mehrere Populationen oder Zeitpunkte je Feld werden
  nicht getrennt ausgegeben.
- **Ereignisse 0/71:** Dort stehen Prozentwerte statt Zähler — ein fehlendes
  Kandidatenformat, kein Auflösungsproblem.
- **Kandidaten- und Zellebene bleiben getrennt.** 0,346 Key-Recall heißt
  „irgendein Kandidat passt“, 0,093 heißt „die eine Ausgabe ist richtig“.

## 7. Reproduktion

```bash
cd "D:/daswu/AIResearch"

# Dokumentmodell (Phase 1)
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phase1_dokumentbericht.py

# Kandidaten (Phase 3)
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli candidates \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phase3_candidates_dev379

# Evidenz (Phase 5)
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli evidence \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phase5_evidence_dev379

# Auflösung (Phase 6)
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.harness_v4.cli resolve \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phase6_resolution_dev379

# Tests
PYTHONIOENCODING=utf-8 .venv/bin/python -m pytest \
  research_agent/tests/test_harness_v4_*.py research_agent/tests/test_harness_v3_*.py -q
```

Laufzeit: Kandidaten und Evidenz je ca. 60 s, Auflösung ca. 57 s, Tests ca. 2 s.

## 8. Empfehlung

Weiter mit der **Zeilenbindung**, nicht mit neuen Kopfzeilen-Formen:

1. Tabellenzeilen über den Zeilenindex ausrichten und den Endpunktvergleich auf
   Zeile plus Tabellenunterschrift beschränken.
2. Zeitpunkt aus der Zeile als Konsistenzregel aufnehmen (Baseline vs.
   Follow-up), auch ohne Goldannotation.
3. Ereignisse als eigenes Kandidatenformat prüfen (Prozent vs. Zähler).

Kein Netzlauf, kein Modellaufruf. Neuer Korpus und Oracle-Experimente erst,
wenn Zell-Recall und Precision stabil über dem Kandidaten-Key-Recall (0,346)
liegen.
