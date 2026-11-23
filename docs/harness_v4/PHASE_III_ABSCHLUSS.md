# Phase III – Rundenabschluss (negativ, B6g unveraendert)

Stand: 24.11.2026 · Alle drei Ursachen-Vorpruefungen abgeschlossen, keine
Pipeline-Aenderung offen, kein Modellaufruf, kein Netz.

## 1. Ergebnis in einem Satz

Keine der drei priorisierten Ursachen (P1 Satz-Statistik, P2 Kopf-Statistik,
P3 Kopf-/Caption-Arm) hat die Vorbedingung erfuellt – kein einziges Beispiel
fliesst mit einer minimalen Regel bis `resolved`. Die Runde wird mit
Negativ-Ergebnis geschlossen; B6g bleibt eingefroren.

## 2. Was geprueft wurde

| Ursache | Artefakt | Commit | Ergebnis |
|---|---|---|---|
| P1 Satz-Statistik | `PHASE_III_P1_VORPRUEFUNG.md` | `d3bd54c` | verworfen: Hypothesen falsch statt leer; `yun2024:138` braucht Rollen-Parsing; einzige `arm-ok`-Instanz ist Zitations-Artefakt (`yun2024:36`) |
| P2 Kopf-Statistik | `PHASE_III_P2_VORPRUEFUNG.md` | `2ed2019` | verworfen: Kopf traegt Arm, keine Statistik (`yun2024:208`); `1/2→mean`-Raten ohne Kopfbeleg |
| P3 Kopf-/Caption-Arm | `PHASE_III_P3_VORPRUEFUNG.md` | diese Runde | verworfen: bester Fall (`yun2024:21`) bindet korrekt, scheitert in Resolution an Zeilen-Endpunkt-Gleichstand; 16/17 Treffer aus einer Tabelle |
| P1/P3-mini Experiment | `PHASE_III_AUSWERTUNG_P1_P3MINI.md` | `18f9452` | end-zu-end ohne Gewinn, revertiert |

Fruehere Runden: Stufe 0–1 No-Go, Forensik-NO-GO, Ausnahmen-Ruecknahme
(`7ef37c`), Dokumentreferenz B6 (67 Docs, Median-Recall 0,0, `9c0a1b7`).

## 3. Strukturelle Einsichten (bleibend, ohne Umbau-Entscheidung)

1. **Fehler sind gepaart, nicht isoliert.** Die Tiefenbeispiele zeigen
   Arm+Statistik-Ausfaelle (`yun2024:138`), Arm+Zeilen-Ausfaelle
   (`yun2024:21`) und Hypothesen-Fehlbelegung statt Hypothesen-Leere.
   Einzelne Fallback-Regeln koennen dort prinzipiell nicht auf `resolved`
   kommen.
2. **Die Bindungskette endet haeufiger in der Resolution als im Binder.**
   `yun2024:21` beweist: korrekter Arm + korrekte Statistik genuegen nicht,
   wenn Zeilen den Endpunkt nicht tragen (22 identische Schluessel).
3. **Klumpung dominiert.** Top-2 Gold-Docs tragen 236/1471 Zellen; die
   P3-Treffer stammen zu 16/17 aus einer Tabelle; die P1-`arm-ok`-Klasse
   ist ein einziger Kandidat. Jede kuenftige Hypothese muss Klumpung
   ausweisen, sonst misst sie ein Dokument, kein Verfahren.
4. **FP-Leitplanke haelt.** 5 bereits falsch gebundene P1-Faelle,
   128 Regel-Hebelwirkung im P3-Test: Aufweichungen ohne Beleg gefaehrden
   Precision (287→271 nach Revert steht).

## 4. Eingefrorene Gueltigkeit

- B6-Referenz (`dokumentreferenz.json`, 67 Docs) und B6g-Code sind die
  einzige Wertungsgrundlage. Jede kuenftige Aenderung misst sich gepaart
  je Dokument dagegen; Pool-F1 allein zaehlt nicht.
- Checks grün bei Abschluss: `test_harness_v4_semantics.py` 20/20,
  `pruefe_report_patch.py` wirksam. Keine Quelldatei geaendert
  (nur `docs/`).

## 5. Empfehlung: Runde schliessen, naechste Hypothese schärfen statt bauen

1. **Diese Runde schliessen** (dieses Dokument): keine der drei Ursachen
   rechtfertigt Bauaufwand; Modell-Budget bleibt geschont.
2. **Naechste Runde nur mit Fehlerhypothese auf Resolutionsebene:**
   Der harte Restfehler ist die Zeilen-Endpunkt-Zuordnung in
   Mehr-Outcome-Tabellen (`yun2024:21`-Klasse: 22 gleiche Schluessel).
   Kandidat: Outcome-Block-Parsing (welche Zeilen gehoeren zu welchem
   Endpunkt). Das ist Tabellenstruktur-Arbeit und braucht vorab dieselbe
   Vorpruefung: ein Beispiel, das mit Blockwissen bis `resolved` kommt,
   sonst verwerfen.
3. **Alternativ Straffung des Claims:** B6 als Extraktions-Basis mit
   dokumentierter Negativ-Forensik festhalten und Performance-Arbeit
   ruhen lassen, bis ein neuer Hypothesenansatz mit belegtem Beispiel
   vorliegt. Kein Erfolg ohne Referenzvergleich.
