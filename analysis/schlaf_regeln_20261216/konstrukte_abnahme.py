"""Abnahme Regel K (konstrukte_vorregistrierung.md): M1-M4, offline.

    python analysis/schlaf_regeln_20261216/konstrukte_abnahme.py SCHLAF_KOPIE ABSTRACTS_SCHLAF IQ_KOPIE ABSTRACTS_IQ

SCHLAF_KOPIE: Kopie von Lauf 20261216_120450 (lauf.db, fulltext/, berichte/).
IQ_KOPIE: Lauf-Ordner 20261215_115030_review2 (wird nur gelesen; die DB wird
vorher in den Scratchpad kopiert). Kein Modell, kein Netz.
Ausgabe: konstrukte_abnahme.json neben diesem Skript.
"""
import asyncio
import json
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HIER))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402
import lesefenster_messung as M  # noqa: E402

SCHLAF_PROJEKT = ROOT / "data/projekte/schlafqualitaet/projekt.json"
IQ_PROJEKT = ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/projekt.json"


def _strategie(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8")).get("suchstrategie") or {}


def _mit_phrasen(begriffe: dict, strategie: dict) -> dict:
    neu = dict(begriffe)
    neu.update(O.konstrukt_phrasen(strategie.get("pico_en") or {}, strategie))
    return neu


def _quellen(db_pfad: Path, abstracts: dict) -> dict:
    con = sqlite3.connect("file:%s?mode=ro" % db_pfad.as_posix(), uri=True)
    aus = {sid: " ".join([t or "", abstracts.get(str(sid).replace("pmc:", ""), {})
                          .get("abstract", "")])
           for sid, t in con.execute("select id, title from sources")}
    con.close()
    return aus


def _schalter(**werte):
    alt = {k: getattr(O, k) for k in werte}
    for k, v in werte.items():
        setattr(O, k, v)
    return alt


def _zieltor(db, begriffe, quellen):
    ziel, verworfen = O._zielzeilen(db, begriffe, quellen)
    return ({str(z.get("id")): {k: z.get(k) for k in ("id", "source_id", "effect",
                                                       "n", "outcome", "comparison")}
             for z in ziel}, verworfen)


def m1(kopie: Path, begriffe: dict) -> dict:
    gate = (kopie / "berichte/03_gatekeeper.md").read_text(encoding="utf-8")
    ids = [z.split("|")[1].strip() for z in gate.splitlines()
           if z.startswith("| PMC") and ("eingeschlossen" in z
                                         or "Korrelationen gedruckt" in z)]
    mit_ziel = abgedeckt = 0
    fehlend = []
    for pmcid in ids:
        text = O._normalisiere((kopie / "fulltext" / ("%s.txt" % pmcid))
                               .read_text(encoding="utf-8"))
        ab = O._abschnitte(text)
        sperre = [(int(x["start"]), int(x["end"])) for x in ab if x.get("is_references")]
        ziel = M.zielstellen(text, sperre)
        lese, _ = O._lesetext(text, ab, begriffe)
        if ziel:
            mit_ziel += 1
            if any(text[s:e].strip() and text[s:e].strip() in lese for s, e, _ in ziel):
                abgedeckt += 1
            else:
                fehlend.append(pmcid)
    return {"mit_ziel": mit_ziel, "abgedeckt": abgedeckt, "fehlend": fehlend,
            "muss_mind_40": abgedeckt >= 40, "soll_42": abgedeckt >= 42}


def m3(db, wort_begriffe: dict, phrasen_begriffe: dict) -> dict:
    """Zeilen, deren Variablen die Einzelwort-, nicht aber die Phrasen-Konstrukte treffen."""
    def treffer(begriffe):
        e = O._expositionsmuster_zeile(begriffe)
        k = O._konstrukte(begriffe)
        return e, k
    alt = _schalter(KONSTRUKT_PHRASEN_AKTIV=False)
    e_w, k_w = treffer(wort_begriffe)
    _schalter(KONSTRUKT_PHRASEN_AKTIV=True)
    e_p, k_p = treffer(phrasen_begriffe)
    _schalter(**alt)
    beispiele = []
    for z in db.get_study_effects() or []:
        text = " ".join(str(z.get(f) or "") for f in ("outcome", "comparison"))
        wort = bool(e_w.search(text)) or k_w[1](text)
        _schalter(KONSTRUKT_PHRASEN_AKTIV=True)
        phrase = bool(e_p.search(text)) or k_p[1](text)
        _schalter(**alt)
        if wort and not phrase:
            beispiele.append({"source_id": z.get("source_id"), "variablen": text[:160]})
    return {"anzahl": len(beispiele), "beispiele": beispiele}


def main(schlaf: str, ab_schlaf: str, iq: str, ab_iq: str) -> None:
    kopie = Path(schlaf)
    wort = json.loads((kopie / "berichte/begriffe.json").read_text(encoding="utf-8"))
    phrasen = _mit_phrasen(wort, _strategie(SCHLAF_PROJEKT))
    quellen = _quellen(kopie / "lauf.db", json.loads(Path(ab_schlaf).read_text(encoding="utf-8")))
    db = Database(str(kopie / "lauf.db"))
    erg = {"phrasen_schlaf": {k: phrasen.get(k) for k in ("intervention_phrasen",
                                                          "outcome_phrasen")}}
    alt = _schalter(VARIABLENPAAR_AKTIV=True, KONSTRUKT_PHRASEN_AKTIV=True,
                    LESEFENSTER_V2_AKTIV=True, PAARWAHL_D1_AKTIV=False,
                    TEILGRUPPEN_N_AKTIV=False, FACHNOTEN_AKTIV=False)
    try:
        erg["M1"] = m1(kopie, phrasen)
        mit_k, verw_k = _zieltor(db, phrasen, quellen)
        _schalter(KONSTRUKT_PHRASEN_AKTIV=False)
        ohne_k, _ = _zieltor(db, wort, quellen)
        _schalter(KONSTRUKT_PHRASEN_AKTIV=True)
        werte = {(str(z["source_id"]), z["effect"]) for z in mit_k.values()}
        richtige = [("pmc:PMC12235964", 0.4), ("pmc:PMC13463745", 0.475),
                    ("pmc:PMC13163972", 0.235)]
        falsche = [("pmc:PMC12235964", 0.35), ("pmc:PMC13463745", -0.353)]
        erg["M2"] = {
            "zieltor_mit_k": list(mit_k.values()),
            "richtige_drin": {"%s %s" % r: r in werte for r in richtige},
            "falsche_draussen": {"%s %s" % f: f not in werte for f in falsche},
            "neu_gegenueber_wortkonstrukten": [mit_k[i] for i in mit_k if i not in ohne_k],
            "weg_gegenueber_wortkonstrukten": [ohne_k[i] for i in ohne_k if i not in mit_k],
            "verworfen_gruende_mit_k": sorted({v["grund"] for v in verw_k}),
        }
        erg["M3"] = m3(db, wort, phrasen)
        # M4: IQ-Kopie (nur lesend; DB in ein Temp-Verzeichnis kopiert)
        iq_ordner = Path(iq)
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / "lauf.db"
            src = sqlite3.connect("file:%s?mode=ro" % (iq_ordner / "lauf.db").as_posix(), uri=True)
            dst = sqlite3.connect(str(ziel))
            src.backup(dst)
            src.close()
            dst.close()
            shutil.copytree(iq_ordner / "fulltext", Path(tmp) / "fulltext")
            iq_db = Database(str(ziel))
            iq_wort = json.loads((iq_ordner / "berichte/begriffe.json").read_text(encoding="utf-8"))
            iq_phr = _mit_phrasen(iq_wort, _strategie(IQ_PROJEKT))
            iq_q = _quellen(ziel, json.loads(Path(ab_iq).read_text(encoding="utf-8")))
            iq_mit, _ = _zieltor(iq_db, iq_phr, iq_q)
            _schalter(KONSTRUKT_PHRASEN_AKTIV=False)
            iq_ohne, _ = _zieltor(iq_db, iq_wort, iq_q)
            _schalter(KONSTRUKT_PHRASEN_AKTIV=True)
            frei = ["pmc:PMC9465416", "pmc:PMC7589140", "pmc:PMC9036222"]
            quellen_mit = {str(z["source_id"]) for z in iq_mit.values()}
            erg["M4"] = {
                "phrasen_iq": {k: iq_phr.get(k) for k in ("intervention_phrasen",
                                                          "outcome_phrasen")},
                "freigegebene_drin": {f: f in quellen_mit for f in frei},
                "identisch": sorted(iq_mit) == sorted(iq_ohne),
                "nur_mit_k": [iq_mit[i] for i in iq_mit if i not in iq_ohne],
                "nur_ohne_k": [iq_ohne[i] for i in iq_ohne if i not in iq_mit],
            }
    finally:
        _schalter(**alt)
    (HIER / "konstrukte_abnahme.json").write_text(json.dumps(
        erg, ensure_ascii=False, indent=2), encoding="utf-8")
    kurz = {"M1": {k: erg["M1"][k] for k in ("mit_ziel", "abgedeckt", "muss_mind_40", "soll_42")},
            "M2": {k: erg["M2"][k] for k in ("richtige_drin", "falsche_draussen")},
            "M2_neu": len(erg["M2"]["neu_gegenueber_wortkonstrukten"]),
            "M2_weg": len(erg["M2"]["weg_gegenueber_wortkonstrukten"]),
            "M3": erg["M3"]["anzahl"],
            "M4": {k: erg["M4"][k] for k in ("freigegebene_drin", "identisch")}}
    print(json.dumps(kurz, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
