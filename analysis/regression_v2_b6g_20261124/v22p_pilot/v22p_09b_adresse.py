"""Pilot B, Nachauswertung: Zelladresse aus Tabelle + Beleg + Armzeile.

Kein neuer Modellaufruf. Die vorhandenen Antworten aus Pilot B werden
deterministisch weiterverarbeitet:

    Tabelle      vom Modell (Beleg nennt die Tabelle)
    Spalte/Zeile aus dem Beleg (Spaltenkette) bzw. aus dem Record-Arm
    Zahl         aus dem XML-Kandidaten der so adressierten Zelle

Damit wird sichtbar, ob die Zelle mit dem Ankerwert auffindbar ist, wenn man
die Adresse aus Modellbeleg und Record-Arm bildet statt vom Modell zu verlangen,
dass es die Zeile nennt.

Ausgabe: v22p_09b_adresse.json
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
ANKER = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402
from extended_benchmark.zuordnung.arm_binding import binde_arm  # noqa: E402
from extended_benchmark.zuordnung.orientation import bestimme_orientierung  # noqa: E402
from extended_benchmark.zuordnung.timepoint_binding import binde_zeitpunkt  # noqa: E402


def _modul(name: str, datei: Path):
    spec = importlib.util.spec_from_file_location(name, datei)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


p9 = _modul("pilot_b", Path(__file__).with_name("v22p_09_verifikation.py"))
pilot = p9._pilot


def _toleranz(text: str) -> float:
    stellen = [len(m) for m in re.findall(r"\d+(?:[.,](\d+))?", text) if m]
    return 0.5 * 10 ** (-max(stellen)) if stellen else 1e-9


def main() -> int:
    kontext_liste = json.loads(KONTEXT.read_text(encoding="utf-8"))["kontext"]
    kontext = {r["record_id"]: r for r in kontext_liste}

    anker = []
    for z in json.loads(ANKER.read_text(encoding="utf-8"))["zeilen"]:
        if z["status"] != "derived" or z["dokument_id"] not in p9.DOKUMENTE:
            continue
        m = re.search(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)",
                      z["fundstelle"].split(" | ")[-1])
        if not m:
            continue
        anker.append(dict(z, pruefwert=float(m.group(2).replace(",", ".")),
                          toleranz=_toleranz(m.group(2))))

    tabellen = []
    for dok_id in p9.DOKUMENTE:
        dokument = lade_dokument(XML / f"{dok_id}.xml")
        outcomes = []
        for r in kontext_liste:
            if r["dokument"] != dok_id:
                continue
            text = (r.get("outcome") or "").strip()
            if text and text not in outcomes:
                outcomes.append(text)
        for tabelle in dokument.tabellen:
            tabellen.append((dok_id, tabelle, baue_graph(tabelle),
                             kandidaten_aus_tabelle(tabelle), outcomes))

    modell_je_tabelle = {}
    for dok_id, tabelle, graph, kandidaten, outcomes in tabellen:
        antwort = pilot.frage(p9._prompt(tabelle, graph, outcomes))  # Cache
        modell_je_tabelle[(dok_id, tabelle.tabelle_id)] = p9._parse(
            antwort["antwort_roh"])

    zaehler = {"adresse_mit_wert": 0, "adresse_ohne_wert": 0,
               "kein_modelltreffer": 0, "vollstaendig": 0, "arm_zeitpunkt_ok": 0}
    faelle = []

    for a in anker:
        dok_id = a["dokument_id"]
        record = kontext.get(a["record_id"], {})
        erwartet_outcome = record.get("outcome", "")
        arm_namen = [record.get("intervention") or "", record.get("comparator") or ""]
        rollen = {(record.get("intervention") or "").lower(): "intervention",
                  (record.get("comparator") or "").lower(): "comparator"}
        erwarteter_arm_name = record.get(a["arm"], "")
        befund = {"modelltreffer": 0, "zellen": [], "mit_wert": False,
                  "vollstaendig": False}

        for d, tabelle, graph, kandidaten, _outcomes in tabellen:
            if d != dok_id:
                continue
            modell = modell_je_tabelle.get((d, tabelle.tabelle_id), {})
            orientierung = bestimme_orientierung(graph, arm_namen)
            for eintrag in modell.get("treffer", []):
                if not pilot._gleich(eintrag["outcome"], erwartet_outcome):
                    continue
                if eintrag["konfidenz"] < p9.KONFIDENZ_SCHWELLE:
                    continue
                befund["modelltreffer"] += 1
                beleg = eintrag["beleg"]
                # Spalte aus dem Beleg: welche Kopfkette steht im Beleg?
                spalten = [s for s, kette in graph.kopf_je_spalte.items()
                           if kette and any(len(teil.strip()) > 3
                                            and teil.strip().lower() in beleg.lower()
                                            for teil in kette)]
                if eintrag["spalte"] is not None:
                    spalten = [eintrag["spalte"]]
                # Adresse symmetrisch bilden: wo die Arme in den Spalten stehen,
                # liefert der Record den Arm (Spalte) und das Modell die Zeile;
                # wo die Arme in den Zeilen stehen, umgekehrt.
                if orientierung.art == "arme_in_spalten":
                    arm_spalten = [s2 for s2, kette in graph.kopf_je_spalte.items()
                                   if any(pilot._gleich(teil, erwarteter_arm_name)
                                          for teil in kette)]
                    if eintrag["spalte"] is not None:
                        arm_spalten = [eintrag["spalte"]] + arm_spalten
                    if eintrag["zeile"] is not None:
                        zeilen = [eintrag["zeile"]]
                    else:
                        zeilen = [z for z in tabelle.datenzeilen
                                  if pilot._gleich(graph.label(z), erwartet_outcome)]
                    spalten = sorted(set(arm_spalten))
                else:
                    if eintrag["zeile"] is not None:
                        zeilen = [eintrag["zeile"]]
                    else:
                        zeilen = [z for z in tabelle.datenzeilen
                                  if pilot._gleich(graph.label(z), erwarteter_arm_name)]
                for zeile in zeilen:
                    for spalte in spalten:
                        zellen = [k for k in kandidaten
                                  if k.zeile == zeile and k.spalte == spalte]
                        for kandidat in zellen:
                            treffer_wert = (abs(kandidat.zahl - a["pruefwert"])
                                            <= a["toleranz"] + 1e-9)
                            arm = binde_arm(graph, kandidat.zeile, kandidat.spalte,
                                            orientierung, rollen)
                            zt = binde_zeitpunkt(graph, kandidat.zeile, kandidat.spalte)
                            arm_ok = arm.status == "bound" and arm.arm == a["arm"]
                            zt_ok = zt.status == "bound" and bool(zt.zeitpunkt)
                            befund["zellen"].append({
                                "tabelle": tabelle.tabelle_id, "zeile": zeile,
                                "spalte": spalte, "zahl": kandidat.zahl,
                                "wert_ok": treffer_wert, "arm_ok": arm_ok,
                                "zeitpunkt_ok": zt_ok,
                                "gruppe": graph.gruppe(zeile),
                                "label": graph.label(zeile)})
                            if treffer_wert:
                                befund["mit_wert"] = True
                            if treffer_wert and arm_ok and zt_ok:
                                befund["vollstaendig"] = True

        if befund["modelltreffer"] == 0:
            ergebnis = "kein_modelltreffer"
        elif befund["vollstaendig"]:
            ergebnis = "vollstaendig"
        elif befund["mit_wert"]:
            ergebnis = "adresse_mit_wert"
        else:
            ergebnis = "adresse_ohne_wert"
        zaehler[ergebnis] += 1
        if befund["mit_wert"]:
            zaehler["adresse_mit_wert_gesamt"] = zaehler.get(
                "adresse_mit_wert_gesamt", 0) + 1
        faelle.append({"record_id": a["record_id"], "arm": a["arm"],
                       "outcome": erwartet_outcome[:60], "pruefwert": a["pruefwert"],
                       "erwarteter_arm_name": erwarteter_arm_name,
                       "ergebnis": ergebnis, "modelltreffer": befund["modelltreffer"],
                       "zellen": sorted(befund["zellen"], key=lambda z: (not z["wert_ok"], not z["arm_ok"]))[:6]})

    ergebnis = {
        "zweck": "Nachauswertung Pilot B: Adresse aus Modellbeleg + Record-Arm",
        "hinweis": "kein neuer Modellaufruf, Cache-Antworten aus Pilot B",
        "anker": len(anker),
        "ergebnis": {k: v for k, v in zaehler.items()
                     if k in ("adresse_ohne_wert", "kein_modelltreffer",
                              "vollstaendig")},
        "zelle_mit_wert": sum(1 for f in faelle if any(z["wert_ok"] for z in f["zellen"])),
        "vollstaendig_mit_zeitpunktpruefung": sum(
            1 for f in faelle if f["ergebnis"] == "vollstaendig"
            and any(z["wert_ok"] and z["arm_ok"] and z["zeitpunkt_ok"]
                    for z in f["zellen"])),
        "vollstaendig": sum(1 for f in faelle if f["ergebnis"] == "vollstaendig"),
        "faelle": faelle,
    }
    (OUT / "v22p_09b_adresse.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "faelle"},
                     ensure_ascii=False, indent=1))
    for f in faelle[:8]:
        print(f"  {f['record_id']:12} {f['arm']:12} {f['outcome'][:26]:26} "
              f"{f['ergebnis']:18} treffer={f['modelltreffer']} "
              f"zellen={[(z['tabelle'], z['zeile'], z['spalte'], z['wert_ok'], z['arm_ok'], z['zeitpunkt_ok']) for z in f['zellen'][:3]]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
