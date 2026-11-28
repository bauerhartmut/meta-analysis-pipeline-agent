#!/usr/bin/env python3
"""Phase-0-Zugangspruefung fuer META-REBUILD-02: Octary et al. 2023.

Fall: Vitamin D und Sturz-/Frakturrisiko bei aelteren Erwachsenen
(DOI 10.4235/agmr.23.0047, PMC10556715), 17 RCTs; Fraktur-Pool mit k = 8.

Das Skript prueft zwei Dinge, die vor einem Extraktionsbenchmark belegt sein
muessen:

1. Abgleich der Fraktur-Abbildung (Fig. 3). Die acht Zeilen werden aus dem
   Volltext gelesen; nachgerechnet werden RevMan-Groessen (Odds Ratio je
   Studie, DerSimonian-Laird-Poolung, Q, tau², I², Z, Wald-KI mit 1,96).
   Stimmen Summen, Q, tau², I² und Z, gilt die Ablesung als gesichert.
2. Aufloesung der acht Primaerstudien ueber Europe PMC (nur mit --netz):
   DOI, PMID, PMCID und OA-Kennzeichen. Es wird nichts heruntergeladen.

Standard ist ein reiner Offline-Lauf ohne Netzanfrage. Kein Modellaufruf,
keine Aenderung an Benchmark, Goldwerten oder frueheren Fallordnern.

Aufruf::

    python scripts/octary2023_phase0.py
    python scripts/octary2023_phase0.py --netz
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALL = ROOT / "data" / "meta_nachbau" / "rebuild02_octary2023"

EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
UA = "AIResearch-MetaRebuild-Phase0/1.0 (Forschungsprojekt, lokal)"

# Fig. 3, Zeile fuer Zeile aus dem Volltext gelesen (RevMan 5.4.1, M-H random).
# ref = Nummer im Literaturverzeichnis der Meta-Analyse, subgruppe = 1.1.1/1.1.2,
# jahr = Publikationsjahr laut Literaturverzeichnis (Schluessel der Aufloesung).
ZEILEN = [
    {"studie": "Flicker 2005", "ref": 31, "jahr": 2005, "subgruppe": "1.1.1 Vitamin D2",
     "e1": 25, "n1": 313, "e2": 35, "n2": 312, "gewicht": 6.0,
     "or": 0.69, "lo": 0.40, "hi": 1.18,
     "suchtitel": "Should older people in residential care receive vitamin D to prevent falls"},
    {"studie": "Law 2006", "ref": 39, "jahr": 2006, "subgruppe": "1.1.1 Vitamin D2",
     "e1": 88, "n1": 1762, "e2": 71, "n2": 1955, "gewicht": 14.3,
     "or": 1.39, "lo": 1.01, "hi": 1.92,
     "suchtitel": "Vitamin D supplementation and the prevention of fractures and falls"},
    {"studie": "Smith 2007", "ref": 32, "jahr": 2007, "subgruppe": "1.1.1 Vitamin D2",
     "e1": 306, "n1": 4727, "e2": 279, "n2": 4713, "gewicht": 31.4,
     "or": 1.10, "lo": 0.93, "hi": 1.30,
     "suchtitel": "Effect of annual intramuscular vitamin D on fracture risk in elderly men and women"},
    {"studie": "Grant 2005", "ref": 28, "jahr": 2005, "subgruppe": "1.1.2 Vitamin D3",
     "e1": 212, "n1": 1343, "e2": 196, "n2": 1332, "gewicht": 24.8,
     "or": 1.09, "lo": 0.88, "hi": 1.34,
     "suchtitel": "Oral vitamin D3 and calcium for secondary prevention of low-trauma fractures in elderly people"},
    {"studie": "Pfeifer 2009", "ref": 36, "jahr": 2009, "subgruppe": "1.1.2 Vitamin D3",
     "e1": 7, "n1": 122, "e2": 12, "n2": 120, "gewicht": 2.0,
     "or": 0.55, "lo": 0.21, "hi": 1.44,
     "suchtitel": "Effects of a long-term vitamin D and calcium supplementation on falls and parameters of muscle function"},
    {"studie": "Sanders 2010", "ref": 41, "jahr": 2010, "subgruppe": "1.1.2 Vitamin D3",
     "e1": 137, "n1": 1131, "e2": 109, "n2": 1125, "gewicht": 18.6,
     "or": 1.28, "lo": 0.98, "hi": 1.68,
     "suchtitel": "Annual high-dose oral vitamin D and falls and fractures in older women"},
    {"studie": "Glendenning 2012", "ref": 40, "jahr": 2012, "subgruppe": "1.1.2 Vitamin D3",
     "e1": 10, "n1": 353, "e2": 10, "n2": 333, "gewicht": 2.4,
     "or": 0.94, "lo": 0.39, "hi": 2.29,
     "suchtitel": "Effects of three-monthly oral 150,000 IU cholecalciferol supplementation on falls, mobility, and muscle strength"},
    {"studie": "Hin 2017", "ref": 38, "jahr": 2017, "subgruppe": "1.1.2 Vitamin D3",
     "e1": 6, "n1": 204, "e2": 1, "n2": 101, "gewicht": 0.4,
     "or": 3.03, "lo": 0.36, "hi": 25.52,
     "suchtitel": "Optimum dose of vitamin D for disease prevention in older people"},
]

# Gedruckte Poolwerte der Gesamtzeile und der beiden Subgruppen.
GEDRUCKT = {
    "gesamt": {"n1": 9955, "n2": 9991, "e1": 791, "e2": 713,
               "or": 1.12, "lo": 0.97, "hi": 1.29,
               "q": 9.19, "df": 7, "tau2": 0.01, "i2": 24.0, "z": 1.59},
    "1.1.1 Vitamin D2": {"n1": 6802, "n2": 6980, "e1": 419, "e2": 385,
                         "or": 1.09, "lo": 0.82, "hi": 1.45,
                         "q": 5.01, "df": 2, "tau2": 0.04, "i2": 60.0, "z": 0.58},
    "1.1.2 Vitamin D3": {"n1": 3153, "n2": 3011, "e1": 372, "e2": 328,
                         "or": 1.13, "lo": 0.96, "hi": 1.34,
                         "q": 4.16, "df": 4, "tau2": 0.00, "i2": 4.0, "z": 1.44},
}


def studien_or(e1: int, n1: int, e2: int, n2: int) -> dict:
    """Odds Ratio mit Woolf-Varianz auf der Log-Skala; 0,5-Korrektur bei Nullzellen."""
    a, b, c, d = e1, n1 - e1, e2, n2 - e2
    korrektur = 0.5 if 0 in (a, b, c, d) else 0.0
    a, b, c, d = a + korrektur, b + korrektur, c + korrektur, d + korrektur
    y = math.log((a * d) / (b * c))
    var = 1.0 / a + 1.0 / b + 1.0 / c + 1.0 / d
    return {"y": y, "var": var, "se": math.sqrt(var)}


def dl_pool(zeilen: list) -> dict:
    """DerSimonian-Laird mit neu geschaetztem tau² und Wald-KI (1,96)."""
    einzeln = [studien_or(z["e1"], z["n1"], z["e2"], z["n2"]) for z in zeilen]
    w = [1.0 / s["var"] for s in einzeln]
    sw = sum(w)
    y_fix = sum(wi * s["y"] for wi, s in zip(w, einzeln)) / sw
    q = sum(wi * (s["y"] - y_fix) ** 2 for wi, s in zip(w, einzeln))
    df = len(zeilen) - 1
    c = sw - sum(wi * wi for wi in w) / sw
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    ws = [1.0 / (s["var"] + tau2) for s in einzeln]
    sws = sum(ws)
    y = sum(wi * s["y"] for wi, s in zip(ws, einzeln)) / sws
    se = math.sqrt(1.0 / sws)
    i2 = max(0.0, (q - df) / q) * 100.0 if q > 0 else 0.0
    return {
        "or": math.exp(y), "lo": math.exp(y - 1.96 * se), "hi": math.exp(y + 1.96 * se),
        "q": q, "df": df, "tau2": tau2, "i2": i2, "z": y / se,
        "gewichte": [100.0 * wi / sws for wi in ws],
        "einzeln": [{"or": math.exp(s["y"]),
                     "lo": math.exp(s["y"] - 1.96 * s["se"]),
                     "hi": math.exp(s["y"] + 1.96 * s["se"])} for s in einzeln],
    }


def pruefe(name: str, zeilen: list, soll: dict, toleranz: dict) -> dict:
    ist = dl_pool(zeilen)
    summen = {
        "n1": sum(z["n1"] for z in zeilen), "n2": sum(z["n2"] for z in zeilen),
        "e1": sum(z["e1"] for z in zeilen), "e2": sum(z["e2"] for z in zeilen),
    }
    abw = {k: abs(ist[k] - soll[k]) for k in ("or", "lo", "hi", "q", "tau2", "i2", "z")}
    summen_ok = all(summen[k] == soll[k] for k in summen)
    passt = summen_ok and all(abw[k] <= toleranz[k] for k in abw)
    return {"gruppe": name, "gedruckt": soll, "nachgerechnet": {
        k: round(ist[k], 6) for k in ("or", "lo", "hi", "q", "tau2", "i2", "z")},
        "summen": summen, "summen_stimmen": summen_ok,
        "abweichung": {k: round(v, 6) for k, v in abw.items()},
        "gewichte_nachgerechnet": [round(g, 1) for g in ist["gewichte"]],
        "passt": passt}


def hole(url: str, timeout: int = 40) -> tuple:
    anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            return int(antwort.status), antwort.read()
    except Exception as e:                                    # noqa: BLE001
        return 0, str(type(e).__name__ + ": " + str(e)).encode()


def epmc_aufloesen(titel: str, jahr: str, nachname: str) -> dict:
    """Titelsuche, aber nur Treffer mit passendem Jahr und Erstautor gelten.

    Die reine Titelsuche liefert bei diesem Korpus Leserbriefe und Korrigenda
    mit fast identischem Titel (Law 2006, Hin 2017). Deshalb wird zuerst mit
    PUB_YEAR gesucht und danach unter den Treffern der Datensatz gewaehlt,
    dessen Erstautor und Jahr stimmen. Ohne solche Uebereinstimmung bleibt die
    Zeile offen; es wird nie der erste Treffer ungeprueft uebernommen.
    """
    treffer: list = []
    for frage in ('TITLE:"' + titel + '" AND PUB_YEAR:' + str(jahr),
                  'TITLE:"' + titel + '"'):
        url = EPMC_SEARCH + "?" + urllib.parse.urlencode(
            {"query": frage, "format": "json", "resultType": "core", "pageSize": 10})
        status, roh = hole(url)
        if status != 200:
            return {"fehler": roh.decode("utf-8", "replace")[:120]}
        daten = json.loads(roh.decode("utf-8", "replace"))
        treffer = ((daten.get("resultList") or {}).get("result") or [])
        passend = [r for r in treffer
                   if (r.get("pubYear") or "") == str(jahr)
                   and nachname.lower() in (r.get("authorString") or "").lower()]
        if passend:
            treffer = passend
            break
        if treffer:
            break                                        # zweite Chance ohne Jahr
    if not treffer:
        return {"fehler": "kein Treffer"}
    r = treffer[0]
    autor_ok = bool(r.get("authorString")
                    and nachname.lower() in r["authorString"].lower())
    jahr_ok = (r.get("pubYear") or "") == str(jahr)
    return {
        "zuordnung": ("autor+jahr" if autor_ok and jahr_ok
                      else "jahr" if jahr_ok else "offen"),
        "titel": (r.get("title") or "")[:160],
        "autoren": (r.get("authorString") or "")[:80],
        "journal": r.get("journalTitle") or "",
        "jahr": r.get("pubYear") or "",
        "doi": r.get("doi") or "",
        "pmid": r.get("pmid") or "",
        "pmcid": r.get("pmcid") or "",
        "oa": r.get("isOpenAccess") or "",
        "in_pmc": r.get("inPMC") or "",
        "in_epmc": r.get("inEPMC") or "",
        "pdf": r.get("hasPDF") or "",
        "lizenz": r.get("license") or "",
        "weitere_treffer": len(treffer),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--netz", action="store_true",
                        help="die acht Studien ueber Europe PMC aufloesen")
    parser.add_argument("--pause", type=float, default=0.6,
                        help="Pause zwischen Netzanfragen in Sekunden")
    args = parser.parse_args()

    FALL.mkdir(parents=True, exist_ok=True)
    protokoll = {
        "stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fall": "rebuild02_octary2023",
        "doi": "10.4235/agmr.23.0047",
        "pmcid": "PMC10556715",
        "k_fraktur": len(ZEILEN),
        "modus": "netz" if args.netz else "offline",
        "abgleich": [], "studien": [], "grenzen": [],
    }

    print("== Fig. 3 (Fraktur), k = " + str(len(ZEILEN)) + " ==")
    toleranz = {"or": 0.005, "lo": 0.01, "hi": 0.01, "q": 0.02,
                "tau2": 0.005, "i2": 1.0, "z": 0.01}
    gesamt = pruefe("gesamt", ZEILEN, GEDRUCKT["gesamt"], toleranz)
    protokoll["abgleich"].append(gesamt)
    print("  Pool:        " + f"{gesamt['nachgerechnet']['or']:.4f} "
          f"[{gesamt['nachgerechnet']['lo']:.3f}; {gesamt['nachgerechnet']['hi']:.3f}] "
          f"(gedruckt 1,12 [0,97; 1,29])  passt={gesamt['passt']}")
    print("  Summen:      " + str(gesamt["summen"]) + "  stimmen="
          + str(gesamt["summen_stimmen"]))
    for name in ("1.1.1 Vitamin D2", "1.1.2 Vitamin D3"):
        teil = pruefe(name, [z for z in ZEILEN if z["subgruppe"] == name],
                      GEDRUCKT[name], toleranz)
        protokoll["abgleich"].append(teil)
        print("  " + name.ljust(18) + f"{teil['nachgerechnet']['or']:.4f} "
              f"[{teil['nachgerechnet']['lo']:.3f}; {teil['nachgerechnet']['hi']:.3f}]"
              "  passt=" + str(teil["passt"]))

    # Zeilen mit nachgerechneten Einzel-OR als CSV (Reproduktionsbeleg).
    mit_einzel = dl_pool(ZEILEN)
    with (FALL / "fig3_zeilen.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["studie", "ref", "subgruppe", "e1", "n1", "e2", "n2",
                         "or_gedruckt", "lo_gedruckt", "hi_gedruckt",
                         "or_nachgerechnet", "lo_nachgerechnet", "hi_nachgerechnet",
                         "gewicht_gedruckt", "gewicht_nachgerechnet"])
        for z, e in zip(ZEILEN, mit_einzel["einzeln"]):
            writer.writerow([z["studie"], z["ref"], z["subgruppe"], z["e1"], z["n1"],
                             z["e2"], z["n2"], z["or"], z["lo"], z["hi"],
                             round(e["or"], 4), round(e["lo"], 4), round(e["hi"], 4),
                             z["gewicht"], ""])
    # Gewichte nachtragen (Spalte am Ende, damit die Reihenfolge oben lesbar bleibt).
    with (FALL / "fig3_zeilen.csv").open(encoding="utf-8-sig", newline="") as f:
        zeilen_csv = list(csv.reader(f))
    for i, g in enumerate(mit_einzel["gewichte"], start=1):
        zeilen_csv[i][-1] = str(round(g, 1))
    with (FALL / "fig3_zeilen.csv").open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(zeilen_csv)

    if args.netz:
        print("== Primaerstudien ueber Europe PMC ==")
        for z in ZEILEN:
            treffer = epmc_aufloesen(z["suchtitel"], z["jahr"], z["studie"].split()[0])
            time.sleep(args.pause)
            eintrag = {"studie": z["studie"], "ref": z["ref"], **treffer}
            protokoll["studien"].append(eintrag)
            print("  " + z["studie"].ljust(18)
                  + (treffer.get("doi") or "-").ljust(34)
                  + (treffer.get("pmcid") or "-").ljust(14)
                  + " OA=" + (treffer.get("oa") or "-")
                  + " pdf=" + (treffer.get("pdf") or "-")
                  + " zuordnung=" + (treffer.get("zuordnung") or "-")
                  + ("" if treffer.get("zuordnung") == "autor+jahr"
                     else "  ACHTUNG: nicht eindeutig"))
        eindeutig = sum(1 for s in protokoll["studien"]
                        if s.get("zuordnung") == "autor+jahr")
        mit_pmcid = sum(1 for s in protokoll["studien"] if s.get("pmcid"))
        print("  eindeutig zugeordnet: " + str(eindeutig) + "/" + str(len(ZEILEN))
              + ", mit PMCID: " + str(mit_pmcid))
    else:
        protokoll["grenzen"].append(
            "Offline-Lauf: DOIs, PMIDs und OA-Status der acht Studien nicht geprueft.")

    protokoll["grenzen"] += [
        "Die Fraktur-Zeilen stammen aus dem Vektortext der Abbildung im Verlags-PDF; "
        "eine unabhaengige Bildpruefung der Abbildung steht aus.",
        "Stimmen Summen und RevMan-Kennzahlen, ist die Ablesung gesichert; die "
        "Richtigkeit der Originalzahlen selbst belegt erst der Abgleich mit den "
        "acht Primaerpublikationen.",
        "Fig. 5 (Fraktur nach Dosis) ist im Fliesstext mit sechs und zwei Studien "
        "beschrieben; die Abbildung selbst zeigt andere Zeilenzahlen. Das betrifft "
        "den Fraktur-Pool Fig. 3 nicht, ist aber vor einer Verwendung zu klaeren.",
    ]
    (FALL / "abgleich.json").write_text(
        json.dumps(protokoll, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n  Tabellen:  data/meta_nachbau/rebuild02_octary2023/fig3_zeilen.csv")
    print("  Protokoll: data/meta_nachbau/rebuild02_octary2023/abgleich.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
