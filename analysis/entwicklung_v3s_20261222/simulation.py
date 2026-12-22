"""Ganzer Ablauf gegen den nachgestellten Anbieter mit den 43 echten Volltexten, ohne Modell und ohne Guthaben.
Jede erste Antwort des Arms v3s nennt eine falsche Beschriftung, also folgt bei jeder Studie mit Tabelle genau eine Rueckfrage. Ergebnis in simulation/ (nicht im Repo)."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
VERGLEICH = HIER.parent / "vergleich_v3_v2"
sys.path[:0] = [str(HIER.parents[1]), str(VERGLEICH), str(HIER.parent / "validierung_offene_meta_20261221")]
import vergleich                                                  # noqa: E402
from nachgestellt import Anbieter                                 # noqa: E402

ARME = ("v3", "v3s")


def antwort(label_a):
    return json.dumps({"correlation": {"status": "found", "location": {"table": "T1", "label_a": label_a, "label_b": "Nichtvorhanden", "other_labels": []}, "type": "not_reported", "type_evidence": None, "reason": ""}})


def main():
    auf = vergleich.auftraege(HIER, ARME)
    ziel = HIER / "simulation"
    shutil.rmtree(ziel, ignore_errors=True)
    summen = {vergleich.basis.summe(x): k for k, x in auf.items()}
    plan = {k: [antwort("Gibtesnicht")] for k in auf}
    plan.update({f"{k}_rueck": [json.dumps({"correlation": {"status": "not_reported", "location": None, "reason": ""}})] for k in auf if k.endswith("_v3s")})

    def kennung(p):
        if len(p["messages"]) == 4:
            erste = {**p, "messages": p["messages"][:2]}
            return summen.get(vergleich.basis.summe(erste), "UNBEKANNT") + "_rueck"
        return summen.get(vergleich.basis.summe(p), "UNBEKANNT")
    a = Anbieter(plan, kennung)
    try:
        r = subprocess.run([sys.executable, str(VERGLEICH / "vergleich.py"), "simulation", "--satz", str(HIER), "--url", a.url, "--ziel", str(ziel), "--zeit", "30", "--arme", ",".join(ARME)],
                           capture_output=True, text=True, encoding="utf-8")
    finally:
        a.zu()
    gesendet = [k for k, *_ in a.anfragen]
    rueck = [m for *_, p in a.anfragen if len(p["messages"]) == 4 for m in [p["messages"][3]["content"]]]
    print(r.stdout[-400:], r.stderr[-400:])
    print(json.dumps({"exit": r.returncode, "gesendet": len(gesendet), "unbekannt": gesendet.count("UNBEKANNT") + sum("UNBEKANNT" in k for k in gesendet),
                      "rueckfragen": len(rueck), "rueckfrage_mit_ziffer": sum(any(c.isdigit() for c in m.replace("T1", "")) for m in rueck)}))
    subprocess.run([sys.executable, str(HIER / "auswerten.py"), str(ziel)])


if __name__ == "__main__":
    main()
