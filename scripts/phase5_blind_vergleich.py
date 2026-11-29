#!/usr/bin/env python3
"""Vergleich der blinden Extraktion mit dem Gold (getrennt vom Extraktionsschritt).

Die Extraktion (`phase5_blind_extraktion.py`) liest keine Golddatei. Hier wird
verglichen - und zwar auf drei Ebenen, weil ein einziger Abstandswert die
Frage nicht beantwortet:

1. **direkt**: blindes g/d gegen das Gold-g, wo beide dieselbe Groesse sind;
2. **t-Ebene**: wo das Gold nur als g vorliegt und die Fallzahlen im Datensatz
   stehen, wird das implizite t gerechnet (`t = g/J / sqrt(1/n1+1/n2)`) und
   gegen das blind aus b/SE gewonnene t gestellt;
3. **Pool**: Substitution der blinden Werte in die 12-Effekt-Analyse.

Der Vergleich aendert nichts am Gold; er liest `effects_raw.csv` nur.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for pfad in (str(ROOT), str(ROOT / "scripts")):
    if pfad not in sys.path:
        sys.path.insert(0, pfad)

import phase2b_2512_statistik as referenz  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
DATEN = BASE / "daten"
ZIEL_JSON = DATEN / "phase5_blind_vergleich.json"
ZIEL_MD = BASE / "phase5_blind_vergleich.md"


def zahl(wert):
    text = str(wert or "").strip().replace(",", ".")
    try:
        return float(text) if text else None
    except ValueError:
        return None


def gold():
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle, delimiter=";") if r.get("Study_ID")]
    ergebnis = {}
    for r in rows:
        gewaehlt = referenz.waehle(referenz.fall_effekte(r))
        n1, n2 = zahl(r.get("n_treatment")), zahl(r.get("n_control"))
        if gewaehlt is None or n1 is None or n2 is None:
            continue
        yi, vi = referenz.j_korrektur(gewaehlt, int(n1), int(n2))
        ident = "%s/%s" % (r["Study_ID"], r["Report_ID"])
        df = int(n1 + n2 - 2)
        j = 1 - 3 / (4 * df - 1)
        ergebnis[ident] = {
            "g": yi, "vi": vi, "n1": int(n1), "n2": int(n2),
            "methode": gewaehlt["methode"],
            "t_implizit": (yi / j) / math.sqrt(1 / n1 + 1 / n2) if j else None,
        }
    return ergebnis


def pool(effekte):
    y = [e["g"] for e in effekte]
    vi = [e["vi"] for e in effekte]
    mu, se, tau2, _ = referenz.reml(y, vi)
    q, df = referenz.q_stat(y, vi)
    return {"estimate": mu, "se": se, "ci_lo": mu - referenz.Z * se,
            "ci_hi": mu + referenz.Z * se, "tau2": tau2,
            "I2": referenz.i2_metafor(vi, tau2)}


def main() -> int:
    blind = json.loads((DATEN / "phase5_blind.json").read_text(encoding="utf-8"))
    gold_werte = gold()
    g_liste = [{"id": k, **v} for k, v in gold_werte.items()]
    basis = pool(g_liste)

    zeilen = []
    for e in blind["einzelpruefung"]:
        ident = e["id"]
        soll = gold_werte.get(ident, {})
        eintrag = {"id": ident, "status": e["status"],
                   "gold_g": soll.get("g"), "gold_methode": soll.get("methode"),
                   "blind_g": e.get("g"), "blind_d": e.get("d"),
                   "blind_t": e.get("t"), "gold_t_implizit": soll.get("t_implizit")}
        if e.get("g") is not None and soll.get("g") is not None:
            eintrag["delta"] = abs(e["g"] - soll["g"])
            eintrag["ebene"] = "g"
        elif e.get("t") is not None and soll.get("t_implizit") is not None:
            eintrag["delta"] = abs(e["t"] - soll["t_implizit"])
            eintrag["ebene"] = "t"
        elif e.get("d") is not None and soll.get("g") is not None:
            eintrag["delta"] = abs(e["d"] - soll["g"])
            eintrag["ebene"] = "d~g (d ohne J-Korrektur)"
        else:
            eintrag["delta"] = None
            eintrag["ebene"] = "-"
        zeilen.append(eintrag)

    # Pool mit dem blinden S001-Wert (der einzige Fall mit vollstaendigem g).
    ersetzt = [dict(x) for x in g_liste]
    for x in ersetzt:
        if x["id"] == "S001/R001" and blind["einzelpruefung"][0].get("g") is not None:
            g_blind = blind["einzelpruefung"][0]["g"]
            x["g"] = g_blind
            x["vi"] = (x["n1"] + x["n2"]) / (x["n1"] * x["n2"]) + g_blind ** 2 / (
                2 * (x["n1"] + x["n2"]))
    nachher = pool(ersetzt)

    vergleichbar = [z for z in zeilen if z["delta"] is not None]
    nah = [z for z in vergleichbar if z["delta"] <= max(0.001, 0.01 * abs(z["gold_g"] or 1))]

    bericht = {
        "blind_g": blind["g_gerechnet"],
        "vergleichbar": len(vergleichbar),
        "innerhalb_1pct": len(nah),
        "basis_pool": basis,
        "pool_mit_blindem_s001": nachher,
        "einzelpruefung": zeilen,
    }
    ZIEL_JSON.write_text(json.dumps(bericht, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    ZIEL_MD.write_text("\n".join(schreibe(bericht)) + "\n", encoding="utf-8")

    print("vergleichbar: %d | innerhalb 1 %%: %d" % (len(vergleichbar), len(nah)))
    print("Pool Gold  : %.6f [%.4f; %.4f] I2 %.2f"
          % (basis["estimate"], basis["ci_lo"], basis["ci_hi"], basis["I2"]))
    print("Pool blind : %.6f [%.4f; %.4f] I2 %.2f"
          % (nachher["estimate"], nachher["ci_lo"], nachher["ci_hi"], nachher["I2"]))
    for z in zeilen:
        print("  %-12s %-8s blind %-8s gold %-8s |diff| %s" % (
            z["id"], z["ebene"],
            "-" if z["blind_g"] is None else "%.4f" % z["blind_g"],
            "-" if z["gold_g"] is None else "%.4f" % z["gold_g"],
            "-" if z["delta"] is None else "%.4f" % z["delta"]))
    return 0


def schreibe(b):
    z = ["# Blind gegen Gold: Vergleich", "",
         "Getrennt vom Extraktionsschritt, damit Entwicklung und Evaluation "
         "nicht vermischt werden. Das Gold ist unveraendert.", "",
         "## Kennzahlen", "", "| Kennzahl | Wert |", "|---|---:|",
         "| vergleichbare Effekte | %d |" % b["vergleichbar"],
         "| davon innerhalb 1 %% | **%d** |" % b["innerhalb_1pct"], "",
         "## Einzelvergleich", "",
         "| Effekt | Ebene | blind | Gold (g) | |diff| |",
         "|---|---|---:|---:|---:|"]
    for e in b["einzelpruefung"]:
        blind = e["blind_g"] if e["blind_g"] is not None else e["blind_t"]
        z.append("| %s | %s | %s | %s | %s |" % (
            e["id"], e["ebene"],
            "-" if blind is None else "%.4f" % blind,
            "-" if e["gold_g"] is None else "%.6f" % e["gold_g"],
            "-" if e["delta"] is None else "%.4f" % e["delta"]))
    z += ["", "## Pool", "",
          "| Groesse | Gold | mit blindem S001 | |diff| |", "|---|---:|---:|---:|"]
    for schluessel, label in (("estimate", "Pooled g"), ("ci_lo", "KI unten"),
                              ("ci_hi", "KI oben"), ("tau2", "tau^2"), ("I2", "I^2")):
        z.append("| %s | %.6f | %.6f | %.2e |" % (
            label, b["basis_pool"][schluessel], b["pool_mit_blindem_s001"][schluessel],
            abs(b["pool_mit_blindem_s001"][schluessel] - b["basis_pool"][schluessel])))
    z += ["", "Erzeugt von `scripts/phase5_blind_vergleich.py`."]
    return z


if __name__ == "__main__":
    sys.exit(main())
