"""Schickt gespeicherte Modellantworten durch Version 3 und durch Version 3 mit Skill. Kein Modellaufruf, kein Netz.

Smartphone-Satz: echte Antworten der Version 3 aus dem Probelauf. Satz vom 2026-12-21: Antworten der Version 2 und der Anweisung ohne Regeln; deren
Zeilen- und Spaltennamen werden als Beschriftungen eingesetzt. Zeigt nur, was der Code mit gegebenen Beschriftungen macht, nicht, was das Modell mit dem Skill antwortet."""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
ANALYSE = HIER.parent
sys.path[:0] = [str(HIER.parents[1]), str(ANALYSE / "vergleich_v3_v2")]
import wertung as w                                              # noqa: E402
from research_agent.meta.extraktion_skills import dokument, pruefung as v1  # noqa: E402
from research_agent.meta.extraktion_skills.v2 import pruefung as v2        # noqa: E402
from research_agent.meta.extraktion_skills.v3 import ablesen               # noqa: E402
from research_agent.meta.extraktion_skills.v3s import lader                # noqa: E402


def als_v3(d, text: str) -> str:
    k = (v2.lies(text) or {}).get("correlation")
    ort = k.get("location") if isinstance(k, dict) and isinstance(k.get("location"), dict) else {}
    t = d.tabellen.get(str(ort.get("table") or ""))
    if t is None:
        return text
    a, b = ort.get("row_label"), ort.get("column_label")
    if m := re.fullmatch(r"\(?(\d{1,2})\)?\.?", str(b or "").strip()):      # blosse Spaltennummer: Name der so nummerierten Zeile
        namen = [n for z in t.datenzeilen() if (n := v2.zeilenname(t, z)) and re.match(rf"{m.group(1)}\b", n[0])]
        b = " ".join(namen[0]) if len(namen) == 1 else " ".join(ablesen.spalten(t)[0].get(v1.ganzzahl(ort.get("column")), []))
    return json.dumps({"correlation": {"status": k.get("status"), "location": {"table": t.kennung, "label_a": a, "label_b": b, "other_labels": []}, "reason": k.get("reason")}})


def main():
    referenz = json.loads((HIER / "referenz.json").read_text(encoding="utf-8"))
    zahl, fragen, auffaellig = {}, Counter(), []
    with open(HIER / "fragen.csv", encoding="utf-8", newline="") as f:
        zeilen = list(csv.DictReader(f, delimiter=";"))
    for z in zeilen:
        p, a, b, r = z["pmcid"], z["variable_a"], z["variable_b"], referenz[z["pmcid"]]
        d = dokument.lade((HIER / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
        quellen = {"v3": ANALYSE / f"probelauf_v3_20261222/antworten/{p}.txt"} if r["satz"] == "smartphone" else \
                  {arm: ANALYSE / f"validierung_offene_meta_20261221/antworten/{p}_{arm}.txt" for arm in ("v2", "neutral")}
        for arm, datei in quellen.items():
            text = datei.read_text(encoding="utf-8")
            text = text if arm == "v3" else als_v3(d, text)
            alt, neu = w.v3_fall(d, text, r["gruppe"], r["r"], a, b), w.v3s_fall(d, text, None, r["gruppe"], r["r"], a, b)
            for name, x in (("V3", alt), ("V3 mit Skill, ohne Rueckfrage", neu)):
                zahl.setdefault(f"{r['satz']} / {arm} / {name}", Counter())[f"{r['gruppe']} {x['urteil']}"] += 1
            if lader.rueckfrage(d, lader.lies(d, text, a, b), text):
                fragen[f"{r['satz']} / {arm} / {r['gruppe']}"] += 1
            if alt["urteil"] != neu["urteil"]:
                auffaellig.append([p, arm, alt["urteil"], neu["urteil"]])
    print(json.dumps({"zahl": zahl, "bekaemen_rueckfrage": fragen, "geaendert": auffaellig}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
