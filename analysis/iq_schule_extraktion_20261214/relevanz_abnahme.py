"""Abnahme der Relevanzauswahl nach relevanz_vorregistrierung.md (offline).

Aufruf: python analysis/iq_schule_extraktion_20261214/relevanz_abnahme.py
Bildet den Gatekeeper des Beobachtungspfads mit dem echten Code nach
(Normalisierung, Ergebnisfenster, Korrelationsdetektor, _relevanz,
_rang_beobachtung) und schreibt relevanz_abnahme.json.
"""
import asyncio
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parents[1]))
from research_agent.meta import literature  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402
from research_agent.meta.reading import ergebnisfenster, gedruckte_korrelationen  # noqa: E402

LAUF = HIER.parents[1] / "data/IQundSchule/einfluss-von-iq-auf-schulleistung-2/laeufe/20261214_151250"
PICO = {"population": "school-age children", "intervention": "early childhood IQ",
        "comparison": "IQ", "outcome": "academic achievement"}

labels = json.loads((HIER / "relevanz_labels.json").read_text(encoding="utf-8"))["labels"]
review = json.loads((LAUF / "berichte" / "review.json").read_text(encoding="utf-8"))
jahr = {s["pmcid"]: s.get("jahr") for s in review["studien"]}
begriffe = O.mit_design(asyncio.run(literature.zweisprachige_begriffe(PICO, None, None)),
                        "beobachtung")
kandidaten = []
for lab in labels:
    roh = (LAUF / "fulltext" / (lab["pmcid"] + ".txt")).read_text(encoding="utf-8", errors="replace")
    text = O._normalisiere(roh)
    fenster = ergebnisfenster(text, O._abschnitte(text)).get("text") or text
    treffer = gedruckte_korrelationen(fenster, begriffe.get("outcome") or []) \
        or gedruckte_korrelationen(text, begriffe.get("outcome") or [])
    e = {"pmcid": lab["pmcid"], "title": lab["titel"], "abstract": roh[:4000],
         "year": jahr.get(lab["pmcid"]) or 0, "anzahl_treffer": len(treffer),
         "label": lab["label"], "alt": lab["alt_eingeschlossen"]}
    e["relevanz"] = O._relevanz(e, treffer, begriffe)
    e["geeignet"] = bool(treffer) and not e["relevanz"]["grund"]  # wie Gatekeeper
    kandidaten.append(e)
geeignet = sorted([e for e in kandidaten if e["geeignet"]], key=O._rang_beobachtung)
top = geeignet[:20]
rang = {e["pmcid"]: i + 1 for i, e in enumerate(geeignet)}
ergebnis = {
    "geeignet": len(geeignet), "von": len(kandidaten),
    "top20_T": sum(e["label"] == "T" for e in top),
    "alt20_T": sum(e["label"] == "T" and e["alt"] for e in kandidaten),
    "top20_uebersicht": sum(e["relevanz"]["uebersicht"] for e in top),
    "kriterium_1_T_mind_8": sum(e["label"] == "T" for e in top) >= 8,
    "kriterium_2_keine_uebersicht": not any(e["relevanz"]["uebersicht"] for e in top),
    "rang_PMC5175510": rang.get("PMC5175510"), "rang_PMC10850557": rang.get("PMC10850557"),
    "T_ohne_korrelation": [e["pmcid"] for e in kandidaten if e["label"] == "T" and not e["anzahl_treffer"]],
    "rangliste": [{"rang": i + 1, "pmcid": e["pmcid"], "label": e["label"],
                   "E": e["relevanz"]["E"], "O": e["relevanz"]["O"], "K": e["relevanz"]["K"],
                   "treffer": e["anzahl_treffer"], "titel": e["title"][:90]}
                  for i, e in enumerate(geeignet)],
    "nicht_geeignet": [{"pmcid": e["pmcid"], "label": e["label"],
                        "grund": e["relevanz"]["grund"] or "keine Korrelation gedruckt"}
                       for e in kandidaten if not e["geeignet"]],
}
(HIER / "relevanz_abnahme.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in ergebnis.items() if k not in ("rangliste", "nicht_geeignet")}, ensure_ascii=False))
for z in ergebnis["rangliste"][:25]:
    print(z["rang"], z["pmcid"], z["label"], "E%d O%d K%d t%d" % (z["E"], z["O"], z["K"], z["treffer"]), z["titel"])
