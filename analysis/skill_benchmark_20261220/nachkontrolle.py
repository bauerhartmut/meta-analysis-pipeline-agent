"""Nachkontrolle NACH dem Lauf (nicht vorab geplant): Zitattreue und Gruende der Codepruefung. Aendert kein Ergebnis."""
import sys
from lauf import *

buchst = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
aus = {}
for arm in ("neutral", "skill"):
    z, alarm = Counter(), Counter()
    for p in GOLD:
        text, d = (ROH / f"{p}_{arm}.txt").read_bytes().decode("utf-8"), doku(p)
        alles = " ".join(d.ansicht().split())
        for q in re.findall(r'"quote": "((?:[^"\\]|\\.)+)"', json.dumps(lies_json(text), ensure_ascii=False)):
            q = " ".join(json.loads(f'"{q}"').split())
            z["woertlich" if q in alles else "nur Satzzeichen anders" if buchst(q) in buchst(alles) else "Wortlaut anders"] += 1
        if werte_aus(p, arm, text)["r"] == "richtig":
            for b in pruefung.pruefe(d, text, GOLD[p]["a"], GOLD[p]["b"])["befunde"]["correlation"]:
                if b["ergebnis"] == pruefung.NEIN:
                    alarm[f"{b['pruefung']}: {b['grund']}"] += 1
    aus[arm] = {"zitate": z, "widerspruch_trotz_richtigem_wert": alarm}
(HIER / "nachkontrolle.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print(json.dumps(aus, ensure_ascii=False, indent=1))
