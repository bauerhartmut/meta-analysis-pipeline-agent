"""Arm-Mapping-Diagnostik fuer Pilot B (nur Cache, kein Modellaufruf).

Teilt die abgelehnten Anker in zwei Klassen:

    namens_mapping        Orientierung passt, aber der Record-Armname kommt in
                          der Tabelle nicht woertlich vor
    orientierung_falsch   die Armbezeichnungen stehen auf der anderen Achse als
                          erkannt
    orientierung_unbekannt  keine Orientierung erkannt
    beide                 falsche/unbekannte Orientierung und kein woertlicher
                          Armname

Der Aehnlichkeitsvergleich ist **nur Diagnose**. Es wird nichts zugeordnet.

Ausgabe: v22p_11_armdiagnose.json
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
ADRESSEN = OUT / "v22p_10_adressbildung.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402
from extended_benchmark.zuordnung.aehnlichkeit import signale  # noqa: E402
from extended_benchmark.zuordnung.orientation import bestimme_orientierung  # noqa: E402
from extended_benchmark.zuordnung.zelladresse import arm_spalten, arm_zeilen  # noqa: E402

DOKUMENTE = ("PMC4319071", "PMC5380326")

def _pilot_b():
    spec = importlib.util.spec_from_file_location(
        "pilot_b", Path(__file__).with_name("v22p_09_verifikation.py"))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul

p9 = _pilot_b()


def _toleranz(text: str) -> float:
    stellen = [len(m) for m in re.findall(r"\d+(?:[.,](\d+))?", text) if m]
    return 0.5 * 10 ** (-max(stellen)) if stellen else 1e-9


def _naechster(name: str, kandidaten: list[str]) -> dict:
    """Bester Aehnlichkeitswert - nur zur Diagnose, keine Zuordnung."""
    bester = {"kandidat": "", "wert": 0.0, "art": "", "detail": ""}
    for kandidat in kandidaten:
        for signal in signale(name, kandidat):
            if signal.wert > bester["wert"]:
                bester = {"kandidat": kandidat, "wert": round(signal.wert, 2),
                          "art": signal.art, "stark": signal.stark,
                          "detail": signal.detail[:80]}
    return bester


def main() -> int:
    kontext = {r["record_id"]: r
               for r in json.loads(KONTEXT.read_text(encoding="utf-8"))["kontext"]}
    vorher = {f["record_id"] + "|" + f["arm"]: f
              for f in json.loads(ADRESSEN.read_text(encoding="utf-8"))["faelle"]}

    anker = []
    for z in json.loads(ANKER.read_text(encoding="utf-8"))["zeilen"]:
        if z["status"] != "derived" or z["dokument_id"] not in DOKUMENTE:
            continue
        m = re.search(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)",
                      z["fundstelle"].split(" | ")[-1])
        if not m:
            continue
        anker.append(dict(z, pruefwert=float(m.group(2).replace(",", "."))))

    # Tabellen, in denen das Modell (Pilot B, Cache) das Record-Outcome belegt.
    modell_tabellen: dict[str, dict[str, list[str]]] = {}
    for dok_id in DOKUMENTE:
        dokument = lade_dokument(XML / f"{dok_id}.xml")
        outcomes = []
        for r in kontext.values():
            if r["dokument"] != dok_id:
                continue
            text = (r.get("outcome") or "").strip()
            if text and text not in outcomes:
                outcomes.append(text)
        for tabelle in dokument.tabellen:
            graph = baue_graph(tabelle)
            antwort = p9._pilot.frage(p9._prompt(tabelle, graph, outcomes))
            geparst = p9._parse(antwort["antwort_roh"])
            for eintrag in geparst.get("treffer", []):
                if eintrag["konfidenz"] < p9.KONFIDENZ_SCHWELLE:
                    continue
                for r_id, r in kontext.items():
                    if r["dokument"] != dok_id:
                        continue
                    if p9._pilot._gleich(eintrag["outcome"], r.get("outcome", "")):
                        modell_tabellen.setdefault(r_id, {}).setdefault(
                            r.get("outcome", ""), []).append(tabelle.tabelle_id)

    dokumente = {}
    diagnosen = []
    zaehler = {"kein_fehler": 0, "namens_mapping": 0, "orientierung_falsch": 0,
               "orientierung_unbekannt": 0, "beide": 0}

    for a in anker:
        dok_id = a["dokument_id"]
        if dok_id not in dokumente:
            dokumente[dok_id] = lade_dokument(XML / f"{dok_id}.xml")
        record = kontext.get(a["record_id"], {})
        arm_name = record.get(a["arm"], "")
        partner_name = record.get("comparator" if a["arm"] == "intervention"
                                 else "intervention", "")
        status_vorher = vorher.get(f"{a['record_id']}|{a['arm']}", {})

        # Tabelle bestimmen: die aus dem vorherigen Lauf mit den meisten Adressen
        beste = None
        for tabelle in dokumente[dok_id].tabellen:
            graph = baue_graph(tabelle)
            namen = [record.get("intervention") or "", record.get("comparator") or ""]
            orientierung = bestimme_orientierung(graph, namen)
            z_arm = arm_zeilen(graph, arm_name)
            s_arm = arm_spalten(graph, arm_name)
            z_partner = arm_zeilen(graph, partner_name)
            s_partner = arm_spalten(graph, partner_name)
            treffer = len(z_arm) + len(s_arm) + len(z_partner) + len(s_partner)
            kandidaten = kandidaten_aus_tabelle(tabelle)
            mit_wert = any(abs(k.zahl - a["pruefwert"]) <= _toleranz(m.group(0)) + 1e-9
                           for k in kandidaten)
            in_modell = tabelle.tabelle_id in modell_tabellen.get(
                a["record_id"], {}).get(record.get("outcome", ""), [])
            rang = (in_modell, mit_wert, treffer)
            if beste is None or rang > beste["rang"]:
                beste = {"rang": rang, "tabelle": tabelle, "graph": graph,
                         "orientierung": orientierung, "z_arm": z_arm, "s_arm": s_arm,
                         "z_partner": z_partner, "s_partner": s_partner}

        tabelle, graph = beste["tabelle"], beste["graph"]
        orientierung = beste["orientierung"]
        achse_arm = ("beide" if beste["z_arm"] and beste["s_arm"] else
                     "zeile" if beste["z_arm"] else
                     "spalte" if beste["s_arm"] else "keine")
        art = orientierung.art
        art_achse = ("spalte" if art == "arme_in_spalten" else
                     "zeile" if art == "arme_in_zeilen" else "")

        if status_vorher.get("ergebnis") in ("korrekt", "mehrdeutig"):
            klasse = "kein_fehler"
        elif art == "unklar" and achse_arm == "keine":
            klasse = "beide"
        elif art == "unklar":
            klasse = "orientierung_unbekannt"
        elif achse_arm == "keine":
            klasse = "namens_mapping"
        elif art_achse != achse_arm and achse_arm != "beide":
            klasse = "orientierung_falsch"
        else:
            klasse = "namens_mapping"

        zeilen_labels = [graph.label(z) for z in tabelle.datenzeilen if graph.label(z)]
        spalten_koepfe = [" | ".join(k) for s, k in sorted(graph.kopf_je_spalte.items()) if k]
        kandidatenachse = zeilen_labels if achse_arm == "zeile" else spalten_koepfe
        aehnlich = _naechster(arm_name, kandidatenachse) if kandidatenachse else {}

        zaehler[klasse] += 1
        diagnosen.append({
            "record_id": a["record_id"], "dokument": dok_id,
            "tabelle": tabelle.tabelle_id, "arm": a["arm"],
            "record_intervention": record.get("intervention", ""),
            "record_comparator": record.get("comparator", ""),
            "armname_gesucht": arm_name,
            "orientierung": art, "orientierung_status": orientierung.status,
            "orientierung_beleg": orientierung.hinweis,
            "orientierung_treffer_kopf": orientierung.treffer_kopf,
            "orientierung_treffer_zeile": orientierung.treffer_zeile,
            "tabellenarme_zeilen": [f"Z{z}: {graph.label(z)}" for z in beste["z_arm"] + beste["z_partner"]],
            "tabellenarme_spalten": [f"S{s}: {' | '.join(graph.kopf(s))}"
                                     for s in sorted(set(beste["s_arm"] + beste["s_partner"]))],
            "achse_arm_gefunden": achse_arm,
            "arm_woertlich": achse_arm != "keine",
            "aehnlichster_name": aehnlich,
            "ergebnis_vorher": status_vorher.get("ergebnis", ""),
            "fehlerklasse": klasse,
        })

    ergebnis = {
        "zweck": "Arm-Mapping-Diagnostik: Namensproblem oder Orientierungsproblem",
        "hinweis": "kein Modellaufruf, keine Zuordnung, Aehnlichkeit nur Diagnose",
        "anker": len(diagnosen),
        "klassen": zaehler,
        "orientierung_korrekt": sum(1 for d in diagnosen
                                    if (d["orientierung"] == "arme_in_spalten"
                                        and d["achse_arm_gefunden"] in ("spalte", "beide"))
                                    or (d["orientierung"] == "arme_in_zeilen"
                                        and d["achse_arm_gefunden"] in ("zeile", "beide"))),
        "orientierung_falsch": sum(1 for d in diagnosen
                                   if d["fehlerklasse"] == "orientierung_falsch"),
        "orientierung_unbekannt": sum(1 for d in diagnosen
                                      if d["orientierung"] == "unklar"),
        "faelle": diagnosen,
    }
    (OUT / "v22p_11_armdiagnose.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "faelle"},
                     ensure_ascii=False, indent=1))
    for d in diagnosen:
        print(f"  {d['record_id']:12} {d['arm']:12} {d['tabelle']:22} "
              f"{d['orientierung']:16} achse={d['achse_arm_gefunden']:7} "
              f"arm='{d['armname_gesucht'][:24]:24}' "
              f"{d['fehlerklasse']:22} naehe={d['aehnlichster_name'].get('wert')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
