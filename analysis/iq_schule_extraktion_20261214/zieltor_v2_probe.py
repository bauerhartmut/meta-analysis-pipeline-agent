"""Offline-Probe Zieltor v2 auf einer Kopie der DB von Lauf 20261214_223217.

Aufruf: python analysis/iq_schule_extraktion_20261214/zieltor_v2_probe.py KOPIE.db
Quellentext = Titel + erste 4000 Zeichen des Volltexts (die DB hat keine Abstracts).
"""
import asyncio
import collections
import json
import sqlite3
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import literature, orchestrator as O  # noqa: E402
from research_agent.meta.pooling import pool  # noqa: E402

PROJEKT = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2"
LAUF = PROJEKT / "laeufe/20261214_223217"
p = json.loads((PROJEKT / "projekt.json").read_text(encoding="utf-8"))
pico = {k: str((p.get("pico") or {}).get(k) or "") for k in ("population", "intervention", "comparison", "outcome")}
con = sqlite3.connect(sys.argv[1])
anfang = {}
for sid, pfad in con.execute("select source_id, path from source_texts"):
    f = LAUF / "fulltext" / Path(pfad or "").name
    if f.exists():
        anfang[sid] = f.read_text(encoding="utf-8", errors="replace")[:4000]
quellen = {sid: " ".join([t or "", anfang.get(sid, "")]) for sid, t in con.execute("select id, title from sources")}
begriffe = O.mit_design(asyncio.run(literature.zweisprachige_begriffe(pico, None, None)), "beobachtung")
db = Database(sys.argv[1])
ziel, verw = O._zielzeilen(db, begriffe, quellen)
std = O._standardisierte(db, begriffe, quellen)
erg = pool(std["usable"], "reml")
zeilen = {r[0]: r for r in con.execute("select id, effect_type, comparison, effect, n from study_effects")}
iq_verworfen = [{"source_id": v["source_id"], "outcome": v["outcome"], "comparison": zeilen[v["id"]][2],
                 "r": zeilen[v["id"]][3], "grund": v["grund"]}
                for v in verw if v.get("id") in zeilen and zeilen[v["id"]][1] == "r"
                and O._expositionsmuster_zeile(begriffe).search(str(v["outcome"]) + " " + str(zeilen[v["id"]][2] or ""))]
out = {"zielzeilen": [{"source_id": z["source_id"], "outcome": z["outcome"], "comparison": z.get("comparison"),
                       "r": z["effect"], "n": z.get("n"), "n_quelle": z.get("n_quelle") or "zeile",
                       "zitat": str(z.get("quote") or "")[:200]} for z in ziel],
       "usable": [{"source_id": u["source_id"], "r": u["effect"], "n": u.get("n"), "scale": u["scale"]} for u in std["usable"]],
       "refused": [{"source_id": u["source_id"], "grund": u.get("reason")} for u in std["refused"]],
       "k": erg.get("k"), "pool_z": erg.get("estimate"), "ci": [erg.get("ci_low"), erg.get("ci_high")],
       "pool_r": O._als_r(erg) if erg.get("k") else None, "i2": erg.get("i2"),
       "verworfen": collections.Counter(v["grund"].split(" (")[0] for v in verw).most_common(),
       "iq_r_zeilen_verworfen": iq_verworfen}
(HIER / "zieltor_v2_probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("zielzeilen", "usable", "refused", "k", "pool_r", "i2")}, ensure_ascii=False, indent=1, default=str))
