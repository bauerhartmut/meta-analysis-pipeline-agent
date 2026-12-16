"""Abnahme der Regeln A, C und D1 auf einer Kopie von Lauf 20261216_120450.

    python analysis/schlaf_regeln_20261216/abnahme.py KOPIE_ORDNER ABSTRACTS_JSON

KOPIE_ORDNER enthaelt lauf.db, fulltext/ und berichte/begriffe.json (Kopie,
nie der laufende Lauf). Wie im Lauf: Quellentext = Titel + Abstract. Je
Variante werden die Schalter nur im Speicher gesetzt und `pruefe_zeilen`
(ohne Modell) ausgefuehrt. Ausgabe: abnahme.json neben diesem Skript mit
den Review-Zeilen je Variante und den Zeilen, die eine Regel aendert -
das ist die vorregistrierte Stichprobe fuer die Handpruefung.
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
from research_agent.meta import orchestrator as O  # noqa: E402

SCHALTER = ("VARIABLENPAAR_AKTIV", "FACHNOTEN_AKTIV", "TEILGRUPPEN_N_AKTIV",
            "PAARWAHL_D1_AKTIV")
VARIANTEN = {
    "basis": {},
    "A": {"VARIABLENPAAR_AKTIV": True},
    "C": {"TEILGRUPPEN_N_AKTIV": True},
    "A+D1": {"VARIABLENPAAR_AKTIV": True, "PAARWAHL_D1_AKTIV": True},
    "A+C+D1": {"VARIABLENPAAR_AKTIV": True, "TEILGRUPPEN_N_AKTIV": True,
               "PAARWAHL_D1_AKTIV": True},
}
FELDER = ("row_id", "id", "source_id", "effect_type", "effect", "n",
          "n_quelle", "outcome", "comparison", "quote", "paar_quelle", "mass")


def _kurz(zeile: dict) -> dict:
    return {f: zeile.get(f) for f in FELDER if f in zeile}


def main(kopie: str, abstracts: str) -> None:
    ordner = Path(kopie)
    begriffe = json.loads((ordner / "berichte/begriffe.json").read_text(encoding="utf-8"))
    ab = json.loads(Path(abstracts).read_text(encoding="utf-8"))
    con = sqlite3.connect(str(ordner / "lauf.db"))
    topic = con.execute("select lauf from lauf_status order by geaendert desc "
                        "limit 1").fetchone()[0]
    quellen = {sid: " ".join([t or "", ab.get(str(sid).replace("pmc:", ""), {})
                              .get("abstract", "")])
               for sid, t in con.execute("select id, title from sources")}
    con.close()
    db = Database(str(ordner / "lauf.db"))
    projekt = json.loads((ROOT / "data/projekte/schlafqualitaet/projekt.json")
                         .read_text(encoding="utf-8"))
    pico = {k: str((projekt.get("pico") or {}).get(k) or "")
            for k in ("population", "intervention", "comparison", "outcome")}
    ergebnis = {"lauf": "20261216_120450", "varianten": {}}
    alt = {s: getattr(O, s) for s in SCHALTER}
    try:
        for name, setzen in VARIANTEN.items():
            for s in SCHALTER:
                setattr(O, s, bool(setzen.get(s, False)))
            ziel, verworfen = O._zielzeilen(db, begriffe, quellen)
            vor = asyncio.run(O.pruefe_zeilen(db, topic, begriffe, quellen,
                                              llm=None, pico=pico))
            ergebnis["varianten"][name] = {
                "zieltor": [_kurz(z) for z in ziel],
                "verworfen_gruende": sorted({v["grund"] for v in verworfen}),
                "verworfen": [{k: v.get(k) for k in ("id", "source_id", "grund")}
                              for v in verworfen],
                "review": [_kurz(u) for u in vor["usable"]],
            }
    finally:
        for s, w in alt.items():
            setattr(O, s, w)
    basis = {str(z.get("id")): z for z in ergebnis["varianten"]["basis"]["zieltor"]}
    for name in VARIANTEN:
        if name == "basis":
            continue
        v = {str(z.get("id")): z for z in ergebnis["varianten"][name]["zieltor"]}
        ergebnis["varianten"][name]["aenderungen"] = {
            "entfernt": [basis[i] for i in basis if i not in v],
            "neu": [v[i] for i in v if i not in basis],
            "geaendert": [{"vorher": basis[i], "nachher": v[i]} for i in v
                          if i in basis and (v[i].get("effect"), v[i].get("n"))
                          != (basis[i].get("effect"), basis[i].get("n"))],
        }
    (HIER / "abnahme.json").write_text(json.dumps(ergebnis, ensure_ascii=False,
                                                  indent=2), encoding="utf-8")
    for name, v in ergebnis["varianten"].items():
        a = v.get("aenderungen") or {}
        print("%-7s zieltor %2d  review %2d  entfernt %d  neu %d  geaendert %d"
              % (name, len(v["zieltor"]), len(v["review"]),
                 len(a.get("entfernt", [])), len(a.get("neu", [])),
                 len(a.get("geaendert", []))))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
