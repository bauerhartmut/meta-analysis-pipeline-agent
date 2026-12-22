"""Alle gespeicherten Antworten durch die alte und die neue Fassung von Version 3 mit Skill. Kein Modell, kein Netz. Schreibt nachspielen.json.
Die alte Fassung kommt unveraendert aus Commit dbce001. Je Antwort zaehlt die erste Runde; Rueckfragen aendern sich mit dem Code und lassen sich nicht nachspielen."""
import csv
import importlib
import importlib.machinery
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
ANALYSE, WURZEL = HIER.parent, HIER.parents[1]
sys.path[:0] = [str(WURZEL), str(ANALYSE / "vergleich_v3_v2")]
import wertung as w                                              # noqa: E402
als_v3 = importlib.machinery.SourceFileLoader("spiel1", str(ANALYSE / "entwicklung_v3s_20261222" / "nachspielen.py")).load_module().als_v3
from research_agent.meta.extraktion_skills import dokument       # noqa: E402
from research_agent.meta.extraktion_skills.v3s import lader as neu  # noqa: E402

PAKET = "research_agent/meta/extraktion_skills/v3s"


def alte_fassung():
    import research_agent.meta.extraktion_skills as p
    ordner = Path(tempfile.mkdtemp())
    (ordner / "v3s_alt").mkdir()
    for n in ("__init__.py", "lader.py", "zuordnung.py", "finden.md"):
        (ordner / "v3s_alt" / n).write_bytes(subprocess.run(["git", "show", f"dbce001:{PAKET}/{n}"], capture_output=True, check=True, cwd=WURZEL).stdout)
    p.__path__.append(str(ordner))
    return importlib.import_module("research_agent.meta.extraktion_skills.v3s_alt.lader")


def quellen():
    for satz, ordner in (("Entwicklung", "entwicklung_v3s_20261222"), ("Testlauf", "validierung_rohdaten_20261222")):
        o = ANALYSE / ordner
        referenz = json.loads((o / "referenz.json").read_text(encoding="utf-8"))
        with open(o / "fragen.csv", encoding="utf-8", newline="") as f:
            for z in csv.DictReader(f, delimiter=";"):
                p, r = z["pmcid"], referenz[z["pmcid"]]
                d = dokument.lade((o / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
                texte = {t.stem[len(p) + 1:] or "v3s": t for t in (o / "antworten").glob(f"{p}*.txt") if t.stem == p or t.stem.startswith(p + "_")}
                if satz == "Entwicklung":
                    texte["probelauf"] = ANALYSE / f"probelauf_v3_20261222/antworten/{p}.txt"
                    texte.update({f"offene_meta_{a}": ANALYSE / f"validierung_offene_meta_20261221/antworten/{p}_{a}.txt" for a in ("v2", "neutral")})
                for arm, datei in texte.items():
                    if datei.exists() and (text := datei.read_text(encoding="utf-8")):
                        yield satz, arm, p, r["gruppe"], r["r"], d, als_v3(d, text) if arm.startswith("offene_meta") else text, z["variable_a"], z["variable_b"]


def main():
    alt = alte_fassung()
    zahl, geaendert = {}, []
    for satz, arm, p, g, r, d, text, a, b in quellen():
        ea, en = alt.lies(d, text, a, b), neu.lies(d, text, a, b)
        x, y = w._urteile(ea, g, r), w._urteile(en, g, r)
        for name, u in (("alt", x), ("neu", y)):
            zahl.setdefault(f"{satz} / {arm}", {}).setdefault(name, Counter())[u["urteil"]] += 1
        if (x["zustand"], x["wert"]) != (y["zustand"], y["wert"]):
            geaendert.append([satz, arm, p, g, r, f"{x['zustand']} {x['wert']} {x['urteil']}", f"{y['zustand']} {y['wert']} {y['urteil']}", ea["grund"][:120]])
    aus = {"zahl": zahl, "neu_falsch": [x for x in geaendert if x[6].endswith(" falsch") and not x[5].endswith(" falsch")],
           "verloren": [x for x in geaendert if x[5].endswith("None richtig") + x[5].startswith("gelesen") * x[5].endswith(" richtig") and not (x[6].endswith(" richtig") and not x[6].endswith("nicht richtig")) and not x[5].endswith("nicht richtig")],
           "geaendert": geaendert}
    (HIER / "nachspielen.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(zahl, ensure_ascii=False))
    for k in ("neu_falsch", "verloren", "geaendert"):
        print(k, len(aus[k]))
        for x in aus[k]:
            print("  ", x)


if __name__ == "__main__":
    main()
