#!/usr/bin/env python3
"""Phase 6: die Einzelergebnisse zu einer maschinenlesbaren Datei buendeln.

Die Zahlen werden aus den Ergebnissen der Einzelskripte gelesen, nicht noch
einmal getippt: `s003_clm.json`, `s001_compliance.json`, `dedup_s003.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase6_externe_validierung" / "ergebnisse.json"
S003_JSON = ROOT / "data" / "meta_nachbau" / "s003_debategpt" / "s003_clm.json"
S001_JSON = ROOT / "data" / "meta_nachbau" / "s001_schoenegger" / "s001_compliance.json"
DEDUP_JSON = ROOT / "data" / "meta_nachbau" / "phase6_externe_validierung" / "dedup_s003.json"
S003_TEST = ROOT / "data" / "meta_nachbau" / "s003_debategpt" / "s003_harness_test.json"

SHA = {
    "s003_debategpt.csv":
        "523c39704053142d1682b21cc34775b2e0cab2fe84d234e4a162cab315bc2152",
    "s001_df_extended.csv":
        "a9f0358a0a724b9f6ce4200d3f006e60b7bf790669d26357e7c9aa971547388b",
    "s001_Merged_Analyses_Experiment_1.r":
        "9740b3173a3f2c48034fb94e9c182e1906a96b9c26759047287ebfe5a7a72786",
    "s003_regressionAnalysisR.ipynb":
        "91442901f131bf7d593f599fafbe1341f2e52a94b12e3cf0edd1feab45aacb49",
    "s003_process_data.py":
        "974d7a2e6c5607a97cdecd8c432e8676688641819ab26e5d3e9b00192c0608b7",
}


def lade(pfad):
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def main() -> int:
    s003 = lade(S003_JSON)
    s001 = lade(S001_JSON)
    dedup = lade(DEDUP_JSON)
    harness = lade(S003_TEST)

    ergebnis = {
        "stand": "2026-11-29",
        "commits": {"vor_phase6": "def2511"},
        "quellen_sha256": SHA,
        "s003": {
            "modell": "ordinal::clm(y ~ treatmentType, nominal = ~ pre)",
            "n": s003["n"],
            "parameter": s003["parameter"],
            "dof": s003["dof"],
            "dof_autoren": s003["dof_autoren"],
            "loglik": s003["loglik"],
            "konvergiert": s003["konvergiert"],
            "gradient_norm": s003["gradient_norm"],
            "toleranz_relativ": s003["toleranz_relativ"],
            "reproduziert": s003["reproduziert"],
            "kontraste": s003["kontraste"],
            "harness": harness,
        },
        "s001": {
            "n_llm": s001["n_llm"], "n_human": s001["n_human"], "df": s001["df"],
            "llm": s001["llm"], "human": s001["human"],
            "t": s001["t"], "d": s001["d"], "hedges_g": s001["hedges_g"],
            "paper": s001["paper"], "gold": s001["gold"],
            "gold_fehler": s001["gold_fehler"],
        },
        "dedup": dedup,
        "bewertung": {
            "s003": "vollstaendig reproduziert" if s003["reproduziert"] else "nicht reproduziert",
            "s001": "offene Rohdaten gefunden",
            "goldstandardfehler": "bestaetigt",
            "harness_extraktion": "bestaetigt",
            "produktionsaenderung": "NO-GO",
        },
    }
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("geschrieben:", ZIEL.relative_to(ROOT))
    print("S003 reproduziert:", ergebnis["s003"]["reproduziert"])
    for name, e in ergebnis["s003"]["kontraste"].items():
        print("  %-26s OR %.4f (Paper %.3f)  d %.4f  p %.4f"
              % (name, e["or"], e["or_paper"], e["log_odds"] * 0.5513, e["p"]))
    print("S001: d %.4f  g %.4f  t %.3f" % (s001["d"], s001["hedges_g"], s001["t"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
