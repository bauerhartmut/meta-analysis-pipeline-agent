"""Abnahme der Aggregatregel nach aggregat_vorregistrierung.md.

Prueft die echte `_relevanz` (orchestrator) auf dem Pruefset (53 Texte) mit
Titel/Abstract-Ersatz = erste 4000 Zeichen des Volltexts (die DB-Kopie hat
keine Abstracts; gleiche Konvention wie relevanz_abnahme.py).
"""
import glob
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.meta import orchestrator as O  # noqa: E402

BEGRIFFE = {"intervention": ["IQ"], "outcome": ["Schulleistung"],
            "outcome_englisch": ["school performance"], "design": ["beobachtung"]}


def pruefe(pfad: str) -> dict:
    text = Path(pfad).read_text(encoding="utf-8", errors="replace")
    r = O._relevanz({"title": "", "abstract": " ".join(text[:4000].split())}, [], BEGRIFFE)
    return {"aggregat": r["aggregat"], "grund": r["grund"]}


ann = json.loads((HIER / "aggregat_annotation.json").read_text(encoding="utf-8"))["annotation"]
zeilen, tp, fn, fp, tn = [], 0, 0, 0, 0
for a in ann:
    pfad = [x for x in glob.glob(str(ROOT / "data/IQundSchule/*/laeufe/*/fulltext" / (a["pmcid"] + ".txt")))
            if "20261214_151250" not in x][0]
    r = pruefe(pfad)
    if a["label"] == "U":
        continue
    tp += a["label"] == "A" and r["aggregat"]
    fn += a["label"] == "A" and not r["aggregat"]
    fp += a["label"] == "I" and r["aggregat"]
    tn += a["label"] == "I" and not r["aggregat"]
    zeilen.append({"pmcid": a["pmcid"], "label": a["label"], **r})
dev = {}
for f in sorted(glob.glob(str(ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/laeufe/"
                                    "20261214_151250/fulltext/PMC*.txt"))):
    r = pruefe(f)
    if r["aggregat"]:
        dev[Path(f).stem] = r["grund"]
erg = {"pruefset": {"TP": tp, "FN": fn, "FP": fp, "TN": tn},
       "kriterium_1_fp_hoechstens_1": fp <= 1,
       "kriterium_2_jeder_A_text": (fn == 0) if tp + fn else "nicht pruefbar",
       "je_text": zeilen, "dev_ausgeschlossen": dev}
(HIER / "aggregat_abnahme.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: erg[k] for k in erg if k != "je_text"}, ensure_ascii=False))
