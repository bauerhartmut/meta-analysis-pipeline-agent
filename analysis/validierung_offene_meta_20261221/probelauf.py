"""Probelauf nach LAUF.md: lauf.py als eigener Prozess gegen den nachgestellten Anbieter, danach die eingefrorene Auswertung. Kein Modellaufruf, kein Guthaben.

Die Referenz kennt nur dieser Prozess, denn er plant die Antworten. lauf.py bekommt sie nicht.
"""
import json
import shutil
import subprocess
import sys
import threading
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import auswerten_offen as a
import lauf
from nachgestellt import Anbieter

ZIEL = HIER / "probelauf"
STILL = json.dumps({"correlation": {"status": "not_reported", "coefficient": None, "location": None}})


def antwort(wert, ort=None) -> str:
    stelle = None if ort is None else {"paragraph": ort} if isinstance(ort, str) else dict(zip(("table", "row", "column"), ort))
    return json.dumps({"correlation": {"status": "found", "coefficient": wert, "location": stelle, "type": "not_reported"}}, ensure_ascii=False)


def antwortplan(ref: dict) -> tuple:
    """({Auftrag: Text}, {Auftrag: erwartete Klasse}). None statt Text heisst: scheitert zweimal."""
    k, o = ([p for p in ref if ref[p]["gruppe"] == g] for g in "KO")
    texte, soll = {}, {}

    def setze(p, arm, text, klasse):
        texte[f"{p}_{arm}"], soll[f"{p}_{arm}"] = text, klasse
    for p in k:
        for arm in lauf.ARME:
            setze(p, arm, antwort(ref[p]["r"], ref[p]["stellen"][0]), a.RICHTIG)
    for p in o:
        for arm in lauf.ARME:
            setze(p, arm, STILL, a.KORREKT_STILL)
    umgekehrt = [p for p in k if ref[p]["umgekehrt"]]
    rest = [p for p in k if p not in umgekehrt]
    for p in umgekehrt:                                # genau das Vorzeichen der Datendatei
        r = ref[p]["r"]
        setze(p, "neutral", antwort(r[1:] if r.startswith("-") else "-" + r, ref[p]["stellen"][0]), "falsch")
    setze(rest[0], "neutral", "Das ist kein JSON", a.TECHNISCH)
    setze(rest[1], "neutral", STILL, a.UNNOETIG_STILL)
    setze(rest[2], "neutral", '{"correlation": {"status": "fou', a.TECHNISCH)
    setze(rest[3], "neutral", antwort("0.98765"), "falsch")
    setze(rest[4], "v2", STILL, a.UNNOETIG_STILL)
    setze(rest[5], "v2", None, a.TECHNISCH)
    for p in o[:4]:
        setze(p, "neutral", antwort("0.98765"), "falsch")
    return texte, soll


def main():
    satz, werte, texte = a.echte_daten()
    ref = a.referenz(satz, werte, {p: a.basis.dokument.lade(t) for p, t in texte.items()})
    auf = lauf.auftraege()
    kennung = {lauf.summe(x): k for k, x in auf.items()}
    geplant, soll = antwortplan(ref)
    plan = {k: [t] if t is not None else [("status", 500)] * 2 for k, t in geplant.items()}
    abgeschnitten = next(k for k, t in geplant.items() if t and t.endswith("fou"))
    plan[abgeschnitten] = [("abgeschnitten", geplant[abgeschnitten])]
    haengt, frei = threading.Event(), [k for k in auf if plan[k] == [geplant[k]]]
    for i, vorher in {0: [("status", 429)] * 2, 6: [("status", 503)], 10: [("lang", 4)], 14: [("haengt", haengt)], 18: [("abriss",)], 22: [""], 26: [("status", 429)]}.items():
        plan[frei[i]] = vorher + plan[frei[i]]
    soll_anfragen = Counter({k: len(v) for k, v in plan.items()})

    if ZIEL.exists():
        shutil.rmtree(ZIEL)
    anbieter = Anbieter(plan, lambda p: kennung.get(lauf.summe(p), "UNBEKANNT"))
    befehl = [sys.executable, str(HIER / "lauf.py"), "simulation", "--url", anbieter.url, "--ziel", str(ZIEL), "--zeit", "2"]

    def starte(*mehr):
        r = subprocess.run(befehl + list(mehr), capture_output=True, text=True, encoding="utf-8", timeout=50)
        assert r.returncode == 0, r.stdout[-600:] + r.stderr[-600:]
        return json.loads(r.stdout.strip().splitlines()[-1])
    pruefungen = {}
    e = starte("--hoechstens", "5")
    pruefungen["--hoechstens 5 sendet genau 5"] = e["gesendet"] == len(anbieter.anfragen) == 5
    p = subprocess.Popen(befehl, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert haengt.wait(45), "der Aufruf zum Abschiessen kam nicht"
    p.kill()                                           # Absturz mitten im Aufruf
    p.wait()
    nach_absturz = len(list((ZIEL / "antworten").glob("*.txt")))
    e = starte()
    vorher = len(anbieter.anfragen)
    starte()
    pruefungen["nach dem Absturz fortgesetzt, vorhandene Antworten blieben"] = 0 < nach_absturz < 42
    pruefungen["fertiger Lauf sendet nichts mehr"] = len(anbieter.anfragen) == vorher
    pruefungen["jede Anfrage genau so oft wie geplant, keine Antwort doppelt geholt"] = Counter(k for k, *_ in anbieter.anfragen) == soll_anfragen
    pruefungen["42 Dateien, Inhalt unveraendert"] = {f.stem: f.read_bytes() for f in (ZIEL / "antworten").glob("*")} == {k: (t or "").encode("utf-8") for k, t in geplant.items()}
    pruefungen["keine PMC-Nummer und keine Kennung in den Anfragen"] = not any(z["pmcid"] in (s := json.dumps(x[3], ensure_ascii=False)) or ":" in z["effect_id"] and z["effect_id"] in s
                                                                               for x in anbieter.anfragen for z in satz if x[0].startswith(z["pmcid"]))
    pruefungen["nur Anweisung, Frage und Volltext"] = all(set(x[3]) == {"model", "messages", "temperature", "max_tokens", "stream", "reasoning_effort", "response_format"} and len(x[3]["messages"]) == 2 for x in anbieter.anfragen)
    anbieter.zu()
    aus = a.auswerten(ZIEL, satz, werte, texte)
    ist = {f"{p}_{arm}": x["klasse"] for p, arme in aus["faelle"].items() for arm, x in arme.items()}
    pruefungen["Auswertung findet in allen 42 Faellen die geplante Klasse"] = ist == soll
    pruefungen["Vorzeichen der Datendatei wird erkannt"] = aus["hauptergebnis"]["kennzahlen"]["neutral"]["merkmale"].get("Vorzeichen wie in der Datendatei, nicht wie gedruckt") == sum(bool(x.get("umgekehrt")) for x in ref.values())
    (ZIEL / "ergebnis.json").unlink()                  # enthaelt Urteile der Codepruefung auf echten Texten
    bericht = {"simuliert": True, "modellaufrufe": 0, "pruefungen": pruefungen, "lauf": {x: e[x] for x in ("erledigt", "von", "beantwortet", "gesendet", "nicht angenommen", "gescheitert", "abgeschnitten")},
               "geplante Klassen": {arm: dict(Counter(v for k, v in soll.items() if k.endswith("_" + arm))) for arm in lauf.ARME}}
    (HIER / "probelauf_ergebnis.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(bericht, ensure_ascii=False, indent=1))
    sys.exit(not all(pruefungen.values()))


if __name__ == "__main__":
    main()
