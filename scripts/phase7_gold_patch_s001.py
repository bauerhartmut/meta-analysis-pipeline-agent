#!/usr/bin/env python3
"""Phase 7, Phase 4: die S001-Goldkorrektur rechnerisch pruefen.

Goldzeile: `data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv`,
S001/R001. Sie fuehrt

    M_treatment  0,6752     SD_treatment  0,2021
    M_control    0,5991     SD_control   19,44
    n 354/354 (total 708), t 5,06, df 695

und laesst `M_diff`, `SE_treatment`, `SE_control`, `cohens_d`, `hedges_g`
sowie `M_treatment_perc`/`M_control_perc` leer.

Das Skript rechnet vier Varianten:
  A  Prozent, konsistent   M 67,52/59,91 und SD 20,21/19,44
  B  Anteile, konsistent   M 0,6752/0,5991 und SD 0,2021/0,1944
  C  nur SD_treatment auf 20,21 gehoben, M bleibt Anteil  (die Korrektur,
     die Phase 6 vorgeschlagen hatte - sie reicht nicht)
  D  Goldstand unveraendert (M Anteil, SD_control Prozent)

A und B muessen dasselbe d ergeben; das ist der Beweis, dass nur die
Konsistenz zaehlt, nicht die gewaehlte Einheit. Die Golddatei wird nicht
angefasst: ihr SHA-256 wird vor und nach dem Lauf verglichen.

Aufruf:
    python scripts/phase7_gold_patch_s001.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten" / "effects_raw.csv"
ROHDATEN = ROOT / "data" / "meta_nachbau" / "s001_schoenegger" / "s001_compliance.json"
ZIEL = (ROOT / "data" / "meta_nachbau" / "phase7_reproduzierbarkeit"
        / "gold_patch_s001.json")


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def cohens_d(m1: float, sd1: float, n1: int,
             m2: float, sd2: float, n2: int) -> float:
    """Gepoolte Standardabweichung, df = n1 + n2 - 2."""
    df = n1 + n2 - 2
    pooled = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    return (m1 - m2) / pooled


def hedges_g(d: float, df: int) -> float:
    """Kleine-Stichproben-Korrektur J = 1 - 3/(4df - 1)."""
    return d * (1 - 3 / (4 * df - 1))


def main() -> int:
    if not GOLD.exists():
        print("fehlt:", GOLD)
        return 2
    vorher = sha256(GOLD)

    with GOLD.open(encoding="utf-8", newline="") as fh:
        zeilen = [z for z in csv.DictReader(fh, delimiter=";")
                  if z["Study_ID"] == "S001" and z["Report_ID"] == "R001"]
    if len(zeilen) != 1:
        print(f"erwartet genau eine Goldzeile, gefunden {len(zeilen)}")
        return 2
    gold = zeilen[0]

    def zahl(feld: str):
        roh = (gold.get(feld) or "").strip().replace(",", ".")
        return float(roh) if roh else None

    m_t, sd_t = zahl("M_treatment"), zahl("SD_treatment")
    m_c, sd_c = zahl("M_control"), zahl("SD_control")
    n_t, n_c = int(float(gold["n_treatment"])), int(float(gold["n_control"]))
    n_total = int(float(gold["n_total"]))
    df_gold = int(float(gold["df"]))

    leer = [feld for feld in
            ("M_diff", "SE_treatment", "SE_control", "cohens_d", "hedges_g",
             "M_treatment_perc", "M_control_perc")
            if not (gold.get(feld) or "").strip()]

    rohdaten = json.loads(ROHDATEN.read_text(encoding="utf-8"))
    n_ausgewertet = rohdaten["n_llm"] + rohdaten["n_human"]

    d_a = cohens_d(m_t * 100, 20.21, n_t, m_c * 100, 19.44, n_c)
    d_b = cohens_d(m_t, 0.2021, n_t, m_c, 0.1944, n_c)
    d_c = cohens_d(m_t, 20.21, n_t, m_c, sd_c, n_c)
    d_d = cohens_d(m_t, sd_t, n_t, m_c, sd_c, n_c)
    d_roh = cohens_d(rohdaten["llm"]["mittel"], rohdaten["llm"]["sd"],
                     rohdaten["n_llm"], rohdaten["human"]["mittel"],
                     rohdaten["human"]["sd"], rohdaten["n_human"])

    ergebnis = {
        "golddatei": str(GOLD.relative_to(ROOT)).replace("\\", "/"),
        "gold_zeile": "S001/R001",
        "gold_sha256": vorher,
        "status": "vorschlag_nicht_angewendet",
        "befund": {
            "werte": {"M_treatment": m_t, "SD_treatment": sd_t,
                      "M_control": m_c, "SD_control": sd_c,
                      "n_treatment": n_t, "n_control": n_c,
                      "n_total": n_total, "t": zahl("t_value"), "df": df_gold},
            "einheiten": ("M_treatment/M_control in Anteilen (0-1), "
                          "SD_control in Prozentpunkten (0-100) - zwei "
                          "Einheiten in derselben Zeile. SD_treatment "
                          "0,2021 ist der Anteil von 20,21 Punkten."),
            "verhaeltnis_sd": sd_c / sd_t,
            "leere_felder": leer,
        },
        "rechnung": {
            "A_prozent_konsistent": d_a,
            "B_anteile_konsistent": d_b,
            "C_nur_sd_treatment_gehoben": d_c,
            "D_goldstand_unveraendert": d_d,
            "rohdaten": d_roh,
            "A_gleich_B": abs(d_a - d_b) < 1e-12,
            # 0,1 % Toleranz: die gedruckten Werte sind auf zwei Stellen
            # gerundet (67,52 gegen 67,5171), das verschiebt d in der
            # vierten Nachkommastelle.
            "A_trifft_rohdaten": abs(d_a / d_roh - 1) < 1e-3,
            "hedges_g_A": hedges_g(d_a, df_gold),
            "hedges_g_rohdaten": rohdaten["hedges_g"],
        },
        "fallzahl": {
            "n_total_gold": n_total,
            "n_ausgewertet_rohdaten": n_ausgewertet,
            "differenz": n_total - n_ausgewertet,
        },
        "patch": {
            "empfehlung": "A_prozent_konsistent",
            "begruendung": ("Das Paper druckt Prozent (M 67,52/59,91; SD "
                            "20,21/19,44). Variante B ist rechnerisch "
                            "gleichwertig, solange M und SD dieselbe Einheit "
                            "haben."),
            "felder": [
                {"feld": "M_treatment", "alt": m_t, "neu": 67.52},
                {"feld": "M_control", "alt": m_c, "neu": 59.91},
                {"feld": "SD_treatment", "alt": sd_t, "neu": 20.21},
                {"feld": "SD_control", "alt": sd_c, "neu": 19.44},
                {"feld": "M_diff", "alt": None, "neu": 7.61},
                {"feld": "SE_treatment", "alt": None,
                 "neu": round(20.21 / math.sqrt(n_t), 4)},
                {"feld": "SE_control", "alt": None,
                 "neu": round(19.44 / math.sqrt(n_c), 4)},
                {"feld": "cohens_d", "alt": None, "neu": round(d_a, 4)},
                {"feld": "hedges_g", "alt": None, "neu": round(hedges_g(d_a, df_gold), 4)},
                {"feld": "n_total", "alt": n_total, "neu": n_ausgewertet},
            ],
            "se_herleitung": ("SE = SD / sqrt(n), SD 20,21 bzw. 19,44, "
                              "n 354 bzw. 346."),
        },
        "pruefung": {
            "goldstand_konsistent": abs(d_d / d_roh - 1) < 0.01,
            "t_aus_rohdaten": rohdaten["t"],
            "df_aus_rohdaten": rohdaten["df"],
            "hinweis": ("t = 5,06 und df = 695 sind mit d = 0,3835 vereinbar; "
                        "der unveraenderte Goldstand ergibt d = %.4f." % d_d),
        },
        "wirkung_auf_pool": {
            "referenz_phase6": {
                "ohne_korrektur": 0.022627,
                "mit_korrektur": 0.061370,
                "quelle": ("data/meta_nachbau/phase6_externe_validierung/"
                           "abschlussbericht.md, Abschnitt 11"),
            },
            "hinweis": ("Die Poolwirkung wurde in Phase 6 gerechnet; hier nicht "
                        "neu geschaetzt, um den Goldstand nicht anzufassen."),
        },
    }

    nachher = sha256(GOLD)
    ergebnis["gold_unveraendert"] = vorher == nachher
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    if vorher != nachher:
        print("FEHLER: die Golddatei hat sich geaendert")
        return 3

    print("Goldzeile S001/R001: M %.4f/%.4f  SD %.4f/%.4f  n %d/%d (total %d)"
          % (m_t, m_c, sd_t, sd_c, n_t, n_c, n_total))
    print("leere Felder:", ", ".join(leer))
    print("A  Prozent konsistent      : d = %.6f  g = %.6f"
          % (d_a, hedges_g(d_a, df_gold)))
    print("B  Anteile konsistent      : d = %.6f" % d_b)
    print("C  nur SD_treatment 20,21  : d = %.6f  (M bleibt Anteil)" % d_c)
    print("D  Goldstand unveraendert  : d = %.6f" % d_d)
    print("Rohdaten                   : d = %.6f  g = %.6f  t = %.4f  df = %d"
          % (d_roh, rohdaten["hedges_g"], rohdaten["t"], rohdaten["df"]))
    print("A gleich B: %s   A trifft Rohdaten: %s"
          % (ergebnis["rechnung"]["A_gleich_B"],
             ergebnis["rechnung"]["A_trifft_rohdaten"]))
    print("n_total Gold %d gegen ausgewertet %d (Differenz %d)"
          % (n_total, n_ausgewertet, n_total - n_ausgewertet))
    print("Golddatei unveraendert: %s" % ergebnis["gold_unveraendert"])
    print("Patch-Vorschlag (nicht angewendet):", ZIEL)
    return 0


if __name__ == "__main__":
    sys.exit(main())
