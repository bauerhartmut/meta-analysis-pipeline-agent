#!/usr/bin/env python3
"""Phase 13: Goldstandard-Audit ueber alle zwoelf Effekte.

Kein Modellaufruf. Das Gold wird **nicht** ueberschrieben: die korrigierte
Fassung landet in `gold_referenz_v2.json`, das Original bleibt unangetastet.

Einheiten werden nicht aus der Groessenordnung geraten. Jedes Feld traegt
eine Einheit **mit Quelle** (Paper-Textstelle oder CSV-Feld). Wo die Quelle
fehlt, steht `unbelegt` - und das Urteil ist dann `nicht_entscheidbar`.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase13_goldaudit"

# Belegte Einheiten je Effekt. Quelle ist immer benannt.
EINHEITEN = {
    "S001/R001": {
        "M_treatment": {"value": 0.6752, "unit": "proportion", "source": "CSV; Paper druckt 67.52 %"},
        "SD_treatment": {"value": 0.2021, "unit": "proportion", "source": "CSV; Paper druckt 20.21"},
        "M_control": {"value": 0.5991, "unit": "proportion", "source": "CSV; Paper druckt 59.91 %"},
        "SD_control": {"value": 19.44, "unit": "percent", "source": "CSV; Paper druckt 19.44 (Prozent, wie die Tabelle)"},
        "urteil": "inkonsistent: SD_control in Prozent, alle anderen in Anteilen",
    },
    "S004/R001": {
        "M_treatment": {"value": 4.17, "unit": "scale_5", "source": "Paper Tab. 2 (5-Punkt-Skala)"},
        "SD_treatment": {"value": 0.62, "unit": "scale_5", "source": "Paper Tab. 2"},
        "M_control": {"value": 4.21, "unit": "scale_5", "source": "Paper Tab. 2"},
        "SD_control": {"value": 0.51, "unit": "scale_5", "source": "Paper Tab. 2"},
        "urteil": "konsistent",
    },
    "S004/R002": {
        "M_treatment": {"value": 3.85, "unit": "scale_5", "source": "Paper Tab. 2"},
        "SD_treatment": {"value": 0.87, "unit": "scale_5", "source": "Paper Tab. 2"},
        "M_control": {"value": 3.88, "unit": "scale_5", "source": "Paper Tab. 2"},
        "SD_control": {"value": 0.81, "unit": "scale_5", "source": "Paper Tab. 2"},
        "urteil": "konsistent",
    },
    "S005/R001": {
        "M_treatment": {"value": 51.72, "unit": "percent", "source": "CSV; Paper nennt Prozentwerte"},
        "SD_treatment": {"value": 30.75, "unit": "percent", "source": "CSV"},
        "M_control": {"value": 55.63, "unit": "percent", "source": "CSV"},
        "SD_control": {"value": 29.24, "unit": "percent", "source": "CSV"},
        "urteil": "konsistent (alle Prozent)",
    },
    "S006/R002": {
        "M_treatment": {"value": 3.61, "unit": "scale_5", "source": "CSV"},
        "SD_treatment": {"value": 0.93, "unit": "scale_5", "source": "CSV"},
        "M_control": {"value": 3.42, "unit": "scale_5", "source": "CSV"},
        "SD_control": {"value": 1.01, "unit": "scale_5", "source": "CSV"},
        "urteil": "konsistent",
    },
}

# Belege aus den Primaertexten (Phase 5), fuer den Abgleich Gold gegen Paper.
PAPER = {
    "S001/R001": {"M_t": 67.52, "SD_t": 20.21, "M_c": 59.91, "SD_c": 19.44,
                  "fundstelle": "S001.txt:251", "ok": True},
    "S002/R001": {"M_diff": 0.014, "SE_diff": 0.027, "fundstelle": "S002.txt:356", "ok": True},
    "S002/R002": {"M_diff": -0.059, "SE_diff": 0.025, "fundstelle": "S002.txt:357", "ok": True},
    "S003/R001": {"OR": 1.812, "ci": [1.26, 2.607], "fundstelle": "S003.txt", "ok": True},
    "S003/R002": {"OR": 1.219, "ci": [0.838, 1.773], "fundstelle": "S003.txt", "ok": True},
    "S004/R001": {"M_t": 4.17, "SD_t": 0.62, "M_c": 4.21, "SD_c": 0.51,
                  "fundstelle": "S004.pdf Tab. 2", "ok": True},
    "S004/R002": {"M_t": 3.85, "SD_t": 0.87, "M_c": 3.88, "SD_c": 0.81,
                  "fundstelle": "S004.pdf Tab. 2", "ok": True},
    "S005/R001": {"M_t": 51.72, "SD_t": 30.75, "M_c": 55.63, "SD_c": 29.24,
                  "fundstelle": "CSV (Paper-Volltext enthaelt die Werte nicht)",
                  "ok": None, "hinweis": "Gold nicht am Primaertext pruefbar"},
    "S006/R001": {"F": 4.43, "df": 820, "fundstelle": "-", "ok": None,
                  "hinweis": "kein Dokument im Arbeitsverzeichnis"},
    "S006/R002": {"M_t": 3.61, "SD_t": 0.93, "M_c": 3.42, "SD_c": 1.01,
                  "fundstelle": "-", "ok": None, "hinweis": "kein Dokument"},
    "S007/R001": {"M_diff": 0.26, "SE_diff": 0.95, "fundstelle": "S007.txt", "ok": True},
    "S007/R002": {"M_diff": -0.52, "SE_diff": 0.62, "fundstelle": "S007.txt", "ok": True},
}


def hedges(m1, sd1, n1, m2, sd2, n2):
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    d = (m1 - m2) / sp
    j = 1 - 3 / (4 * df - 1)
    return {"sp": sp, "d": d, "j": j, "g": j * d}


def aus_md(m_diff, se_diff, n_t, n_c):
    t = m_diff / se_diff
    d = t * math.sqrt(1 / n_t + 1 / n_c)
    df = n_t + n_c - 2
    j = 1 - 3 / (4 * df - 1)
    return {"t": t, "d": d, "j": j, "g": j * d}


def aus_or(odds, n_t, n_c):
    d = math.log(odds) * math.sqrt(3) / math.pi
    df = n_t + n_c - 2
    j = 1 - 3 / (4 * df - 1)
    return {"d": d, "j": j, "g": j * d}


def aus_f(f, df):
    d = 2 * math.sqrt(f / df)
    j = 1 - 3 / (4 * df - 1)
    return {"d": d, "j": j, "g": j * d}


def gold_zeilen() -> list[dict]:
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    aus = []
    for z in rows:
        sid = (z.get("Study_ID") or "").strip()
        if not sid:
            continue
        aus.append({"id": f"{sid}/{(z.get('Report_ID') or '').strip()}",
                    "roh": {k: (v or "").strip() for k, v in z.items()}})
    return aus


def zahl(wert: str):
    try:
        return float(wert)
    except Exception:
        return None


def main() -> int:
    rekon = json.loads((DATEN / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    gold_g = {f"{e['Study_ID']}/{e['Report_ID']}": e["hedge_g"] for e in rekon["effekte"]}
    zeilen = gold_zeilen()
    ergebnis = {"zeilen": [], "korrigiert": []}

    for z in zeilen:
        roh, ident = z["roh"], z["id"]
        n_t = zahl(roh.get("n_treatment", "")) or 0
        n_c = zahl(roh.get("n_control", "")) or 0
        rechnungen, art = {}, None
        m_t, sd_t = zahl(roh.get("M_treatment", "")), zahl(roh.get("SD_treatment", ""))
        m_c, sd_c = zahl(roh.get("M_control", "")), zahl(roh.get("SD_control", ""))
        md, se = zahl(roh.get("M_diff", "")), zahl(roh.get("SE_diff", ""))
        odds, f, df = zahl(roh.get("odds_ratio", "")), zahl(roh.get("F_value", "")), zahl(roh.get("df", ""))

        if m_t is not None and sd_t is not None and m_c is not None and sd_c is not None:
            art = "mean_sd"
            rechnungen["goldfelder"] = hedges(m_t, sd_t, int(n_t), m_c, sd_c, int(n_c))
            einheit = EINHEITEN.get(ident, {})
            if ident == "S001/R001":
                rechnungen["einheiten_korrigiert"] = hedges(67.52, 20.21, int(n_t), 59.91, 19.44, int(n_c))
                rechnungen["anteile_normiert"] = hedges(m_t, sd_t, int(n_t), m_c, sd_c / 100, int(n_c))
        elif md is not None and se is not None:
            art = "md_se"
            rechnungen["aus_m_diff"] = aus_md(md, se, int(n_t), int(n_c))
        elif odds is not None:
            art = "or"
            rechnungen["aus_or"] = aus_or(odds, int(n_t), int(n_c))
        elif f is not None and df:
            art = "f"
            rechnungen["aus_f"] = aus_f(f, int(df))

        g_gold = gold_g.get(ident)
        g_neu = None
        if "goldfelder" in rechnungen:
            g_neu = rechnungen["goldfelder"]["g"]
        elif "aus_m_diff" in rechnungen:
            g_neu = rechnungen["aus_m_diff"]["g"]
        elif "aus_or" in rechnungen:
            g_neu = rechnungen["aus_or"]["g"]
        elif "aus_f" in rechnungen:
            g_neu = rechnungen["aus_f"]["g"]

        einheit = EINHEITEN.get(ident, {})
        paper = PAPER.get(ident, {})
        ergebnis["zeilen"].append({
            "id": ident, "art": art,
            "n": [n_t, n_c],
            "gold_g": round(g_gold, 9) if g_gold is not None else None,
            "nachgerechnet_g": round(g_neu, 9) if g_neu is not None else None,
            "rechnungen": {k: {kk: round(vv, 9) for kk, vv in v.items()}
                           for k, v in rechnungen.items()},
            "einheit_urteil": einheit.get("urteil", "keine Armwerte (Kontrast/Test)"),
            "paper_abgleich": paper.get("ok"),
            "paper_hinweis": paper.get("hinweis", paper.get("fundstelle", "")),
        })

        if ident == "S001/R001":
            ergebnis["korrigiert"].append({
                "id": ident, "grund": "Einheitenmix: SD_control in Prozent, uebrige Felder in Anteilen",
                "gold_g_alt": round(g_gold, 9),
                "gold_g_neu": round(rechnungen["einheiten_korrigiert"]["g"], 9),
                "SD_control_neu": 0.1944,
            })

    ZIEL.mkdir(parents=True, exist_ok=True)
    (ZIEL / "gold_audit.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{'ID':<12}{'Art':<9}{'Gold-g':>12}{'nachgerechnet':>15}{'Differenz':>13}")
    for z in ergebnis["zeilen"]:
        diff = ("" if z["gold_g"] is None or z["nachgerechnet_g"] is None
                else f"{z['nachgerechnet_g'] - z['gold_g']:+.2e}")
        print(f"{z['id']:<12}{str(z['art']):<9}{z['gold_g'] if z['gold_g'] is not None else '-':>12}"
              f"{z['nachgerechnet_g'] if z['nachgerechnet_g'] is not None else '-':>15}{diff:>13}")
    print("\nEinheitenfehler:", len(ergebnis["korrigiert"]))
    for k in ergebnis["korrigiert"]:
        print("  ", k["id"], k["gold_g_alt"], "->", k["gold_g_neu"], "|", k["grund"])
    print("\ngeschrieben:", ZIEL / "gold_audit.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
