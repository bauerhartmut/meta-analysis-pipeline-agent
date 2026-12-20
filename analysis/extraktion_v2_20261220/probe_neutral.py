"""Gegenprobe: Antworten des neutralen Prompts durch die Pruefung v2. Wird ein falscher Wert bestaetigt?"""
from probe import GOLD, HIER, ROH, Counter, doku, json, lies_json, uebertragen, v1, v2, werte_aus

z, faelle = Counter(), {}
for p, g in GOLD.items():
    text = (ROH / f"{p}_neutral.txt").read_bytes().decode("utf-8")
    richtig, x = werte_aus(p, "neutral", text)["r"], lies_json(text)
    alt = v1.pruefe(doku(p), text, g["a"], g["b"])["teile"].get("correlation")
    e = v2.pruefe(doku(p), json.dumps(uebertragen(x), ensure_ascii=False), g["a"], g["b"])
    z[f"v1 Wert {richtig}: {alt}"] += 1
    z[f"v2 Wert {richtig}: {e['teile']['correlation']}"] += 1
    faelle[p] = {"wert": richtig, "v1": alt, "v2": e["teile"]["correlation"],
                 "gruende": [f"{b['pruefung']}: {b['grund']}" for b in e["befunde"]["correlation"] if b["ergebnis"] != v1.JA]}
(HIER / "probe_neutral.json").write_text(json.dumps({"zaehlung": z, "faelle": faelle}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print(json.dumps(z, ensure_ascii=False, indent=1))
for p, f in faelle.items():
    if f["wert"] != "richtig" or f["v2"] == v1.NEIN:
        print(p, f)
