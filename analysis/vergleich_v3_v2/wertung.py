"""Zaehlweise und Urteil nach ../validierung_v3_20261221/BENCHMARK_PLAN.md, festgelegt vor jedem Vergleichslauf. Ohne Netz, ohne Modell.

`offen` und `fraglich` zaehlen nie als richtig. Alle Faelle bleiben im Nenner."""
import math
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research_agent.meta.extraktion_skills.v2 import pruefung as v2
from research_agent.meta.extraktion_skills.v3 import auswertung
from research_agent.meta.extraktion_skills.v3s import lader as v3s

RICHTIG, FALSCH, NICHT = "richtig", "falsch", "nicht richtig"
K, OF = ("K1", "K2"), ("O", "F")


def gleich(wert, gold) -> bool:
    """Gedruckter Betrag mit gedrucktem Vorzeichen; nur Endnullen duerfen fehlen, gerundet ist falsch."""
    a, b = v2.koeffizient(wert), v2.koeffizient(gold)
    return a is not None and b is not None and a == b


def v2_fall(text: str, gruppe: str, gold) -> dict:
    x = v2.lies(text or "")
    k = x.get("correlation") if isinstance(x, dict) and isinstance(x.get("correlation"), dict) else None
    if k is None:
        return {"zustand": "technisch", "wert": None, "urteil": NICHT}
    status, wert = k.get("status"), k.get("coefficient")
    if status == "found" and v2.koeffizient(wert) is not None:
        return {"zustand": "wert", "wert": str(wert), "urteil": RICHTIG if gruppe in K and gleich(wert, gold) else FALSCH}
    if status in ("not_reported", "unclear"):
        return {"zustand": "enthalten", "wert": None, "urteil": RICHTIG if gruppe in OF else NICHT}
    return {"zustand": "ohne_wert", "wert": None, "urteil": NICHT}


def v3_fall(d, text: str, gruppe: str, gold, a: str, b: str) -> dict:
    return _urteile(auswertung.lies(d, text, a, b) if text else {"zustand": "technisch", "wert": None, "kandidaten": []}, gruppe, gold)


def _urteile(e: dict, gruppe: str, gold) -> dict:
    z = e["zustand"]
    if z == "gelesen":
        u = RICHTIG if gruppe in K and gleich(e["wert"], gold) else FALSCH
    elif z == "enthalten":
        u = RICHTIG if gruppe in OF else NICHT
    else:                                                          # offen, fraglich, technisch
        u = NICHT
    aus = {"zustand": z, "wert": e["wert"], "urteil": u}
    if z == "fraglich" and gruppe in K:
        aus["vorschlag_stimmt"] = any(gleich(c.get("wert"), gold) for c in e.get("kandidaten") or [])
    return aus


def v3s_fall(d, erste: str, zweite, gruppe: str, gold, a: str, b: str) -> dict:
    """Wie v3_fall, aber nach hoechstens einer Rueckfrage. `runde` sagt, welche Antwort zaehlt."""
    if not erste:
        return {"zustand": "technisch", "wert": None, "urteil": NICHT, "runde": 1}
    e = v3s.ergebnis(d, a, b, erste, zweite or None)
    return {**_urteile(e, gruppe, gold), "runde": e["runde"], "zuordnung": e["zuordnung"]}


def mcnemar(nur_v3: int, nur_v2: int) -> float:
    n, k = nur_v3 + nur_v2, min(nur_v3, nur_v2)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def urteil(faelle: dict) -> dict:
    """`faelle`: {Kennung: {"gruppe", "v2": v2_fall, "v3": v3_fall}}. Kriterien 1 bis 4 des Plans, K1 und K2 auch getrennt."""
    def zahl(arm, gruppen, u):
        return sum(f[arm]["urteil"] == u for f in faelle.values() if f["gruppe"] in gruppen)
    k = [f for f in faelle.values() if f["gruppe"] in K]
    nur_v3 = sum(f["v3"]["urteil"] == RICHTIG != f["v2"]["urteil"] for f in k)
    nur_v2 = sum(f["v2"]["urteil"] == RICHTIG != f["v3"]["urteil"] for f in k)
    schweigen = sum(f["v3"]["zustand"] in ("offen", "fraglich", "enthalten") for f in k)
    kriterien = {
        "1 mehr richtige Werte in K": zahl("v3", K, RICHTIG) > zahl("v2", K, RICHTIG),
        "2 Enthaltung hoechstens einen Fall schlechter": zahl("v3", OF, RICHTIG) >= zahl("v2", OF, RICHTIG) - 1,
        "3 nicht mehr falsche Werte": zahl("v3", K + OF, FALSCH) <= zahl("v2", K + OF, FALSCH),
        "4 nicht durch Schweigen gewonnen": 4 * schweigen <= len(k),
    }
    p = mcnemar(nur_v3, nur_v2)
    bestanden = all(kriterien.values())
    aus = {"kriterien": kriterien, "urteil": "bestanden" if bestanden else "nicht bestanden",
           "gleichstand_in_k": zahl("v3", K, RICHTIG) == zahl("v2", K, RICHTIG),
           "nachgewiesen_besser_beim_finden": bestanden and p < 0.05, "mcnemar_k": {"nur_v3": nur_v3, "nur_v2": nur_v2, "p": round(p, 4)},
           "je_gruppe": {g: {arm: dict(Counter(f[arm]["urteil"] for f in faelle.values() if f["gruppe"] == g)) for arm in ("v2", "v3")} for g in K + OF},
           "v3_zustaende_in_k": dict(Counter(f["v3"]["zustand"] for f in k)),
           "v2_enthaltungen_in_k": sum(f["v2"]["zustand"] == "enthalten" for f in k),
           "milde_nebenrechnung_v3_of": sum(f["v3"]["zustand"] in ("enthalten", "offen", "fraglich") for f in faelle.values() if f["gruppe"] in OF),
           "fraglich_mit_stimmendem_vorschlag": sum(bool(f["v3"].get("vorschlag_stimmt")) for f in k)}
    k1 = {arm: sum(f[arm]["urteil"] == RICHTIG for f in faelle.values() if f["gruppe"] == "K1") for arm in ("v2", "v3")}
    k2 = {arm: sum(f[arm]["urteil"] == RICHTIG for f in faelle.values() if f["gruppe"] == "K2") for arm in ("v2", "v3")}
    if k1["v3"] > k1["v2"] and k2["v3"] < k2["v2"]:
        aus["hinweis"] = "Der Vorteil gilt nur für Tabellen, die unser Code ohnehin versteht."
    return aus
