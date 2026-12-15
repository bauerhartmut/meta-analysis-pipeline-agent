"""Review eines abgeschlossenen Laufs auf einer Kopie neu oeffnen.

    python analysis/iq_schule_extraktion_20261214/review_kopie_oeffnen.py \
        LAUF_ID ABSTRACTS_JSON [PORT]

Kopiert laeufe/LAUF_ID nach laeufe/LAUF_ID_review2 (einmalig; danach wird
die Kopie weiterverwendet, Entscheidungen bleiben erhalten). Wie im echten
Lauf: Quellentext = Titel + Abstract (Europe PMC, ABSTRACTS_JSON), Begriffe
aus berichte/begriffe.json des Laufs. Bricht ab, wenn die Kopie andere
Review-Zeilen ergibt als der Lauf. Kein Modell, kein Netz; Pooling nach
"Finalisieren" lokal (llm=None, ohne R).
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
from research_agent.meta import review, review_ui  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402

PROJEKT = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2"


def kopiere(quelle: Path, ziel: Path) -> None:
    if ziel.exists():
        return
    ziel.mkdir(parents=True)
    shutil.copytree(quelle / "fulltext", ziel / "fulltext")
    shutil.copytree(quelle / "berichte", ziel / "berichte")
    src = sqlite3.connect("file:%s?mode=ro" % (quelle / "lauf.db").as_posix(), uri=True)
    dst = sqlite3.connect(str(ziel / "lauf.db"))
    src.backup(dst)
    src.close()
    dst.close()


def main(lauf_id: str, abstracts: str, port: int = 8799) -> None:
    quelle = PROJEKT / "laeufe" / lauf_id
    ziel = PROJEKT / "laeufe" / (lauf_id + "_review2")
    soll = json.loads((quelle / "berichte/review.json").read_text(encoding="utf-8"))
    kopiere(quelle, ziel)
    # Fruehere Handkorrekturen (n, Zahlen, Zitat) leben in review.json; der
    # Neuaufbau unten wuerde sie verwerfen. Erst die Kopie, sonst der Lauf.
    vorher = json.loads((ziel / "berichte/review.json").read_text(encoding="utf-8"))
    korrigiert = {str(z["row_id"]): z for z in (vorher.get("zeilen") or [])
                  + (soll.get("zeilen") or []) if z.get("korrigiert")}
    ab = json.loads(Path(abstracts).read_text(encoding="utf-8"))
    projekt = json.loads((PROJEKT / "projekt.json").read_text(encoding="utf-8"))
    pico = {k: str((projekt.get("pico") or {}).get(k) or "")
            for k in ("population", "intervention", "comparison", "outcome")}
    frage = projekt.get("these") or ""
    begriffe = json.loads((quelle / "berichte/begriffe.json").read_text(encoding="utf-8"))
    db_pfad = ziel / "lauf.db"
    con = sqlite3.connect(str(db_pfad))
    topic = con.execute("select lauf from lauf_status order by geaendert desc limit 1").fetchone()[0]
    quellen = {sid: " ".join([t or "", ab.get(str(sid).replace("pmc:", ""), {})
                              .get("abstract", "")])
               for sid, t in con.execute("select id, title from sources")}
    geprueft = [{"pmcid": str(sid).replace("pmc:", ""), "title": t or "", "year": j}
                for sid, t, j in con.execute(
                    "select id, title, substr(publication_date, 1, 4) from sources")]
    con.close()
    db = Database(str(db_pfad))
    review.init(db)
    vorpruefung = asyncio.run(O.pruefe_zeilen(db, topic, begriffe, quellen,
                                              llm=None, pico=pico))
    ist = sorted(str(u["row_id"]) for u in vorpruefung["usable"])
    erwartet = sorted(str(z["row_id"]) for z in soll["zeilen"])
    if ist != erwartet:
        raise SystemExit("Kopie weicht vom Lauf ab: %s statt %s" % (ist, erwartet))
    print("Kopie reproduziert die %d Review-Zeilen des Laufs." % len(ist), flush=True)
    berichte = ziel / "berichte"
    zustand = O._review_zustand(db, ziel, topic, frage, pico, {}, geprueft, [],
                                quellen, begriffe, vorpruefung, [])
    uebernommen = 0
    for zeile in zustand["zeilen"]:
        alt = korrigiert.get(str(zeile.get("row_id")))
        if alt:
            for feld in ("n", "n_quelle", "events", "events_control", "n_treatment",
                         "n_control", "quote", "quote_start", "quote_end",
                         "korrigiert", "entscheidung", "notiz"):
                if feld in alt:
                    zeile[feld] = alt[feld]
            uebernommen += 1
    if uebernommen:
        review.schreibe_review(ziel, zustand)
        print("Handkorrekturen uebernommen: %d" % uebernommen, flush=True)
    review.setze_status(db, topic, review.STATUS_WARTET,
                        "%d Zeilen zur Pruefung (Kopie)" % len(zustand["zeilen"]))
    protokoll = O._protokoll_text(frage, pico, "", design="beobachtung")

    def bei_freigabe() -> dict:
        erg = asyncio.run(O._nach_freigabe(
            db, ziel, berichte, None, False, topic=topic, forschungsfrage=frage,
            pico=pico, query="", suchstring={}, suchergebnis={}, geprueft=geprueft,
            gewaehlt=[], geeignet=[], kandidaten=[], begriffe=begriffe,
            quellen=quellen, stats={}, retries=[], protokoll=protokoll,
            quarantaene=[], vorpruefung=vorpruefung))
        return {"status": review.STATUS_FERTIG, "gepoolt": erg.get("gepoolt"),
                "g": erg.get("g"), "blocker": erg.get("blocker"),
                "manuskript": (erg.get("dateien") or {}).get("manuskript")}

    review_ui.starte(ziel, bei_freigabe, lauf=topic, db_pfad=str(db_pfad),
                     host="127.0.0.1", port=int(port), blockierend=True, log=print)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *(int(a) for a in sys.argv[3:4]))
