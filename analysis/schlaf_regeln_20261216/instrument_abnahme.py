"""Abnahme Regel I (instrument_vorregistrierung.md): M1-M4, offline.

    python analysis/schlaf_regeln_20261216/instrument_abnahme.py LAUF3_KOPIE IQ_KOPIE ABSTRACTS_IQ

LAUF3_KOPIE: Kopie von Lauf 20261216_142219 (lauf.db per backup, fulltext/,
berichte/). Abstracts speichert der Lauf nicht: der Quelltext je Studie ist
Titel plus Anfang des Volltexts (5000 Zeichen). Kontrolle: ohne Regel I muss
das Zieltor genau die Review-Zeilen des Laufs ergeben (`basis_reproduziert`).
IQ_KOPIE: Lauf-Ordner 20261215_115030_review2 (nur gelesen, DB-Kopie im Temp).
Ausgabe: instrument_abnahme.json neben diesem Skript.
"""
import json
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402

IQ_PROJEKT = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/projekt.json"


def _schalter(**werte):
    alt = {k: getattr(O, k) for k in werte}
    for k, v in werte.items():
        setattr(O, k, v)
    return alt


def _zieltor(db, begriffe, quellen, aktiv: bool):
    alt = _schalter(INSTRUMENTWAHL_AKTIV=aktiv)
    try:
        ziel, verworfen = O._zielzeilen(db, begriffe, quellen)
    finally:
        _schalter(**alt)
    return ({str(z.get("source_id")): {k: z.get(k) for k in
                                       ("id", "effect", "n", "outcome", "comparison")}
             for z in ziel}, verworfen)


def _quellen_aus_volltext(kopie: Path) -> dict:
    con = sqlite3.connect("file:%s?mode=ro" % (kopie / "lauf.db").as_posix(), uri=True)
    aus = {}
    for sid, titel in con.execute("select id, title from sources"):
        pfad = kopie / "fulltext" / ("%s.txt" % str(sid).replace("pmc:", ""))
        anfang = pfad.read_text(encoding="utf-8", errors="ignore")[:5000] if pfad.exists() else ""
        aus[sid] = " ".join([titel or "", anfang])
    con.close()
    return aus


def main(lauf3: str, iq: str, ab_iq: str) -> None:
    kopie = Path(lauf3)
    begriffe = json.loads((kopie / "berichte/begriffe.json").read_text(encoding="utf-8"))
    review = json.loads((kopie / "berichte/review.json").read_text(encoding="utf-8"))["zeilen"]
    review_ids = {"pmc:" + r["pmcid"]: str(r["row_id"]) for r in review}
    quellen = _quellen_aus_volltext(kopie)
    db = Database(str(kopie / "lauf.db"))
    erg = {}
    alt = _schalter(VARIABLENPAAR_AKTIV=True, KONSTRUKT_PHRASEN_AKTIV=True,
                    PAARWAHL_D1_AKTIV=False, TEILGRUPPEN_N_AKTIV=False,
                    FACHNOTEN_AKTIV=False)
    try:
        ohne, _ = _zieltor(db, begriffe, quellen, False)
        mit, verw = _zieltor(db, begriffe, quellen, True)
        basis = {s: ohne.get(s, {}).get("id") for s in review_ids}
        erg["basis_reproduziert"] = all(str(basis[s]) == review_ids[s] for s in review_ids)
        erg["basis_abweichungen"] = {s: [review_ids[s], basis[s]] for s in review_ids
                                     if str(basis[s]) != review_ids[s]}
        # M1 Entwurfsfaelle
        p1, p2 = "pmc:PMC10594478", "pmc:PMC13362819"
        erg["M1"] = {"PMC10594478": mit.get(p1), "PMC10594478_ok":
                     (mit.get(p1) or {}).get("effect") == 0.531
                     and "PSQI" in str((mit.get(p1) or {}).get("comparison"))
                     and "controll" not in str((mit.get(p1) or {}).get("comparison")).lower(),
                     "PMC13362819": mit.get(p2), "PMC13362819_ok": p2 not in mit}
        # M2 uebrige Review-Studien
        uebrige = [s for s in review_ids if s not in (p1, p2)]
        erg["M2"] = {"geprueft": len(uebrige),
                     "abweichend": {s: {"vorher": ohne.get(s), "nachher": mit.get(s)}
                                    for s in uebrige
                                    if (ohne.get(s) or {}).get("id") != (mit.get(s) or {}).get("id")},
                     "verloren": [s for s in uebrige if s not in mit]}
        # M3 Beschreibung ueber die ganze Kopie
        i1 = [v for v in verw if "Regel I1" in str(v.get("grund"))]
        erg["M3"] = {"i1_verworfen": len(i1),
                     "i1_studien": sorted({str(v["source_id"]) for v in i1}),
                     "i1_beispiele": [{"source_id": v["source_id"], "outcome": str(v.get("outcome"))[:100]}
                                      for v in i1],
                     "umgewaehlt_gesamt": sorted(s for s in set(ohne) | set(mit)
                                                 if (ohne.get(s) or {}).get("id")
                                                 != (mit.get(s) or {}).get("id"))}
        # M4 IQ-Regression (DB im Temp kopiert)
        iq_ordner = Path(iq)
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / "lauf.db"
            src = sqlite3.connect("file:%s?mode=ro" % (iq_ordner / "lauf.db").as_posix(), uri=True)
            dst = sqlite3.connect(str(ziel))
            src.backup(dst)
            src.close()
            dst.close()
            if (iq_ordner / "fulltext").exists():
                shutil.copytree(iq_ordner / "fulltext", Path(tmp) / "fulltext")
            iq_db = Database(str(ziel))
            iq_b = json.loads((iq_ordner / "berichte/begriffe.json").read_text(encoding="utf-8"))
            strat = json.loads(IQ_PROJEKT.read_text(encoding="utf-8")).get("suchstrategie") or {}
            iq_b.update(O.konstrukt_phrasen(strat.get("pico_en") or {}, strat))
            abstracts = json.loads(Path(ab_iq).read_text(encoding="utf-8"))
            con = sqlite3.connect("file:%s?mode=ro" % ziel.as_posix(), uri=True)
            iq_q = {sid: " ".join([t or "", abstracts.get(str(sid).replace("pmc:", ""), {})
                                   .get("abstract", "")])
                    for sid, t in con.execute("select id, title from sources")}
            con.close()
            iq_ohne, _ = _zieltor(iq_db, iq_b, iq_q, False)
            iq_mit, _ = _zieltor(iq_db, iq_b, iq_q, True)
            frei = ["pmc:PMC9465416", "pmc:PMC7589140", "pmc:PMC9036222"]
            erg["M4"] = {"freigegebene_drin": {f: f in iq_mit for f in frei},
                         "identisch": {s: v["id"] for s, v in iq_ohne.items()}
                         == {s: v["id"] for s, v in iq_mit.items()}}
    finally:
        _schalter(**alt)
    (HIER / "instrument_abnahme.json").write_text(
        json.dumps(erg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"basis_reproduziert": erg["basis_reproduziert"],
                      "basis_abweichungen": erg["basis_abweichungen"],
                      "M1": {k: erg["M1"][k] for k in ("PMC10594478_ok", "PMC13362819_ok")},
                      "M1_wahl": erg["M1"]["PMC10594478"],
                      "M2": {"geprueft": erg["M2"]["geprueft"],
                             "abweichend": list(erg["M2"]["abweichend"]),
                             "verloren": erg["M2"]["verloren"]},
                      "M3": {k: erg["M3"][k] for k in ("i1_verworfen", "i1_studien",
                                                         "umgewaehlt_gesamt")},
                      "M4": erg["M4"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
