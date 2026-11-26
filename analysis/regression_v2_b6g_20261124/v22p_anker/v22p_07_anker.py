"""P7: die 20 SE-Anker vierdimensional pruefen.

Ein Anker gilt nur als vollstaendig getroffen, wenn alle vier Bedingungen
erfuellt sind:

    Zahl      Kandidat innerhalb der Rundungstoleranz des gedruckten Werts
    Arm       gebundener Arm entspricht dem Ankerarm
    Outcome   gebundenes Outcome entspricht dem Record-Outcome
    Zeitpunkt strukturell belegt (die Referenz nennt keinen Zeitpunkt)

Die Zeitpunktbedingung ist als ``strukturell`` markiert und nicht gegen eine
Referenz geprueft - das wird im Ergebnis ausgewiesen, nicht verschwiegen.

Read-only gegenueber Daten. Die Referenzwerte werden nur hier gelesen.
Ausgabe: v22p_07_anker.json
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
ANKER = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
P6 = REPO / "analysis/regression_v2_b6g_20261124/v22p_p6/v22p_06b_zellen.py"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.evaluation.scoring import _nahe  # noqa: E402
from extended_benchmark.zuordnung.zellidentitaet import zell_schluessel  # noqa: E402


def _p6_modul():
    spec = importlib.util.spec_from_file_location("p6", P6)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def _toleranz(text: str) -> float:
    """Halbe Einheit der letzten gedruckten Stelle, mindestens 1e-9."""
    treffer = re.findall(r"-?\d+(?:[.,](\d+))?", text)
    stellen = [len(m) for m in treffer if m]
    if not stellen:
        return 1e-9
    return 0.5 * 10 ** (-max(stellen))


def _outcome_gleich(a: str, b: str) -> bool:
    def norm(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    return na == nb or na in nb or nb in na


def main() -> int:
    anker_alle = json.loads(ANKER.read_text(encoding="utf-8"))["zeilen"]
    anker = []
    for z in anker_alle:
        if z["status"] != "derived":
            continue
        m = re.search(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)",
                      z["fundstelle"].split(" | ")[-1])
        if not m:
            continue
        anker.append(dict(z, pruefwert=float(m.group(2).replace(",", ".")),
                          erwartete_kennzahl="se"))

    p6 = _p6_modul()
    je_dokument = p6.dokumente()
    zuordnungen = p6.lauf_p6(je_dokument)

    kontext = {}
    for dok in je_dokument.values():
        for r in dok:
            kontext[r["record_id"]] = r

    einzelfaelle = []
    zaehler = {"zahl": 0, "arm": 0, "outcome": 0, "zeitpunkt": 0, "vollstaendig": 0,
               "falsch": 0, "mehrdeutig": 0, "nicht_gebunden": 0,
               "zahl_als_kandidat": 0}
    ankerzellen = set()

    for a in anker:
        dok = a["dokument_id"]
        tol = _toleranz(a["fundstelle"].split(" | ")[-1].split("(")[-1].rstrip(")"))
        kandidaten = [z for z in zuordnungen
                      if z.dokument == dok and abs(z.zahl - a["pruefwert"]) <= tol + 1e-9]
        gebunden = [z for z in kandidaten if z.status == "bound"]
        erwartetes_outcome = kontext.get(a["record_id"], {}).get("outcome", "")

        arm_ok = any(z.arm == a["arm"] for z in gebunden)
        outcome_ok = any(z.arm == a["arm"]
                         and _outcome_gleich(z.outcome, erwartetes_outcome)
                         for z in gebunden)
        zeitpunkt_ok = any(z.arm == a["arm"]
                           and _outcome_gleich(z.outcome, erwartetes_outcome)
                           and z.zeitpunkt_status == "bound" and z.zeitpunkt
                           for z in gebunden)
        zahl_als_kandidat = bool(kandidaten)
        zahl_ok = bool(gebunden)
        if zahl_als_kandidat:
            zaehler["zahl_als_kandidat"] += 1
        vollstaendig = zahl_ok and arm_ok and outcome_ok and zeitpunkt_ok

        if vollstaendig:
            zaehler["vollstaendig"] += 1
            for z in gebunden:
                if z.arm == a["arm"]:
                    ankerzellen.add(zell_schluessel(z))
        elif gebunden:
            zaehler["falsch"] += 1
        elif kandidaten:
            zaehler["mehrdeutig"] += 1
        else:
            zaehler["nicht_gebunden"] += 1

        for name, wert in (("zahl", zahl_ok), ("arm", arm_ok),
                           ("outcome", outcome_ok), ("zeitpunkt", zeitpunkt_ok)):
            zaehler[name] += 1 if wert else 0

        einzelfaelle.append({
            "record_id": a["record_id"], "dokument": dok, "arm": a["arm"],
            "field": a["field"], "pruefwert": a["pruefwert"],
            "erwartetes_outcome": erwartetes_outcome[:70],
            "kandidaten": len(kandidaten), "gebunden": len(gebunden),
            "zahl_als_kandidat": zahl_als_kandidat,
            "zahl": zahl_ok, "arm_ok": arm_ok, "outcome_ok": outcome_ok,
            "zeitpunkt_ok": zeitpunkt_ok, "zeitpunkt_referenz": None,
            "vollstaendig": vollstaendig,
            "fundstellen": [
                {"tabelle": z.tabelle_id, "zeile": z.zeile, "spalte": z.spalte,
                 "arm": z.arm, "outcome": z.outcome[:50],
                 "zeitpunkt": z.zeitpunkt, "status": z.status,
                 "begruendung": z.begruendung[:60]}
                for z in kandidaten[:3]],
        })

    ergebnis = {
        "zweck": "20 SE-Anker vierdimensional: Zahl, Arm, Outcome, Zeitpunkt",
        "anker": len(anker),
        "eindeutige_ankerzellen": len(ankerzellen),
        "zahl_als_kandidat": zaehler["zahl_als_kandidat"],
        "treffer_je_dimension": {k: zaehler[k] for k in
                                 ("zahl", "arm", "outcome", "zeitpunkt")},
        "vollstaendig": zaehler["vollstaendig"],
        "falsch_gebunden": zaehler["falsch"],
        "mehrdeutig": zaehler["mehrdeutig"],
        "nicht_gebunden": zaehler["nicht_gebunden"],
        "zeitpunkt_dimension": "strukturell belegt, nicht referenzgeprueft",
        "einzelfaelle": einzelfaelle,
    }
    (OUT / "v22p_07_anker.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "einzelfaelle"},
                     ensure_ascii=False, indent=1))
    for f in einzelfaelle:
        print(f"  {f['record_id']:12} {f['arm']:12} {f['field'][:22]:22} "
              f"pruef={f['pruefwert']:>7} kand={f['kandidaten']} geb={f['gebunden']} "
              f"Z={f['zahl']} A={f['arm_ok']} O={f['outcome_ok']} T={f['zeitpunkt_ok']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
