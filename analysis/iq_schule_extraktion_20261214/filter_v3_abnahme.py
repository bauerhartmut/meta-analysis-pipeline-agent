"""Abnahme Filter v3 (filter_v3_vorregistrierung.md), deskriptiv.

    python analysis/iq_schule_extraktion_20261214/filter_v3_abnahme.py \
        KOPIE27_DIR KOPIE397_DIR ABSTRACTS_JSON [ALT_COMMIT]

Jedes KOPIE-Verzeichnis enthaelt lauf.db und fulltext/ des Laufs. Gearbeitet
wird auf einer frischen Arbeitskopie je Durchgang; die Kopien bleiben
unveraendert. ALT_COMMIT (Standard 869bcce) liefert den Orchestrator ohne
die Regeln. Schreibt filter_v3_abnahme.json neben dieses Skript.
"""
import asyncio
import importlib.util
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import literature  # noqa: E402
from research_agent.meta import orchestrator as NEU  # noqa: E402

PROJEKT = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2"
QUARANTAENE = "kein verifizierter Zitatbeleg (Quarantaene der Pipeline)"


def lade_alt(commit: str):
    quelle = subprocess.run(
        ["git", "show", "%s:research_agent/meta/orchestrator.py" % commit],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    import re
    quelle = re.sub(r"^(\s*)from \.\. import ", r"\1from research_agent import ",
                    quelle, flags=re.M)
    quelle = re.sub(r"^(\s*)from \.\.(\w)", r"\1from research_agent.\2", quelle, flags=re.M)
    quelle = re.sub(r"^(\s*)from \. import ", r"\1from research_agent.meta import ",
                    quelle, flags=re.M)
    quelle = re.sub(r"^(\s*)from \.(\w)", r"\1from research_agent.meta.\2", quelle, flags=re.M)
    pfad = Path(tempfile.mkdtemp()) / "orchestrator_alt.py"
    pfad.write_text(quelle, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("orchestrator_alt", pfad)
    modul = importlib.util.module_from_spec(spec)
    sys.modules["orchestrator_alt"] = modul
    spec.loader.exec_module(modul)
    return modul


def arbeitskopie(kopie: Path) -> Path:
    ziel = Path(tempfile.mkdtemp()) / kopie.name
    ziel.mkdir()
    shutil.copytree(kopie / "fulltext", ziel / "fulltext")
    shutil.copy2(kopie / "lauf.db", ziel / "lauf.db")
    con = sqlite3.connect(ziel / "lauf.db")
    # Pipeline-Reihenfolge nachstellen: die Quarantaene der Laufzeit wird
    # zurueckgesetzt und neu gesetzt (mit bzw. ohne Zitatrand davor).
    con.execute("UPDATE study_effects SET rejection_reason = '' "
                "WHERE rejection_reason = ?", (QUARANTAENE,))
    con.commit()
    con.close()
    return ziel


def begriffe_fuer(szenario: str, pico: dict) -> dict:
    b = asyncio.run(literature.zweisprachige_begriffe(pico, None, None))
    if szenario == "eng":
        b = dict(b, intervention=["IQ"], intervention_englisch=["early childhood", "IQ"])
    return NEU.mit_design(b, "beobachtung")


def durchgang(modul, kopie: Path, quellen_ab: dict, begriffe: dict, rand: bool) -> dict:
    arbeit = arbeitskopie(kopie)
    db = Database(str(arbeit / "lauf.db"))
    gerettet = modul._zitatrand(db) if rand else []
    modul._quarantaene(db)
    con = sqlite3.connect(arbeit / "lauf.db")
    quellen = {sid: " ".join([t or "", quellen_ab.get(str(sid).replace("pmc:", ""), {})
                              .get("abstract", "")])
               for sid, t in con.execute("select id, title from sources")}
    s = modul._standardisierte(db, begriffe, quellen)
    filter_weg = sorted({str(v.get("source_id")) for v in s["verworfen"]
                         if "nennt die Intervention nicht" in str(v.get("grund"))})
    return {"usable": [(u["source_id"], u["effect"], u["n"], u.get("n_quelle") or "zeile")
                       for u in s["usable"]],
            "interventionsfilter": filter_weg, "zitatrand": gerettet}


def main(k27: str, k397: str, abstracts: str, alt_commit: str = "869bcce") -> None:
    alt = lade_alt(alt_commit)
    ab = json.loads(Path(abstracts).read_text(encoding="utf-8"))
    projekt = json.loads((PROJEKT / "projekt.json").read_text(encoding="utf-8"))
    pico = {k: str((projekt.get("pico") or {}).get(k) or "")
            for k in ("population", "intervention", "comparison", "outcome")}
    aus = {"alt_commit": alt_commit, "laeufe": {}}
    for name, kopie in (("27B_223217", Path(k27)), ("397B_103159", Path(k397))):
        aus["laeufe"][name] = {}
        for szenario in ("deterministisch", "eng"):
            b = begriffe_fuer(szenario, pico)
            aus["laeufe"][name][szenario] = {
                "ohne_regeln": durchgang(alt, kopie, ab, b, rand=False),
                "mit_regeln": durchgang(NEU, kopie, ab, b, rand=True)}
    eng = aus["laeufe"]["397B_103159"]["eng"]["ohne_regeln"]["interventionsfilter"]
    aus["vorbedingung_eng"] = {
        "PMC9036222 scheitert ohne Regel 1 am Interventionsfilter (397B)":
            "pmc:PMC9036222" in eng}
    (HIER / "filter_v3_abnahme.json").write_text(
        json.dumps(aus, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(aus, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:])
