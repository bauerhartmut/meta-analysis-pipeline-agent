"""In-Sample-Abnahme der Tabellenregel fuer n (tabellen_n_vorregistrierung.md).

    python analysis/iq_schule_extraktion_20261214/tabellen_n_abnahme.py KOPIE.db

KOPIE.db ist eine Kopie von laeufe/20261214_223217/lauf.db. Neben der Kopie
muss der Ordner fulltext/ des Laufs liegen (die DB speichert Volltexte
relativ). Schreibt tabellen_n_abnahme.json neben dieses Skript.
"""
import asyncio
import json
import sqlite3
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import literature  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402

PROJEKT = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2"
LAUF = PROJEKT / "laeufe/20261214_223217"


def main(kopie: str) -> None:
    projekt = json.loads((PROJEKT / "projekt.json").read_text(encoding="utf-8"))
    pico = {k: str((projekt.get("pico") or {}).get(k) or "")
            for k in ("population", "intervention", "comparison", "outcome")}
    con = sqlite3.connect(kopie)
    anfang = {}
    for sid, pfad in con.execute("select source_id, path from source_texts"):
        datei = LAUF / "fulltext" / Path(pfad or "").name
        if datei.exists():
            anfang[sid] = datei.read_text(encoding="utf-8", errors="replace")[:4000]
    quellen = {sid: " ".join([t or "", anfang.get(sid, "")])
               for sid, t in con.execute("select id, title from sources")}
    begriffe = O.mit_design(asyncio.run(literature.zweisprachige_begriffe(pico, None, None)),
                            "beobachtung")
    db = Database(kopie)
    O.TABELLEN_N_AKTIV = True          # Abnahme misst die Regel selbst
    s = O._standardisierte(db, begriffe, quellen)
    zeilen = []
    for u in s["usable"]:
        text = db.read_source_text(
            (db.get_source_text_for_source(u["source_id"]) or {}).get("id", "")) or ""
        start = int(u.get("quote_start") or -1)
        zeile = text[text.rfind("\n", 0, start) + 1:text.find("\n", start)] if start >= 0 else ""
        zeilen.append({"pmcid": u["source_id"].replace("pmc:", ""), "r": u["effect"],
                       "n": u["n"], "stufe": u.get("n_quelle") or "zeile",
                       "zitat_in_pipe_tabelle": zeile.lstrip().startswith("|"),
                       "fundzeile": zeile[:160]})
    stufe = {z["pmcid"]: (z["n"], z["stufe"]) for z in zeilen}
    muss = {
        "PMC9036222 erhaelt 421 mit tabelle_paar":
            stufe.get("PMC9036222") == (421, "tabelle_paar"),
        "PMC5175510 behaelt 407 aus der Zeile":
            stufe.get("PMC5175510") == (407, "zeile"),
    }
    aus = {"kopie": Path(kopie).name, "zeilen": zeilen, "muss": muss,
           "bestanden": all(muss.values())}
    (HIER / "tabellen_n_abnahme.json").write_text(
        json.dumps(aus, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(aus, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
