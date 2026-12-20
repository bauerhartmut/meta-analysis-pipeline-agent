"""Trockenprobe ohne Modell: die 40 Angaben der Pruefliste als Behauptungen gegen die Codepruefung.

Das ist der Entwicklungssatz. Die Zahlen messen NICHT die Qualitaet eines Modells
und sind kein unabhaengiger Test; die Regeln entstanden an denselben Arbeiten.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [".", "analysis/smartphone_pruefliste_20261220"]
from angaben import A
from research_agent.meta.extraktion_skills import dokument, pruefung

HIER = Path(__file__).parent
VOLL = Path("data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2/fulltext")
PAAR = ("smartphone addiction", "sleep quality")
LISTE = json.loads(Path("analysis/smartphone_pruefliste_20261220/daten.json").read_text(encoding="utf-8"))
RICHTUNG = {"hoch = schlechterer Schlaf": "higher_is_worse", "hoch = besserer Schlaf": "higher_is_better"}


def ort(d, zitat):
    for p, (_, t) in d.absaetze.items():
        if zitat and zitat in t:
            return {"paragraph": p, "quote": zitat}
    for k, t in d.tabellen.items():
        if zitat and zitat in " ".join([t.label, t.titel, t.fuss] + [" ".join(z) for z in t.gitter]):
            return {"table": k, "quote": zitat}
    return None


def n_zitat(t):
    for text in (t.titel, t.fuss, " ".join(" ".join(z) for z in t.gitter)):
        m = re.search(r"(?i)\bN\s*=\s*[\d,]+", text)
        if m:
            return m.group(0)
    return ""


def behauptung(z, d):
    tab = A[z["pmcid"]]["tab"]
    stelle = None
    if tab:
        nr, zeile, spalte, wert = tab
        for t in d.tabellen.values():
            if t.label.rstrip(".: ") != nr:
                continue
            for i in t.datenzeilen():
                for j in range(1, len(t.gitter[i - 1]) + 1):
                    if t.zelle(i, j) == wert and zeile in t.zeilenkopf(i) and spalte in t.spaltenkopf(j):
                        stelle = {"table": t.kennung, "row": i, "column": j, "row_label": zeile, "column_label": spalte}
    else:
        stelle = ort(d, z["zitat_satz"])
    n = ort(d, z["n_beleg"])
    erste = re.findall(r"-?\d\.\d+", z["r_gedruckt"])[0]
    art = z["korrelationsart"].split(" ")[0]
    kern = lambda s: re.split(r" ?[(,]", s)[0]
    return {"correlation": {"status": "found", "coefficient": erste, "variable_a": PAAR[0], "variable_b": PAAR[1], "wave": "", "location": stelle or {},
                            "type": art if art in pruefung.ARTEN else "not_reported", "type_evidence": ort(d, z["korrelationsart_beleg"])},
            "sample_size": {"analysed": {"value": z["n"], **n} if n else None,
                            "for_result": {"value": z["n"], "table": stelle["table"], "quote": n_zitat(d.tabellen[stelle["table"]])} if stelle and "table" in stelle and "steht an" in z["n_bezug"] else None},
            "scales": [{"variable": "variable_a", "instrument": kern(z["handy_variable"]), "subscale": "total", "instrument_evidence": ort(d, z["handy_beleg"]), "printed_direction": "higher_is_more",
                        "direction_evidence": ort(d, z["handy_richtung_beleg"]), "reversal": "none_reported", "used_direction": "higher_is_more"},
                       {"variable": "variable_b", "instrument": kern(z["schlaf_variable"]), "subscale": "total", "instrument_evidence": ort(d, z["schlaf_beleg"]),
                        "printed_direction": next((v for k, v in RICHTUNG.items() if z["schlaf_richtung"].startswith(k)), "not_reported"),
                        "direction_evidence": ort(d, z["schlaf_richtung_beleg"]), "reversal": "none_reported", "used_direction": next((v for k, v in RICHTUNG.items() if z["schlaf_richtung"].startswith(k)), "not_reported")}]}


def faelschungen(b, d):
    """Absichtlich falsche Fassungen einer Behauptung; keine darf an der genannten Pruefung bestehen."""
    def kopie(**k):
        neu = json.loads(json.dumps(b))
        for pfad, wert in k.items():
            ziel = neu
            *weg, letzte = pfad.split("__")
            for w in weg:
                ziel = ziel[int(w) if w.isdigit() else w]
            ziel[letzte] = wert
        return neu
    o, r = b["correlation"]["location"], b["correlation"]["coefficient"]
    yield "wert", "Vorzeichen gedreht", kopie(correlation__coefficient=r[1:] if r.startswith("-") else "-" + r)
    yield "wert", "Ziffer geändert", kopie(correlation__coefficient=r[:-1] + str((int(r[-1]) + 1) % 10))
    if "table" in o:
        t = d.tabellen[o["table"]]
        if t.zelle(o["column"], o["row"]) != t.zelle(o["row"], o["column"]):
            yield "wert", "Zeile und Spalte vertauscht", kopie(correlation__location__row=o["column"], correlation__location__column=o["row"])
        for i in t.datenzeilen():
            x = pruefung.koeffizient(t.zelle(i, o["column"]))
            if i != o["row"] and x is not None and abs(x) < 1:
                yield "beschriftung", "Wert der Nachbarzeile, alter Name", kopie(correlation__location__row=i, correlation__coefficient=str(x))
                break
    if b["correlation"]["type"] in pruefung.ARTEN:
        yield "korrelationsart", "andere Korrelationsart", kopie(correlation__type="Kendall")
    if b["sample_size"]["analysed"]:
        yield "n_analysed", "andere Fallzahl", kopie(sample_size__analysed__value=b["sample_size"]["analysed"]["value"] + 7)
    if b["scales"][1]["printed_direction"] in pruefung.UMKEHR:
        yield "richtung:variable_b", "Richtung gedreht", kopie(scales__1__printed_direction=pruefung.UMKEHR[b["scales"][1]["printed_direction"]])
    yield "umpolung:variable_b", "Umpolung ohne Beleg", kopie(scales__1__reversal="by_authors")


if __name__ == "__main__":
    gefaelscht = {}
    aus, zaehl = {}, {}
    for liste in LISTE.values():
        for z in liste:
            d = dokument.lade((VOLL / f"{z['pmcid']}.xml").read_text(encoding="utf-8"))
            e = pruefung.pruefe(d, json.dumps(behauptung(z, d), ensure_ascii=False), *PAAR)
            aus[z["pmcid"]] = e
            for pr, was, falsch in faelschungen(behauptung(z, d), d):
                f = pruefung.pruefe(d, json.dumps(falsch, ensure_ascii=False), *PAAR)
                urteil = [x["ergebnis"] for t in f["befunde"].values() for x in t if x["pruefung"] == pr]
                gefaelscht.setdefault(was, Counter())["DURCHGERUTSCHT" if urteil and all(u == pruefung.JA for u in urteil) else "erkannt" if pruefung.NEIN in urteil else "nicht bestätigt"] += 1
            for t in e["befunde"].values():
                for b in t:
                    zaehl.setdefault(b["pruefung"], Counter())[b["ergebnis"]] += 1
    (HIER / "probe.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(Counter(e["ergebnis"] for e in aus.values()))
    for k, c in zaehl.items():
        print(f"{k:28}", dict(c))
    print("\nAbsichtlich falsche Behauptungen:")
    for k, c in gefaelscht.items():
        print(f"{k:36}", dict(c))
    (HIER / "probe_zahlen.json").write_text(json.dumps({"gesamt": Counter(e["ergebnis"] for e in aus.values()), "je_pruefung": zaehl, "faelschungen": gefaelscht}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    if "-v" in sys.argv:
        for p, e in aus.items():
            print("\n" + p, e["ergebnis"])
            for t in e["befunde"].values():
                for b in t:
                    if b["ergebnis"] != pruefung.JA:
                        print("  ", "!!" if b["ergebnis"] == pruefung.NEIN else "? ", b["pruefung"], "|", b["grund"][:150], "|", b["stelle"], str(b["vom_code_gelesen"])[:170])
