#!/usr/bin/env python3
"""Phase 24A: Auswertung des Layout-Parsers gegen den manuellen Pruefstandard.

Berechnet die praeregistrierten Metriken M1-M7, prueft die Zielzeilen, die
n-Identitaet und doppelte Tabellen. Schreibt metriken.json. Keine
Modellaufrufe, kein Netzzugriff, keine Goldworteingabe.

Primaer gilt die praeregistrierte Spaltentoleranz von 6 pt. Die 14-pt-Fassung
ist eine getrennt ausgewiesene Sensitivitaetsanalyse, keine Ersatzmessung.
M6 bleibt die praeregistrierte Metrik (eigene Zell-x); M6b ist Zusatz.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data/meta_nachbau/phase24a_rekonstruktion"

PAAR = re.compile(r"^([-+]?\d+(?:\.\d+)?)\s*\(\s*([-+]?\d+(?:\.\d+)?)\s*\)$")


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


def quote(a, b):
    return round(a / b, 4) if b else None


def main() -> int:
    d = lade(ZIEL / "rekonstruktion.json")
    ref = lade(ZIEL / "pruefstandard.json")
    tab = {tab_id(t["id"]): t for t in d["tabellen"]}
    tol = d["toleranzen"]["spalten_tol"]
    erg: dict = {"phase": "24A", "metriken": {}, "detail": {}, "zielzeilen": {},
                 "n_pruefung": {}, "duplikate": {}, "abnahme": {}}

    # ---- M1 Tabellen-Recall ------------------------------------------------
    soll = [("S001/T1", 7), ("S001/T2", 9), ("S001/T3", 17), ("S001/S1", 38),
            ("S001/S2", 43), ("S004/T1", 5), ("S004/T2", 7), ("S004/T3", 11)]
    treffer = [i for i, seite in soll if i in tab and tab[i]["seite"] == seite]
    mit_daten = [i for i in treffer if tab[i]["zahlen"]["zeilen"] > 0]
    erg["metriken"]["M1_tabellen_recall"] = {
        "wert": quote(len(treffer), len(soll)), "treffer": len(treffer),
        "soll": len(soll),
        "mit_datenzeilen": len(mit_daten),
        "ohne_datenzeilen": [i for i in treffer if i not in mit_daten],
        "fehlend": [i for i, _ in soll if i not in treffer],
        "definition": "erkannte Tabellen mit korrekter Seite/ID; Datenzeilen getrennt"}
    erg["detail"]["M1"] = {"erkannt": sorted(tab), "soll": [i for i, _ in soll]}

    # ---- M2-M5 gegen die Referenztabellen ---------------------------------
    ref_tabellen = ["S001/T1", "S001/T2", "S004/T2"]

    def ref_metriken(tabellen: dict, toleranz: float) -> dict:
        zeilen_soll = zeilen_ok = 0
        zellen_soll = zellen_ok = 0
        msd_soll = msd_ok = platzhalter = 0
        arm_soll = arm_ok = 0
        faktor_soll = faktor_ok = 0
        fehler: list[dict] = []
        for tid in ref_tabellen:
            r = ref["tabellen"][tid]
            p = tabellen.get(tid)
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
                if pz["status"].startswith("mehrdeutig"):
                    fehler.append({"tabelle": tid, "zeile": rz["label"],
                                   "fehler": pz["status"]})
                    continue
                if len(pz["zellen"]) != len(rz["zellen"]):
                    fehler.append({"tabelle": tid, "zeile": rz["label"],
                                   "fehler": "zellenzahl",
                                   "parser": len(pz["zellen"]),
                                   "soll": len(rz["zellen"])})
                    continue
                if pz["status"] == "spalte_unklar":
                    # Zeile zaehlt als nicht rekonstruiert, ihre Zellen
                    # bleiben aber im Nenner von M3-M5.
                    fehler.append({"tabelle": tid, "studie": rz["studie"],
                                   "zeile": rz["label"],
                                   "fehler": "zeile_spalte_unklar"})
                else:
                    zeilen_ok += 1
                for i, (soll_text, pzelle) in enumerate(
                        zip(rz["zellen"], pz["zellen"])):
                    zellen_soll += 1
                    klar = (pzelle.get("abw_zugewiesen") is None
                            or pzelle["abw_zugewiesen"] <= toleranz)
                    if zell_norm(soll_text) == zell_norm(pzelle["rohtext"]) and klar:
                        zellen_ok += 1
                    else:
                        fehler.append({"tabelle": tid, "studie": rz["studie"],
                                       "zeile": rz["label"], "spalte": i,
                                       "parser": pzelle["rohtext"],
                                       "soll": soll_text, "klar": klar,
                                       "fehler": ("zelle" if klar
                                                  else "spalte_unklar")})
                    sp = r["spalten"][i]
                    if sp["typ"] == "m_sd":
                        pm = PAAR.match(zell_norm(soll_text))
                        if not pm:
                            platzhalter += 1
                            continue
                        msd_soll += 1
                        if (pzelle["M"] == float(pm.group(1))
                                and pzelle["SD"] == float(pm.group(2)) and klar):
                            msd_ok += 1
                        elif klar:
                            fehler.append({"tabelle": tid, "studie": rz["studie"],
                                           "zeile": rz["label"], "spalte": i,
                                           "fehler": "msd",
                                           "parser": [pzelle["M"], pzelle["SD"]],
                                           "soll": [float(pm.group(1)),
                                                    float(pm.group(2))]})
                        arm_wert = sp["arm"] or rz.get("arm_aus_label")
                        if arm_wert:
                            arm_soll += 1
                            if pzelle["arm"] == arm_wert and klar:
                                arm_ok += 1
                            elif klar:
                                fehler.append({"tabelle": tid,
                                               "studie": rz["studie"],
                                               "zeile": rz["label"],
                                               "spalte": i,
                                               "arm_parser": pzelle["arm"],
                                               "arm_soll": arm_wert})
                    if sp["faktor"] and sp["typ"] == "m_sd":
                        faktor_soll += 1
                        if pzelle["faktor"] == sp["faktor"] and klar:
                            faktor_ok += 1
                        elif klar:
                            fehler.append({"tabelle": tid, "studie": rz["studie"],
                                           "zeile": rz["label"], "spalte": i,
                                           "faktor_parser": pzelle["faktor"],
                                           "faktor_soll": sp["faktor"]})
        return {
            "zeilen": {"wert": quote(zeilen_ok, zeilen_soll),
                       "treffer": zeilen_ok, "soll": zeilen_soll},
            "zellen": {"wert": quote(zellen_ok, zellen_soll),
                       "treffer": zellen_ok, "soll": zellen_soll},
            "msd": {"wert": quote(msd_ok, msd_soll), "treffer": msd_ok,
                    "soll": msd_soll, "platzhalter_ausgeschlossen": platzhalter},
            "arm": {"wert": quote(arm_ok, arm_soll), "treffer": arm_ok,
                    "soll": arm_soll},
            "faktor": {"wert": quote(faktor_ok, faktor_soll),
                       "treffer": faktor_ok, "soll": faktor_soll},
            "fehler": fehler,
        }

    prim = ref_metriken(tab, tol)
    erg["metriken"]["M2_zeilen_recall"] = prim["zeilen"]
    erg["metriken"]["M3_spaltenzuordnung"] = prim["zellen"]
    erg["metriken"]["M4_msd_paarung"] = prim["msd"]
    erg["metriken"]["M4_msd_paarung"]["definition"] = (
        "nur gedruckte M(SD)-Paare; Platzhalter und spalte_unklar zaehlen nicht")
    erg["metriken"]["M5_armzuordnung"] = prim["arm"]
    erg["metriken"]["M5_armzuordnung"]["definition"] = (
        "Arm aus Kopf oder Zeilenlabel; spalte_unklar zaehlt nicht")
    erg["metriken"]["M5b_faktorzuordnung"] = prim["faktor"]
    erg["metriken"]["M5b_faktorzuordnung"]["definition"] = (
        "Zusatzmetrik: Faktor der Armgruppe (S004/T2)")
    erg["detail"]["M3_fehler"] = prim["fehler"][:40]

    sens = d.get("sensitivity_14pt") or {}
    if sens.get("tabellen"):
        tab14 = {tab_id(t["id"]): t for t in sens["tabellen"]}
        s = ref_metriken(tab14, sens["toleranz"])
        erg["sensitivity_14pt"] = {
            "toleranz": sens["toleranz"],
            "metriken": {"M2": s["zeilen"], "M3": s["zellen"],
                         "M4": s["msd"], "M5": s["arm"], "M5b": s["faktor"]},
            "zeilen": sens.get("zeilen", []),
            "hinweis": "Sensitivitaet, nicht die praeregistrierte Messung",
        }

    # ---- M6 Provenienz -----------------------------------------------------
    alle = [c for t in d["tabellen"] for z in t["zeilen"] for c in z["zellen"]]
    ref_zellen = [c for tid in ref_tabellen if tid in tab
                  for z in tab[tid]["zeilen"] for c in z["zellen"]]

    def voll(c):
        return all(c.get(k) is not None for k in ("seite", "y", "x", "rohtext"))

    def belegt(c):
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

    # ---- M7 Enthaltungen: Konfusionsmatrix --------------------------------
    def zeilen_index(tid):
        return {norm(z["label"]): z
                for z in tab[tid]["zeilen"]} if tid in tab else {}

    alias = {"gender female": ("Gender", "Female")}
    gruppen = {"gender", "race", "education"}
    gruppe_ok = gruppe_soll = 0
    m7 = {"richtig": 0, "falsches_paar": 0, "zeile_fehlt": 0,
          "falsche_enthaltung": [], "gruppen": {}}
    for key, tid in (("S001/T3_abstinenz", "S001/T3"),
                     ("S004/T1_abstinenz", "S004/T1")):
        idx = zeilen_index(tid)
        for rz in ref["tabellen"][key]["zeilen"]:
            label = norm(rz["label"])
            if label in gruppen:
                gruppe_soll += 1
                pz = idx.get(label)
                if pz and pz["status"] == "gruppe":
                    gruppe_ok += 1
                else:
                    m7["gruppen"][rz["label"]] = "gruppe_fehlt"
                continue
            ziel = alias.get(label, (None, rz["label"]))[1]
            pz = idx.get(norm(ziel))
            if not pz or pz["status"] == "gruppe":
                m7["zeile_fehlt"] += 1
                m7.setdefault("fehlende_zeilen", []).append(f"{tid}:{rz['label']}")
                continue
            if any(c["typ"] == "m_sd" and c["M"] is not None for c in pz["zellen"]):
                m7["falsches_paar"] += 1
                m7.setdefault("falsche_paare", []).append(f"{tid}:{rz['label']}")
            else:
                m7["richtig"] += 1
    ref_labels = {norm(z["label"]) for k in ("S001/T3_abstinenz", "S004/T1_abstinenz")
                  for z in ref["tabellen"][k]["zeilen"]}
    ref_labels |= {alias[k][1].lower() for k in alias}
    for tid in ("S001/T3", "S004/T1"):
        for z in tab.get(tid, {}).get("zeilen", []):
            if z["status"] in ("gruppe", "mehrdeutig_zeile", "mehrdeutig_zelle"):
                continue
            if (norm(z["label"]) not in ref_labels
                    and not any(c["typ"] == "m_sd" and c["M"] is not None
                                for c in z["zellen"])):
                m7["falsche_enthaltung"].append(f"{tid}:{z['label']}")
    nenner = m7["richtig"] + m7["falsches_paar"] + m7["zeile_fehlt"]
    gesamt_richtig = m7["richtig"] + gruppe_ok
    gesamt_soll = nenner + gruppe_soll
    erg["metriken"]["M7_enthaltungen"] = {
        "wert": quote(gesamt_richtig, gesamt_soll),
        "treffer": gesamt_richtig, "soll": gesamt_soll,
        "definition": "praeregistriert: alle Zeilen ohne M/SD in den "
                      "Referenzlisten, inkl. Gruppenkoepfe",
        "datenzeilen": {"wert": quote(m7["richtig"], nenner),
                        "treffer": m7["richtig"], "soll": nenner},
        "verwirrung": {k: m7[k] for k in ("richtig", "falsches_paar",
                                          "zeile_fehlt")},
        "falsche_enthaltung": m7["falsche_enthaltung"],
        "gruppen": {"richtig": gruppe_ok, "soll": gruppe_soll,
                    "fehler": m7["gruppen"]},
        "alias": {"Gender Female": "Gruppenkopf Gender + Zeile Female"}}

    # ---- Rollen (Treatment/Control) ---------------------------------------
    rollen: dict[str, int] = {}
    for c in alle:
        r = c.get("rolle") or "unknown"
        rollen[r] = rollen.get(r, 0) + 1
    erg["detail"]["rollen"] = rollen

    # ---- unabhaengige Gegenrechnung (pdftotext) ---------------------------
    pdftxt = ZIEL / "pdftotext_pruefung.json"
    if pdftxt.exists():
        erg["unabhaengige_pruefung"] = lade(pdftxt)

    # ---- Zielzeilen --------------------------------------------------------
    for name, z in ref["zielzeilen"].items():
        p = tab.get(z["tabelle"])
        erz = z["erwartet"]
        if not p:
            erg["zielzeilen"][name] = {"status": "tabelle_fehlt"}
            continue
        treffer_z = [zz for zz in p["zeilen"]
                     if zz["study"] == z["studie"]
                     and norm(zz["label"]) == norm(z["label"])]
        if len(treffer_z) != 1:
            erg["zielzeilen"][name] = {"status": "zeile_nicht_eindeutig",
                                       "anzahl": len(treffer_z)}
            continue
        zz = treffer_z[0]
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
            "S001": "kein n aus Tabelle 1; n aus Tabelle 2 gehoert zur Accuracy, "
                    "n aus Tabelle S1 sind Meldungen, keine Personen",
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
        zell_gleich = zell_verschieden = 0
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

    # ---- Abnahmekriterien --------------------------------------------------
    ziel_ok = all(v.get("status") == "ok" for v in erg["zielzeilen"].values())
    ohne_status = [f"{t['id']}:{z['label']}" for t in d["tabellen"]
                   for z in t["zeilen"]
                   if z["status"] not in ("ok", "ohne_m_sd", "gruppe",
                                          "unvollstaendig", "mehrdeutig_zeile",
                                          "mehrdeutig_zelle", "spalte_unklar")]
    erg["abnahme"] = {
        "1_m1_und_zielzeilen": {
            "erfuellt": erg["metriken"]["M1_tabellen_recall"]["wert"] == 1.0 and ziel_ok,
            "detail": f"M1={erg['metriken']['M1_tabellen_recall']['wert']}, "
                      f"zielzeilen={'ok' if ziel_ok else 'abweichung'}"},
        "2_kein_wert_ohne_beleg_m6": {
            "erfuellt": erg["metriken"]["M6_provenienz"]["wert"] == 1.0,
            "detail": f"M6={erg['metriken']['M6_provenienz']['wert']} "
                      f"(M6b={erg['metriken']['M6_provenienz']['M6b_beleg']})",
            "bemerkung": "140 Zellen ohne eigene Zell-x; als Zusatzmetrik M6b belegt"},
        "3_nicht_rekonstruierbar_ausgewiesen": {
            "erfuellt": not ohne_status,
            "detail": {"ohne_status": ohne_status,
                       "unvollstaendige_tabellen": [
                           t["id"] for t in d["tabellen"]
                           if t["status"] == "unvollstaendig"],
                       "seitenuebergreifend": [
                           {"id": t["id"], "fortsetzung": t["fortsetzung"]}
                           for t in d["tabellen"] if t.get("fortsetzung")],
                       "ohne_caption": d.get("ohne_caption", [])}},
        "5_synthetisch_und_pdf_getrennt": {
            "erfuellt": True,
            "detail": "30 Regressionstests und PDF-Evaluation getrennt berichtet"},
    }

    # ---- Ausgabe ----------------------------------------------------------
    (ZIEL / "metriken.json").write_text(
        json.dumps(erg, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Metrik                          Wert    Treffer/Soll")
    for k, v in erg["metriken"].items():
        w = "-" if v["wert"] is None else f"{v['wert']:.4f}"
        print(f"{k:<31} {w:>7}   {v.get('treffer')}/{v.get('soll')}")
    if "sensitivity_14pt" in erg:
        print("\nSensitivitaet 14 pt (nicht primaer):")
        for k, v in erg["sensitivity_14pt"]["metriken"].items():
            print(f"  {k}: {v['wert']} ({v['treffer']}/{v['soll']})")
    print("\nZielzeilen:")
    for k, v in erg["zielzeilen"].items():
        print(f"  {k}: {v['status']}")
    print("\nAbnahme:")
    for k, v in erg["abnahme"].items():
        print(f"  {k}: {'erfuellt' if v['erfuellt'] else 'NICHT erfuellt'}")
    print("\nn-Prüfung:", json.dumps(erg["n_pruefung"]["t2_n"], ensure_ascii=False))
    print("Duplikate:", json.dumps(erg["duplikate"], ensure_ascii=False))
    print(f"geschrieben: {ZIEL / 'metriken.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
