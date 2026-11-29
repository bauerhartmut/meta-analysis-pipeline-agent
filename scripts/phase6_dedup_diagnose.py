#!/usr/bin/env python3
"""S003: dreifach gelesene OR-Zeilen - faengt das Pooling sie?

Kein Eingriff in den Produktionspfad. Das Skript nimmt die S003-Zeilen aus
`pipeline_extraktion_phase5.json`, baut daraus poolbare Effekte (OR -> d),
und stellt drei Varianten gegenueber:

1. alle Zeilen, wie sie im Lauf stehen (jede Lesung zaehlt),
2. eine Zeile je gedrucktem Effekt,
3. das, was `research_agent.meta.pooling._collapse_same_study` daraus macht -
   also der Produktionspfad.

Der Unterschied zwischen (1) und (3) ist der Gewichtsfaktor, den die
Mehrfachlesung sonst erzeugen wuerde.
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research_agent.meta.pooling import _collapse_same_study, pool  # noqa: E402

QUELLE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten" / "pipeline_extraktion_phase5.json"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase6_externe_validierung" / "dedup_s003.json"
K = math.sqrt(3) / math.pi


def or_zeilen() -> list[dict]:
    lauf = json.loads(QUELLE.read_text(encoding="utf-8"))
    zeilen = []
    for doc in lauf["dokumente"]:
        if doc["id"] != "S003":
            continue
        for z in doc["zeilen"]:
            if str(z.get("effect_type") or "").lower() != "or":
                continue
            if z.get("effect") is None or z.get("ci_low") is None:
                continue
            or_wert = float(z["effect"])
            lo, hi = float(z["ci_low"]), float(z["ci_high"])
            se_logor = (math.log(hi) - math.log(lo)) / (2 * 1.959964)
            zeilen.append({
                "est": math.log(or_wert) * K,
                "se": se_logor * K,
                "label": "S003",
                "source": "S003 (Salvi et al. 2025)",
                "study_id": "S003",
                "comparison": str(z.get("outcome") or ""),
                "or": or_wert,
            })
    return zeilen


def main() -> int:
    zeilen = or_zeilen()
    schluessel = [(round(z["or"], 4), round(z["se"], 6)) for z in zeilen]
    haeufig = Counter(schluessel)

    # Variante 2: erste Zeile je (OR, SE)
    gesehen, eindeutig = set(), []
    for z, s in zip(zeilen, schluessel):
        if s in gesehen:
            continue
        gesehen.add(s)
        eindeutig.append(z)

    # Variante 3: Produktionspfad
    behalten, verworfen = _collapse_same_study([dict(z) for z in zeilen])

    def kurz(p):
        return {"k": p["k"], "pooled": p["pooled"],
                "i2": p["i2"], "tau2": p["tau2"]}

    ergebnis = {
        "zeilen_gesamt": len(zeilen),
        "verschiedene_effekte": len(eindeutig),
        "mehrfach": {str(k[0]): n for k, n in haeufig.items() if n > 1},
        "pool_alle": kurz(pool(zeilen)),
        "pool_eindeutig": kurz(pool(eindeutig)),
        "pool_produktionspfad": kurz(pool(behalten)),
        "verworfen_produktionspfad": len(verworfen),
        "hinweis": ("Vergleich der Gewichte: derselbe Effekt dreimal gelesen "
                    "geht mit dreifachem Gewicht ein, wenn nicht dedupliziert "
                    "wird; auf der Effektskala aendert sich der Punktschaetzer "
                    "dadurch nicht, das Intervall aber schon."),
    }
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Zeilen mit OR: %d | verschiedene Effekte: %d" % (len(zeilen), len(eindeutig)))
    print("Mehrfach gelesen:", {k: v for k, v in ergebnis["mehrfach"].items()})
    for name in ("pool_alle", "pool_eindeutig", "pool_produktionspfad"):
        e = ergebnis[name]
        print("  %-24s k=%d  d=%s  I2=%s" % (
            name, e["k"],
            "-" if e["pooled"] is None else "%.4f" % e["pooled"],
            "-" if e["i2"] is None else "%.1f" % e["i2"]))
    print("Produktionspfad verwirft %d Zeilen." % len(verworfen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
