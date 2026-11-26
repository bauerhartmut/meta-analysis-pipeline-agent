"""Deterministische Adressbildung fuer Pilot B, ohne Modellaufruf.

Fuer jeden Modelltreffer (Tabelle + Outcome + Beleg) werden die Koordinaten
deterministisch gebildet:

    Arme in Zeilen:  Armzeile aus dem Record-Armnamen, Outcome-Spalte aus dem
                     Beleg (Kopfkette)
    Arme in Spalten: Armspalte aus dem Record-Armnamen, Outcome-Zeile aus dem
                     Beleg (Zeilenlabel)

Zeitpunkt aus Gruppenzeile oder Kopfkette. Zahl aus dem XML-Kandidaten.

Kategorien je Anker: korrekt, mehrdeutig, falsch, abgelehnt, fehlender_wert.
Fehlerursachen getrennt: outcome, adressbildung, arm, zeitpunkt.

Ausgabe: v22p_10_adressbildung.json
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
from extended_benchmark.zuordnung.zelladresse import (  # noqa: E402
    adressen,
    arm_spalten,
    arm_zeilen,
)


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

    modell = {}
    for dok_id, tabelle, graph, kandidaten, outcomes in tabellen:
        antwort = pilot.frage(p9._prompt(tabelle, graph, outcomes))  # Cache
        modell[(dok_id, tabelle.tabelle_id)] = p9._parse(antwort["antwort_roh"])

    zaehler = {"korrekt": 0, "mehrdeutig": 0, "falsch": 0, "abgelehnt": 0,
               "fehlender_wert": 0}
    ursachen = {"outcome": 0, "adressbildung": 0, "arm": 0, "zeitpunkt": 0}
    faelle = []

    for a in anker:
        dok_id = a["dokument_id"]
        record = kontext.get(a["record_id"], {})
        erwartet_outcome = record.get("outcome", "")
        arm_name = record.get(a["arm"], "")
        namen = [record.get("intervention") or "", record.get("comparator") or ""]
        rollen = {(record.get("intervention") or "").lower(): "intervention",
                  (record.get("comparator") or "").lower(): "comparator"}

        treffer_fuer_outcome = 0
        alle_adressen = []
        arm_in_tabelle = False
        for d, tabelle, graph, kandidaten, _outcomes in tabellen:
            if d != dok_id:
                continue
            orientierung = bestimme_orientierung(graph, namen)
            arme_in_zeilen = orientierung.art != "arme_in_spalten"
            if (arm_zeilen(graph, arm_name) if arme_in_zeilen
                    else arm_spalten(graph, arm_name)):
                arm_in_tabelle = True
            je_zelle: dict[tuple, list] = {}
            for kandidat in kandidaten:
                je_zelle.setdefault((kandidat.zeile, kandidat.spalte), []).append(kandidat)
            for eintrag in modell.get((d, tabelle.tabelle_id), {}).get("treffer", []):
                if not pilot._gleich(eintrag["outcome"], erwartet_outcome):
                    continue
                if eintrag["konfidenz"] < p9.KONFIDENZ_SCHWELLE:
                    continue
                treffer_fuer_outcome += 1
                for adresse in adressen(graph, orientierung, arm_name,
                                        eintrag["beleg"], eintrag["zeile"],
                                        eintrag["spalte"]):
                    zellen = je_zelle.get((adresse.zeile, adresse.spalte), [])
                    wert = any(abs(k.zahl - a["pruefwert"]) <= a["toleranz"] + 1e-9
                               for k in zellen)
                    arm = binde_arm(graph, adresse.zeile, adresse.spalte,
                                    orientierung, rollen)
                    alle_adressen.append({
                        "tabelle": tabelle.tabelle_id, "zeile": adresse.zeile,
                        "spalte": adresse.spalte, "wert": wert,
                        "arm": arm.arm, "arm_status": arm.status,
                        "arm_ok": arm.arm == a["arm"] and arm.status == "bound",
                        "zeitpunkt": adresse.zeitpunkt,
                        "quelle_zeitpunkt": adresse.quelle_zeitpunkt,
                        "beleg": eintrag["beleg"][:80]})

        mit_wert = [x for x in alle_adressen if x["wert"]]
        zeitpunkte = {x["zeitpunkt"] for x in mit_wert if x["zeitpunkt"]}

        if treffer_fuer_outcome == 0:
            ergebnis, ursache = "abgelehnt", "outcome"
        elif not alle_adressen:
            # Zwei verschiedene Ursachen: der Record-Arm kommt in der Tabelle
            # nicht vor, oder der Beleg trifft keine Spalte/Zeile.
            ergebnis = "abgelehnt"
            ursache = "adressbildung" if arm_in_tabelle else "arm"
        elif not mit_wert:
            ergebnis, ursache = "fehlender_wert", "adressbildung"
        elif len(zeitpunkte) != 1:
            ergebnis, ursache = "mehrdeutig", "zeitpunkt"
        elif not any(x["arm_ok"] for x in mit_wert):
            ergebnis, ursache = "falsch", "arm"
        else:
            ergebnis, ursache = "korrekt", ""
        zaehler[ergebnis] += 1
        if ursache:
            ursachen[ursache] += 1

        faelle.append({
            "record_id": a["record_id"], "arm": a["arm"],
            "outcome": erwartet_outcome[:60], "pruefwert": a["pruefwert"],
            "ergebnis": ergebnis, "ursache": ursache,
            "modelltreffer_outcome": treffer_fuer_outcome,
            "adressen": len(alle_adressen),
            "adressen_mit_wert": len(mit_wert),
            "zeitpunkte": sorted(zeitpunkte),
            "beispiele": sorted(mit_wert, key=lambda x: not x["arm_ok"])[:4],
        })

    ergebnis = {
        "zweck": "Deterministische Adressbildung fuer Pilot B",
        "hinweis": "kein Modellaufruf; Cache-Antworten aus Pilot B",
        "anker": len(anker),
        "ergebnis": zaehler,
        "ursachen": ursachen,
        "vorher": {
            "p6_regelbasiert": {"korrekt": 0, "mehrdeutig": 20, "falsch": 0,
                                "abgelehnt": 0, "fehlender_wert": 0},
            "pilot_a": {"korrekt": 0, "mehrdeutig": 10, "falsch": 10,
                        "abgelehnt": 0, "fehlender_wert": 0},
            "pilot_b_roh": {"korrekt": 0, "mehrdeutig": 20, "falsch": 0,
                            "abgelehnt": 0, "fehlender_wert": 0},
        },
        "zeitpunktregel": "Zeitpunkt aus Gruppenzeile/Kopfkette; genau einer "
                          "unter den werttragenden Zellen, sonst mehrdeutig. "
                          "Der Anker nennt keinen Zeitpunkt.",
        "faelle": faelle,
    }
    (OUT / "v22p_10_adressbildung.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "faelle"},
                     ensure_ascii=False, indent=1))
    for f in faelle:
        print(f"  {f['record_id']:12} {f['arm']:12} {f['outcome'][:24]:24} "
              f"{f['ergebnis']:14} {f['ursache']:14} adr={f['adressen']:3} "
              f"mitWert={f['adressen_mit_wert']:2} zt={f['zeitpunkte'][:2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
