"""Vergleichslauf Version 3 gegen Version 2: je Frage zwei Aufrufe. Senden, Journal und Sicherung aus lauf.py des Satzes vom 2026-12-21, unveraendert.

Arme: --arme v2,v3 (Standard) oder z. B. v3,v3s. Ein einzelner Arm geht auch. Arm v3s ist Version 3 mit Skill; bleibt sein Ergebnis `offen` oder `fraglich`, folgt genau eine Rueckfrage (Schluessel ..._v3s_rueck).

`python vergleich.py prompts --satz ORDNER [--arme ..]`             schreibt die Pruefsummen in ORDNER/prompts.json, sendet nichts
`python vergleich.py bereit --satz ORDNER`                           prueft alles, sendet nichts
`python vergleich.py echt --satz ORDNER --freigegeben`               kostet Guthaben, nur nach ausdruecklicher Freigabe
`python vergleich.py simulation --satz ORDNER --url http://127.0.0.1:PORT --ziel ORDNER2`

ORDNER enthaelt fragen.csv (pmcid;variable_a;variable_b;welle) und volltexte/PMC....xml. Referenzwerte liegen nicht dort und werden hier nie gelesen.
Vor jedem Senden: Version 2 und 3 unveraendert laut ../extraktion_v3_20261221/einfrieren.py, jede Anfrage gleich ihrer Pruefsumme."""
import argparse
import asyncio
import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
WURZEL = HIER.parents[1]
sys.path.insert(0, str(WURZEL))
import importlib.util

_plan = importlib.util.spec_from_file_location("lauf_basis", HIER.parent / "validierung_offene_meta_20261221" / "lauf.py")
basis = importlib.util.module_from_spec(_plan)                # Ablage, laufe, sende, summe, stand: eigener Name, kein Zufallsimport
_plan.loader.exec_module(basis)
from research_agent.meta.extraktion_skills import dokument
from research_agent.meta.extraktion_skills.v2 import lader as lader2
from research_agent.meta.extraktion_skills.v3 import lader as lader3
from research_agent.meta.extraktion_skills.v3s import lader as lader3s

ARME = ("v2", "v3")
LADER = {"v2": lader2, "v3": lader3, "v3s": lader3s}
SPALTEN = ["pmcid", "variable_a", "variable_b", "welle"]


def anfrage(xml: str, a: str, b: str, welle: str, arm: str) -> dict:
    """Genau das, was gesendet wird. `aktiv=True` gilt nur hier; im Programm bleiben beide Versionen aus."""
    d = dokument.lade(xml)
    nachrichten = LADER[arm].nachrichten([], d, a, b, welle, einstellung=LADER[arm].Einstellung(aktiv=True))
    return {"model": basis.MODELL, "messages": list(nachrichten), "temperature": basis.TEMPERATUR, "max_tokens": basis.MAX_TOKENS, "stream": False,
            "reasoning_effort": "none", "response_format": {"type": "json_object"}}


def fragen(satz: Path) -> list:
    with open(satz / "fragen.csv", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f, delimiter=";")
        if r.fieldnames != SPALTEN:
            sys.exit(f"fragen.csv muss genau diese Spalten haben: {SPALTEN}")
        return list(r)


def auftraege(satz: Path, arme=ARME) -> dict:
    """{pmcid_arm: Anfrage}. Reihenfolge der Studien wie in fragen.csv, die Arme wechseln sich mit dem Vortritt ab."""
    aus = {}
    for i, z in enumerate(fragen(satz)):
        xml = (satz / "volltexte" / f"{z['pmcid']}.xml").read_text(encoding="utf-8")
        for arm in arme if i % 2 == 0 else arme[::-1]:
            aus[f"{z['pmcid']}_{arm}"] = anfrage(xml, z["variable_a"], z["variable_b"], z["welle"], arm)
    return aus


def rueckfragen(satz: Path, ab, auf: dict) -> dict:
    """Zweite Runde des Arms v3s: nur wo die erste Antwort beim Code `offen` oder `fraglich` bleibt. Haengt am gespeicherten Text, ist also beim Fortsetzen gleich."""
    aus = {}
    for z in fragen(satz):
        k = f"{z['pmcid']}_v3s"
        if k not in auf or not ab.fertig(k):
            continue
        text = (ab.antworten / f"{k}.txt").read_text(encoding="utf-8")
        d = dokument.lade((satz / "volltexte" / f"{z['pmcid']}.xml").read_text(encoding="utf-8"))
        if text and (frage := lader3s.rueckfrage(d, lader3s.lies(d, text, z["variable_a"], z["variable_b"]), text)):
            aus[f"{k}_rueck"] = {**auf[k], "messages": lader3s.zweite(auf[k]["messages"], text, frage)}
    return aus


def main():
    p = argparse.ArgumentParser(usage=__doc__)
    p.add_argument("was", choices=("prompts", "bereit", "echt", "simulation", "stand"))
    p.add_argument("--satz", type=Path, required=True)
    p.add_argument("--freigegeben", action="store_true")
    p.add_argument("--url", default="")
    p.add_argument("--ziel", type=Path)
    p.add_argument("--zeit", type=float, default=basis.ZEIT)
    p.add_argument("--arme", default=",".join(ARME))
    a = p.parse_args()
    arme = tuple(a.arme.split(","))
    if len(arme) not in (1, 2) or len(set(arme)) != len(arme) or not set(arme) <= set(LADER):
        sys.exit(f"--arme braucht einen oder zwei verschiedene aus {sorted(LADER)}")
    satz = a.satz.resolve()
    ziel = (a.ziel or satz).resolve()
    if a.was == "echt" and (not a.freigegeben or a.url or a.ziel or a.zeit != basis.ZEIT):
        sys.exit("Der echte Lauf braucht die ausdrückliche Freigabe des Nutzers und --freigegeben, ohne andere Schalter")
    if a.was == "simulation" and (not re.fullmatch(r"http://127\.0\.0\.1:\d+", a.url) or ziel == satz):
        sys.exit("Die Simulation braucht --url http://127.0.0.1:PORT und einen eigenen Ordner --ziel")
    if a.was in ("bereit", "echt", "simulation") and subprocess.run([sys.executable, str(HIER.parent / "extraktion_v3_20261221" / "einfrieren.py")]).returncode:
        sys.exit("Version 2 oder 3 weicht vom eingefrorenen Stand ab; nichts gesendet")
    auf = auftraege(satz, arme)
    summen = {k: basis.summe(x) for k, x in auf.items()}
    if a.was == "prompts":
        (satz / "prompts.json").write_text(json.dumps(summen, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(len(auf), "Anfragen;", sum(len(m["content"]) for x in auf.values() for m in x["messages"]), "Zeichen insgesamt")
        return
    if json.loads((satz / "prompts.json").read_text(encoding="utf-8")) != summen:
        sys.exit("Eine Anfrage weicht von prompts.json ab; nichts gesendet")
    ab = basis.Ablage(ziel)
    if a.was == "stand":
        print(json.dumps(basis.stand(ab, auf), ensure_ascii=False))
        return
    if a.was == "simulation":
        url, schluessel = a.url, "simulation"
    else:
        os.chdir(WURZEL)
        from research_agent.meta import projects
        anbieter = projects.aktiver_provider()
        url, schluessel = anbieter["base_url"], anbieter["api_key"]
        if not url.startswith("https://") or not schluessel:
            sys.exit("Kein Anbieter mit Schlüssel eingerichtet; nichts gesendet")
        if a.was == "bereit":
            print(f"bereit: {len(auf)} Anfragen unverändert, Versionen eingefroren, Anbieter und Schlüssel vorhanden. Nichts gesendet")
            return
    try:
        ab.sperren()
        try:
            senden = lambda x: basis.sende(url, schluessel, x, a.zeit)
            e = asyncio.run(basis.laufe(ab, auf, senden, melde=lambda t: print(t, flush=True)))
            if "v3s" in arme and e["erledigt"] == e["von"]:
                zwei = rueckfragen(satz, ab, auf)
                (ziel / "rueckfragen.json").write_text(json.dumps({k: basis.summe(x) for k, x in zwei.items()}, indent=1) + "\n", encoding="utf-8", newline="\n")
                print(f"Rueckfragen: {len(zwei)}", flush=True)
                e = {"runde_1": e, "rueckfragen": asyncio.run(basis.laufe(ab, zwei, senden, melde=lambda t: print(t, flush=True)))}
        finally:
            ab.freigeben()
    except basis.Halt as h:
        print(json.dumps(basis.stand(ab, auf), ensure_ascii=False))
        sys.exit(f"ANGEHALTEN: {h}")
    print(json.dumps(e, ensure_ascii=False))


if __name__ == "__main__":
    main()
