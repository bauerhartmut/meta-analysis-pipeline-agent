"""Abnahme Korrelationsdetektor v2 nach detektor_vorregistrierung.md.

Alter Detektor: `reading.py` aus dem Commit, der in ALT_COMMIT steht (git show).
Neuer Detektor: der Arbeitsstand. Gemessen wird je Text, ob mindestens ein
Treffer entsteht. Die Normalisierung entspricht dem Gatekeeper.
Aufruf: python analysis/iq_schule_extraktion_20261214/detektor_abnahme.py ALT_COMMIT
"""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.meta import orchestrator as O  # noqa: E402
from research_agent.meta import reading as neu  # noqa: E402

alt_commit = sys.argv[1]
quelle = subprocess.run(["git", "show", "%s:research_agent/meta/reading.py" % alt_commit],
                        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
tmp = Path(tempfile.mkdtemp()) / "reading_alt.py"
quelle = re.sub(r"\bfrom \.\.", "from research_agent.", quelle)
quelle = re.sub(r"\bfrom \.", "from research_agent.meta.", quelle)
tmp.write_text(quelle, encoding="utf-8")
spec = importlib.util.spec_from_file_location("reading_alt", tmp)
alt = importlib.util.module_from_spec(spec)
sys.modules["reading_alt"] = alt
spec.loader.exec_module(alt)


def findet(modul, pfad: str) -> int:
    text = O._normalisiere(Path(pfad).read_text(encoding="utf-8", errors="replace"))
    return len(modul.gedruckte_korrelationen(text))


stich = json.loads((HIER / "detektor_stichprobe.json").read_text(encoding="utf-8"))
wahr = {a["pmcid"]: a["label"] for a in
        json.loads((HIER / "detektor_annotation.json").read_text(encoding="utf-8"))["annotation"]}
zeilen, kennz = [], {}
for name, modul in (("alt", alt), ("neu", neu)):
    tp = fn = fp = tn = 0
    for e in stich["stichprobe"]:
        n = findet(modul, str(ROOT / e["pfad"]))
        y = wahr[e["pmcid"]]
        if y == "U":
            continue
        tp += y == "Y" and n > 0
        fn += y == "Y" and n == 0
        fp += y == "N" and n > 0
        tn += y == "N" and n == 0
        zeilen.append({"detektor": name, "pmcid": e["pmcid"], "label": y, "treffer": n})
    kennz[name] = {"TP": tp, "FN": fn, "FP": fp, "TN": tn,
                   "recall": round(tp / (tp + fn), 3) if tp + fn else None}
abnahme = {
    "kriterium_1_recall": (kennz["neu"]["recall"] >= kennz["alt"]["recall"] + 0.20
                           or kennz["neu"]["recall"] == 1.0),
    "kriterium_2_fp": kennz["neu"]["FP"] <= kennz["alt"]["FP"] + 1,
}
lauf = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/laeufe/20261214_151250/fulltext"
fehlschlaege = ["PMC10532248", "PMC7422740", "PMC9583534", "PMC9539936",
                "PMC10453080", "PMC9785841", "PMC6963451"]
dev = {p: {"alt": findet(alt, str(lauf / (p + ".txt"))), "neu": findet(neu, str(lauf / (p + ".txt")))}
       for p in fehlschlaege}
dev_alle = {"alt": sum(findet(alt, str(f)) > 0 for f in lauf.glob("PMC*.txt")),
            "neu": sum(findet(neu, str(f)) > 0 for f in lauf.glob("PMC*.txt"))}
erg = {"alt_commit": alt_commit, "kennzahlen": kennz, "abnahme": abnahme,
       "je_text": zeilen, "dev_fehlschlaege": dev, "dev_texte_mit_treffer": dev_alle}
(HIER / "detektor_abnahme.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: erg[k] for k in ("kennzahlen", "abnahme", "dev_fehlschlaege", "dev_texte_mit_treffer")},
                 ensure_ascii=False))
