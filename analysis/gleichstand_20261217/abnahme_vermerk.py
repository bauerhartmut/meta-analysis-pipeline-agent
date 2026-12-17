"""Abnahme Regel V (vorregistrierung_vermerk.md, bac35e0): M1, M2, M3-Liste, M4-RCT.

    python analysis/gleichstand_20261217/abnahme_vermerk.py ARBEITSORDNER ABSTRACTS_IQ

Nutzt die Hilfen von abnahme.py (DB-Kopie per Backup samt Volltexten).
Ausgabe: abnahme_vermerk.json. Kein Modell, kein Netz.
M3 (Klassifikation berechtigt/Rauschen am Volltext) steht danach von Hand in
ergebnis_vermerk.md; hier wird nur die Liste der Vermerke ausgegeben.
"""
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(ROOT))
import abnahme as A  # noqa: E402
from research_agent.database import Database  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402

DATEN = {k: v for k, v in A.DATENSAETZE.items() if k != "S1"}
RCT = {
    "ondansetron": ROOT / "data/projekte/ondansetron-vs-placebo-bei-postoperativer-uebelk/laeufe/20261213_121059",
    "dexmedetomidin": ROOT / "data/projekte/dexmedetomidin-vs-placebo-bei-postoperativem-del-2/laeufe/20261213_214816",
}
ENTWURF = {"pmc:PMC8516329": "A1", "pmc:PMC13645706": "A1",
           "pmc:PMC13506468": "A1", "pmc:PMC13856045": "A1"}


def _zieltor(db_pfad, begriffe, quellen, v_an):
    alt = A._schalter(GLEICHSTAND_VERMERK_AKTIV=v_an, GLEICHSTAND_AKTIV=False)
    try:
        ziel, verw = O._zielzeilen(Database(str(db_pfad)), begriffe, quellen)
    finally:
        A._schalter(**alt)
    return {str(z.get("source_id")): z for z in ziel}, verw


def main(arbeit: str, abstracts_iq: str) -> None:
    arbeit = Path(arbeit)
    abstracts = json.loads(Path(abstracts_iq).read_text(encoding="utf-8"))
    alt = A._schalter(VARIABLENPAAR_AKTIV=True, KONSTRUKT_PHRASEN_AKTIV=True,
                      INSTRUMENTWAHL_AKTIV=True, PAARWAHL_D1_AKTIV=False,
                      TEILGRUPPEN_N_AKTIV=False, FACHNOTEN_AKTIV=False)
    erg = {}
    try:
        for kz, (lauf, projekt, _) in DATEN.items():
            db = A._kopie(lauf, arbeit / ("V_" + kz))
            b = A._begriffe(lauf, projekt)
            q = A._quellen(db, abstracts if kz == "IQ" else None)
            aus, _ = _zieltor(db, b, q, False)
            an, _ = _zieltor(db, b, q, True)
            ohne_feld = {s: {k: v for k, v in z.items() if k != "gleichstand"}
                         for s, z in an.items()}
            d = {"studien": len(aus),
                 "ids_gleich": {s: z.get("id") for s, z in aus.items()}
                 == {s: z.get("id") for s, z in an.items()},
                 "zeilen_gleich_bis_auf_feld": ohne_feld == aus,
                 "verloren": [s for s in aus if s not in an],
                 "vermerke": {s: {"gewaehlt": {"id": z["id"], "r": z["effect"], "n": z.get("n"),
                                              "variablentext": O._variablentext(z)[:160]},
                                  "alternativen": z["gleichstand"]}
                              for s, z in an.items() if z.get("gleichstand")}}
            d["anzahl_vermerke"] = len(d["vermerke"])
            d["anteil_vermerke"] = round(len(d["vermerke"]) / max(1, len(an)), 3)
            erg[kz] = d
        # M4: RCT-Zieltor mit V an und aus
        rct = {}
        for name, lauf in RCT.items():
            db = A._kopie(lauf, arbeit / ("V_" + name))
            pico = json.loads((lauf / "berichte/lauf.json").read_text(
                encoding="utf-8")).get("pico") or {}
            b = {k: [v] if v else [] for k, v in pico.items()}
            b["design"] = "rct"  # Begriffe der RCT-Laeufe: nur das PICO der Lauf-Datei
            q = A._quellen(db)
            aus, va = _zieltor(db, b, q, False)
            an, vb = _zieltor(db, b, q, True)
            rct[name] = {"zieltor_gleich": aus == an, "verworfen_gleich": va == vb,
                         "studien": len(aus)}
        erg["RCT"] = rct
    finally:
        A._schalter(**alt)
    a1 = erg["A1"]["vermerke"]
    erg["M2"] = {s: s in a1 for s in ENTWURF}
    erg["M2_alternativen"] = {s: [(x["effect"], x["latent"]) for x in a1[s]["alternativen"]]
                              for s in ENTWURF if s in a1}
    (HIER / "abnahme_vermerk.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1),
                                               encoding="utf-8")
    for kz in DATEN:
        d = erg[kz]
        print(kz, "ids_gleich", d["ids_gleich"], "zeilen_gleich", d["zeilen_gleich_bis_auf_feld"],
              "verloren", d["verloren"], "studien", d["studien"],
              "vermerke", d["anzahl_vermerke"], d["anteil_vermerke"])
    print("M2", erg["M2"]); print("M2 alt", erg["M2_alternativen"]); print("RCT", rct)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
