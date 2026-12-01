#!/usr/bin/env python3
"""Phase 24A: Auswertung des Layout-Parsers gegen den manuellen Pruefstandard.

Berechnet die praeregistrierten Metriken M1-M7, prueft die Zielzeilen, die
n-Identitaet und doppelte Tabellen. Schreibt metriken.json. Keine
Modellaufrufe, kein Netzzugriff, keine Goldworteingabe.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data/meta_nachbau/phase24a_rekonstruktion"


def norm(s: str | None) -> str:
    t = str(s or "").lower()
    for a, b in (("\u2013", "-"), ("\u2212", "-"), ("\u2014", "-")):
        t = t.replace(a, b)
    t = re.sub(r"(?<=\d)\s*-\s*(?=\d)", "-", t)
    t = re.sub(r"\s*-\s*", "-", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def zell_norm(s: str) -> str:
    t = str(s or "").replace("\u2212", "-").replace("\u2013", "-")
    t = re.sub(r"^([-+])\s+", r"\1", t.strip())
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def lade(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def tab_id(kennung: str) -> str:
    return re.sub(r"/TS(\d+)$", r"/S\1", kennung)


def main() -> int:
    d = lade(ZIEL / "rekonstruktion.json")
    ref = lade(ZIEL / "pruefstandard.json")
    tab = {tab_id(t["id"]): t for t in d["tabellen"]}
    erg: dict = {"phase": "24A", "metriken": {}, "detail": {}, "zielzeilen": {},
                 "n_pruefung": {}, "duplikate": {}}

    # ---- M1 Tabellen-Recall ------------------------------------------------
    soll = [("S001/T1", 7), ("S001/T2", 9), ("S001/T3", 17), ("S001/S1", 38),
            ("S001/S2", 43), ("S004/T1", 5), ("S004/T2", 7), ("S004/T3", 11)]
    treffer = [i for i, seite in soll if i in tab and tab[i]["seite"] == seite]
    erg["metriken"]["M1_tabellen_recall"] = {
        "wert": len(treffer) / len(soll), "treffer": len(treffer),
        "soll": len(soll), "fehlend": [i for i, _ in soll if i not in treffer]}
    erg["detail"]["M1"] = {"erkannt": sorted(tab), "soll": [i for i, _ in soll]}

    # ---- M2-M5 gegen die Referenztabellen ---------------------------------
    ref_tabellen = ["S001/T1", "S001/T2", "S004/T2"]
    zeilen_soll = zeilen_ok = 0
    zellen_soll = zellen_ok = 0
    msd_soll = msd_ok = 0
    arm_soll = arm_ok = 0
    struktur_soll = struktur_ok = 0
    fehler: list[dict] = []

    for tid in ref_tabellen:
        r = ref["tabellen"][tid]
        p = tab.get(tid)
        if not p:
            fehler.append({"tabelle": tid, "fehler": "tabelle_fehlt"})
            continue
        p_zeilen = {(z["study"], norm(z["label"])): z for z in p["zeilen"]}
        for rz in r["zeilen"]:
            zeilen_soll += 1
            key = (rz["studie"], norm(rz["label"]))
            pz = p_zeilen.get(key)
            if not pz:
                fehler.append({"tabelle": tid, "zeile": rz["label"],
                               "fehler": "zeile_fehlt"})
                continue
            if len(pz["zellen"]) != len(rz["zellen"]):
                fehler.append({"tabelle": tid, "zeile": rz["label"],
                               "fehler": "zellenzahl",
                               "parser": len(pz["zellen"]),
                               "soll": len(rz["zellen"])})
                continue
            zeilen_ok += 1
            for i, (soll_text, pzelle) in enumerate(zip(rz["zellen"], pz["zellen"])):
                zellen_soll += 1
                if zell_norm(soll_text) == zell_norm(pzelle["rohtext"]):
                    zellen_ok += 1
                else:
                    fehler.append({"tabelle": tid, "zeile": rz["label"],
                                   "spalte": i, "parser": pzelle["rohtext"],
                                   "soll": soll_text})
                sp = r["spalten"][i]
                if sp["typ"] == "m_sd":
                    msd_soll += 1
                    pm = re.match(r"^([-+]?\d+(?:\.\d+)?)\s*\(\s*([-+]?\d+(?:\.\d+)?)\s*\)$",
                                  zell_norm(soll_text))
                    if pm and pzelle["M"] == float(pm.group(1)) \
                            and pzelle["SD"] == float(pm.group(2)):
                        msd_ok += 1
                    elif not pm and pzelle["M"] is None and pzelle["SD"] is None:
                        msd_ok += 1
                    if sp["arm"]:
                        arm_soll += 1
                        if pzelle["arm"] == sp["arm"]:
                            arm_ok += 1
                        else:
                            fehler.append({"tabelle": tid, "zeile": rz["label"],
                                           "spalte": i, "arm_parser": pzelle["arm"],
                                           "arm_soll": sp["arm"]})
                    if sp["faktor"]:
                        struktur_soll += 1
                        if pzelle["faktor"] == sp["faktor"]:
                            struktur_ok += 1

    def quote(a, b):
        return round(a / b, 4) if b else None

    erg["metriken"]["M2_zeilen_recall"] = {"wert": quote(zeilen_ok, zeilen_soll),
                                            "treffer": zeilen_ok, "soll": zeilen_soll}
    erg["metriken"]["M3_spaltenzuordnung"] = {"wert": quote(zellen_ok, zellen_soll),
                                               "treffer": zellen_ok, "soll": zellen_soll}
    erg["metriken"]["M4_msd_paarung"] = {"wert": quote(msd_ok, msd_soll),
                                          "treffer": msd_ok, "soll": msd_soll}
    erg["metriken"]["M5_armzuordnung"] = {"wert": quote(arm_ok, arm_soll),
                                           "treffer": arm_ok, "soll": arm_soll}
    erg["detail"]["M3_fehler"] = fehler[:40]

    # ---- M6 Provenienz -----------------------------------------------------
    alle = [c for t in d["tabellen"] for z in t["zeilen"] for c in z["zellen"]]
    ref_zellen = [c for tid in ref_tabellen if tid in tab
                  for z in tab[tid]["zeilen"] for c in z["zellen"]]

    def voll(c):
        return all(c.get(k) is not None for k in ("seite", "y", "x", "rohtext"))

    def belegt(c):
        """Beleg = Seite+y+Rohtext und (Zell-x oder Run-x + Zeichenoffset)."""
        return (c.get("seite") is not None and c.get("y") is not None
                and bool(c.get("rohtext"))
                and (c.get("x") is not None
                     or (c.get("run_x") is not None
                         and c.get("offset") is not None)))

    streng_n = sum(1 for c in alle if voll(c))
    belegt_n = sum(1 for c in alle if belegt(c))
    erg["metriken"]["M6_provenienz"] = {
        "wert": quote(streng_n, len(alle)),
        "treffer": streng_n, "soll": len(alle),
        "definition": "praeregistriert: Seite+y+x+Rohtext je Zelle",
        "M6b_beleg": quote(belegt_n, len(alle)),
        "M6b_treffer": belegt_n,
        "M6b_definition": "Seite+y+Rohtext und (Zell-x oder Run-x+Zeichenoffset)",
        "referenztabellen_streng": quote(
            sum(1 for c in ref_zellen if voll(c)), len(ref_zellen)),
        "referenztabellen_belegt": quote(
            sum(1 for c in ref_zellen if belegt(c)), len(ref_zellen)),
        "ohne_x": sum(1 for c in alle if c.get("x") is None)}
    erg["detail"]["M6"] = {
        "ohne_x_nach_tabelle": {
            t["id"]: sum(1 for z in t["zeilen"] for c in z["zellen"]
                         if c.get("x") is None) for t in d["tabellen"]}}

    # ---- M7 Enthaltungen ---------------------------------------------------
    ent = {}
    for tid in ("S001/T3", "S004/T1"):
        p = tab.get(tid)
        if not p:
            continue
        ohne = sum(1 for z in p["zeilen"]
                   if not any(c["typ"] == "m_sd" for c in z["zellen"]))
        ent[tid] = {"zeilen": len(p["zeilen"]), "ohne_paar": ohne}
    # Referenz: S001/T3 13 Zeilen ohne M/SD, S004/T1 12 (alle ausser Age).
    soll_ent = 13 + 12
    ok_ent = sum(v["ohne_paar"] for v in ent.values())
    erg["metriken"]["M7_enthaltungen"] = {"wert": quote(ok_ent, soll_ent),
                                           "treffer": ok_ent, "soll": soll_ent,
                                           "tabellen": ent}

    # ---- Zielzeilen --------------------------------------------------------
    for name, z in ref["zielzeilen"].items():
        p = tab.get(z["tabelle"])
        erz = z["erwartet"]
        if not p:
            erg["zielzeilen"][name] = {"status": "tabelle_fehlt"}
            continue
        treffer = [zz for zz in p["zeilen"]
                   if zz["study"] == z["studie"] and norm(zz["label"]) == norm(z["label"])]
        if len(treffer) != 1:
            erg["zielzeilen"][name] = {"status": "zeile_nicht_eindeutig",
                                        "anzahl": len(treffer)}
            continue
        zz = treffer[0]
        ist = {}
        beleg = {}
        for c in zz["zellen"]:
            if (c["typ"] == "m_sd" and c["arm"] in erz
                    and c["faktor"] == z.get("faktor")):
                ist[c["arm"]] = {"M": c["M"], "SD": c["SD"]}
                beleg[c["arm"]] = {"rohtext": c["rohtext"], "seite": c["seite"],
                                   "x": c["x"], "y": c["y"]}
        erg["zielzeilen"][name] = {
            "status": "ok" if ist == erz else "abweichung",
            "tabelle": z["tabelle"], "studie": z["studie"], "label": z["label"],
            "ist": ist, "soll": erz, "beleg": beleg,
            "zeilen_status": zz["status"]}

    # ---- n-Identitaet ------------------------------------------------------
    n_q = {(n["tabelle"], n["zeile"]): n for n in d["n_zeilen"]}
    t2 = [n for n in d["n_zeilen"] if n["tabelle"] == "S001/T2"]
    ts1 = [n for n in d["n_zeilen"] if n["tabelle"].endswith("TS1")]
    erg["n_pruefung"] = {
        "t1_hat_n_spalte": any(s["typ"] == "n" for s in tab["S001/T1"]["spalten"])
        if "S001/T1" in tab else None,
        "t2_n": [{"zeile": n["zeile"], "wert": n["wert"], "arm": n["arm_aus_label"]}
                 for n in t2],
        "ts1_n": [{"zeile": n["zeile"], "wert": n["wert"], "arm": n["arm_aus_label"]}
                  for n in ts1],
        "ts1_caption": tab["S001/S1"]["caption"] if "S001/S1" in tab else None,
        "verwendung_fuer_compliance": {
            "S001": "kein n aus Tabelle 1; n aus Tabelle 2 gehoert zur Accuracy, n aus Tabelle S1 sind Meldungen, keine Personen",
            "S004": "keine n-Spalte; F(1,343) ist ein Freiheitsgrad"},
        "regel": "n nur aus derselben Tabelle wie der Effekt; sonst Enthaltung",
    }

    # ---- Duplikate ---------------------------------------------------------
    def msd_signatur(t):
        return [(z["study"], norm(z["label"]),
                 tuple((c["arm"], c["M"], c["SD"]) for c in z["zellen"]
                       if c["typ"] == "m_sd")) for z in t["zeilen"]]

    if "S004/T2" in tab and "S004/T3" in tab:
        a, b = msd_signatur(tab["S004/T2"]), msd_signatur(tab["S004/T3"])
        gleich = sum(1 for x, y in zip(a, b) if x == y)
        zell_gleich = 0
        zell_verschieden = 0
        for x, y in zip(a, b):
            for cx, cy in zip(x[2], y[2]):
                if cx == cy:
                    zell_gleich += 1
                else:
                    zell_verschieden += 1
        erg["duplikate"] = {"S004/T2_vs_T3": {
            "zeilen_gleich": gleich, "zeilen": len(a),
            "msd_zellen_gleich": zell_gleich,
            "msd_zellen_verschieden": zell_verschieden,
            "identische_msd": zell_verschieden == 0 and zell_gleich > 0,
            "hinweis": "T2 und T3 sind verschiedene ANOVA-Modelle mit denselben "
                       "M/SD; die M/SD sind keine unabhaengige zweite Evidenz"}}

    # ---- Ausgabe ----------------------------------------------------------
    (ZIEL / "metriken.json").write_text(
        json.dumps(erg, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Metrik                          Wert    Treffer/Soll")
    for k, v in erg["metriken"].items():
        w = "-" if v["wert"] is None else f"{v['wert']:.4f}"
        print(f"{k:<31} {w:>7}   {v.get('treffer')}/{v.get('soll')}")
    print("\nZielzeilen:")
    for k, v in erg["zielzeilen"].items():
        print(f"  {k}: {v['status']}")
    print("\nn-Prüfung:", json.dumps(erg["n_pruefung"]["t2_n"], ensure_ascii=False))
    print("Duplikate:", json.dumps(erg["duplikate"], ensure_ascii=False))
    print(f"geschrieben: {ZIEL / 'metriken.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
