"""Gegenpruefung: eingebaute V2-Fassung gegen die Messung (lesefenster_ergebnis.md).

    python analysis/schlaf_regeln_20261216/lesefenster_umsetzung_check.py KOPIE_ORDNER

Die Produktion nimmt die Begriffe des Laufs (berichte/begriffe.json,
Einzelwoerter); die Messung nutzte feste Phrasen. Geprueft wird, ob die
eingebaute Fassung die Phrasen-Zielstellen der Messung ebenso abdeckt.
Kein Modell, kein Netz.
"""
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parents[1]))
sys.path.insert(0, str(HIER))
from research_agent.meta import orchestrator as O  # noqa: E402
import lesefenster_messung as M  # noqa: E402


def main(kopie: str) -> None:
    ordner = Path(kopie)
    begriffe = json.loads((ordner / "berichte/begriffe.json").read_text(encoding="utf-8"))
    gate = (ordner / "berichte/03_gatekeeper.md").read_text(encoding="utf-8")
    ids = [z.split("|")[1].strip() for z in gate.splitlines()
           if z.startswith("| PMC") and ("eingeschlossen" in z
                                         or "Korrelationen gedruckt" in z)]
    alt = O.LESEFENSTER_V2_AKTIV
    O.LESEFENSTER_V2_AKTIV = True
    zeilen, abgedeckt, mit_ziel, laengen, stufen = [], 0, 0, [], {}
    try:
        for pmcid in ids:
            text = O._normalisiere((ordner / "fulltext" / ("%s.txt" % pmcid))
                                   .read_text(encoding="utf-8"))
            ab = O._abschnitte(text)
            sperre = [(int(x["start"]), int(x["end"])) for x in ab
                      if x.get("is_references")]
            ziel = M.zielstellen(text, sperre)
            lese, herkunft = O._lesetext(text, ab, begriffe)
            # Zielstelle abgedeckt, wenn ihr Text im Lesetext steht.
            treffer = sum(1 for s, e, _ in ziel if text[s:e].strip() and
                          text[s:e].strip() in lese)
            stufe = herkunft.split(":")[0]
            stufen[stufe] = stufen.get(stufe, 0) + 1
            laengen.append(len(lese))
            if ziel:
                mit_ziel += 1
                abgedeckt += 1 if treffer else 0
            zeilen.append({"pmcid": pmcid, "ziel": len(ziel), "im_fenster": treffer,
                           "laenge": len(lese), "herkunft": herkunft})
    finally:
        O.LESEFENSTER_V2_AKTIV = alt
    zusammen = {"studien": len(ids), "mit_ziel": mit_ziel,
                "abdeckung_umsetzung": abdeckung if (abdeckung := abgedeckt) else 0,
                "abdeckung_messung_v2": 42, "abdeckung_messung_v0": 29,
                "laenge_mittel": round(sum(laengen) / max(1, len(laengen))),
                "laenge_max": max(laengen or [0]), "stufen": stufen,
                "stufe3": sum(1 for z in zeilen if "Stufe 3" in z["herkunft"])}
    (HIER / "lesefenster_umsetzung_check.json").write_text(json.dumps(
        {"zusammenfassung": zusammen, "studien": zeilen}, ensure_ascii=False,
        indent=2), encoding="utf-8")
    print(json.dumps(zusammen, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
