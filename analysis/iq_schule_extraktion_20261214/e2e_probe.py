"""E2E-Probe des Korrelationspfads auf einer Scratch-Kopie (nicht im Repo).
Eine synthetische Zeile SYNTH-1 (Quelle PMC9036222) macht k = 2; sie ist
ein Testdatum, keine Lesung."""
import asyncio, json, sqlite3, sys
from pathlib import Path
sys.path.insert(0, "D:/daswu/AIResearch")
from research_agent.database import Database
from research_agent.meta import literature, orchestrator as O
S = Path(sys.argv[1])
db_pfad = S / "lauf.db"
con = sqlite3.connect(db_pfad); con.row_factory = sqlite3.Row
basis = dict(con.execute("select * from study_effects where source_id='pmc:PMC5175510' "
                         "and effect_type='r' and outcome like 'Mid-year Arabic%' limit 1").fetchone())
synth = dict(basis, id="SYNTH-1", source_id="pmc:PMC9036222", effect=0.40, n=300,
             outcome="Mid-year Arabic score (SYNTH)", disputed=0, rejection_reason="")
cols = ",".join(synth); con.execute("insert into study_effects (%s) values (%s)" % (
    cols, ",".join("?" * len(synth))), list(synth.values())); con.commit()
pico = {"population": "school-age children", "intervention": "early childhood IQ",
        "comparison": "IQ", "outcome": "academic achievement"}
begriffe = O.mit_design(asyncio.run(literature.zweisprachige_begriffe(pico, None, None)), "beobachtung")
anfang = {}
for sid, pfad in con.execute("select source_id, path from source_texts"):
    d = S / "fulltext" / Path(pfad or "").name
    if d.exists():
        anfang[sid] = d.read_text(encoding="utf-8", errors="replace")[:4000]
quellen = {sid: (t or "") + " " + anfang.get(sid, "") for sid, t in con.execute("select id,title from sources")}
quellen["pmc:PMC9036222"] += " IQ"
db = Database(str(db_pfad))
erg = asyncio.run(O.finalisiere(
    db, S, S / "berichte", None, False, topic="IQ", forschungsfrage="IQ und Schule",
    pico=pico, query="q", suchstring={"query": "q"}, suchergebnis={}, geprueft=[],
    gewaehlt=[], geeignet=[], kandidaten=[], begriffe=begriffe, quellen=quellen,
    stats={}, retries=[], protokoll=O._protokoll_text("IQ", pico, "q", design="beobachtung"),
    quarantaene=[], modus="autonom"))
daten = json.loads((S / "berichte" / "analyse.json").read_text(encoding="utf-8"))
print("design", daten.get("design"), "k", daten["pool_reml"].get("k"))
print("pool_r", daten.get("pool_r"))
print("stichproben", [(s["source_id"], s.get("n"), s.get("gespeichert"), s.get("fehler")) for s in daten["stichproben"]])
print("ergebnis-keys", {k: erg.get(k) for k in ("design", "skala", "g", "fisher_z", "r", "gepoolt")} if isinstance(erg, dict) else erg)
