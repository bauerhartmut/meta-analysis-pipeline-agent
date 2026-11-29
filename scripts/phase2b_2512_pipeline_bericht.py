#!/usr/bin/env python3
"""Bericht zum Pipeline-Lauf (Phase 2B): Extraktion und Abgleich gegen Gold."""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
DATEN = BASE / "daten"


def main() -> int:
    lauf = json.loads((DATEN / "pipeline_extraktion.json").read_text(encoding="utf-8"))
    ab = json.loads((DATEN / "pipeline_abgleich.json").read_text(encoding="utf-8"))
    probe = json.loads((DATEN / "probe_s001.json").read_text(encoding="utf-8"))

    L, add = [], None
    add = L.append
    add("# Phase 2B: Lauf der Projekt-Pipeline auf den sieben Primaerstudien")
    add("")
    add("Ziel: die Meta-Analyse von 2512.01431 nicht mit Audit-Skripten, sondern")
    add("mit der Effekt-Extraktion der Projekt-Pipeline rekonstruieren.")
    add("")
    add("Aufbau: lokale Volltexte (keine Suche, kein Netzzugriff ausser dem")
    add("Modellaufruf), Kette wie im Orchestrator (`save_source_text` ->")
    add("Tabellenbloecke -> `EffectExtractor`), Modell `gwdg/qwen3.5-397b-a17b`,")
    add("eine Lesung je Dokument (kein Doppelpass).")
    add("")
    add("## Befund 1: die Produktionseinstellung liest die Ergebnisse nicht")
    add("")
    add("Mit dem Standardbudget von 24.000 Zeichen lieferte S001 **0 Zeilen**.")
    add("Ursache ist die Textauswahl, nicht das Modell: Der Volltext hat 135.120")
    add("Zeichen, der Ergebnisabschnitt mit den Compliance-Werten liegt bei Zeichen")
    add("19.429 - im gewaehlten Fenster kommt `67.52` **null** mal vor.")
    add("")
    add("Gegenprobe: derselbe Prompt mit einem Fenster, das die Stelle enthaelt,")
    add(("liefert **%d Zeilen**, darunter den Gesamtwert `7.61` mit KI "
         "`[4.66; 10.56]` - exakt Tabelle 1 der Primaerstudie.") % len(probe["zeilen"]))
    add("")
    add("## Befund 2: mit groesserem Fenster extrahiert die Pipeline, rekonstruiert")
    add("## die Meta-Analyse aber nicht")
    add("")
    add("Mit 60.000 Zeichen Budget:")
    add("")
    add("| Dokument | extrahierte Zeilen | davon in g konvertierbar |")
    add("|---|---:|---:|")
    for sid, z in ab["dokumente"].items():
        add("| %s | %d | %d |" % (sid, z["zeilen"], z["konvertierbar"]))
    add("| **gesamt** | **%d** | **%d** |" % (ab["zeilen_gesamt"], ab["konvertierbar"]))
    add("")
    add("Abgleich gegen die zwoelf Gold-Effekte (Konversion wie im Review:")
    add("MD/SE -> t -> d, OR -> d, danach J-Korrektur):")
    add("")
    add("- Gold-Effekte mit einer konvertierbaren Pipeline-Zeile: **%d/%d**"
        % (ab["mit_pipeline_zeile"], ab["gold_effekte"]))
    add("- davon innerhalb 1 %% des Gold-g: **%d/%d**"
        % (ab["exakt_rekonstruiert_1pct"], ab["gold_effekte"]))
    add("")
    add("| Studie | Rep | Outcome (Gold) | g Gold | g Pipeline | Abweichung |")
    add("|---|---|---|---:|---:|---:|")
    for e in ab["paare"]:
        add("| %s | %s | %s | %.4f | %s | %s |" % (
            e["studie"], e["report"], e["gold_outcome"],
            e["gold_g"],
            "-" if e["pipeline_g"] is None else "%.4f" % e["pipeline_g"],
            "-" if e["delta_g"] is None else "%.4f" % e["delta_g"]))
    add("")
    add("## Was die Pipeline richtig gelesen hat")
    add("")
    add("Fuer S007 traf sie die beiden Regressionswerte des Reviews exakt:")
    add("`0.26` (SE `0.95`) und `-0.52` (SE `0.62`). Fuer S001 traf sie die")
    add("Truthful-Bedingung (`3.48 [0.82; 6.14]`), nicht aber den Gesamtwert")
    add("(`7.61`), den das Review gepoolt hat.")
    add("")
    add("## Warum die Rekonstruktion scheitert")
    add("")
    add("1. **Kein Arm-n.** Das Zeilenschema hat ein Feld `n` fuer die")
    add("   Gesamtstichprobe. Fuer `d = t * sqrt(1/n1 + 1/n2)` braucht man die")
    add("   Armgroessen; bei S007 sind es 300/300, das Feld nennt 1.203.")
    add("2. **Fehlende Praezision.** S005 liefert sechs Zeilen ohne SE und ohne KI")
    add("   (`23.0`, `19.1`, ...) - nicht konvertierbar.")
    add("3. **Leere Dokumente.** S004 (PsyArXiv-PDF) ergab 0 Zeilen.")
    add("4. **Skalierung.** S003 gab `or`-Werte wie `0.812` bei KI `[0.26; 1.607]`,")
    add("   waehrend das Review `1.812` verwendet - die Zeile meint offenbar einen")
    add("   anderen Bezug (log-OR/Referenzarm), nicht dieselbe Groesse.")
    add("5. **Fehlende Studie.** S006 hat keine freie Kopie und lief nicht mit.")
    add("")
    add("## Verdikt")
    add("")
    add("Die Pipeline hat die Meta-Analyse **nicht** rekonstruiert: 0 von 12")
    add("Gold-Effekten liegen nach der Konversion innerhalb 1 %. Sie liest")
    add("einzelne Werte korrekt, wenn sie im Textfenster stehen - die")
    add("Rekonstruktion der gepoolten Statistik bleibt der Audit-Kette")
    add("vorbehalten (max. Abweichung 3,1e-08 gegen die Autorenwerte).")
    add("")
    add("Fuer die Aussendarstellung heisst das: die Pipeline liefert die")
    add("Extraktion, das Audit die Rekonstruktion. Der Satz \"unsere Pipeline hat")
    add("die Meta-Analyse reproduziert\" ist mit diesem Lauf nicht belegt.")
    add("")
    add("## Reproduktion")
    add("")
    add("```")
    add(".venv/bin/python.exe scripts/phase2b_2512_pipeline_lauf.py --alle --einfach --budget 60000")
    add("python scripts/phase2b_2512_pipeline_abgleich.py")
    add("python scripts/phase2b_2512_pipeline_bericht.py")
    add("```")
    add("")
    add("Rohdaten: `daten/pipeline_extraktion.json` (50 Zeilen),")
    add("`daten/pipeline_abgleich.json`, `daten/probe_s001.json`, Lauf-DB")
    add("`pipeline_lauf.db` und Log `pipeline_lauf.log` (lokal, gitignoriert).")

    (BASE / "pipeline_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("geschrieben:", BASE / "pipeline_report.md")
    print("Zeilen:", len(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
