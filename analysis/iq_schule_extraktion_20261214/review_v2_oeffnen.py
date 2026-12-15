"""Review fuer Lauf 20261214_223217 mit Zieltor v2 neu aufbauen und oeffnen.

Arbeitet auf einer KOPIE des Laufordners (Original bleibt unberuehrt):
    python analysis/iq_schule_extraktion_20261214/review_v2_oeffnen.py [PORT]

Ziel: laeufe/20261214_223217_zieltor_v2. Gibt es die Kopie schon, wird sie
weiterverwendet (Entscheidungen bleiben erhalten). Kein Netz, kein Modell:
Pooling und Manuskript laufen nach "Finalisieren" lokal (llm=None, ohne R).

Quellentext = Titel + erste 4000 Zeichen des Volltexts. Die DB traegt keine
Abstracts; der echte Lauf nutzte Titel + Abstract der Suchantwort.
"""
import asyncio
import json
import shutil
import sqlite3
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import literature, review, review_ui  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402

PROJEKT = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2"
QUELLE = PROJEKT / "laeufe/20261214_223217"
ZIEL = PROJEKT / "laeufe/20261214_223217_zieltor_v2"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8799


def kopiere() -> None:
    if ZIEL.exists():
        return
    shutil.copytree(QUELLE / "fulltext", ZIEL / "fulltext")
    shutil.copytree(QUELLE / "berichte", ZIEL / "berichte")
    src = sqlite3.connect("file:%s?mode=ro" % (QUELLE / "lauf.db").as_posix(), uri=True)
    dst = sqlite3.connect(str(ZIEL / "lauf.db"))
    src.backup(dst)
    src.close()
    dst.close()


def main() -> None:
    kopiere()
    projekt = json.loads((PROJEKT / "projekt.json").read_text(encoding="utf-8"))
    pico = {k: str((projekt.get("pico") or {}).get(k) or "")
            for k in ("population", "intervention", "comparison", "outcome")}
    frage = projekt.get("these") or ""
    db_pfad = ZIEL / "lauf.db"
    con = sqlite3.connect(str(db_pfad))
    topic = con.execute("select lauf from lauf_status order by geaendert desc limit 1").fetchone()[0]
    anfang = {}
    for sid, pfad in con.execute("select source_id, path from source_texts"):
        datei = ZIEL / "fulltext" / Path(pfad or "").name
        if datei.exists():
            anfang[sid] = datei.read_text(encoding="utf-8", errors="replace")[:4000]
    quellen = {sid: " ".join([t or "", anfang.get(sid, "")])
               for sid, t in con.execute("select id, title from sources")}
    geprueft = [{"pmcid": str(sid).replace("pmc:", ""), "title": t or "", "year": j}
                for sid, t, j in con.execute("select id, title, substr(publication_date, 1, 4) from sources")]
    con.close()
    begriffe = O.mit_design(asyncio.run(literature.zweisprachige_begriffe(pico, None, None)),
                            "beobachtung")
    db = Database(str(db_pfad))
    review.init(db)
    # Wie im echten Lauf: pruefe_zeilen liefert usable + armpruefung.
    vorpruefung = asyncio.run(O.pruefe_zeilen(db, topic, begriffe, quellen,
                                              llm=None, pico=pico))
    berichte = ZIEL / "berichte"
    zustand = O._review_zustand(db, ZIEL, topic, frage, pico, {}, geprueft, [],
                                quellen, begriffe, vorpruefung, [])
    review.setze_status(db, topic, review.STATUS_WARTET,
                        "%d Zeilen zur Pruefung (Zieltor v2)" % len(zustand["zeilen"]))
    print("Zeilen zur Pruefung:", [(z["pmcid"], z.get("effect"), z.get("n"), z.get("n_quelle"))
                                   for z in zustand["zeilen"]], flush=True)
    protokoll = O._protokoll_text(frage, pico, "", design="beobachtung")

    def bei_freigabe() -> dict:
        # Wie im echten Lauf: Entscheidungen lesen, Korrekturen (auch n)
        # erneut durch die Gates schicken, dann poolen (_nach_freigabe).
        erg = asyncio.run(O._nach_freigabe(
            db, ZIEL, berichte, None, False, topic=topic, forschungsfrage=frage,
            pico=pico, query="", suchstring={}, suchergebnis={}, geprueft=geprueft,
            gewaehlt=[], geeignet=[], kandidaten=[], begriffe=begriffe,
            quellen=quellen, stats={}, retries=[], protokoll=protokoll,
            quarantaene=[], vorpruefung=vorpruefung))
        return {"status": review.STATUS_FERTIG, "gepoolt": erg.get("gepoolt"),
                "g": erg.get("g"), "blocker": erg.get("blocker"),
                "manuskript": (erg.get("dateien") or {}).get("manuskript")}

    review_ui.starte(ZIEL, bei_freigabe, lauf=topic, db_pfad=str(db_pfad),
                     host="127.0.0.1", port=PORT, blockierend=True, log=print)


if __name__ == "__main__":
    main()
