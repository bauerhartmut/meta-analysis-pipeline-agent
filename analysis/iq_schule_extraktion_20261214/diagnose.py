"""Diagnose: warum der IQ-Schulleistungs-Lauf 20261214_151250 keine Zahl poolt.

Read-only auf einer DB-Kopie. Aufruf:
    python analysis/iq_schule_extraktion_20261214/diagnose.py KOPIE.db LAUFORDNER

Ergebnis: diagnose.json neben diesem Skript.
1. Inventar der gelesenen Zeilen (Effekttyp, befuellte Felder).
2. Echter Torcode `_zielzeilen` mit den Lauf-Begriffen (PICO englisch).
3. Kontrafaktisch: PICO-Tore aus -> woran scheitert jede Zeile dann?
4. Abstinenzgruende aus review.json zum Abgleich.
"""
import asyncio
import collections
import json
import sqlite3
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parents[1]))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import literature  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402

PICO = {"population": "school-age children", "intervention": "early childhood IQ",
        "comparison": "IQ", "outcome": "academic achievement"}


def kurz(grund: str) -> str:
    return grund.split(" (")[0]


def main(db_pfad: str, lauf: str) -> dict:
    con = sqlite3.connect(db_pfad)
    con.row_factory = sqlite3.Row
    zeilen = [dict(r) for r in con.execute("select * from study_effects")]
    felder = ["effect", "se", "ci_low", "n", "events", "events_control",
              "n_treatment", "n_control", "arm1_mean", "arm2_mean"]
    distinkt = {(z["source_id"], z["outcome"], z["effect_type"], z["effect"])
                for z in zeilen}
    inventar = {
        "zeilen": len(zeilen),
        "distinkte_werte": len(distinkt),
        "quellen_mit_zeilen": len({z["source_id"] for z in zeilen}),
        "quellen_im_volltext": con.execute(
            "select count(*) from source_texts").fetchone()[0],
        "effekttyp": collections.Counter(z["effect_type"] for z in zeilen).most_common(),
        "befuellt": {f: sum(z[f] is not None for z in zeilen) for f in felder},
        "rejection_reason": collections.Counter(
            z["rejection_reason"] or "" for z in zeilen).most_common(),
    }
    begriffe = asyncio.run(literature.zweisprachige_begriffe(PICO, None, None))
    # Die DB traegt keine Abstracts (sources.content leer). Naeherung an
    # Titel/Abstract der Suchantwort: Titel + Volltextanfang (4000 Zeichen).
    volltext = Path(lauf) / "fulltext"
    anfang = {}
    for sid, pfad in con.execute("select source_id, path from source_texts"):
        datei = volltext / Path(pfad or "").name
        if datei.exists():
            anfang[sid] = datei.read_text(encoding="utf-8", errors="replace")[:4000]
    quellen = {sid: " ".join([t or "", anfang.get(sid, "")]) for sid, t in
               con.execute("select id,title from sources")}
    db = Database(db_pfad)
    ziel, verworfen = O._zielzeilen(db, begriffe, quellen)
    echt = {"begriffe_intervention": begriffe.get("intervention"),
            "begriffe_comparison": begriffe.get("comparison"),
            "begriffe_outcome": begriffe.get("outcome"),
            "zielzeilen": len(ziel),
            "verworfen": collections.Counter(kurz(v["grund"]) for v in verworfen).most_common(),
            "hinweis": "quellen = Titel + Volltextanfang (4000 Zeichen); der Lauf "
                       "nutzte Titel + Abstract der Suchantwort (nicht in der DB)"}
    # Kontrafaktisch: kein PICO-Wort, jede Quelle nennt eine Kontrolle.
    ziel2, verw2 = O._zielzeilen(db, {}, {k: "control" for k in quellen})
    ohne_tore = {"zielzeilen": len(ziel2),
                 "verworfen": collections.Counter(kurz(v["grund"]) for v in verw2).most_common()}
    review = json.loads((Path(lauf) / "berichte" / "review.json").read_text(encoding="utf-8"))
    lauf_abst = collections.Counter(kurz(a["grund"]) for a in review["abstinenz"]).most_common()
    # Korrelationen mit n: was ein r-Pfad faende.
    r_n = [z for z in zeilen if z["effect_type"] == "r" and z["effect"] is not None and z["n"]]
    r_quellen = collections.Counter(z["source_id"] for z in r_n).most_common()
    # Korrelationspfad (ab Commit nach 33be224): design = beobachtung.
    from research_agent.meta.pooling import pool
    begriffe_b = O.mit_design(begriffe, "beobachtung")
    ziel_b, verw_b = O._zielzeilen(db, begriffe_b, quellen)
    std = O._standardisierte(db, begriffe_b, quellen)
    pool_b = pool(std["usable"], "reml")
    korrelationspfad = {
        "zielzeilen": len(ziel_b),
        "verworfen": collections.Counter(kurz(v["grund"]) for v in verw_b).most_common(),
        "usable": [{"source_id": u["source_id"], "outcome": u["outcome"],
                    "comparison": u.get("comparison"), "r": u["effect"],
                    "n": u.get("n"), "scale": u["scale"]} for u in std["usable"]],
        "refused": [{"source_id": u["source_id"], "outcome": u["outcome"],
                     "grund": u.get("reason")} for u in std["refused"]],
        "pool_k": pool_b.get("k"),
        "pool_r": O._als_r(pool_b) if pool_b.get("k") else None,
    }
    return {"lauf": str(lauf), "inventar": inventar, "tor_echt": echt,
            "korrelationspfad": korrelationspfad,
            "tor_kontrafaktisch_ohne_pico": ohne_tore,
            "lauf_review_abstinenz": lauf_abst, "lauf_review_zeilen": len(review["zeilen"]),
            "korrelationen_mit_n": {"zeilen": len(r_n), "quellen": r_quellen}}


if __name__ == "__main__":
    erg = main(sys.argv[1], sys.argv[2])
    (HIER / "diagnose.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    print(json.dumps(erg, ensure_ascii=False, indent=1))
