# Harness zuerst, Mensch danach - Architekturpruefung

Stand 2026-12-11. Leitfrage: Arbeitet der Harness autonom und prueft der
Mensch nur noch schnell?

## Soll

1. Der Harness liest jede Studie und **traegt das Ergebnis als Zeile ein**
   (Werte, woertlicher Beleg, Tabellenkopf, Armnamen, Pruefbefunde).
2. Der Mensch sieht Zeile und markierte Belegstellen und entscheidet:
   freigeben, korrigieren, ablehnen.
3. In den Pool zaehlen nur freigegebene Zeilen.

## Ist (vor dieser Aenderung)

| Baustein | Stand | passt zum Soll? |
|---|---|---|
| Produktiver Hybrid-Lauf (`meta/orchestrator.py`, `_hybrid_lauf`, `_review_zustand`) | Modell-Extraktion (`TabellenLeser`), Zitatpruefung, Armpruefung, dann Zeilen mit `entscheidung = offen` | ja |
| UI-Demo-Korpus (`scripts/baue_ui_demo_20261210.py`) | **ohne Modell** gebaut: nur Regelleser und Prozent-Rueckrechnung; `pass2` leer | nein - zeigt nicht die Architektur |
| Harness v3 (`harness_v3 model-run`) | eigener Mess- und Benchmarkpfad; Antworten in `answers.jsonl`, keine Verbindung zum Review-Zustand | nein |
| Review-UI | Modellergebnis nur als Vorschlag; Mensch muss uebernehmen und anlegen; Feldspruenge (n im Kopf) nur fuer bestehende Zeilen | nein |
| Manuell angelegte Zeile (`_neue_zeile`) | gilt sofort als `human_edited` (freigegeben) | Sonderfall: Mensch erfasst selbst |
| Pool (`_zustand_json`) | nur `FREIGABEN` | ja |

## Aenderung

- `research_agent/meta/review_harness.py`: `trage_ein` macht aus
  gespeicherten Harness-Antworten **offene Zeilen** (Quelle
  `harness_modell`) mit Beleg-Span, Kopf-Span, Armnamen aus dem Kopf und
  Pruefbefunden. Nicht eingetragen: Studien mit vorhandener Zeile,
  "Keine Primaerstudie", "Andere Fragestellung", unvollstaendige oder
  mehrdeutige Antworten - jeweils mit Grund im Bericht.
- `scripts/harness_zeilen_eintragen.py <lauf> [--schreiben]`: Trockenlauf
  oder Eintrag; Bericht `berichte/harness_eintrag_<datum>.json`.
- Review-UI: bei Harness-Zeilen keine Vorschlagsboxen mehr; Quelle
  "Harness (Modell), vom Menschen zu pruefen".

UI-Demo: 4 offene Zeilen eingetragen (PMC13723177, PMC12691621,
PMC12922267, PMC11080087), 31 mit Grund uebersprungen; Pool unveraendert
k = 5, bis der Mensch freigibt.

## Was fuer das Soll noch fehlt

1. **Harness im Lauf statt nachtraeglich.** Heute: Netzlauf per Skript,
   danach Eintrag per Skript. Im Soll ruft der Lauf den Harness selbst auf
   und schreibt die Zeilen. Das betrifft `meta/orchestrator.py` (Vorpruefung)
   und ist eine produktive Aenderung - nur mit Freigabe.
2. **Kopfpruefung im Lauf.** `review_pruefung` laeuft nur in der UI. Im
   Lauf koennte sie Zeilen mit Fehlerbefund markieren, bevor der Mensch sie
   sieht (die UI tut das heute beim Anzeigen).
3. **Belegsuche des Harness.** Bei PMC10902989 kam die Delirium-Zeile nicht
   in den Prompt; das Modell konnte nichts finden.
4. **Zeitpunkt-Pruefung.** PMC13496124: Modell waehlt die 7-Tage-Zeile statt
   der primaeren ITT-Zeile; keine Pruefung erkennt das.
5. **Ueberstimmen der Sperre.** Drei Zeilen mit Fehlerbefund sind mit der
   Notiz "n" freigegeben. Eine einbuchstabige Begruendung reicht heute; fuer
   "schnell pruefen" ist das zu billig.
