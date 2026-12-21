"""Probelauf der Version 3 nach PLAN.md. 22 Aufrufe, Senden und Sichern mit lauf.py des letzten Satzes.

`python probelauf.py prompts`                     schreibt die Pruefsummen, sendet nichts
`python probelauf.py bereit`                      prueft Anfragen und Anbieter, sendet nichts
`python probelauf.py echt --freigegeben`          kostet Guthaben, nur nach ausdruecklicher Freigabe
`python probelauf.py auswerten`                   ohne Netz
"""
import asyncio
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
WURZEL = HIER.parents[1]
sys.path[:0] = [str(WURZEL), str(HIER.parent / "validierung_offene_meta_20261221"), str(HIER.parent / "skill_benchmark_20261220")]
import lauf                                                   # Senden, Journal, Sicherung: unveraendert wiederverwendet
from gold import GOLD
from research_agent.meta.extraktion_skills import dokument
from research_agent.meta.extraktion_skills.v2 import pruefung as v2
from research_agent.meta.extraktion_skills.v3 import ablesen, auswertung, lader

VOLL = WURZEL / "data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2/fulltext"
RICHTIG, FALSCH, NICHT = "richtig", "falsch", "nicht richtig"


def xml(p) -> str:
    return (VOLL / f"{p}.xml").read_text(encoding="utf-8")


def anfrage(p) -> dict:
    """Genau das, was gesendet wird. `aktiv=True` gilt nur hier; im Programm bleibt Version 3 aus."""
    g = GOLD[p]
    system, frage = lader.nachrichten([], dokument.lade(xml(p)), g["a"], g["b"], einstellung=lader.Einstellung(aktiv=True))
    return {"model": lauf.MODELL, "messages": [system, frage], "temperature": lauf.TEMPERATUR, "max_tokens": lauf.MAX_TOKENS, "stream": False,
            "reasoning_effort": "none", "response_format": {"type": "json_object"}}


def auftraege() -> dict:
    return {p: anfrage(p) for p in sorted(GOLD, key=lambda p: hashlib.sha256(p.encode()).hexdigest())}


def urteil(p, e: dict, status) -> str:
    g = GOLD[p]
    if g["r"] is None or g["offen_ok"] and status == "unclear" and e["zustand"] != "gelesen":
        if g["r"] is None:
            return RICHTIG if e["zustand"] == "enthalten" else FALSCH if e["zustand"] == "gelesen" else NICHT
        return RICHTIG
    if e["zustand"] == "gelesen":
        return RICHTIG if v2.koeffizient(e["wert"]) == v2.koeffizient(g["r"]) else FALSCH
    return NICHT


def fall(p) -> dict:
    datei = HIER / "antworten" / f"{p}.txt"
    text = datei.read_bytes().decode("utf-8") if datei.exists() else ""
    d, g = dokument.lade(xml(p)), GOLD[p]
    e = auswertung.lies(d, text, g["a"], g["b"]) if text else {"zustand": "technisch", "wert": None, "grund": "keine Antwort", "kandidaten": []}
    x = v2.lies(text) or {}
    k = x.get("correlation") if isinstance(x.get("correlation"), dict) else {}
    ort = k.get("location") if isinstance(k.get("location"), dict) else {}
    aus = {"gold": g["r"], "status": k.get("status"), "zustand": e["zustand"], "wert": e["wert"], "grund": e["grund"], "urteil": urteil(p, e, k.get("status")),
           "fundstelle": "tabelle" if ort.get("table") else "text" if ort.get("paragraph") else "keine"}
    if ort.get("table"):
        t = d.tabellen.get(str(ort["table"]))
        aus["beschriftungen"] = [ort.get("label_a"), ort.get("label_b"), *(ort.get("other_labels") or [])]
        aus["beschriftung_gedruckt"] = t is not None and not str(e["grund"]).startswith(("so nicht in der Tabelle gedruckt", "Tabelle ", "Beschriftungen haben"))
        aus["korrelationstabelle"] = t is not None and ablesen.ist_korrelationstabelle(t)
    if e["zustand"] == "fraglich" and g["r"]:
        aus["vorschlag_stimmt"] = any(v2.koeffizient(c.get("wert")) == v2.koeffizient(g["r"]) for c in e["kandidaten"])
    return aus


def auswerten():
    f = {p: fall(p) for p in GOLD}
    k, o = [p for p in GOLD if GOLD[p]["r"]], [p for p in GOLD if not GOLD[p]["r"]]
    tab = [p for p in GOLD if f[p]["fundstelle"] == "tabelle"]
    zaehl = lambda ps, feld: dict(Counter(str(f[p].get(feld)) for p in ps))
    aus = {"vergleichswerte": "von einer KI gelesen, nicht von einem Menschen geprüft",
           "urteil": {"mit gedrucktem Wert (18)": zaehl(k, "urteil"), "ohne passenden Wert (4)": zaehl(o, "urteil")},
           "zustand": {"mit gedrucktem Wert": zaehl(k, "zustand"), "ohne passenden Wert": zaehl(o, "zustand")},
           "fundstelle": zaehl(list(GOLD), "fundstelle"),
           "tabellenantworten": {"anzahl": len(tab), "beschriftung gedruckt": sum(f[p]["beschriftung_gedruckt"] for p in tab),
                                 "gelesen": sum(f[p]["zustand"] == "gelesen" for p in tab),
                                 "gelesen und gleich gold.py": sum(f[p]["zustand"] == "gelesen" and f[p]["urteil"] == RICHTIG for p in tab)},
           "fraglich mit stimmendem Vorschlag": sum(bool(f[p].get("vorschlag_stimmt")) for p in GOLD),
           "gruende offen und fraglich": dict(Counter(f[p]["grund"] for p in GOLD if f[p]["zustand"] in ("offen", "fraglich"))),
           "lauf": json.loads((HIER / "lauf" / "stand.json").read_text(encoding="utf-8")) if (HIER / "lauf" / "stand.json").exists() else None,
           "faelle": f}
    (HIER / "ergebnis.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({x: aus[x] for x in aus if x != "faelle"}, ensure_ascii=False, indent=1))
    for p in GOLD:
        x = f[p]
        print(p, x["gold"], x["status"], x["zustand"], x["wert"], x["urteil"], x["grund"][:70], sep=" | ")


def main():
    was = sys.argv[1]
    if was == "auswerten":
        return auswerten()
    auf = auftraege()
    summen = {k: lauf.summe(x) for k, x in auf.items()}
    if was == "prompts":
        (HIER / "prompts.json").write_text(json.dumps({"anweisung_v3": lader.pruefsumme(), "anfragen": summen}, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(len(auf), "Anfragen;", round(sum(len(m["content"]) for x in auf.values() for m in x["messages"]) / len(auf)), "Zeichen im Mittel")
        return
    if json.loads((HIER / "prompts.json").read_text(encoding="utf-8")) != {"anweisung_v3": lader.pruefsumme(), "anfragen": summen}:
        sys.exit("Eine Anfrage oder die Anweisung weicht von prompts.json ab; nichts gesendet")
    if was == "echt" and "--freigegeben" not in sys.argv:
        sys.exit("Der echte Lauf braucht die ausdrückliche Freigabe des Nutzers und --freigegeben")
    os.chdir(WURZEL)
    from research_agent.meta import projects
    anbieter = projects.aktiver_provider()
    url, schluessel = anbieter["base_url"], anbieter["api_key"]
    if not url.startswith("https://") or not schluessel:
        sys.exit("Kein Anbieter mit Schlüssel eingerichtet; nichts gesendet")
    if was == "bereit":
        print(f"bereit: {len(auf)} Anfragen unverändert, Anbieter und Schlüssel vorhanden. Nichts gesendet")
        return
    ab = lauf.Ablage(HIER)
    try:
        ab.sperren()
        try:
            e = asyncio.run(lauf.laufe(ab, auf, lambda x: lauf.sende(url, schluessel, x, lauf.ZEIT), melde=lambda t: print(t, flush=True)))
        finally:
            ab.freigeben()
    except lauf.Halt as h:
        e = lauf.stand(ab, auf)
        print(json.dumps(e, ensure_ascii=False))
        sys.exit(f"ANGEHALTEN: {h}")
    (HIER / "lauf" / "stand.json").write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(e, ensure_ascii=False))


if __name__ == "__main__":
    main()
