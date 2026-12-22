"""Wie viele absichtlich falsche Griffe stoppt die Zuordnungspruefung? Kein Modell, kein Netz. Schreibt falsche_griffe.json.
In jeder lesbaren Antwort des Testlaufs mit gedrucktem Wert wird je eine Beschriftung durch jede andere Zeile der Tabelle ersetzt."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nachspielen as n                                          # noqa: E402
from research_agent.meta.extraktion_skills import dokument       # noqa: E402
from research_agent.meta.extraktion_skills.v3s import aufbau, lader  # noqa: E402

H = n.ANALYSE / "validierung_rohdaten_20261222"


def main():
    alt = n.alte_fassung()
    faelle, z, durch = json.loads((H / "ergebnis.json").read_text(encoding="utf-8"))["faelle"], Counter(), []
    for p, x in faelle.items():
        if x["gruppe"] != "K1":
            continue
        d = dokument.lade((H / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
        a = json.loads((H / "antworten" / f"{p}_v3s.txt").read_text(encoding="utf-8"))
        o = a["correlation"].get("location")
        if not o or not o.get("table") or lader.lies(d, json.dumps(a), x["a"], x["b"])["zustand"] != "gelesen":
            continue
        zeilen = [" ".join(m) for m in aufbau._zeilen(d.tabellen[o["table"]]).values()]
        for seite in ("label_a", "label_b"):
            echt = o[seite]
            for m in zeilen:
                if m in (o["label_a"], o["label_b"]) or echt is None or lader.zuordnung.normal(m) == lader.zuordnung.normal(echt):
                    continue
                o[seite] = m
                ra, rn = (f.lies(d, json.dumps(a), x["a"], x["b"]) for f in (alt, lader))
                z["alte Fassung liest" if ra["zustand"] == "gelesen" else "alte Fassung stoppt", "neue liest" if rn["zustand"] == "gelesen" else "neue stoppt"] += 1
                if rn["zustand"] == "gelesen" and ra["zustand"] != "gelesen":
                    durch.append([p, x[seite[-1]], echt, m, rn["zuordnung"], ra["grund"][:110]])
            o[seite] = echt
    aus = {"zahl": {" / ".join(k): v for k, v in sorted(z.items())}, "neu_durchgelassen": durch}
    (n.HIER / "falsche_griffe.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(aus["zahl"], ensure_ascii=False))
    for b in durch:
        print("  ", b)


if __name__ == "__main__":
    main()
