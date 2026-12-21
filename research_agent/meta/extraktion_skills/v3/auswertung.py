"""Macht aus einer Antwort der Version 3 ein gelesenes Ergebnis und prueft es mit der Codepruefung der Version 2.

Zustaende der Korrelation:
- gelesen:   Beschriftungen eindeutig, der Code hat den Wert gelesen (oder ein Zitat im Text nennt ihn)
- offen:     Modell meint, es gibt einen Wert; der Code kann ihn nicht eindeutig lesen (passt nur ohne eine weitere
             Beschriftung genau eine Zelle, wird sie als Kandidat gezeigt)
- fraglich:  Modell enthaelt sich, aber an einer Stelle steht ein Wert. Nur Kandidaten fuer den Menschen
- enthalten: Modell enthaelt sich, der Code findet keine Stelle
- technisch: Antwort nicht lesbar
Aus `fraglich` und `offen` wird nie ein Ergebnis. Die Originalantwort bleibt unveraendert.
"""
from __future__ import annotations

import copy
import json
from typing import Dict, List, Optional

from ..dokument import Dokument
from ..v2 import pruefung as v2
from . import ablesen


def _dict(x) -> Dict:
    return x if isinstance(x, dict) else {}


def _text(x) -> Optional[str]:
    return x.strip() if isinstance(x, str) and x.strip() else None


def _lesen(d: Dokument, ort: Dict) -> ablesen.Lesung:
    t = d.tabellen.get(str(ort.get("table") or ""))
    if t is None:
        return ablesen.Lesung(ablesen.OFFEN, f"Tabelle {ort.get('table')} gibt es nicht")
    weitere = ort.get("other_labels") or []
    if not isinstance(weitere, list) or not all(isinstance(x, str) for x in weitere) or any(ort.get(k) is not None and not _text(ort.get(k)) for k in ("label_a", "label_b")):
        return ablesen.Lesung(ablesen.OFFEN, "Beschriftungen haben nicht die verlangte Form", t.kennung)
    e = ablesen.lies_tabelle(t, _text(ort.get("label_a")), _text(ort.get("label_b")), weitere)
    behauptet = ort.get("coefficient")
    if e.zustand == ablesen.GELESEN and behauptet not in (None, "") and v2.koeffizient(behauptet) != v2.koeffizient(e.wert):
        return ablesen.Lesung(ablesen.OFFEN, "Modell nennt ungefragt einen anderen Wert als gedruckt", t.kennung, None, e.zellen)
    return e


def _stelle(e: ablesen.Lesung) -> Dict:
    return {"tabelle": e.tabelle, "zellen": [list(z) for z in e.zellen], "wert": e.wert}


def lies(d: Dokument, antwort: str, variable_a: str, variable_b: str) -> Dict:
    """Zustand, Wert und Grund der Korrelation, dazu die Antwort in der Form der Version 2."""
    x = v2.lies(antwort)
    if x is None:
        return {"zustand": "technisch", "wert": None, "grund": "Antwort ist kein lesbares JSON", "kandidaten": [], "form_v2": None}
    k = _dict(x.get("correlation"))
    ort, status = _dict(k.get("location")), k.get("status")
    wert, stelle, kandidaten, neu = None, None, [], None        # type: Optional[str], Optional[Dict], List[Dict], Optional[Dict]
    e = _lesen(d, ort) if ort.get("table") else None
    if e and e.zustand == ablesen.GELESEN and (teil := ablesen.teilwert(d, e, [variable_a, variable_b])):
        e = ablesen.Lesung(ablesen.OFFEN, f"vielleicht nur ein Teilwert: {teil}", e.tabelle, None, e.zellen)
    if status == "found":
        if e:
            zustand, grund = e.zustand, e.grund
            if e.zustand == ablesen.OFFEN and e.grund.startswith("passt nur ohne"):     # nur ein Hinweis fuer den Menschen
                kandidaten = [{"tabelle": e.tabelle, "zellen": [list(z) for z in e.zellen], "wert": ablesen.gedruckt(d.tabellen[e.tabelle].zelle(*e.zellen[0]))}]
            if e.zustand == ablesen.GELESEN:
                (z, s), t = e.zellen[0], d.tabellen[e.tabelle]
                wert, stelle = e.wert, _stelle(e)
                neu = {"table": e.tabelle, "row": z, "column": s, "row_label": v2.zeilenname(t, z)[-1], "column_label": ablesen.spalten(t)[0][s][-1]}
        elif ort.get("paragraph"):
            r = v2.koeffizient(ort.get("coefficient"))
            befund, _ = v2.beleg(d, ort, "wert")
            im_zitat = r is not None and befund["ergebnis"] == v2.JA and v2._satzwert(d, str(ort.get("quote")), r, variable_a, variable_b, "")[0]["ergebnis"] == v2.JA
            if im_zitat and abs(r) <= 1:
                zustand, grund, wert = "gelesen", "Zitat steht im Text", str(ort["coefficient"])
                stelle = {"absatz": ort["paragraph"], "wert": wert}
                neu = {"paragraph": ort["paragraph"], "quote": ort.get("quote")}
            else:
                zustand, grund = "offen", "Koeffizient fehlt, steht nicht im Zitat oder das Zitat steht so nicht an der Stelle"
        else:
            zustand, grund = "offen", "keine Fundstelle genannt"
    elif status in ("not_reported", "unclear"):
        if e and e.zustand == ablesen.GELESEN:
            kandidaten = [_stelle(e)]
            zustand, grund = "fraglich", "Modell enthält sich, an den genannten Beschriftungen steht aber ein Wert"
        else:
            genannt = ablesen.in_begruendung(d, str(k.get("reason") or ""), variable_a, variable_b)
            kandidaten = [_stelle(f) for f in genannt or ablesen.moegliche_stellen(d, variable_a, variable_b)]
            zustand = "fraglich" if kandidaten else "enthalten"
            grund = "Modell enthält sich, seine Begründung zeigt aber auf eine gefüllte Zelle" if genannt else "Modell enthält sich, der Code findet Stellen mit passenden Beschriftungen" if kandidaten else "Modell enthält sich, der Code findet keine passende Stelle"
    else:
        zustand, grund = "offen", "Status fehlt oder ist unbekannt"
    form = copy.deepcopy(x)
    form["correlation"] = {**{n: k.get(n) for n in ("type", "type_evidence", "reason")}, "location": neu, "coefficient": wert,
                           "status": "found" if wert else status if status in ("not_reported", "unclear") else "unclear"}
    return {"zustand": zustand, "wert": wert, "grund": grund, "stelle": stelle, "kandidaten": kandidaten, "form_v2": form}


def pruefe(d: Dokument, antwort: str, variable_a: str, variable_b: str, welle: str = "") -> Dict:
    """Lesung und Codepruefung. Der Befund `wert` ist bei Tabellen kein unabhaengiger Beleg: Der Code hat den Wert selbst gelesen.
    Unabhaengig bleibt, ob die Beschriftungen zu den gefragten Variablen gehoeren (`variablenpaar`). Nichts wird freigegeben."""
    e = lies(d, antwort, variable_a, variable_b)
    p = v2.pruefe(d, json.dumps(e["form_v2"], ensure_ascii=False) if e["form_v2"] else "", variable_a, variable_b, welle)
    return {"version": "3", **{n: e[n] for n in ("zustand", "wert", "grund", "kandidaten")}, "stelle": e.get("stelle"), "pruefung": p, "freigabe": "offen"}
