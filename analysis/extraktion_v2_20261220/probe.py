"""Trockenprobe der Codepruefung v2 ohne Modellaufruf.

Die gespeicherten Skill-Antworten des Benchmarks (22 Studien) werden in das
Format der Version 2 uebertragen und neu geprueft. Damit sind diese 22 Studien
ab jetzt ENTWICKLUNGSSATZ. Die Probe sagt nichts darueber, wie gut das Modell
mit der neuen Anweisung antwortet.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parents[1]), str(HIER.parent / "skill_benchmark_20261220")]
from lauf import GOLD, ROH, doku, lies_json, werte_aus
from research_agent.meta.extraktion_skills import pruefung as v1
from research_agent.meta.extraktion_skills.v2 import pruefung as v2


def uebertragen(x):
    """v1-Antwort in v2-Form. Nur Umbenennung; nichts wird ergaenzt."""
    k, g = x.get("correlation") or {}, x.get("sample_size") or {}
    f, n = g.get("for_result"), g.get("analysed")
    wahl = f or n
    skalen = {}
    for s in x.get("scales") or []:
        r, u = s.get("printed_direction"), s.get("reversal")
        skalen[s.get("variable")] = {
            "instrument": s.get("instrument"), "instrument_evidence": s.get("instrument_evidence"),
            "original_direction": {"status": "found" if r in v1.RICHTUNGEN else "not_reported", "value": r if r in v1.RICHTUNGEN else None, "evidence": s.get("direction_evidence")},
            "reversal": {"status": {"by_authors": "found", "none_reported": "not_reported"}.get(u, "unclear"), "evidence": s.get("reversal_evidence")}}
    return {"correlation": {**k, "type": k.get("type")}, "measurement_time": {"status": "found" if k.get("wave") else "single", "label": k.get("wave")},
            "sample_size": {"status": "found", "value": wahl.get("value"), "basis": "this_result" if f else "whole_sample", "evidence": wahl} if wahl else {}, "scales": skalen}


def faelschungen(x):
    """Absichtlich falsche Fassungen: (betroffene Pruefung, Name, Antwort)."""
    def kopie(aendern):
        neu = json.loads(json.dumps(x))
        aendern(neu)
        return neu
    k = x["correlation"]
    r = str(k["coefficient"]).strip()
    z = r.rstrip("*")
    yield "wert", "Vorzeichen gedreht", kopie(lambda y: y["correlation"].update(coefficient=z[1:] if z[0] in "-−" else "-" + z))
    yield "wert", "Ziffer geändert", kopie(lambda y: y["correlation"].update(coefficient=z[:-1] + str((int(z[-1]) + 1) % 10)))
    if (k.get("location") or {}).get("table"):
        yield "wert", "Nachbarzeile", kopie(lambda y: y["correlation"]["location"].update(row=k["location"]["row"] - 1))
        yield "wert", "Nachbarspalte", kopie(lambda y: y["correlation"]["location"].update(column=k["location"]["column"] - 1))
    yield "korrelationsart", "andere Korrelationsart", kopie(lambda y: y["correlation"].update(type="Kendall"))
    if x["sample_size"]:
        yield "fallzahl", "andere Fallzahl", kopie(lambda y: y["sample_size"].update(value=x["sample_size"]["value"] + 7))
    for v, s in x["scales"].items():
        if s["original_direction"]["value"] in v1.UMKEHR:
            yield "richtung", "Richtung gedreht", kopie(lambda y: y["scales"][v]["original_direction"].update(value=v1.UMKEHR[s["original_direction"]["value"]]))
        if s["reversal"]["status"] == "not_reported":
            yield "umpolung", "Umpolung ohne Beleg", kopie(lambda y: y["scales"][v].update(reversal={"status": "found", "evidence": s["instrument_evidence"]}))


if __name__ == "__main__":
    alt, neu, falsch, faelle = Counter(), Counter(), {}, {}
    for p, g in GOLD.items():
        text, d = (ROH / f"{p}_skill.txt").read_bytes().decode("utf-8"), doku(p)
        richtig = werte_aus(p, "skill", text)["r"]
        x = uebertragen(lies_json(text))
        a = v1.pruefe(d, text, g["a"], g["b"])["teile"]["correlation"]
        e = v2.pruefe(d, json.dumps(x, ensure_ascii=False), g["a"], g["b"])
        alt[f"Wert {richtig}: {a}"] += 1
        neu[f"Wert {richtig}: {e['teile']['correlation']}"] += 1
        faelle[p] = {"wert": richtig, "v1": a, "v2": e["teile"], "fehlend": e["fehlend"], "enthaltungen": e["enthaltungen"], "zitatfehler": e["zitatfehler"],
                     "widersprueche": [f"{b['pruefung']}: {b['grund']} {b['stelle']}" for t in e["befunde"].values() for b in t if b["ergebnis"] == v1.NEIN]}
        if x["correlation"].get("status") == "found":
            for pr, was, y in faelschungen(x):
                b = [b["ergebnis"] for t in v2.pruefe(d, json.dumps(y, ensure_ascii=False), g["a"], g["b"])["befunde"].values() for b in t if b["pruefung"] in (pr, "n_fuer_ergebnis" if pr == "fallzahl" else pr) and b["ebene"] == "inhalt"]
                falsch.setdefault(was, Counter())["widersprüchlich" if v1.NEIN in b else "BESTÄTIGT" if b and all(u == v1.JA for u in b) else "nicht prüfbar"] += 1
    aus = {"korrelationsteil_v1": alt, "korrelationsteil_v2": neu, "faelschungen": falsch, "faelle": faelle}
    (HIER / "probe.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: aus[k] for k in list(aus)[:3]}, ensure_ascii=False, indent=1))
    for p, f in faelle.items():
        print(p, f["wert"], "|", f["v1"], "->", *f["v2"].values(), "|", f["fehlend"][:3], f["zitatfehler"], f["widersprueche"])
