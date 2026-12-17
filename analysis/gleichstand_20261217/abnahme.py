"""Abnahme Regel G (vorregistrierung.md, 5bb12df): M1-M4 offline.

    python analysis/gleichstand_20261217/abnahme.py ARBEITSORDNER ABSTRACTS_IQ

ARBEITSORDNER: leerer Ordner im Temp; jede Lauf-DB wird dort per
sqlite3-Backup kopiert (WAL-sicher), die Originale werden nur gelesen.
ABSTRACTS_IQ: Abstracts des IQ-Laufs (wie in instrument_abnahme.py).
Quelltext je Studie (A1, S1-S3): Titel plus Anfang des Volltexts
(5000 Zeichen), denn Abstracts speichert der Lauf nicht. Kontrolle: mit G aus
muss das Zieltor die Review-Zeilen reproduzieren (basis_reproduziert).
Ausgabe: abnahme.json neben diesem Skript. Kein Modell, kein Netz.
"""
import json
import shutil
import sqlite3
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402

SCHLAF = ROOT / "data/projekte/schlafqualitaet"
DATENSAETZE = {
    "A1": (ROOT / "data/projekte/achtsamkeit-und-stress/laeufe/20261217_104623",
           ROOT / "data/projekte/achtsamkeit-und-stress/projekt.json", True),
    "S3": (SCHLAF / "laeufe/20261216_142219", SCHLAF / "projekt.json", True),
    "S1": (SCHLAF / "laeufe/20261216_110525", SCHLAF / "projekt.json", False),
    "S2": (SCHLAF / "laeufe/20261216_120450", SCHLAF / "projekt.json", False),
    "IQ": (ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/laeufe/"
                  "20261215_115030_review2",
           ROOT / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/projekt.json", True),
}
ENTWURF = ["pmc:PMC13856045", "pmc:PMC10987724", "pmc:PMC8516329",
           "pmc:PMC13645706", "pmc:PMC13506468"]


def _schalter(**werte):
    alt = {k: getattr(O, k) for k in werte}
    for k, v in werte.items():
        setattr(O, k, v)
    return alt


def _kopie(quelle: Path, ziel: Path) -> Path:
    ziel.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect("file:%s?mode=ro" % (quelle / "lauf.db").as_posix(), uri=True)
    dst = sqlite3.connect(str(ziel / "lauf.db"))
    src.backup(dst)
    src.close()
    dst.close()
    if (quelle / "fulltext").exists() and not (ziel / "fulltext").exists():
        shutil.copytree(quelle / "fulltext", ziel / "fulltext")
    return ziel / "lauf.db"


def _begriffe(lauf: Path, projekt: Path) -> dict:
    b = json.loads((lauf / "berichte/begriffe.json").read_text(encoding="utf-8"))
    if not b.get("outcome_phrasen"):
        strat = json.loads(projekt.read_text(encoding="utf-8")).get("suchstrategie") or {}
        b.update(O.konstrukt_phrasen(strat.get("pico_en") or {}, strat))
    return b


def _quellen(db_pfad: Path, abstracts=None) -> dict:
    db = Database(str(db_pfad))
    con = sqlite3.connect("file:%s?mode=ro" % db_pfad.as_posix(), uri=True)
    aus = {}
    for sid, titel in con.execute("select id, title from sources"):
        if abstracts is not None:
            rest = abstracts.get(str(sid).replace("pmc:", ""), {}).get("abstract", "")
        else:
            rest = ""
            for (tid,) in con.execute("select id from source_texts where source_id=?", (sid,)):
                try:
                    rest = (db.read_source_text(tid) or "")[:5000]
                except Exception:  # noqa: BLE001 - fehlender Text heisst leer
                    rest = ""
                if rest:
                    break
        aus[sid] = " ".join([titel or "", rest])
    con.close()
    return aus


def _zieltor(db_pfad: Path, begriffe: dict, quellen: dict, g_an: bool) -> dict:
    alt = _schalter(GLEICHSTAND_AKTIV=g_an)
    try:
        ziel, _ = O._zielzeilen(Database(str(db_pfad)), begriffe, quellen)
    finally:
        _schalter(**alt)
    return {str(z.get("source_id")): z for z in ziel}


def _kurz(z):
    if not z:
        return None
    return {"id": z.get("id"), "r": z.get("effect"), "n": z.get("n"),
            "variablentext": O._variablentext(z)[:160],
            "skalenwert": O._skalenwert(z), "latent": O._ist_latent(z),
            "gleichstand": z.get("gleichstand")}


def _review_ids(lauf: Path):
    pfad = lauf / "berichte/review.json"
    if not pfad.exists():
        return None
    zeilen = json.loads(pfad.read_text(encoding="utf-8")).get("zeilen") or []
    return {"pmc:" + str(r["pmcid"]).replace("pmc:", ""): str(r["row_id"]) for r in zeilen}


def _klassifikation(db_pfad: Path, studien) -> list:
    """M3: alle r-Zeilen der Studien mit Merkmal (Skalenwert 0/2 oder latent)."""
    con = sqlite3.connect("file:%s?mode=ro" % db_pfad.as_posix(), uri=True)
    con.row_factory = sqlite3.Row
    aus = []
    for row in con.execute("select * from study_effects where lower(effect_type)='r'"):
        row = dict(row)
        if row["source_id"] not in studien:
            continue
        sw, lat = O._skalenwert(row), O._ist_latent(row)
        if sw != 1 or lat:
            aus.append({"source_id": row["source_id"], "id": row["id"], "r": row["effect"],
                        "variablentext": O._variablentext(row)[:200],
                        "skalenwert": sw, "latent": lat})
    con.close()
    return aus


def _verteilung(db_pfad: Path) -> dict:
    con = sqlite3.connect("file:%s?mode=ro" % db_pfad.as_posix(), uri=True)
    con.row_factory = sqlite3.Row
    zahl = {"zeilen_r": 0, "skalenwert_0": 0, "skalenwert_1": 0, "skalenwert_2": 0,
            "latent": 0}
    for row in con.execute("select * from study_effects where lower(effect_type)='r'"):
        row = dict(row)
        zahl["zeilen_r"] += 1
        zahl["skalenwert_%d" % O._skalenwert(row)] += 1
        zahl["latent"] += int(O._ist_latent(row))
    con.close()
    return zahl


def main(arbeit: str, abstracts_iq: str) -> None:
    arbeit = Path(arbeit)
    abstracts = json.loads(Path(abstracts_iq).read_text(encoding="utf-8"))
    alt = _schalter(VARIABLENPAAR_AKTIV=True, KONSTRUKT_PHRASEN_AKTIV=True,
                    INSTRUMENTWAHL_AKTIV=True, PAARWAHL_D1_AKTIV=False,
                    TEILGRUPPEN_N_AKTIV=False, FACHNOTEN_AKTIV=False)
    erg = {}
    try:
        for kz, (lauf, projekt, mit_basis) in DATENSAETZE.items():
            db_pfad = _kopie(lauf, arbeit / kz)
            begriffe = _begriffe(lauf, projekt)
            quellen = _quellen(db_pfad, abstracts if kz == "IQ" else None)
            ohne = _zieltor(db_pfad, begriffe, quellen, False)
            mit = _zieltor(db_pfad, begriffe, quellen, True)
            review = _review_ids(lauf)
            d = {"zieltor_studien": len(ohne)}
            if mit_basis and review:
                abw = {s: [review[s], (ohne.get(s) or {}).get("id")] for s in review
                       if str((ohne.get(s) or {}).get("id")) != review[s]}
                d["basis_reproduziert"] = not abw
                d["basis_abweichungen"] = abw
                d["review_studien"] = len(review)
            else:
                d["basis_reproduziert"] = "nicht anwendbar"
            alle = sorted(set(ohne) | set(mit))
            d["umgewaehlt"] = {s: {"vorher": _kurz(ohne.get(s)), "nachher": _kurz(mit.get(s))}
                               for s in alle
                               if (ohne.get(s) or {}).get("id") != (mit.get(s) or {}).get("id")}
            d["verloren"] = [s for s in ohne if s not in mit]
            d["gleichstaende"] = {s: _kurz(z) for s, z in mit.items() if z.get("gleichstand")}
            d["in_review_umgewaehlt"] = sorted(s for s in d["umgewaehlt"]
                                               if review and s in review)
            studien = set(review or {}) | set(d["umgewaehlt"])
            d["klassifikation_m3"] = _klassifikation(db_pfad, studien)
            d["verteilung_m4"] = _verteilung(db_pfad)
            if kz == "A1":
                d["entwurfsfaelle"] = {s: {"vorher": _kurz(ohne.get(s)),
                                           "nachher": _kurz(mit.get(s))} for s in ENTWURF}
            erg[kz] = d
    finally:
        _schalter(**alt)
    a1 = erg["A1"]["entwurfsfaelle"]
    n = {s: (a1[s]["nachher"] or {}) for s in a1}
    erg["M1"] = {
        "PMC13856045_manifest_0381": (not n["pmc:PMC13856045"].get("latent")
                                      and n["pmc:PMC13856045"].get("r") == -0.381),
        "PMC10987724_083": n["pmc:PMC10987724"].get("r") == -0.83,
        "gleichstand_gesetzt": {s: bool(n[s].get("gleichstand")) for s in
                                ("pmc:PMC8516329", "pmc:PMC13645706", "pmc:PMC13506468")},
        "werte_unveraendert": {s: (a1[s]["vorher"] or {}).get("r") == n[s].get("r")
                               for s in ("pmc:PMC8516329", "pmc:PMC13645706",
                                         "pmc:PMC13506468")},
    }
    (HIER / "abnahme.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    print(json.dumps(erg["M1"], ensure_ascii=False, indent=1))
    for kz in DATENSAETZE:
        d = erg[kz]
        print(kz, "basis", d["basis_reproduziert"], d.get("basis_abweichungen", ""),
              "| studien", d["zieltor_studien"], "| umgewaehlt", list(d["umgewaehlt"]),
              "| in review", d["in_review_umgewaehlt"], "| verloren", d["verloren"],
              "| gleichstaende", list(d["gleichstaende"]), "| merkmale", len(d["klassifikation_m3"]),
              "|", d["verteilung_m4"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
